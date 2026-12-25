/*
BStone mod: static 3D models in the map and halls taller than one tile.

- maps/map_<n>.mesh       triangles already lit (written by tools/artgen/meshkit.py)
- maps/map_<n>_cells.txt  one line per rectangle of tiles, "type x0 y0 x1 y1":
    mesh    wall faces looking onto these tiles are not drawn: the model replaces them
    glass   no walking or shooting through, but you can see past it (glass, nose, engines)
    block   no walking, everything else passes (furniture of the model)

The map stays that of the engine: walls, doors, enemies and saves work as always.
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "3d_def.h"

namespace bstone_mod {

namespace {

enum CellFlag : std::uint8_t
{
	cf_mesh = 1,
	cf_glass = 2,
	cf_block = 4,
};

LevelMesh mesh_data;
std::uint8_t cells[MAPSIZE][MAPSIZE];
bool has_glass = false;

bool read_exact(void* out, std::size_t size, std::FILE* f)
{
	return std::fread(out, 1, size, f) == size;
}

} // namespace

void load_level_mesh(int global_index)
{
	const auto serial = mesh_data.serial + 1;
	mesh_data = LevelMesh{};
	mesh_data.serial = serial;
	std::memset(cells, 0, sizeof(cells));
	has_glass = false;

	if (global_index < 0)
	{
		return;
	}

	const auto base = get_mod_dir() + "maps/map_" + std::to_string(global_index);

	if (auto* f = open_file((base + "_cells.txt"), "rb"))
	{
		char kind[16];
		int x0, y0, x1, y1;

		while (std::fscanf(f, "%15s %d %d %d %d", kind, &x0, &y0, &x1, &y1) == 5)
		{
			const auto name = std::string{kind};
			const auto flag = static_cast<std::uint8_t>(name == "mesh" ? cf_mesh : (name == "glass" ? cf_glass : cf_block));
			has_glass = has_glass || flag == cf_glass;

			for (auto x = std::max(0, x0); x <= std::min(MAPSIZE - 1, x1); ++x)
			{
				for (auto y = std::max(0, y0); y <= std::min(MAPSIZE - 1, y1); ++y)
				{
					cells[x][y] = static_cast<std::uint8_t>(cells[x][y] | flag);
				}
			}
		}

		std::fclose(f);
	}

	auto* f = open_file((base + ".mesh"), "rb");

	if (f == nullptr)
	{
		return;
	}

	// "BSM2", hidden ceiling (0/1), number of pieces and of copies.
	// Piece: texture[48], vertices, xyz in thousandths (int16), uv over 65535 (uint16). Copy: label[16], piece, X and Y axes in the map, origin.
	struct Piece
	{
		std::string tex;
		std::vector<std::int16_t> xyz;
		std::vector<std::uint16_t> uv;
	};

	struct Instance
	{
		char tag[16];
		std::int32_t piece;
		float rx, ry, wx, wy, ox, oy, oz;
	};

	static_assert(sizeof(Instance) == 48, "Instance");

	char magic[4];
	std::int32_t head[3];
	auto pieces = std::vector<Piece>{};
	auto ok = read_exact(magic, 4, f) && std::memcmp(magic, "BSM2", 4) == 0 && read_exact(head, sizeof(head), f) &&
		head[1] >= 0 && head[1] < 256 && head[2] >= 0 && head[2] < 10000;

	for (auto i = 0; ok && i < head[1]; ++i)
	{
		char tex[49] = {};
		std::int32_t count = 0;
		ok = read_exact(tex, 48, f) && read_exact(&count, 4, f) && count > 0 && count < 1000000;

		if (ok)
		{
			auto p = Piece{};
			p.tex = tex;
			p.xyz.resize(static_cast<std::size_t>(count) * 3);
			p.uv.resize(static_cast<std::size_t>(count) * 2);
			ok = read_exact(p.xyz.data(), p.xyz.size() * 2, f) && read_exact(p.uv.data(), p.uv.size() * 2, f);
			pieces.push_back(std::move(p));
		}
	}

	for (auto i = 0; ok && i < head[2]; ++i)
	{
		auto in = Instance{};
		ok = read_exact(&in, sizeof(in), f) && in.piece >= 0 && in.piece < static_cast<int>(pieces.size());

		if (!ok)
		{
			break;
		}

		const auto& p = pieces[static_cast<std::size_t>(in.piece)];
		const auto tag = std::string{in.tag, strnlen(in.tag, 16)};
		const auto tex = hd_texture_id(p.tex.c_str());
		auto g = std::find_if(mesh_data.groups.begin(), mesh_data.groups.end(), [&](const MeshGroup& q) { return q.tex == tex && q.tag == tag; });

		if (g == mesh_data.groups.end())
		{
			mesh_data.groups.emplace_back();
			g = mesh_data.groups.end() - 1;
			g->tag = tag;
			g->tex = tex;
		}

		for (auto k = std::size_t{0}; k * 3 < p.xyz.size(); ++k)
		{
			const auto x = static_cast<float>(p.xyz[k * 3]) / 1000.0F;
			const auto y = static_cast<float>(p.xyz[(k * 3) + 1]) / 1000.0F;
			const auto z = static_cast<float>(p.xyz[(k * 3) + 2]) / 1000.0F;
			g->vertices.push_back(MeshVertex{in.ox + (x * in.rx) + (y * in.wx), in.oy + (x * in.ry) + (y * in.wy), in.oz + z,
				static_cast<float>(p.uv[k * 2]) / 65535.0F, static_cast<float>(p.uv[(k * 2) + 1]) / 65535.0F});
		}
	}

	if (ok)
	{
		mesh_data.hides_ceiling = head[0] != 0;
	}
	else
	{
		mesh_data.groups.clear();
	}

	std::fclose(f);
}

const LevelMesh& level_mesh()
{
	return mesh_data;
}

bool wall_side_hidden(int x, int y, int side)
{
	static const int d[4][2] = {{0, -1}, {1, 0}, {0, 1}, {-1, 0}};
	const auto nx = x + d[side & 3][0];
	const auto ny = y + d[side & 3][1];
	return nx >= 0 && ny >= 0 && nx < MAPSIZE && ny < MAPSIZE && (cells[nx][ny] & cf_mesh) != 0;
}

bool mesh_tile_taken(int x, int y)
{
	return x >= 0 && y >= 0 && x < MAPSIZE && y < MAPSIZE && (cells[x][y] & (cf_glass | cf_block)) != 0;
}

// tiles taken by the model: valid after loading a save too
void apply_mesh_blocks()
{
	for (auto x = 0; x < MAPSIZE; ++x)
	{
		for (auto y = 0; y < MAPSIZE; ++y)
		{
			if ((cells[x][y] & (cf_glass | cf_block)) != 0 && tilemap[x][y] == 0 && actorat[x][y] == nullptr)
			{
				actorat[x][y] = reinterpret_cast<objtype*>(static_cast<std::uintptr_t>(1));
			}
		}
	}
}

bool line_hits_glass(double x0, double y0, double x1, double y1)
{
	if (!has_glass)
	{
		return false;
	}

	const auto dx = x1 - x0;
	const auto dy = y1 - y0;
	const auto steps = static_cast<int>(std::sqrt((dx * dx) + (dy * dy)) / 0.1) + 1;

	for (auto i = 1; i < steps; ++i)
	{
		const auto x = static_cast<int>(x0 + (dx * i / steps));
		const auto y = static_cast<int>(y0 + (dy * i / steps));

		if (x >= 0 && y >= 0 && x < MAPSIZE && y < MAPSIZE && (cells[x][y] & cf_glass) != 0)
		{
			return true;
		}
	}

	return false;
}

} // namespace bstone_mod
