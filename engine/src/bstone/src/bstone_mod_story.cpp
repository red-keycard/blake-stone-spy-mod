/*
BStone mod: the story. Introduction, dossier, mission debrief, manual, death and ending,
all in high definition. The pictures are drawn by tools/blender/story_art.py.

Each screen is a function that draws one frame (draw_) and a loop that reads the keys (run_screen).
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"
#include "bstone_mod_paint.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <string>
#include <vector>

#include "SDL.h"

#include "3d_def.h"
#include "audio.h"
#include "id_ca.h"
#include "id_sd.h"
#include "id_heads.h"
#include "id_in.h"
#include "id_vh.h"
#include "id_vl.h"

void sys_sleep_for(int milliseconds);
void in_handle_events();
void in_clear_mouse_deltas();
void ThreeDRefresh();
void CalcTics();
bool IN_CheckAck();
void IN_StartAck();

namespace bstone_mod {

namespace {

bool is_loading = false;       // the loading card is on screen

using Draw = std::function<void(Painter&, float, double)>; // pen, width (height = 1080), seconds since the start

Draw draw_;
double draw_start = 0.0;

double now_s()
{
	return SDL_GetTicks() / 1000.0;
}

bool pressed(ScanCode a, ScanCode b = ScanCode::sc_none, ScanCode c = ScanCode::sc_none)
{
	for (const auto k : {a, b, c})
	{
		if (k != ScanCode::sc_none && Keyboard[k])
		{
			Keyboard[k] = false;
			return true;
		}
	}

	return false;
}

// Shows a screen until keys() returns true. keys receives the seconds since the start.
void run_screen(const Draw& draw, const std::function<bool(double)>& keys)
{
	const auto old_hud = vid_is_hud;
	const auto old_movie = vid_is_movie;
	vid_is_hud = false;
	vid_is_movie = false;
	menu_view().active = false;
	VL_Bar(0, 0, vga_ref_width, vga_ref_height, 0);
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;
	IN_ClearKeysDown();
	draw_ = draw;
	draw_start = now_s();

	while (true)
	{
		const auto begin = SDL_GetTicks();
		in_handle_events();
		in_clear_mouse_deltas();

		if (keys(now_s() - draw_start))
		{
			break;
		}

		VW_UpdateScreen();
		const auto spent = SDL_GetTicks() - begin;

		if (spent < 10)
		{
			sys_sleep_for(static_cast<int>(10 - spent));
		}
	}

	IN_ClearKeysDown();
	draw_ = nullptr;
	is_loading = false;
	vid_is_hud = old_hud;
	vid_is_movie = old_movie;
}

std::vector<std::string> split_lines(const std::string& s)
{
	auto rows = std::vector<std::string>{};
	auto line = std::string{};

	for (const auto ch : s + "\n")
	{
		if (ch == '\n')
		{
			rows.push_back(line);
			line.clear();
		}
		else
		{
			line += ch;
		}
	}

	return rows;
}

// wraps by itself; returns the y below the last line. max_chars cuts the text (typewriter)
float paragraph(Painter& p, const Font& f, const std::string& s, float x, float y, float w, float px, Rgb c, double a, int max_chars = 100000)
{
	const auto step = px * 1.24F;
	auto left = max_chars;

	for (const auto& row : split_lines(s))
	{
		auto line = std::string{};
		auto word = std::string{};

		const auto flush = [&]()
		{
			const auto shown = line.substr(0, static_cast<std::size_t>(std::max(0, std::min(left, static_cast<int>(line.size())))));
			p.text(f, shown, x, y, px, c, a);
			left -= static_cast<int>(line.size());
			y += step;
			line.clear();
		};

		for (const auto ch : row + " ")
		{
			if (ch != ' ')
			{
				word += ch;
				continue;
			}

			const auto joined = line.empty() ? word : line + " " + word;

			if (!line.empty() && p.width(f, joined, px) > w)
			{
				flush();
				line = word;
			}
			else
			{
				line = joined;
			}

			word.clear();
		}

		flush();
	}

	return y;
}

// 16:9 full-screen picture with a slow pan: k goes from 0 to 1 during the scene
void picture(Painter& p, const char* name, float W, double k, double a, int move)
{
	const auto zoom = 1.04 + (0.07 * (move % 2 == 0 ? k : 1.0 - k));
	const auto s = std::max(static_cast<double>(W) / 1600.0, 1080.0 / 900.0) * zoom;
	const auto w = static_cast<float>(1600.0 * s);
	const auto h = static_cast<float>(900.0 * s);
	const auto side = static_cast<float>((k - 0.5) * (move % 4 < 2 ? 1.0 : -1.0) * 0.022) * w;
	p.quad(hd_texture_id(name), ((W - w) / 2.0F) + side, (1080.0F - h) / 2.0F, w, h, Rgb{255, 255, 255}, a);
}

void footer(Painter& p, const Font& f, float x, const std::vector<std::pair<std::string, std::string>>& keys, float y = 1018.0F)
{
	for (const auto& k : keys)
	{
		const auto w = p.width(f, k.first, 25.0F) + 22.0F;
		p.frame(x, y, w, 34.0F, 2.0F, c_dim, 0.9);
		p.text(f, k.first, x + 11.0F, y + 1.0F, 25.0F, c_text, 1.0);
		p.text(f, k.second, x + w + 12.0F, y + 1.0F, 26.0F, c_dim, 1.0);
		x += w + 46.0F + p.width(f, k.second, 26.0F);
	}
}

void backdrop(Painter& p, float W, const char* name, double dark)
{
	p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);
	const auto t = now_s();
	picture(p, name, W, 0.5 + (0.5 * std::sin(t * 0.11)), 1.0, 0);
	p.bar(0.0F, 0.0F, W, 1080.0F, c_night, dark);
}

float margin(float W)
{
	return std::max(56.0F, std::min(140.0F, (W - 1240.0F) * 0.2F));
}

void page_title(Painter& p, float left, const std::string& over, const std::string& title, double t)
{
	p.text(p.small, over, left + 2.0F, 58.0F, 26.0F, c_cyan, 0.9, 0, 5.0F);
	p.text(p.big, title, left - 3.0F, 76.0F, 88.0F, c_text, 1.0, 0, 1.0F);
	p.bar(left, 180.0F, static_cast<float>(120.0 * smooth(t / 0.5)), 4.0F, c_gold, 1.0);
}

// ==========================================================================
// Narrated scenes: introduction and ending
// ==========================================================================

struct Scene
{
	const char* picture;
	const char* title;
	const char* text;
	double seconds;
};

const Scene intro_scenes[] = {
	{"story_city", "London, 2140",
		"British Intelligence keeps one file it has never been able to close.\nThe name on the cover is Goldfire.", 8.0},
	{"story_institute", "Dr. Pyrus Goldfire",
		"Geneticist. Billionaire. The most generous man on Earth.\nHis STAR Institute feeds whole cities and asks for nothing. We asked why.", 9.0},
	{"story_lab", "What he is growing",
		"Behind the galas there are laboratories, and nothing in those tanks is human any more.\nHe has enough soldiers for one war. He is already selling the next.", 9.5},
	{"story_fortress", "Six sites",
		"An institute, a fortress in orbit, a network under the city, a port, a colony, a shield of satellites.\nStrike one, and the man himself disappears into the other five.", 9.5},
	{"story_dossier", "The dossier",
		"Our last agent inside stole the one document that says where Goldfire hides.\nHe tore it into six pieces and left one at every site. He never came home.", 9.5},
	{"story_arsenal", "Your equipment",
		"A silenced pistol, a knife, a crossbow and three grenades. Quiet tools for a quiet job.\nAnything louder, you will have to take from them.", 8.5},
	{"story_villa", "The last invitation",
		"Bring down the six sites. Put the six pieces back together.\nSomewhere at the end of that trail there is a light in a window, and Goldfire is behind it.", 9.5},
};

const Scene outro_scenes[] = {
	{"story_dawn", "Villa Goldfire, 05:40",
		"The villa burned until morning. Nobody came to put it out: everyone who worked there was already swimming.", 9.0},
	{"story_lab", "The tanks",
		"Six sites, one switch. Without Goldfire's serum the creatures lasted eleven hours.\nThe laboratories are being filled with concrete.", 9.0},
	{"story_dossier", "The file",
		"", 9.0},
	{"story_city", "London, that evening",
		"Officially, there was a fire on a private island and a scientist is missing.\nOfficially, Agent Stone was on holiday. He still has two days left.", 9.5},
};

// Returns false if the player closed it with ESC.
bool run_scenes(const Scene* scenes, int count, const std::vector<std::string>& texts, bool is_intro)
{
	auto index = 0;
	auto changed = -10.0;          // moment of the scene change
	auto previous = -1;
	auto skipped = false;
	const auto fade = 1.1;

	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			const auto age = t - std::max(0.0, changed);
			p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);

			if (previous >= 0 && age < fade)
			{
				picture(p, scenes[previous].picture, W, 1.0, 1.0, previous);
			}

			const auto& s = scenes[index];
			picture(p, s.picture, W, std::min(1.0, age / (s.seconds + 1.5)), smooth(age / fade), index);

			// cinema bars and shade under the text
			p.bar(0.0F, 0.0F, W, 84.0F, c_night, 1.0);
			p.bar(0.0F, 832.0F, W, 248.0F, c_night, 0.93);

			for (auto i = 0; i < 24; ++i)
			{
				p.bar(0.0F, 640.0F + (8.0F * static_cast<float>(i)), W, 8.0F, c_night, 0.93 * std::pow((i + 1) / 24.0, 1.7));
			}

			const auto old = p.fade;
			p.fade = smooth((age - 0.45) / 0.5);
			p.text(p.item, s.title, left, 762.0F, 62.0F, c_gold, 1.0, 0, 1.0F);
			p.bar(left, 840.0F, static_cast<float>(110.0 * smooth((age - 0.5) / 0.6)), 4.0F, c_gold, 1.0);
			paragraph(p, p.small, texts[static_cast<std::size_t>(index)], left, 856.0F, W - (2.0F * left), 38.0F, c_text, 1.0, static_cast<int>((age - 0.7) * 62.0));
			p.fade = old;

			// progress
			for (auto i = 0; i < count; ++i)
			{
				const auto x = left + (52.0F * static_cast<float>(i));
				p.bar(x, 40.0F, 44.0F, 4.0F, c_dim, 0.35);
				p.bar(x, 40.0F, static_cast<float>(44.0 * (i < index ? 1.0 : (i == index ? std::min(1.0, age / s.seconds) : 0.0))), 4.0F, c_gold, 0.95);
			}

			footer(p, p.small, left, {{"ENTER", "NEXT"}, {"ESC", is_intro ? "SKIP THE INTRO" : "SKIP"}});
		},
		[&](double t)
		{
			if (pressed(ScanCode::sc_escape))
			{
				skipped = true;
				return true;
			}

			const auto age = t - std::max(0.0, changed);

			if (pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_mouse_left) || age > scenes[index].seconds)
			{
				if (index + 1 >= count)
				{
					return true;
				}

				previous = index;
				++index;
				changed = t;
				log_text(std::string{"story: "} + scenes[index].picture);
			}

			return false;
		});

	return !skipped;
}

std::vector<std::string> scene_texts(const Scene* scenes, int count)
{
	auto r = std::vector<std::string>{};

	for (auto i = 0; i < count; ++i)
	{
		r.emplace_back(scenes[i].text);
	}

	return r;
}

// title card, with the credits of the original authors
void run_title_card(bool is_end)
{
	run_screen(
		[is_end](Painter& p, float W, double t)
		{
			p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);
			picture(p, is_end ? "story_dawn" : "story_villa", W, std::min(1.0, t / 20.0), 0.35, 0);
			p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 0.35);
			p.fade = smooth(t / 0.8);
			const auto cx = W / 2.0F;
			const auto tw = p.width(p.big, "BLAKE STONE", 190.0F, 4.0F);
			p.text(p.big, "BLAKE STONE", cx, 330.0F, 190.0F, c_text, 1.0, 1, 4.0F);
			p.bar(cx - static_cast<float>(tw * smooth(t / 1.0) / 2.0), 540.0F, static_cast<float>(tw * smooth(t / 1.0)), 4.0F, c_gold, 1.0);
			p.text(p.item, is_end ? "MISSION ACCOMPLISHED" : "ALIENS OF GOLD", cx, 560.0F, 62.0F, c_gold, 1.0, 1, 14.0F);
			p.text(p.small, "Spy Mod - an unofficial fan project", cx, 660.0F, 34.0F, c_cyan, 1.0, 1, 1.0F);
			p.fade = smooth((t - 0.6) / 0.8);
			p.text(p.small, "Based on Blake Stone: Aliens of Gold (1993) by JAM Productions, published by Apogee Software", cx, 820.0F, 30.0F, c_dim, 1.0, 1);
			p.text(p.small, "Built on the BStone engine by Boris I. Bendovsky   -   Arms model by GDQuest", cx, 862.0F, 30.0F, c_dim, 1.0, 1);
			p.fade = 0.6 + (0.4 * std::sin(t * 3.0));
			p.text(p.small, "PRESS ENTER", cx, 970.0F, 34.0F, c_text, 1.0, 1, 4.0F);
		},
		[is_end](double t)
		{
			return t > (is_end ? 30.0 : 9.0) || (t > 0.3 && pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_mouse_left)) || pressed(ScanCode::sc_escape);
		});
}

// ==========================================================================
// Dossier
// ==========================================================================

struct Piece
{
	const char* mission;
	const char* title;
	const char* text;       // what is written on the sheet
	const char* meaning;    // what we gather from it
	const char* picture;
};

const Piece pieces[6] = {
	{"STAR INSTITUTE", "The money",
		"Bank drafts, every one signed by Goldfire in person. For eleven years the Institute has paid a company called Aurelia Holdings. Aurelia has no staff, no office and no customers. It owns one thing: a private island.",
		"Goldfire has a second home, and he does not want his own accountants to know.", "menu_m1"},
	{"FLOATING FORTRESS", "The plans",
		"Architect's drawings for a villa. Two floors, cellars, service lifts, a tower, a landing pad on the roof. Somebody has written on the cellars in red ink: NO WINDOWS. DOUBLE THE DOORS.",
		"The cellars are not for wine. And if we corner him, he will run for the roof.", "menu_m2"},
	{"UNDERGROUND NETWORK", "The boats",
		"A timetable. Supply boats leave the tunnels every Friday night with no names, no flag and no lights, and are back before Saturday's dawn. Always loaded on the way out. Always empty on the way back.",
		"The island is less than one night from the coast. A motorboat can do it.", "menu_m3"},
	{"STAR PORT", "The manifests",
		"Forty crates marked FURNITURE, addressed to the Mediterranean, weighed twice and fed once a day.",
		"The creatures got there before us. The villa is guarded by more than men and dogs.", "menu_m4"},
	{"HABITAT II", "The medical notes",
		"The patient is Goldfire. He has been testing the serum on himself, one drop at a time, writing down every fever. The last line reads: one full glass, and only if they ever reach the roof.",
		"He means to become one of them. The notes also say what the serum cannot heal.", "menu_m5"},
	{"SATELLITE DEFENSE", "The coordinates",
		"A torn corner with two numbers and a small drawing of a star. On its own it means nothing. Laid next to the other pieces, it points to one rock in the middle of the sea.",
		"Villa Goldfire. Now we know which door to knock on.", "menu_m6"},
};

// Floor plan: only what the agent has seen
struct FloorPlan
{
	// tiles: 0 unknown, 1 floor, 2 hidden area, 3 door, 4 locked door, 5 elevator, 6 card, 7 secret passage
	std::vector<std::uint8_t> cells = std::vector<std::uint8_t>(MAPSIZE * MAPSIZE);
	std::vector<std::int8_t> locks = std::vector<std::int8_t>(MAPSIZE * MAPSIZE);
	int x0 = MAPSIZE;
	int y0 = MAPSIZE;
	int x1 = 0;
	int y1 = 0;

	void read();
	void draw(Painter& p, float mx, float my, float mw, float mh, double t) const;
};

const Rgb c_floor{44, 74, 104};
const Rgb c_door{150, 172, 200};
const Rgb c_lift{92, 220, 150};

void FloorPlan::read()
{
	for (auto x = 0; x < MAPSIZE; ++x)
	{
		for (auto y = 0; y < MAPSIZE; ++y)
		{
			if ((travel_table_[x][y] & TT_TRAVELED) == 0 && !(player->tilex == x && player->tiley == y))
			{
				continue;
			}

			const auto tile = tilemap[x][y];
			auto& c = cells[static_cast<std::size_t>((y * MAPSIZE) + x)];

			if ((tile & 0x80) != 0)
			{
				const auto& door = doorobjlist[tile & 0x3F];
				c = door.type == dr_elevator ? 5 : (door.lock != kt_none ? 4 : 3);
				locks[static_cast<std::size_t>((y * MAPSIZE) + x)] = static_cast<std::int8_t>(door.lock);
			}
			else if (tile == 0)
			{
				static_cast<void>(GetAreaNumber(static_cast<std::int8_t>(x), static_cast<std::int8_t>(y)));
				c = GAN_HiddenArea ? 2 : 1;
			}

			if ((travel_table_[x][y] & TT_KEYS) != 0)
			{
				c = 6;
			}

			if ((ExtraRadarFlags & OV_PUSHWALLS) != 0 && mapsegs[1][farmapylookup[y] + x] == PUSHABLETILE)
			{
				c = 7;
			}

			if (c != 0)
			{
				x0 = std::min(x0, x);
				y0 = std::min(y0, y);
				x1 = std::max(x1, x);
				y1 = std::max(y1, y);
			}
		}
	}
}

void FloorPlan::draw(Painter& p, float mx, float my, float mw, float mh, double t) const
{
	const Rgb c_hidden{40, 48, 62};
	const Rgb c_keys[5] = {c_red, Rgb{250, 220, 80}, Rgb{90, 140, 255}, Rgb{90, 220, 120}, Rgb{240, 176, 60}};
	p.bar(mx, my, mw, mh, c_night, 0.80);
	p.frame(mx, my, mw, mh, 2.0F, c_off, 0.6);
	const auto cols = static_cast<float>(x1 - x0 + 3);
	const auto rows = static_cast<float>(y1 - y0 + 3);
	const auto cell = std::floor(std::min(34.0F, std::min(mw / cols, mh / rows)));
	const auto ox = mx + ((mw - (cell * static_cast<float>(x1 - x0 + 1))) / 2.0F);
	const auto oy = my + ((mh - (cell * static_cast<float>(y1 - y0 + 1))) / 2.0F);
	const auto at = [&](int x, int y) { return x < 0 || y < 0 || x >= MAPSIZE || y >= MAPSIZE ? 0 : static_cast<int>(cells[static_cast<std::size_t>((y * MAPSIZE) + x)]); };

	for (auto y = y0; y <= y1; ++y)
	{
		for (auto x = x0; x <= x1; ++x)
		{
			const auto c = at(x, y);

			if (c == 0)
			{
				continue;
			}

			const auto px = ox + (static_cast<float>(x - x0) * cell);
			const auto py = oy + (static_cast<float>(y - y0) * cell);

			// equal strips in a single rectangle
			if (x == x0 || at(x - 1, y) != c || c > 2)
			{
				auto n = 1;

				while (c <= 2 && x + n <= x1 && at(x + n, y) == c)
				{
					++n;
				}

				p.bar(px, py, cell * static_cast<float>(n), cell, c == 2 ? c_hidden : c_floor, 0.95);
			}

			// walls: the edge towards whatever is not floor
			const auto edge = std::max(2.0F, cell * 0.09F);
			const auto wall = [&](int wx, int wy) { return at(wx, wy) == 0 && wx >= 0 && wy >= 0 && wx < MAPSIZE && wy < MAPSIZE && tilemap[wx][wy] != 0 && (tilemap[wx][wy] & 0x80) == 0; };
			if (wall(x - 1, y)) p.bar(px, py, edge, cell, c_text, 0.75);
			if (wall(x + 1, y)) p.bar(px + cell - edge, py, edge, cell, c_text, 0.75);
			if (wall(x, y - 1)) p.bar(px, py, cell, edge, c_text, 0.75);
			if (wall(x, y + 1)) p.bar(px, py + cell - edge, cell, edge, c_text, 0.75);

			if (c >= 3 && c <= 5)
			{
				const auto lock = std::max(0, std::min(4, static_cast<int>(locks[static_cast<std::size_t>((y * MAPSIZE) + x)])));
				const auto colour = c == 5 ? c_lift : (c == 4 ? c_keys[lock] : c_door);
				const auto is_vertical = at(x, y - 1) == 0 && at(x, y + 1) == 0 && (at(x - 1, y) != 0 || at(x + 1, y) != 0);
				is_vertical ? p.bar(px + (cell * 0.36F), py, cell * 0.28F, cell, colour, 1.0) : p.bar(px, py + (cell * 0.36F), cell, cell * 0.28F, colour, 1.0);
			}
			else if (c == 6 || c == 7)
			{
				p.bar(px + (cell * 0.25F), py + (cell * 0.25F), cell * 0.5F, cell * 0.5F, c == 6 ? c_gold : c_cyan, 1.0);
			}
		}
	}

	// the agent, with a tail of dots in the direction he faces
	const auto ax = ox + (static_cast<float>(player->x - x0) * cell);
	const auto ay = oy + (static_cast<float>(player->y - y0) * cell);
	const auto r = std::max(6.0F, cell * 0.36F);
	const auto a = static_cast<double>(player->angle) * 3.14159265 / 180.0;
	p.quad(p.t_glow, ax - (r * 3.5F), ay - (r * 3.5F), r * 7.0F, r * 7.0F, c_gold, 0.35 + (0.25 * std::sin(t * 4.0)));

	for (auto i = 7; i >= 0; --i)
	{
		const auto s = r * (1.0F - (0.11F * static_cast<float>(i)));
		const auto d = static_cast<double>(r) * 0.26 * i;
		p.bar(ax + static_cast<float>(std::cos(a) * d) - (s / 2.0F), ay - static_cast<float>(std::sin(a) * d) - (s / 2.0F), s, s, i == 0 ? c_gold : c_text, 1.0);
	}
}

struct FloorStats
{
	int values[5];
};

FloorStats floor_stats()
{
	auto& stats = gamestuff.level[gamestate.mapon].stats;
	const auto percent = [](double part, double total)
	{
		return total > 0.0 ? std::max(0, std::min(100, static_cast<int>(part * 100.0 / total))) : 100;
	};
	const auto a = percent(stats.accum_points, stats.total_points);
	const auto b = percent(stats.accum_inf, stats.total_inf);
	const auto c = percent(stats.accum_enemy, stats.total_enemy);
	const auto mission = static_cast<int>(ShowStats(0, 0, ss_justcalc, &stats));
	return FloorStats{{a, b, c, (a + b + c) / 3, mission}};
}

float draw_floor_stats(Painter& p, const FloorStats& s, float x, float y, float w, double t)
{
	static const char* names[5] = {"CREDITS FOUND", "INFORMANTS ALIVE", "ENEMIES DOWN", "THIS FLOOR", "WHOLE MISSION"};

	for (auto i = 0; i < 5; ++i)
	{
		y += i == 3 ? 18.0F : 0.0F;
		const auto k = smooth((t - (0.05 * i)) / 0.5);
		p.text(p.small, names[i], x, y, 28.0F, i >= 3 ? c_text : c_dim, 1.0, 0, 1.0F);
		p.text(p.item, std::to_string(s.values[i]) + "%", x + w, y - 4.0F, 32.0F, i >= 3 ? c_gold : c_text, 1.0, 2);
		p.bar(x, y + 40.0F, w, 5.0F, Rgb{52, 62, 80}, 0.95);
		p.bar(x, y + 40.0F, w * static_cast<float>(k * s.values[i] / 100.0), 5.0F, i >= 3 ? c_gold : c_cyan, 1.0);
		y += 66.0F;
	}

	return y;
}

int count_bits(int mask)
{
	auto n = 0;

	for (auto i = 0; i < 6; ++i)
	{
		n += (mask >> i) & 1;
	}

	return n;
}

const char* where_to_look = "Our man always hid it the same way: a room behind a wall that slides, on the first level of the mission. Look for scrape marks on the floor. A scientist who trusts you may be carrying a copy.";

// the six pieces of the torn sheet: found ones are visible, the others are empty outlines
void draw_sheet(Painter& p, float x, float y, float w, float h, int mask, int selected, int fresh, double t)
{
	const auto cw = w / 3.0F;
	const auto ch = h / 2.0F;

	for (auto i = 0; i < 6; ++i)
	{
		const auto cx = x + (cw * static_cast<float>(i % 3));
		const auto cy = y + (ch * static_cast<float>(i / 3));
		const auto has = ((mask >> i) & 1) != 0;
		const auto drop = i == fresh ? static_cast<float>((1.0 - smooth((t - 0.5) / 0.6)) * -90.0) : 0.0F;
		const auto a = i == fresh ? smooth((t - 0.5) / 0.4) : 1.0;

		if (has)
		{
			p.bar(cx + 5.0F, cy + 5.0F + drop, cw - 10.0F, ch - 10.0F, Rgb{214, 198, 160}, a);

			for (auto k = 0; k < 6; ++k)
			{
				const auto lw = (cw - 44.0F) * (0.55F + (0.45F * static_cast<float>(((i * 37) + (k * 53)) % 100) / 100.0F));
				p.bar(cx + 22.0F, cy + 48.0F + drop + (static_cast<float>(k) * (ch - 74.0F) / 6.0F), lw, 7.0F, ((i + k) % 4 == 1) ? Rgb{26, 24, 24} : Rgb{120, 108, 88}, a);
			}

			p.text(p.item, std::to_string(i + 1), cx + 20.0F, cy + 4.0F + drop, 34.0F, Rgb{150, 40, 30}, a);
		}
		else
		{
			p.bar(cx + 5.0F, cy + 5.0F, cw - 10.0F, ch - 10.0F, Rgb{24, 32, 48}, 0.85);
			p.frame(cx + 5.0F, cy + 5.0F, cw - 10.0F, ch - 10.0F, 2.0F, c_off, 0.8);
			p.text(p.item, "?", cx + (cw / 2.0F), cy + (ch / 2.0F) - 34.0F, 56.0F, c_off, 1.0, 1);
		}

		if (i == selected)
		{
			p.frame(cx + 1.0F, cy + 1.0F, cw - 2.0F, ch - 2.0F, 4.0F, c_gold, 1.0);
		}
	}
}

} // namespace

void run_dossier_screen()
{
	if (!story_available())
	{
		return;
	}

	auto selected = 0;
	auto since = 0.0;
	const auto mask = dossier_pieces();

	for (auto i = 0; i < 6; ++i)
	{
		if (i == static_cast<int>(gamestate.episode) && ingame)
		{
			selected = i;
		}
	}

	log_text("dossier opened: " + std::to_string(mask));
	play_effect_gain("shop_move", 0.4F, 0.0F);
	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			const auto n = count_bits(mask);
			backdrop(p, W, "story_dossier", 0.80);
			p.fade = smooth(t / 0.25);
			page_title(p, left, "CASE FILE  /  P. GOLDFIRE", "DOSSIER", t);
			p.text(p.item, std::to_string(n) + " OF 6 PIECES", W - left, 104.0F, 54.0F, n == 6 ? c_gold : c_text, 1.0, 2, 1.0F);

			const auto sheet_w = std::min(620.0F, (W - (2.0F * left)) * 0.42F);
			draw_sheet(p, left, 236.0F, sheet_w, sheet_w * 0.62F, mask, selected, -1, t);

			// list
			for (auto i = 0; i < 6; ++i)
			{
				const auto y = 256.0F + (sheet_w * 0.62F) + (50.0F * static_cast<float>(i));
				const auto has = ((mask >> i) & 1) != 0;
				const auto sel = i == selected;

				if (sel)
				{
					p.quad(p.t_grad, left - 16.0F, y, sheet_w + 16.0F, 46.0F, c_gold, 0.20);
					p.bar(left - 16.0F, y, 5.0F, 46.0F, c_gold, 1.0);
				}

				p.text(p.item, std::to_string(i + 1) + "  " + pieces[i].mission, left + 6.0F, y - 4.0F, 38.0F, sel ? c_gold : (has ? c_text : c_off), 1.0);
				p.text(p.small, has ? "FOUND" : "MISSING", left + sheet_w - 8.0F, y + 6.0F, 27.0F, has ? c_cyan : c_red, has ? 1.0 : 0.8, 2, 2.0F);
			}

			// page
			const auto x = left + sheet_w + 70.0F;
			const auto w = W - x - left;
			const auto& q = pieces[selected];
			const auto age = t - since;
			const auto has = ((mask >> selected) & 1) != 0;
			p.fade = smooth(age / 0.25);
			p.bar(x, 236.0F, w, 720.0F, c_night, 0.80);
			p.bar(x, 236.0F, 4.0F, 720.0F, has ? c_gold : c_off, 1.0);
			p.text(p.small, "PIECE " + std::to_string(selected + 1) + "  /  " + q.mission, x + 40.0F, 262.0F, 28.0F, c_cyan, 1.0, 0, 3.0F);
			p.text(p.item, has ? q.title : "Not found yet", x + 40.0F, 292.0F, 66.0F, has ? c_text : c_dim, 1.0);

			if (has)
			{
				auto y = paragraph(p, p.small, q.text, x + 40.0F, 400.0F, w - 80.0F, 36.0F, c_text, 1.0, static_cast<int>(age * 160.0));
				y += 26.0F;
				p.fade = smooth((age - 0.6) / 0.4);
				p.text(p.small, "WHAT IT TELLS US", x + 40.0F, y, 27.0F, c_gold, 1.0, 0, 3.0F);
				paragraph(p, p.small, q.meaning, x + 40.0F, y + 38.0F, w - 80.0F, 36.0F, c_gold, 0.95);
			}
			else
			{
				const auto y = paragraph(p, p.small, where_to_look, x + 40.0F, 400.0F, w - 80.0F, 36.0F, c_dim, 1.0);
				paragraph(p, p.small, "What you find stays in the file, even if you start a new game.", x + 40.0F, y + 26.0F, w - 80.0F, 32.0F, c_off, 1.0);
			}

			p.fade = smooth(t / 0.25);
			p.text(p.small, n == 0 ? "Every piece you read makes the last fight easier: 5% less strength for Goldfire." :
				"What we learned about the serum: Goldfire will be " + std::to_string(n * 5) + "% weaker in the last fight.", x + 40.0F, 906.0F, p.fit(p.small, std::string(76, 'n'), 29.0F, w - 60.0F), c_cyan, 0.95);
			footer(p, p.small, left, {{"UP / DOWN", "PIECE"}, {"ESC", "BACK"}});
		},
		[&](double t)
		{
			const auto up = pressed(ScanCode::sc_up_arrow, ScanCode::sc_w, ScanCode::sc_mouse_wheel_up) || pressed(ScanCode::sc_left_arrow);
			const auto down = pressed(ScanCode::sc_down_arrow, ScanCode::sc_s, ScanCode::sc_mouse_wheel_down) || pressed(ScanCode::sc_right_arrow, ScanCode::sc_return, ScanCode::sc_space);

			if (up || down)
			{
				selected = (selected + (down ? 1 : 5)) % 6;
				since = t;
				play_effect_gain("shop_move", 0.35F, 0.0F);
			}

			return pressed(ScanCode::sc_escape, ScanCode::sc_j);
		});
}

// End-of-mission debrief: what we found, what we know about it, what is missing.
void run_mission_debrief(int episode, int missions_done)
{
	if (!story_available() || SDL_getenv("BSTONE_MOD_NO_SHOP") != nullptr)
	{
		return;
	}

	episode = std::max(0, std::min(5, episode));
	const auto mask = dossier_pieces();
	const auto has = ((mask >> episode) & 1) != 0;
	const auto n = count_bits(mask);
	log_text("debrief of mission " + std::to_string(episode + 1) + ": dossier " + std::to_string(n) + "/6");

	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			backdrop(p, W, "story_dossier", 0.82);
			p.fade = smooth(t / 0.3);
			page_title(p, left, "DEBRIEFING  /  MISSION " + std::to_string(episode + 1), std::string{pieces[episode].mission} + " IS DOWN", t);

			const auto col = (W - (2.0F * left) - 70.0F) / 2.0F;
			const auto sheet_h = std::min(330.0F, col * 0.5F);
			draw_sheet(p, left, 236.0F, col, sheet_h, mask, episode, has ? episode : -1, t);

			if (t > 0.9 && has)
			{
				p.fade = smooth((t - 0.9) / 0.4);
			}

			auto y = 256.0F + sheet_h;
			p.text(p.small, has ? "FOUND ON THIS MISSION" : "NOT FOUND ON THIS MISSION", left, y, 27.0F, has ? c_cyan : c_red, 1.0, 0, 3.0F);
			p.text(p.item, pieces[episode].title, left, y + 28.0F, 52.0F, has ? c_text : c_dim, 1.0);
			paragraph(p, p.small, has ? pieces[episode].text : where_to_look, left, y + 98.0F, col, 31.0F, has ? c_text : c_dim, 1.0);

			// right column
			const auto x = left + col + 70.0F;
			p.fade = smooth((t - 0.25) / 0.4);
			p.text(p.small, "WHAT WE KNOW", x, 230.0F, 27.0F, c_gold, 1.0, 0, 3.0F);
			y = 270.0F;

			if (n == 0)
			{
				y = paragraph(p, p.small, "Nothing yet. Without the dossier, Goldfire can be anywhere.", x, y, col, 31.0F, c_dim, 1.0);
			}

			for (auto i = 0; i < 6; ++i)
			{
				if (((mask >> i) & 1) != 0)
				{
					p.bar(x, y + 14.0F, 8.0F, 8.0F, c_gold, 1.0);
					y = paragraph(p, p.small, pieces[i].meaning, x + 24.0F, y, col - 24.0F, 31.0F, c_text, 1.0) + 8.0F;
				}
			}

			y = std::max(y + 18.0F, 500.0F);
			p.text(p.small, n == 6 ? "THE DOSSIER IS COMPLETE" : "STILL MISSING", x, y, 27.0F, n == 6 ? c_cyan : c_red, 1.0, 0, 3.0F);
			y += 38.0F;

			for (auto i = 0; i < 6; ++i)
			{
				if (((mask >> i) & 1) == 0)
				{
					p.text(p.small, "Piece " + std::to_string(i + 1), x, y, 30.0F, c_dim, 1.0);
					p.text(p.small, pieces[i].mission, x + 120.0F, y, 30.0F, c_text, 1.0);
					p.text(p.small, ((missions_done >> i) & 1) != 0 ? "mission done, piece left behind" : "ahead of you", x + col, y, 28.0F, c_dim, 1.0, 2);
					y += 38.0F;
				}
			}

			y += 14.0F;
			paragraph(p, p.small, n == 6 ? "Goldfire will be 30% weaker in the last fight: we know what the serum cannot heal." :
				"Left one behind? Choose that mission again from NEW MISSION: what you find stays in the file.", x, y, col, 28.0F, c_cyan, 0.95);
			p.fade = 1.0;
			footer(p, p.small, left, {{"ENTER", "CONTINUE"}});
		},
		[&](double t)
		{
			return t > 0.8 && pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_escape);
		});
}

// ==========================================================================
// Manual: weapons and rules of the game
// ==========================================================================

namespace {

struct Page
{
	const char* name;
	const char* icon;       // nullptr = rules page
	const char* key;
	int damage, rate, range, noise; // notches 0..10
	const char* role;
	const char* text;
};

const Page manual_pages[] = {
	{"SILENCED PISTOL", "icon_pistol", "1  or  X", 3, 6, 6, 1, "Yours from the start. Never runs out.",
		"The old service issue was the Auto Charge pistol: it drew its power from the air and hummed while it did. The workshop kept the endless charge, threw away the hum and added a silencer as long as your hand.\nOne shot at a guard who has not seen you does double work. X brings it to your hand from any other weapon, and X again puts the other one back."},
	{"COMBAT KNIFE", "icon_knife", "6", 9, 4, 1, 0, "Yours from the start.",
		"Every agent is told the knife is for ropes and tins. From behind, on a guard who has no idea you are there, it ends the conversation at once.\nFace to face it is a bad plan."},
	{"SLOW FIRE PROTECTOR", "icon_sfp", "2", 7, 4, 8, 8, "Taken from STAR guards.",
		"The Institute's security pistol, built to stop one intruder with one round. Goldfire's armourers rebored it to .50 when the intruders stopped being human.\nIt kicks, it is loud, and it is precise at a distance. Expect company after the first shot."},
	{"RAPID ASSAULT WEAPON", "icon_rifle", "3", 5, 10, 6, 8, "Taken from STAR guards.",
		"What the elite guards carry when the visitors have gone home. Thirty rounds, cooled barrel, no patience.\nWhen the magazine is empty the pistol jumps into your hand: finish the fight, then go back to the rifle and it reloads itself."},
	{"DUAL NEUTRON DISRUPTOR", "icon_ion", "4", 7, 8, 7, 7, "Found from the middle floors.",
		"Two emitters that were meant to sterilise the laboratories. Somebody noticed that they sterilise guards as well.\nGood against robots and against anything with thick skin."},
	{"PLASMA DISCHARGE UNIT", "icon_pdu", "5", 10, 3, 7, 10, "Found on the deep floors.",
		"A mining charge with a handle. Three shots, each one a small sun that takes the whole room with it.\nIncluding you, if you stand too close to the wall."},
	{"CROSSBOW", "icon_crossbow", "7", 8, 3, 8, 1, "Yours from the start. 20 bolts.",
		"Retired by every army three centuries ago and never bettered for silence. One bolt, one guard, nobody turns round.\nThe bow has to be drawn again after each shot, so choose your moment."},
	{"GRENADES", "icon_grenade", "8  or  G", 10, 2, 6, 10, "Three to begin with. More at the terminals.",
		"G throws one straight away and puts your weapon back in your hand. 8 keeps it ready.\nThey bounce, so a corner is an invitation."},
	{"SHOTGUN", "icon_shotgun", "9", 9, 4, 3, 9, "Bought at the supply terminals.",
		"Eight shells and no finesse. In a corridor it settles arguments, across a hall it only starts them.\nYou can fire while you are still loading."},
	{"RAIL GUN", "icon_rail", "0", 10, 1, 10, 9, "Bought at the supply terminals.",
		"Two steel rails and enough current for a tram. The beam goes through every enemy standing in line, so wait until they queue.\nHold your nerve for a third of a second while it charges."},
	{"GOLDFIRE'S ROTARY CANNON", "icon_rotary", "V", 6, 10, 6, 10, "Only at Villa Goldfire.",
		"Six barrels, black and gold, made for a man who has never carried his own luggage. The barrels need a moment to spin up. After that, very little is left standing."},
	{"STAYING UNSEEN", nullptr, "", 0, 0, 0, 0, "",
		"Guards see in a cone in front of them and hear you when you run. The eye at the top of the screen fills while they are making up their minds: step out of sight and they will come and look, but they will not shout.\n"
		"Cameras turn, and a red light means they have you. Shoot them from a distance. A body on the floor raises the alarm just as well as you do.\n"
		"Dark rooms are on your side. F turns the torch on, and the torch is not."},
	{"SCIENTISTS", nullptr, "", 0, 0, 0, 0, "",
		"Some of the people in white coats work for us. They come to you, they talk, they hand over ammunition and sometimes a piece of the dossier.\n"
		"About one in three is lying. Watch him when a guard walks by: a friend slows down and looks away, a traitor hurries towards the uniform. You have a few steps to change his mind."},
	{"SUPPLIES", nullptr, "", 0, 0, 0, 0, "",
		"Gold, money and points become credits. Between one floor and the next a terminal sells medkits, ammunition, two heavy weapons, a longer magazine and light armour.\n"
		"Your health comes back a little by itself if nobody hits you for a while. The rest you will have to buy or find.\n"
		"R reloads whatever you are holding. E and Q, or the mouse wheel, step through your weapons and show you what comes next."},
	{"DOSSIER AND SECRETS", nullptr, "", 0, 0, 0, 0, "",
		"Six pieces, one for each mission, always on its first level. J opens the file at any time.\n"
		"Some walls slide. Scrape marks on the floor show which side to push from: stand in front of the wall and press the use key. If you like a mystery, hide the marks in OPTIONS, EXTRAS.\n"
		"Finish the six missions, in any order, and the invitation to Villa Goldfire arrives."},
};

constexpr int manual_count = static_cast<int>(sizeof(manual_pages) / sizeof(manual_pages[0]));

} // namespace

void run_field_manual()
{
	static auto selected = 0;
	auto since = 0.0;

	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			backdrop(p, W, "story_arsenal", 0.84);
			p.fade = smooth(t / 0.25);
			page_title(p, left, "AGENT HANDBOOK", "FIELD MANUAL", t);
			const auto list_w = std::min(520.0F, (W - (2.0F * left)) * 0.36F);
			auto y = 218.0F;

			for (auto i = 0; i < manual_count; ++i)
			{
				const auto sel = i == selected;

				if (i == 0 || (manual_pages[i].icon == nullptr && manual_pages[i - 1].icon != nullptr))
				{
					y += i == 0 ? 0.0F : 14.0F;
					p.text(p.small, i == 0 ? "WEAPONS" : "RULES OF THE HOUSE", left, y, 25.0F, c_cyan, 0.9, 0, 4.0F);
					y += 34.0F;
				}

				if (sel)
				{
					p.quad(p.t_grad, left - 16.0F, y, list_w + 16.0F, 42.0F, c_gold, 0.20);
					p.bar(left - 16.0F, y, 5.0F, 42.0F, c_gold, 1.0);
				}

				const auto name = std::string{manual_pages[i].name};
				p.text(p.item, name, left + 6.0F, y - 4.0F, p.fit(p.item, name, 35.0F, list_w - 20.0F), sel ? c_gold : c_text, 1.0);
				y += 44.0F;
			}

			const auto x = left + list_w + 60.0F;
			const auto w = W - x - left;
			const auto& q = manual_pages[selected];
			const auto age = t - since;
			p.fade = smooth(age / 0.22);
			p.bar(x, 226.0F, w, 742.0F, c_night, 0.78);
			p.bar(x, 226.0F, 4.0F, 742.0F, c_gold, 1.0);
			p.text(p.item, q.name, x + 40.0F, 240.0F, p.fit(p.item, q.name, 62.0F, w - 80.0F), c_text, 1.0);
			y = 330.0F;

			if (q.icon != nullptr)
			{
				p.text(p.small, q.role, x + 40.0F, 312.0F, 30.0F, c_gold, 1.0);
				const auto iw = std::min(460.0F, w * 0.5F);
				p.quad(p.t_glow, x + 10.0F, 340.0F, iw + 60.0F, (iw * 0.5F) + 60.0F, c_cyan, 0.16);
				p.quad(hd_texture_id(q.icon), x + 40.0F + static_cast<float>((1.0 - smooth(age / 0.35)) * 40.0), 368.0F, iw, iw * 0.5F, Rgb{255, 255, 255}, 1.0);
				const auto sx = x + 40.0F + iw + 50.0F;
				const auto sw = x + w - 40.0F - sx;
				const std::pair<const char*, int> stats[4] = {{"DAMAGE", q.damage}, {"RATE OF FIRE", q.rate}, {"RANGE", q.range}, {"NOISE", q.noise}};
				auto sy = 366.0F;

				for (const auto& s : stats)
				{
					p.text(p.small, s.first, sx, sy, 24.0F, c_dim, 1.0, 0, 2.0F);
					const auto bw = sw / 10.0F;

					for (auto k = 0; k < 10; ++k)
					{
						p.bar(sx + (bw * static_cast<float>(k)), sy + 31.0F, bw - 4.0F, 9.0F, k < s.second * smooth(age / 0.5) ? (std::string{s.first} == "NOISE" ? c_red : c_gold) : Rgb{44, 54, 72}, 1.0);
					}

					sy += 57.0F;
				}

				p.frame(x + 40.0F, 612.0F, p.width(p.small, q.key, 28.0F) + 28.0F, 38.0F, 2.0F, c_dim, 1.0);
				p.text(p.small, q.key, x + 54.0F, 614.0F, 28.0F, c_text, 1.0);
				y = 672.0F;
			}

			paragraph(p, p.small, q.text, x + 40.0F, y, w - 80.0F, q.icon != nullptr ? 32.0F : 36.0F, c_text, 1.0);
			p.fade = 1.0;
			footer(p, p.small, left, {{"UP / DOWN", "PAGE"}, {"ESC", "BACK"}});
		},
		[&](double t)
		{
			const auto up = pressed(ScanCode::sc_up_arrow, ScanCode::sc_w, ScanCode::sc_mouse_wheel_up) || pressed(ScanCode::sc_left_arrow, ScanCode::sc_page_up);
			const auto down = pressed(ScanCode::sc_down_arrow, ScanCode::sc_s, ScanCode::sc_mouse_wheel_down) || pressed(ScanCode::sc_right_arrow, ScanCode::sc_return, ScanCode::sc_space) || pressed(ScanCode::sc_page_down);

			if (up || down)
			{
				selected = (selected + (down ? 1 : manual_count - 1)) % manual_count;
				since = t;
				play_effect_gain("shop_move", 0.35F, 0.0F);
			}

			return pressed(ScanCode::sc_escape);
		});
}

// ==========================================================================
// Mission briefing
// ==========================================================================

namespace {

struct Brief
{
	const char* operation;
	const char* place;
	const char* text;
	const char* orders;
	const char* picture;
};

const Brief briefs[8] = {
	{"Operation Golden Gate", "STAR INSTITUTE", "Tonight Goldfire opens the doors of the STAR Institute to the rich and the curious. The laboratories behind the glass stay shut, and that is where he breeds something that is not human.\nFront door, back door or service grate: the choice is yours.",
		"Get inside. Find out what he builds and where it goes. Some of the people in the laboratories are our friends. Not all of those who say so.", "story_institute"},
	{"Operation High Tide", "FLOATING FORTRESS", "The Institute was only a shop window. Its shuttles carry the specimens up to the Floating Fortress, a private army base in orbit.\nYou are flying one of those shuttles. For a few minutes more, they think you are a delivery.",
		"Leave the dock before the inspection reaches you. Find out whom Goldfire is arming, and why.", "story_fortress"},
	{"Operation Deep Roots", "UNDERGROUND NETWORK", "The Fortress logs point down. A network of tunnels under the city joins every STAR site, and that is how the creatures move without being seen.\nThe way in is a metro station that closed forty years ago.",
		"Follow the supply lines. The deeper you go, the fewer people you will meet. Trust nothing that breathes down there.", "menu_m3"},
	{"Operation Far Shore", "STAR PORT", "The tunnels end at the STAR Port. From here Goldfire ships his products off the planet, between a load of oranges and a load of spare parts.\nCrews, guards, scanners: a good place to disappear, or to be found.",
		"Get through the freight yard and into the port. We need the manifests and the name of the next ship.", "menu_m4"},
	{"Operation Greenhouse", "HABITAT II", "The next ship is the Auriga, bound for Habitat II: a sealed colony where the creatures are bred and grown. Few guards. Many things that never sleep.\nYou are travelling in the hold, between the crates.",
		"Take the bridge of the Auriga and land her. Then shut the hatcheries down, all of them.", "menu_m5"},
	{"Operation Blind Eye", "SATELLITE DEFENSE", "Goldfire is running. One shield of satellites still hides him from us and keeps our fleet away.\nThe only way in is on foot, along the outside of the hull, with a bottle of oxygen and a pair of magnetic boots.",
		"Switch off the relays, then take the station. When the shield is down he has nowhere left to hide.", "menu_m6"},
	{"Operation Last Dance", "VILLA GOLDFIRE", "The dossier was right: one rock in the middle of the sea, a villa, and a party for his last investors.\nA motorboat will leave you at the jetty. Dress for dinner. Mind the cameras, and mind the dogs.",
		"The cellars lead into the house. Goldfire will run for the roof. Do not let him leave it.", "story_villa"},
	{"The Last Piece", "VILLA GOLDFIRE", "Goldfire has a place to hide, Blake. A villa, somewhere at sea, and we are very close.\nBut we cannot move until every STAR site is down: the others would warn him.",
		"", "story_villa"},
};

} // namespace

void run_story_briefing(int episode, const std::string& missing)
{
	const auto e = std::max(0, std::min(7, episode));
	const auto& b = briefs[e];
	const auto orders = e == 7 ? "Finish all six missions and the invitation is yours. Still standing: " + missing + "." : std::string{b.orders};
	const auto total = static_cast<double>(std::string{b.text}.size());
	const auto mask = dossier_pieces();
	auto ready_at = total / 75.0;
	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);

			if (std::string{b.picture}.find("story_") == 0)
			{
				picture(p, b.picture, W, std::min(1.0, t / 30.0), smooth(t / 0.8), e);
			}
			else
			{
				// level pictures: 640x400, the central band is used
				const auto z = static_cast<float>(0.05 * std::min(1.0, t / 30.0));
				p.quad(hd_texture_id(b.picture), 0.0F, 0.0F, W, 1080.0F, Rgb{255, 255, 255}, smooth(t / 0.8), z, 0.05F + z, 1.0F - z, 0.95F - z);
			}

			p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 0.34);
			p.quad(p.t_grad, 0.0F, 0.0F, W * 1.2F, 1080.0F, c_night, 0.97);
			p.fade = smooth(t / 0.4);
			p.text(p.small, (e < 6 ? "MISSION " + std::to_string(e + 1) + "  /  " : std::string{"EPILOGUE  /  "}) + b.place, left + 2.0F, 150.0F, 28.0F, c_cyan, 1.0, 0, 5.0F);
			p.text(p.big, b.operation, left - 4.0F, 172.0F, p.fit(p.big, b.operation, 118.0F, W - (2.0F * left)), c_text, 1.0);
			p.bar(left, 318.0F, static_cast<float>(140.0 * smooth(t / 0.6)), 4.0F, c_gold, 1.0);
			const auto w = std::min(1000.0F, W - (2.0F * left));
			auto y = paragraph(p, p.small, b.text, left, 354.0F, w, 38.0F, c_text, 1.0, ready_at <= 0.0 ? 100000 : static_cast<int>((t - 0.3) * 75.0));
			y += 30.0F;
			p.fade = smooth((t - ready_at) / 0.5);
			p.text(p.small, "YOUR ORDERS", left, y, 27.0F, c_gold, 1.0, 0, 4.0F);
			paragraph(p, p.small, orders, left, y + 40.0F, w, 38.0F, c_gold, 0.95);
			p.fade = 1.0;
			p.text(p.small, "DOSSIER  " + std::to_string(count_bits(mask)) + " / 6", W - left, 1019.0F, 28.0F, c_gold, 1.0, 2, 2.0F);
			footer(p, p.small, left, {{"ENTER", t > ready_at + 0.3 ? "BEGIN" : "SHOW ALL"}});
		},
		[&](double t)
		{
			if (t > 0.4 && pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_escape))
			{
				if (t > ready_at + 0.3)
				{
					return true;
				}

				ready_at = 0.0;
			}

			return false;
		});
}

// ==========================================================================
// Introduction, ending, death
// ==========================================================================

void run_story_intro(bool from_menu)
{
	const auto count = static_cast<int>(sizeof(intro_scenes) / sizeof(intro_scenes[0]));
	log_text("story: introduction");

	// test: shows a single screen (BSTONE_MOD_STORY_TEST=debrief|outro|gameover|dossier|manual|brief0..7)
	if (const auto* test = SDL_getenv("BSTONE_MOD_STORY_TEST"))
	{
		const auto what = std::string{test};
		if (what == "debrief") { run_mission_debrief(1, 0x03); }
		else if (what == "outro") { run_story_outro(); }
		else if (what == "gameover") { run_game_over(48200); }
		else if (what == "dossier") { run_dossier_screen(); }
		else if (what == "manual") { run_field_manual(); }
		else if (what == "report") { run_mission_report(); }
		else if (what.find("brief") == 0) { run_story_briefing(what.back() - '0', "MISSION 2, 5"); }
	}

	if (run_scenes(intro_scenes, count, scene_texts(intro_scenes, count), true) && !from_menu)
	{
		run_title_card(false);
	}
}

void run_story_outro()
{
	const auto count = static_cast<int>(sizeof(outro_scenes) / sizeof(outro_scenes[0]));
	auto texts = scene_texts(outro_scenes, count);
	const auto n = count_bits(dossier_pieces());
	texts[2] = n == 6 ? "Six pieces, taped together, on a desk in London. The file on Goldfire is closed.\nWe left your name out of it, as agreed." :
		std::to_string(n) + " pieces out of six on a desk in London. Goldfire is gone, but the file stays open.\nSomebody, somewhere, still has the rest of that page.";
	log_text("story: ending, dossier " + std::to_string(n) + "/6");

	if (run_scenes(outro_scenes, count, texts, false))
	{
		run_title_card(true);
	}
}

// Death: the scene stays in the background, turns red and fades out. No 1993 dotted dissolve.
void run_death_screen(int lives_left)
{
	const auto old_hud = vid_is_hud;
	vid_is_hud = true;
	log_text("death: lives left " + std::to_string(lives_left));
	IN_ClearKeysDown();
	draw_ = [lives_left](Painter& p, float W, double t)
	{
		p.bar(0.0F, 0.0F, W, 1080.0F, Rgb{120, 8, 4}, 0.55 * smooth(t / 0.5) * (1.0 - smooth((t - 0.6) / 1.2)));
		p.bar(0.0F, 0.0F, W, 1080.0F, Rgb{4, 5, 10}, 0.90 * smooth((t - 0.3) / 1.2));
		p.fade = smooth((t - 0.7) / 0.5);
		const auto cx = W / 2.0F;
		p.text(p.small, "BRITISH INTELLIGENCE  /  SIGNAL LOST", cx, 392.0F, 28.0F, c_red, 1.0, 1, 5.0F);
		p.text(p.big, "AGENT DOWN", cx, 412.0F, 150.0F, c_text, 1.0, 1, 4.0F);
		p.bar(cx - static_cast<float>(300.0 * smooth((t - 0.8) / 0.7)), 582.0F, static_cast<float>(600.0 * smooth((t - 0.8) / 0.7)), 4.0F, c_red, 1.0);
		p.text(p.item, lives_left < 0 ? "NO SECOND CHANCES LEFT" : (lives_left == 0 ? "THIS IS YOUR LAST CHANCE" : std::to_string(lives_left) + (lives_left == 1 ? " MORE CHANCE" : " MORE CHANCES")), cx, 600.0F, 50.0F, lives_left <= 0 ? c_red : c_gold, 1.0, 1, 3.0F);
	};
	draw_start = now_s();

	while (now_s() - draw_start < 3.4)
	{
		in_handle_events();
		in_clear_mouse_deltas();

		if (now_s() - draw_start < 1.6)
		{
			CalcTics();
			ThreeDRefresh();
		}
		else
		{
			vid_clear_3d();
			VL_Bar(0, 0, vga_ref_width, vga_ref_height, 0);
			VW_UpdateScreen();
		}

		if (now_s() - draw_start > 1.3 && pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_escape))
		{
			break;
		}

		sys_sleep_for(5);
	}

	draw_ = nullptr;
	VL_Bar(0, 0, vga_ref_width, vga_ref_height, 0);
	vid_clear_3d();
	IN_ClearKeysDown();
	vid_is_hud = old_hud;
}

// Game frozen: the 3D scene stays below and a panel is drawn on top until it is closed
static void run_over_game(const Draw& draw, const std::function<bool()>& keys)
{
	const auto old_hud = vid_is_hud;
	vid_is_hud = true;
	IN_ClearKeysDown();
	IN_StartAck();
	draw_ = draw;
	draw_start = now_s();

	while (true)
	{
		in_handle_events();
		in_clear_mouse_deltas();

		if (keys())
		{
			break;
		}

		ThreeDRefresh();
		sys_sleep_for(5);
	}

	draw_ = nullptr;
	vid_is_hud = old_hud;
	IN_ClearKeysDown();
	in_clear_mouse_deltas();
	CalcTics();
}

static bool ui_hidden = false;

bool run_question(const char* raw, bool is_yes_first)
{
	// first line: the question; the others: explanation
	auto lines = std::vector<std::string>{std::string{}};

	for (const auto* c = raw; *c != 0; ++c)
	{
		if (*c == '\n' || *c == '\r')
		{
			lines.emplace_back();
		}
		else
		{
			lines.back() += static_cast<char>(std::toupper(static_cast<unsigned char>(*c)));
		}
	}

	for (auto& l : lines)
	{
		for (const auto* tail : {"ARE YOU SURE (Y OR N)?", "(Y/N)"})
		{
			const auto pos = l.find(tail);

			if (pos != std::string::npos)
			{
				l.erase(pos);
			}
		}

		while (!l.empty() && l.back() == ' ')
		{
			l.pop_back();
		}

		l.erase(0, std::min(l.find_first_not_of(' '), l.size()));
	}

	lines.erase(std::remove(lines.begin(), lines.end(), std::string{}), lines.end());

	if (lines.empty())
	{
		lines.emplace_back("ARE YOU SURE?");
	}

	auto is_yes = is_yes_first;
	auto result = false;
	log_text("question: " + lines.front());

	const auto draw = [&](Painter& p, float W, double t)
	{
		p.fade = smooth(t / 0.2);
		p.bar(0.0F, 0.0F, W, 1080.0F, Rgb{4, 6, 12}, 0.72);
		const auto cx = W / 2.0F;
		auto y = 384.0F;
		p.text(p.big, lines.front(), cx, y, p.fit(p.big, lines.front(), 84.0F, W - 200.0F), c_text, 1.0, 1);
		y += 112.0F;

		for (auto i = std::size_t{1}; i < lines.size(); ++i)
		{
			p.text(p.item, lines[i], cx, y, p.fit(p.item, lines[i], 38.0F, W - 200.0F), c_dim, 1.0, 1);
			y += 50.0F;
		}

		y += 26.0F;

		for (auto i = 0; i < 2; ++i)
		{
			const auto is_sel = (i == 0) == is_yes;
			const auto x = cx + (i == 0 ? -250.0F : 10.0F);
			p.bar(x, y, 240.0F, 74.0F, is_sel ? c_gold : c_night, is_sel ? 0.24 : 0.70);
			p.frame(x, y, 240.0F, 74.0F, 2.0F, is_sel ? c_gold : c_off, 1.0);
			p.text(p.item, i == 0 ? "YES" : "NO", x + 120.0F, y + 12.0F, 42.0F, is_sel ? c_gold : c_dim, 1.0, 1);
		}
	};
	const auto keys = [&]()
	{
		if (pressed(ScanCode::sc_left_arrow, ScanCode::sc_a, ScanCode::sc_mouse_wheel_up))
		{
			is_yes = true;
		}

		if (pressed(ScanCode::sc_right_arrow, ScanCode::sc_d, ScanCode::sc_mouse_wheel_down))
		{
			is_yes = false;
		}

		if (pressed(ScanCode::sc_y))
		{
			result = true;
			return true;
		}

		if (pressed(ScanCode::sc_n, ScanCode::sc_escape, ScanCode::sc_mouse_right))
		{
			return true;
		}

		if (pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_mouse_left))
		{
			result = is_yes;
			return true;
		}

		return false;
	};

	if (ingame && !ui_hidden)
	{
		run_over_game(draw, keys);
	}
	else
	{
		run_screen(
			[&](Painter& p, float W, double t)
			{
				p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);
				draw(p, W, t);
			},
			[&](double) { return keys(); });
	}

	return result;
}

static std::string objective_text()
{
	const auto s = world_objective();

	if (!s.empty())
	{
		return s;
	}

	return mod_level_floor_label() == nullptr && gamestate.mapon < 9 ? "FIND THE RED ACCESS CARD, THEN THE ELEVATOR" : "FIND THE WAY TO THE NEXT FLOOR";
}

void run_pause_screen()
{
	const auto place = mod_level_place();
	const auto objective = world_objective();
	run_over_game(
		[&](Painter& p, float W, double t)
		{
			p.fade = smooth(t / 0.2);
			p.bar(0.0F, 0.0F, W, 1080.0F, Rgb{4, 6, 12}, 0.62);
			const auto cx = W / 2.0F;
			p.text(p.small, place, cx, 400.0F, 28.0F, c_cyan, 1.0, 1, 5.0F);
			p.text(p.big, "PAUSED", cx, 420.0F, 130.0F, c_text, 1.0, 1, 4.0F);
			p.bar(cx - 90.0F, 572.0F, 180.0F, 4.0F, c_gold, 1.0);

			if (!objective.empty())
			{
				p.text(p.item, objective, cx, 594.0F, p.fit(p.item, objective, 38.0F, W - 200.0F), c_gold, 1.0, 1);
			}

			p.text(p.small, "PRESS ANY KEY TO GO ON", cx, 662.0F, 28.0F, c_dim, 1.0, 1, 3.0F);
		},
		[]() { return IN_CheckAck(); });
}

void run_map_screen()
{
	const auto stats = floor_stats();
	const auto place = mod_level_place();
	const auto objective = objective_text();
	auto plan = FloorPlan{};
	plan.read();

	run_over_game(
		[&](Painter& p, float W, double t)
		{
			p.fade = smooth(t / 0.2);
			p.bar(0.0F, 0.0F, W, 1080.0F, Rgb{4, 6, 12}, 0.86);
			const auto left = margin(W);
			page_title(p, left, "FLOOR PLAN", place, t);
			const auto mw = ((W - (2.0F * left)) * 0.60F);
			plan.draw(p, left, 230.0F, mw, 740.0F, t);

			// on the right: what to do and how it is going
			const auto rx = left + mw + 56.0F;
			const auto rw = W - left - rx;
			p.text(p.small, "OBJECTIVE", rx, 226.0F, 26.0F, c_cyan, 1.0, 0, 4.0F);
			auto y = paragraph(p, p.item, objective, rx, 262.0F, rw, 34.0F, c_gold, 1.0) + 30.0F;
			y = draw_floor_stats(p, stats, rx, std::max(y, 420.0F), rw, t) + 14.0F;
			const std::pair<const char*, Rgb> legend[4] = {{"YOU", c_gold}, {"DOOR", c_door}, {"LOCKED: COLOUR OF ITS CARD", c_red}, {"ELEVATOR", c_lift}};

			for (const auto& l : legend)
			{
				p.bar(rx, y + 9.0F, 18.0F, 18.0F, l.second, 1.0);
				p.text(p.small, l.first, rx + 32.0F, y, 26.0F, c_dim, 1.0);
				y += 37.0F;
			}

			footer(p, p.small, left, {{"ANY KEY", "BACK TO THE GAME"}});
		},
		[]() { return IN_CheckAck(); });
}

// The elevator panel: floors on the left, plan and results on the right. The rules are those of 1993:
// the red card opens the first floor still locked. Returns the floor, -1 to stay here.
int run_elevator_screen()
{
	const auto stats = floor_stats();
	const auto names = floor_names(gamestate.episode);
	auto plan = FloorPlan{};
	plan.read();
	const auto current = static_cast<int>(gamestate.mapon);
	auto last_open = 0;

	for (auto i = 1; i < 11; ++i)
	{
		last_open = !gamestuff.level[i].locked ? i : last_open;
	}

	auto has_card = gamestate.numkeys[kt_red] > 0;
	auto selected = has_card && last_open < 10 ? last_open + 1 : (current >= 10 ? 9 : std::max(1, std::min(10, last_open > current ? current + 1 : current)));
	auto message = std::string{};
	auto is_bad = false;
	auto message_t = -10.0;
	auto leave_t = -1.0;
	auto result = -1;

	run_screen(
		[&](Painter& p, float W, double t)
		{
			p.fade = smooth(t / 0.25);
			backdrop(p, W, pieces[std::max(0, std::min(5, static_cast<int>(gamestate.episode)))].picture, 0.80);
			const auto left = margin(W);
			page_title(p, left, "MISSION " + std::to_string(gamestate.episode + 1), "ELEVATOR", t);
			const auto lw = (W - (2.0F * left)) * 0.50F;

			for (auto i = 10; i >= 1; --i)
			{
				const auto y = 226.0F + (static_cast<float>(10 - i) * 66.0F);
				const auto is_locked = gamestuff.level[i].locked != 0;
				const auto is_next = is_locked && i == last_open + 1;
				const auto is_sel = i == selected;

				if (is_sel)
				{
					p.quad(p.t_grad, left - 16.0F, y, lw + 16.0F, 58.0F, c_gold, 0.28);
					p.bar(left - 16.0F, y, 4.0F, 58.0F, c_gold, 1.0);
				}

				const auto colour = is_sel ? c_gold : (is_locked && !is_next ? c_off : c_text);
				p.text(p.big, std::to_string(i), left + 60.0F, y - 1.0F, 50.0F, colour, 1.0, 2);
				const auto name = i < static_cast<int>(names.size()) ? names[static_cast<std::size_t>(i)] : std::string{};
				p.text(p.item, name, left + 88.0F, y + 7.0F, p.fit(p.item, name, 34.0F, lw - 330.0F), colour, 1.0);
				const auto* tag = i == current ? "YOU ARE HERE" : (!is_locked ? "OPEN" : (is_next ? (has_card ? "USE RED CARD" : "NEEDS RED CARD") : "LOCKED"));
				p.text(p.small, tag, left + lw - 16.0F, y + 13.0F, 25.0F, i == current ? c_cyan : (!is_locked || (is_next && has_card) ? c_lift : (is_next ? c_red : c_off)), 1.0, 2, 2.0F);
			}

			const auto rx = left + lw + 64.0F;
			const auto rw = W - left - rx;
			plan.draw(p, rx, 226.0F, rw, 372.0F, t);
			draw_floor_stats(p, stats, rx, 624.0F, rw, t);
			footer(p, p.small, left, {{"UP / DOWN", "FLOOR"}, {"ENTER", "GO"}, {"1 - 0", "FLOOR 1 - 10"}, {"ESC", "STAY HERE"}});

			if (t - message_t < 2.6)
			{
				const auto k = p.fade;
				p.fade = smooth((2.6 - (t - message_t)) / 0.3);
				p.bar(left - 16.0F, 906.0F, lw + 16.0F, 66.0F, c_night, 0.96);
				p.bar(left - 16.0F, 906.0F, 4.0F, 66.0F, is_bad ? c_red : c_lift, 1.0);
				p.text(p.item, message, left + 12.0F, 918.0F, p.fit(p.item, message, 34.0F, lw - 30.0F), is_bad ? c_red : c_lift, 1.0);
				p.fade = k;
			}
		},
		[&](double t)
		{
			if (leave_t >= 0.0)
			{
				return t > leave_t;
			}

			const auto up = pressed(ScanCode::sc_up_arrow, ScanCode::sc_w, ScanCode::sc_mouse_wheel_up) || pressed(ScanCode::sc_right_arrow, ScanCode::sc_d);
			const auto down = pressed(ScanCode::sc_down_arrow, ScanCode::sc_s, ScanCode::sc_mouse_wheel_down) || pressed(ScanCode::sc_left_arrow, ScanCode::sc_a);

			if (up || down)
			{
				selected = ((selected - 1 + (up ? 1 : 9)) % 10) + 1;
				play_effect_gain("shop_move", 0.35F, 0.0F);
			}

			auto target = pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_mouse_left) || pressed(ScanCode::sc_control) ? selected : 0;

			for (auto i = static_cast<int>(ScanCode::sc_1); i <= static_cast<int>(ScanCode::sc_0); ++i)
			{
				if (pressed(static_cast<ScanCode>(i)))
				{
					target = selected = i - static_cast<int>(ScanCode::sc_1) + 1;
				}
			}

			if (target != 0)
			{
				message_t = t;
				is_bad = true;

				if (target == current)
				{
					message = "YOU ARE ALREADY ON THIS FLOOR";
				}
				else if (!gamestuff.level[target].locked)
				{
					is_bad = false;
					message = "GOING TO FLOOR " + std::to_string(target);
					result = target;
					leave_t = t + 0.5;
				}
				else if (target == last_open + 1 && gamestate.numkeys[kt_red] > 0)
				{
					is_bad = false;
					message = "RED CARD ACCEPTED: FLOOR " + std::to_string(target) + " UNLOCKED";
					gamestate.numkeys[kt_red] = 0;
					result = target;
					leave_t = t + 1.4;
				}
				else
				{
					message = target == last_open + 1 ? "FIND THE RED ACCESS CARD ON THIS FLOOR FIRST" : "LOCKED: OPEN THE FLOORS BELOW IT FIRST";
				}

				is_bad ? play_effect_gain("shop_deny", 0.6F, 0.0F) : sd_play_player_item_sound(ELEV_BUTTONSND);
			}

			return leave_t < 0.0 && pressed(ScanCode::sc_escape, ScanCode::sc_mouse_right);
		});

	return result;
}

// Shop and report: the data comes from bstone_mod_shop.cpp, here it is only drawn
void begin_data_screen()
{
	menu_view().active = false;
	vid_is_movie = false;
	VL_Bar(0, 0, vga_ref_width, vga_ref_height, 0);
	draw_start = now_s();
	draw_ = [](Painter& p, float W, double) { p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0); };
}

void end_data_screen()
{
	draw_ = nullptr;
}

void show_shop(const ShopView& v)
{
	draw_ = [v](Painter& p, float W, double t)
	{
		p.fade = smooth(t / 0.25);
		backdrop(p, W, "story_arsenal", 0.84);
		const auto left = margin(W);
		const auto right = W - left;
		page_title(p, left, "BRITISH INTELLIGENCE  /  FIELD SUPPLIES", "RESTOCK", t);
		p.text(p.big, std::to_string(v.credits) + " CR", right, 76.0F, 76.0F, c_gold, 1.0, 2);
		p.text(p.small, "HEALTH " + std::to_string(v.health) + "%", right, 158.0F, 28.0F, v.health < 40 ? c_red : c_dim, 1.0, 2, 2.0F);
		auto y = 222.0F;
		const auto col = left + ((right - left) * 0.42F);

		for (auto i = 0; i < static_cast<int>(v.rows.size()); ++i)
		{
			const auto& r = v.rows[static_cast<std::size_t>(i)];
			const auto is_sel = i == v.selected;

			if (is_sel)
			{
				p.quad(p.t_grad, left - 16.0F, y, right - left + 32.0F, 66.0F, c_gold, 0.30);
				p.bar(left - 16.0F, y, 4.0F, 66.0F, c_gold, 1.0);
			}

			const auto colour = r.state == 1 ? c_lift : (r.state == 2 ? c_off : (is_sel ? c_gold : c_text));

			if (!r.icon.empty())
			{
				p.quad(hd_texture_id(r.icon.c_str()), left + 4.0F, y + 5.0F, 112.0F, 56.0F, Rgb{255, 255, 255}, r.state == 2 ? 0.35 : 1.0);
			}
			else
			{
				p.bar(left + 48.0F, y + 29.0F, 24.0F, 8.0F, colour, 0.9);
				p.bar(left + 56.0F, y + 21.0F, 8.0F, 24.0F, colour, 0.9);
			}

			p.text(p.item, r.name, left + 140.0F, y + 10.0F, 38.0F, colour, 1.0);
			p.text(p.small, r.info, col + 60.0F, y + 17.0F, 29.0F, is_sel ? c_text : c_dim, 1.0);
			p.text(p.item, r.state == 1 ? std::string{"OWNED"} : std::to_string(r.price) + " CR", right, y + 10.0F, 36.0F, r.state == 1 ? c_lift : (r.price > v.credits ? c_red : c_gold), r.state == 2 ? 0.5 : 1.0, 2);
			y += 74.0F;
		}

		if (!v.status.empty())
		{
			p.text(p.item, v.status, right, 1006.0F, 36.0F, v.is_bad ? c_red : c_lift, 1.0, 2);
		}

		footer(p, p.small, left, {{"UP / DOWN", "CHOOSE"}, {"ENTER", "BUY"}, {"ESC", "GO ON"}});
	};
	VW_UpdateScreen();
}

void show_report(const ReportView& v)
{
	draw_ = [v](Painter& p, float W, double t)
	{
		p.fade = smooth(t / 0.25);
		backdrop(p, W, "story_dossier", 0.86);
		const auto left = margin(W);
		const auto right = W - left;
		page_title(p, left, v.over, "FLOOR REPORT", t);
		const auto lw = (right - left) * 0.52F;
		auto y = 236.0F;

		for (auto i = 0; i < v.shown && i < static_cast<int>(v.lines.size()); ++i)
		{
			const auto& l = v.lines[static_cast<std::size_t>(i)];
			p.text(p.small, l.first, left, y + 8.0F, 32.0F, c_dim, 1.0, 0, 1.0F);
			p.text(p.item, l.second, left + lw, y, 44.0F, c_text, 1.0, 2);
			p.bar(left, y + 62.0F, lw, 1.5F, c_off, 0.6);
			y += 76.0F;
		}

		if (v.rating_age >= 0.0)
		{
			const auto rx = left + lw + 80.0F;
			const auto rw = right - rx;
			const auto colour = v.tone == 1 ? c_lift : (v.tone == 2 ? c_red : c_gold);
			const auto k = smooth(v.rating_age / 0.35);
			p.fade *= k;
			p.bar(rx, 236.0F, rw, 470.0F, c_night, 0.80);
			p.bar(rx, 236.0F, 4.0F, 470.0F, colour, 1.0);
			p.text(p.small, "YOUR STYLE", rx + 44.0F, 272.0F, 28.0F, c_cyan, 1.0, 0, 4.0F);
			p.text(p.big, v.rating, rx + 40.0F, 304.0F, p.fit(p.big, v.rating, 120.0F, rw - 80.0F), colour, 1.0);
			paragraph(p, p.small, v.note, rx + 44.0F, 460.0F, rw - 80.0F, 32.0F, c_text, 1.0);
			p.text(p.small, "SCORE", rx + 44.0F, 560.0F, 28.0F, c_cyan, 1.0, 0, 4.0F);
			p.text(p.big, std::to_string(static_cast<int>(v.score * smooth(v.rating_age / 0.9))), rx + 40.0F, 588.0F, 84.0F, c_gold, 1.0);
		}

		p.fade = smooth(t / 0.25);
		footer(p, p.small, left, {{"ENTER", "GO ON"}});
	};
	VW_UpdateScreen();
}

void run_game_over(int score)
{
	const auto episode = std::max(0, std::min(5, static_cast<int>(gamestate.episode)));
	const auto n = count_bits(dossier_pieces());
	log_text("game over");
	run_screen(
		[&](Painter& p, float W, double t)
		{
			const auto left = margin(W);
			backdrop(p, W, "story_lab", 0.45);
			p.quad(p.t_grad, 0.0F, 0.0F, W * 1.1F, 1080.0F, c_night, 0.95);
			p.fade = smooth(t / 0.6);
			p.text(p.small, "MISSION " + std::to_string(episode + 1) + "  /  " + pieces[episode].mission, left + 2.0F, 250.0F, 28.0F, c_red, 1.0, 0, 5.0F);
			p.text(p.big, "MISSION FAILED", left - 4.0F, 270.0F, 140.0F, c_text, 1.0, 0, 2.0F);
			p.bar(left, 432.0F, static_cast<float>(160.0 * smooth(t / 0.6)), 4.0F, c_red, 1.0);
			p.fade = smooth((t - 0.6) / 0.5);
			auto y = paragraph(p, p.small, "\"How disappointing, Mr. Stone. I kept a tank ready with your name on it, and you could not even walk to it.\"", left, 466.0F, std::min(1040.0F, W - (2.0F * left)), 42.0F, c_text, 1.0, static_cast<int>((t - 0.6) * 60.0));
			p.text(p.small, "P. Goldfire", left, y + 6.0F, 32.0F, c_gold, 1.0);
			y += 90.0F;
			p.fade = smooth((t - 1.4) / 0.5);
			p.text(p.small, "SCORE", left, y, 25.0F, c_dim, 1.0, 0, 3.0F);
			p.text(p.item, std::to_string(score), left, y + 26.0F, 50.0F, c_text, 1.0);
			p.text(p.small, "DOSSIER", left + 340.0F, y, 25.0F, c_dim, 1.0, 0, 3.0F);
			p.text(p.item, std::to_string(n) + " OF 6", left + 340.0F, y + 26.0F, 50.0F, c_text, 1.0);
			paragraph(p, p.small, "The pieces you found stay in the file. CONTINUE brings back your last save.", left, y + 104.0F, W - (2.0F * left), 30.0F, c_cyan, 0.95);
			footer(p, p.small, left, {{"ENTER", "CONTINUE"}});
		},
		[](double t)
		{
			return t > 1.0 && pressed(ScanCode::sc_return, ScanCode::sc_space, ScanCode::sc_escape);
		});
}

bool story_available()
{
	return fullview_active() && !get_mod_dir().empty() && get_assets_info().is_aog();
}

void hide_ui_layer(bool is_hidden)
{
	ui_hidden = is_hidden;
}

bool ui_layer_hidden()
{
	return ui_hidden || story_active();
}

// Loading card: place and floor, instead of the blue 1993 frame.
void story_loading(int kind)
{
	const auto episode = std::max(0, std::min(5, static_cast<int>(gamestate.episode)));
	const auto place = kind == 0 ? mod_level_place() : std::string{kind == 1 ? "LOADING MISSION" : "SAVING MISSION"};
	const auto is_villa = place.find("VILLA") != std::string::npos;
	is_loading = true;
	draw_start = now_s();
	draw_ = [episode, place, is_villa, kind](Painter& p, float W, double)
	{
		const auto left = margin(W);
		p.bar(0.0F, 0.0F, W, 1080.0F, c_night, 1.0);
		const auto* pic = is_villa ? "story_villa" : pieces[episode].picture;

		const auto is_hangar = kind == 0 && place.find("HANGAR") != std::string::npos;

		if (is_villa || is_hangar || kind != 0)
		{
			picture(p, kind != 0 ? "story_dossier" : (is_hangar ? "menu_bg" : pic), W, 0.5, 0.55, 0);
		}
		else
		{
			p.quad(hd_texture_id(pic), 0.0F, 0.0F, W, 1080.0F, Rgb{255, 255, 255}, 0.55, 0.0F, 0.05F, 1.0F, 0.95F);
		}

		p.quad(p.t_grad, 0.0F, 0.0F, W * 1.2F, 1080.0F, c_night, 0.97);
		p.text(p.small, kind != 0 ? std::string{"BRITISH INTELLIGENCE"} : is_villa ? std::string{"EPILOGUE"} : "MISSION " + std::to_string(episode + 1), left + 2.0F, 828.0F, 28.0F, c_cyan, 1.0, 0, 5.0F);
		p.text(p.big, place, left - 3.0F, 848.0F, p.fit(p.big, place, 92.0F, W - (2.0F * left)), c_text, 1.0);
		p.bar(left, 958.0F, 140.0F, 4.0F, c_gold, 1.0);
		p.text(p.small, "ONE MOMENT", left, 976.0F, 28.0F, c_dim, 1.0, 0, 4.0F);
	};
	VL_SetPalette(0, 256, vgapal);
	VW_UpdateScreen();

	if (screenfaded)
	{
		VW_FadeIn();
	}
}

void story_loading_end()
{
	if (is_loading)
	{
		is_loading = false;
		draw_ = nullptr;
	}
}

bool story_active()
{
	return static_cast<bool>(draw_);
}

void build_story_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out)
{
	static const auto f_title = load_font("menu_f_title");
	static const auto f_item = load_font("menu_f_item");
	static const auto f_text = load_font("menu_f_text");
	static const auto t_white = hd_texture_id("white");
	static const auto t_grad = hd_texture_id("menu_grad");
	static const auto t_glow = hd_texture_id("menu_glow");
	const auto S = static_cast<float>(screen_h) / 1080.0F;
	auto p = Painter{out, S, t_white, t_grad, t_glow, f_title, f_item, f_text, 1.0};
	draw_(p, static_cast<float>(screen_w) / S, now_s() - draw_start);
}

} // namespace bstone_mod
