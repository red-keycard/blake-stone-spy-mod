/*
BStone mod: fonts and drawing of the high-definition screens (menu, introduction, dossier, manual).
*/

#ifndef BSTONE_MOD_PAINT_INCLUDED
#define BSTONE_MOD_PAINT_INCLUDED

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

#include "bstone_mod_file.h"
#include "bstone_mod.h"

namespace bstone_mod {

struct Rgb { std::uint8_t r, g, b; };

constexpr Rgb c_text{226, 232, 242};
constexpr Rgb c_dim{136, 150, 172};
constexpr Rgb c_off{78, 88, 106};
constexpr Rgb c_gold{246, 190, 84};
constexpr Rgb c_cyan{92, 214, 236};
constexpr Rgb c_red{236, 92, 74};
constexpr Rgb c_night{7, 11, 20};

struct Glyph { float x, y, w, h, xoff, yoff, adv; };

struct Font
{
	int tex = -1;
	float size = 1.0F, ascent = 1.0F, line = 1.0F, tw = 1.0F, th = 1.0F;
	Glyph glyphs[96]{};
};

inline Font load_font(const char* name)
{
	auto font = Font{};
	auto* f = open_file((get_mod_dir() + "hd/" + name + ".txt"), "rb");

	if (f == nullptr)
	{
		return font;
	}

	if (std::fscanf(f, "%f %f %f %f %f", &font.size, &font.ascent, &font.line, &font.tw, &font.th) == 5)
	{
		int c;
		auto g = Glyph{};

		while (std::fscanf(f, "%d %f %f %f %f %f %f %f", &c, &g.x, &g.y, &g.w, &g.h, &g.xoff, &g.yoff, &g.adv) == 8)
		{
			if (c >= 32 && c < 128)
			{
				font.glyphs[c - 32] = g;
			}
		}

		font.tex = hd_texture_id(name);
	}

	std::fclose(f);
	return font;
}

struct Painter
{
	std::vector<HdQuad>& out;
	float S;           // 1 = screen 1080 high
	int t_white, t_grad, t_glow;
	const Font& big;
	const Font& item;
	const Font& small;
	double fade;

	std::uint8_t alpha(double a) const
	{
		return static_cast<std::uint8_t>(std::max(0.0, std::min(1.0, a * fade)) * 255.0);
	}

	void quad(int tex, float x, float y, float w, float h, Rgb c, double a, float u0 = 0.0F, float v0 = 0.0F, float u1 = 1.0F, float v1 = 1.0F)
	{
		out.push_back(HdQuad{tex, x * S, y * S, (x + w) * S, (y + h) * S, u0, v0, u1, v1, c.r, c.g, c.b, alpha(a)});
	}

	void bar(float x, float y, float w, float h, Rgb c, double a)
	{
		quad(t_white, x, y, w, h, c, a);
	}

	void frame(float x, float y, float w, float h, float t, Rgb c, double a)
	{
		bar(x, y, w, t, c, a);
		bar(x, y + h - t, w, t, c, a);
		bar(x, y + t, t, h - (2 * t), c, a);
		bar(x + w - t, y + t, t, h - (2 * t), c, a);
	}

	float width(const Font& f, const std::string& s, float px, float track = 0.0F) const
	{
		auto w = 0.0F;

		for (const auto ch : s)
		{
			const auto i = static_cast<unsigned char>(ch);
			w += (i >= 32 && i < 128 ? f.glyphs[i - 32].adv : 0.0F) * px / f.size + track;
		}

		return s.empty() ? 0.0F : w - track;
	}

	// align: 0 left, 1 centre, 2 right; y = top edge of the line
	void text(const Font& f, const std::string& s, float x, float y, float px, Rgb c, double a, int align = 0, float track = 0.0F)
	{
		const auto k = px / f.size;
		x -= align == 0 ? 0.0F : width(f, s, px, track) * (align == 1 ? 0.5F : 1.0F);

		for (const auto ch : s)
		{
			const auto i = static_cast<unsigned char>(ch);

			if (i < 32 || i >= 128)
			{
				continue;
			}

			const auto& g = f.glyphs[i - 32];

			if (i != 32)
			{
				quad(f.tex, x + (g.xoff * k), y + (g.yoff * k), g.w * k, g.h * k, c, a,
					g.x / f.tw, g.y / f.th, (g.x + g.w) / f.tw, (g.y + g.h) / f.th);
			}

			x += (g.adv * k) + track;
		}
	}

	// reduces the size if the text does not fit
	float fit(const Font& f, const std::string& s, float px, float max_w) const
	{
		const auto w = width(f, s, px);
		return w > max_w ? px * max_w / w : px;
	}

	void toggle(float x, float y, bool on, bool selected)
	{
		bar(x, y, 64.0F, 30.0F, on ? c_gold : Rgb{52, 62, 80}, on ? 0.95 : 0.9);
		bar(x + (on ? 37.0F : 3.0F), y + 3.0F, 24.0F, 24.0F, on ? c_night : (selected ? c_text : c_dim), 1.0);
	}

	void slider(float x, float y, float w, double k, bool selected)
	{
		bar(x, y, w, 8.0F, Rgb{52, 62, 80}, 0.95);
		bar(x, y, static_cast<float>(w * k), 8.0F, selected ? c_gold : c_dim, 1.0);
		bar(x + static_cast<float>(w * k) - 6.0F, y - 9.0F, 12.0F, 26.0F, selected ? c_text : c_dim, 1.0);
	}
};

inline double smooth(double t)
{
	t = std::max(0.0, std::min(1.0, t));
	return t * t * (3.0 - (2.0 * t));
}

} // namespace bstone_mod

#endif // BSTONE_MOD_PAINT_INCLUDED
