/*
Mod per BStone: menu moderno in alta definizione.

I menu del gioco (3d_menu.cpp) continuano a funzionare come sempre e disegnano ancora lo strato 320x200:
qui sotto c'e' solo la descrizione di quello che mostrano (MenuView), che 3d_menu.cpp tiene aggiornata,
e il modo in cui la si disegna a schermo intero sopra tutto il resto.
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

#include "SDL.h"

#include "id_heads.h"
#include "id_vh.h"
#include "id_vl.h"

namespace bstone_mod {

namespace {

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

Font load_font(const char* name)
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

MenuView view_data;
double page_age = 10.0;

struct Painter
{
	std::vector<HdQuad>& out;
	float S;           // 1 = schermo alto 1080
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

	// allinea: 0 sinistra, 1 centro, 2 destra; y = bordo alto della riga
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

	// riduce il corpo se il testo non ci sta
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

double smooth(double t)
{
	t = std::max(0.0, std::min(1.0, t));
	return t * t * (3.0 - (2.0 * t));
}

struct MissionInfo { const char* number; const char* name; const char* text; const char* picture; };

const MissionInfo missions[6] = {
	{"MISSION 1", "STAR INSTITUTE", "BREAK INTO GOLDFIRE'S LABORATORIES", "menu_m1"},
	{"MISSION 2", "FLOATING FORTRESS", "THE KESTREL DOCKS IN ENEMY SPACE", "menu_m2"},
	{"MISSION 3", "UNDERGROUND NETWORK", "THE ABANDONED STATION LEADS BELOW", "menu_m3"},
	{"MISSION 4", "STAR PORT", "FOLLOW THE CARGO, FIND THE SOURCE", "menu_m4"},
	{"MISSION 5", "HABITAT II", "STOWAWAY ON THE FREIGHTER AURIGA", "menu_m5"},
	{"MISSION 6", "SATELLITE DEFENSE", "OUTSIDE THE HULL, NO SECOND CHANCE", "menu_m6"},
};

const char* level_texts[4] = {
	"FEWER ENEMIES, LIGHTER DAMAGE.\nFOR THE STORY.",
	"A FAIR FIGHT.\nTHE RECOMMENDED WAY TO PLAY.",
	"MORE GUARDS, FASTER REACTIONS.\nSTEALTH HELPS.",
	"EVERY ENEMY, FULL DAMAGE.\nNO MISTAKES ALLOWED.",
};

} // namespace

MenuView& menu_view()
{
	return view_data;
}

void menu_view_begin()
{
	const auto was_active = view_data.active;
	const auto cursor = view_data.cursor;
	view_data = MenuView{};
	view_data.active = get_mod_dir().empty() ? false : true;
	view_data.cursor = was_active ? cursor : 0;
}

void menu_view_settle()
{
	const auto start = SDL_GetTicks();

	while (view_data.active && SDL_GetTicks() - start < 900 && (SDL_GetTicks() - start < 50 || page_age < 0.75))
	{
		VW_UpdateScreen();
		SDL_Delay(4);
	}
}

void build_menu_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out)
{
	static const auto f_title = load_font("menu_f_title");
	static const auto f_item = load_font("menu_f_item");
	static const auto f_text = load_font("menu_f_text");
	static const auto t_bg = hd_texture_id("menu_bg");
	static const auto t_white = hd_texture_id("white");
	static const auto t_grad = hd_texture_id("menu_grad");
	static const auto t_glow = hd_texture_id("menu_glow");
	const auto& v = view_data;
	const auto S = static_cast<float>(screen_h) / 1080.0F;
	const auto W = static_cast<float>(screen_w) / S;
	constexpr auto H = 1080.0F;
	const auto now = SDL_GetTicks() / 1000.0;

	// memoria delle animazioni
	static auto last_title = std::string{};
	static auto last_seen = -10.0;
	static auto page_start = 0.0;
	static auto cursor_y = 0.0;
	static auto last_time = 0.0;
	const auto dt = std::max(0.0, std::min(0.1, now - last_time));
	last_time = now;

	auto new_page = false;

	if (last_title != v.title || now - last_seen > 4.0)
	{
		last_title = v.title;
		page_start = now;
		log_text("menu: " + v.title);
		new_page = true;
	}

	last_seen = now;
	const auto age = now - page_start;
	page_age = age;
	auto p = Painter{out, S, t_white, t_grad, t_glow, f_title, f_item, f_text, 1.0};

	// --- sfondo: riempie lo schermo, con una lentissima carrellata
	{
		const auto drift = 1.03 + (0.012 * std::sin(now * 0.13));
		const auto k = std::max(static_cast<double>(W) / 1920.0, 1.0) * drift;
		const auto w = static_cast<float>(1920.0 * k);
		const auto h = static_cast<float>(1080.0 * k);
		// se lo schermo e' stretto si tiene in vista la nave
		const auto x = W >= 1920.0F ? (W - w) / 2.0F : (W - w) * 0.62F;
		p.bar(0.0F, 0.0F, W, H, c_night, 1.0);
		p.quad(t_bg, x + static_cast<float>(5.0 * std::sin(now * 0.09)), (H - h) / 2.0F, w, h, Rgb{255, 255, 255}, 1.0);
		// respiro dei motori
		const auto pulse = 0.10 + (0.05 * std::sin(now * 1.7));
		p.quad(t_glow, x + (w * 0.33F), h * 0.33F, 560.0F, 460.0F, c_cyan, pulse * 0.6);
		p.quad(t_glow, x + (w * 0.62F), h * 0.27F, 560.0F, 460.0F, c_cyan, pulse);
	}

	const auto is_main = v.kind == MenuKind::home;
	const auto wide = !is_main;
	p.quad(t_grad, 0.0F, 0.0F, wide ? W * 1.25F : std::min(W, 1250.0F), H, c_night, 0.97);

	if (wide)
	{
		p.bar(0.0F, 0.0F, W, H, c_night, 0.45);
	}

	const auto left = std::max(56.0F, std::min(140.0F, (W - 1240.0F) * 0.2F));
	p.fade = smooth(age / 0.28);
	const auto slide = static_cast<float>((1.0 - smooth(age / 0.35)) * -34.0);

	// --- titolo
	auto top = 0.0F;

	if (is_main)
	{
		p.text(f_text, "BRITISH INTELLIGENCE  /  AGENT FILE", left + 4.0F, 92.0F, 26.0F, c_cyan, 0.85, 0, 5.0F);
		p.text(f_title, "BLAKE STONE", left - 6.0F, 104.0F, 168.0F, c_text, 1.0, 0, 2.0F);
		const auto tw = p.width(f_title, "BLAKE STONE", 168.0F, 2.0F);
		p.bar(left, 286.0F, static_cast<float>(tw * smooth(age / 0.7)), 4.0F, c_gold, 1.0);
		p.text(f_item, "ALIENS OF GOLD", left, 300.0F, 50.0F, c_gold, 1.0, 0, 15.0F);
		top = 412.0F;
	}
	else
	{
		p.text(f_text, "BLAKE STONE", left + 2.0F, 74.0F, 26.0F, c_cyan, 0.85, 0, 6.0F);
		p.text(f_title, v.title, left - 3.0F, 92.0F, 96.0F, c_text, 1.0, 0, 1.0F);
		p.bar(left, 206.0F, static_cast<float>(120.0 * smooth(age / 0.5)), 4.0F, c_gold, 1.0);
		top = 256.0F;
	}

	// --- righe
	struct Line { int index; float y; float h; };
	auto lines = std::vector<Line>{};
	auto y = top;
	const auto is_cards = v.kind == MenuKind::missions || v.kind == MenuKind::levels;
	const auto is_binds = v.kind == MenuKind::binds;
	const auto is_floors = v.kind == MenuKind::floors;
	const auto row_h = is_main ? 52.0F : (is_cards ? 98.0F : (is_floors ? 47.0F : (v.kind == MenuKind::slots ? 62.0F : (is_binds ? 44.0F : (v.kind == MenuKind::scores ? 62.0F : 66.0F)))));

	for (auto i = 0; i < static_cast<int>(v.rows.size()); ++i)
	{
		const auto& r = v.rows[static_cast<std::size_t>(i)];

		if (r.label.empty() && v.kind != MenuKind::slots)
		{
			y += r.is_gap ? 20.0F : 0.0F;
			continue;
		}

		lines.push_back(Line{i, y, row_h});
		y += row_h;
	}

	const auto col_w = is_main ? 560.0F : std::min(W - (2.0F * left), is_cards ? 660.0F : (is_floors ? 800.0F : 1180.0F));

	// barra della selezione: scivola da una riga all'altra
	for (const auto& l : lines)
	{
		if (l.index != v.cursor || v.kind == MenuKind::scores || is_binds)
		{
			continue;
		}

		cursor_y = new_page ? l.y : cursor_y + ((l.y - cursor_y) * (1.0 - std::exp(-dt * 24.0)));
		p.quad(t_grad, left - 22.0F, static_cast<float>(cursor_y), col_w + 22.0F, l.h - 6.0F, c_gold, 0.20);
		p.bar(left - 22.0F, static_cast<float>(cursor_y), 5.0F, l.h - 6.0F, c_gold, 1.0);
	}

	for (const auto& l : lines)
	{
		const auto& r = v.rows[static_cast<std::size_t>(l.index)];
		const auto sel = l.index == v.cursor && v.kind != MenuKind::scores;
		const auto delay = 0.022 * (static_cast<double>(&l - lines.data()));
		p.fade = smooth((age - delay) / 0.26);
		const auto x = left + slide + (sel && !is_binds ? 10.0F : 0.0F);
		const auto c = !r.enabled ? c_off : (sel ? c_gold : c_text);

		if (is_binds)
		{
			if (r.is_header)
			{
				p.text(f_text, r.label, left + slide, l.y + 4.0F, 30.0F, c_cyan, 1.0, 0, 5.0F);
				p.bar(left, l.y + 40.0F, col_w, 1.0F, c_cyan, 0.35);
				continue;
			}

			p.text(f_text, r.label, left + slide + 16.0F, l.y + 1.0F, 33.0F, sel ? c_gold : c_text, 1.0);

			for (auto k = 0; k < 2; ++k)
			{
				const auto kx = left + (col_w * (k == 0 ? 0.52F : 0.77F));
				const auto kw = col_w * 0.22F;
				const auto on = sel && r.active_key == k;
				p.bar(kx, l.y, kw, 38.0F, on ? (r.is_assigning ? c_red : c_gold) : Rgb{34, 43, 60}, on ? 1.0 : 0.85);
				const auto s = on && r.is_assigning ? std::string{"PRESS A KEY"} : (r.keys[k].empty() ? std::string{"-"} : r.keys[k]);
				p.text(f_text, s, kx + (kw / 2.0F), l.y + 3.0F, p.fit(f_text, s, 28.0F, kw - 12.0F), on ? c_night : (r.keys[k].empty() ? c_off : c_text), 1.0, 1);
			}

			continue;
		}

		if (is_main)
		{
			p.text(f_item, r.label, x, l.y - 6.0F, 46.0F, c, 1.0, 0, 1.5F);

			if (!r.sub.empty())
			{
				p.text(f_text, r.sub, x + p.width(f_item, r.label, 46.0F, 1.5F) + 22.0F, l.y + 5.0F, 27.0F, sel ? c_text : c_dim, 0.9);
			}

			continue;
		}

		if (is_floors)
		{
			p.text(f_item, r.label, x, l.y - 7.0F, 40.0F, c, 1.0);
			const auto nx = left + 210.0F;
			p.text(f_text, r.enabled ? r.value : std::string{"LOCKED"}, nx + (sel ? 10.0F : 0.0F), l.y + 1.0F, p.fit(f_text, r.enabled ? r.value : std::string{}, 30.0F, col_w - 220.0F), !r.enabled ? c_off : (sel ? c_text : c_dim), 1.0);
			continue;
		}

		if (is_cards)
		{
			const auto cut = r.label.find('\n');
			const auto number = cut == std::string::npos ? std::string{} : r.label.substr(0, cut > 0 && r.label[cut - 1] == ':' ? cut - 1 : cut);
			const auto name = cut == std::string::npos ? r.label : r.label.substr(cut + 1);
			p.text(f_text, number, x, l.y + 6.0F, 26.0F, r.enabled ? (sel ? c_text : c_cyan) : c_off, 0.95, 0, 3.0F);
			p.text(f_item, name, x, l.y + 27.0F, p.fit(f_item, name, 50.0F, col_w - 30.0F), c, 1.0);
			continue;
		}

		if (v.kind == MenuKind::slots)
		{
			char number[4];
			std::snprintf(number, sizeof(number), "%02d", l.index + 1);
			p.text(f_text, number, x, l.y + 7.0F, 32.0F, sel ? c_gold : c_cyan, 0.9);
			const auto is_empty = r.value.empty() && !(sel && v.is_typing);

			if (sel && v.is_typing)
			{
				const auto s = v.typing;
				p.text(f_item, s, x + 70.0F, l.y, 42.0F, c_text, 1.0);

				if (std::fmod(now, 0.9) < 0.55)
				{
					p.bar(x + 74.0F + p.width(f_item, s, 42.0F), l.y + 10.0F, 3.0F, 36.0F, c_gold, 1.0);
				}
			}
			else
			{
				p.text(f_item, is_empty ? "EMPTY SLOT" : r.value, x + 70.0F, l.y, p.fit(f_item, r.value, 42.0F, col_w - 220.0F), is_empty ? (sel ? c_dim : c_off) : (sel ? c_gold : c_text), 1.0);

				if (!r.sub.empty())
				{
					p.text(f_text, r.sub, left + col_w - 20.0F, l.y + 9.0F, 27.0F, c_dim, 0.9, 2);
				}
			}

			p.bar(left, l.y + l.h - 5.0F, col_w, 1.0F, c_dim, 0.18);
			continue;
		}

		if (v.kind == MenuKind::scores)
		{
			char number[4];
			std::snprintf(number, sizeof(number), "%d", l.index + 1);
			p.text(f_text, number, left + slide, l.y + 8.0F, 34.0F, l.index == 0 ? c_gold : c_cyan, 0.9);
			const auto is_mine = v.is_typing && l.index == v.cursor;
			const auto agent = is_mine ? v.typing : r.label;
			p.text(f_item, agent, left + slide + 70.0F, l.y, p.fit(f_item, agent, 42.0F, col_w * 0.45F), is_mine || l.index == 0 ? c_gold : c_text, 1.0);

			if (is_mine && std::fmod(now, 0.9) < 0.55)
			{
				p.bar(left + slide + 74.0F + p.width(f_item, agent, 42.0F), l.y + 10.0F, 3.0F, 36.0F, c_gold, 1.0);
			}

			p.text(f_item, r.value, left + (col_w * 0.74F), l.y, 42.0F, l.index == 0 ? c_gold : c_text, 1.0, 2);
			p.text(f_text, r.sub, left + col_w - 20.0F, l.y + 6.0F, 34.0F, c_dim, 1.0, 2);
			p.bar(left, l.y + l.h - 5.0F, col_w, 1.0F, c_dim, 0.18);
			continue;
		}

		// opzioni
		p.text(f_item, r.label, x, l.y + 1.0F, 44.0F, c, 1.0, 0, 0.5F);
		const auto right = left + col_w - 24.0F;

		if (r.toggle >= 0)
		{
			p.toggle(right - 64.0F, l.y + 15.0F, r.toggle != 0, sel);
			p.text(f_text, r.toggle != 0 ? "ON" : "OFF", right - 84.0F, l.y + 9.0F, 32.0F, r.toggle != 0 ? c_gold : c_dim, 1.0, 2);
		}
		else if (r.slider >= 0.0)
		{
			p.slider(right - 420.0F, l.y + 27.0F, 420.0F, r.slider, sel);
		}
		else if (!r.value.empty())
		{
			const auto vw = p.width(f_text, r.value, 36.0F);

			if (sel)
			{
				p.text(f_text, "<", right - vw - 62.0F, l.y + 5.0F, 38.0F, c_gold, 1.0);
				p.text(f_text, ">", right - 18.0F, l.y + 5.0F, 38.0F, c_gold, 1.0);
			}

			p.text(f_text, r.value, right - 32.0F, l.y + 6.0F, 36.0F, sel ? c_text : c_dim, 1.0, 2);
		}

		p.bar(left, l.y + l.h - 5.0F, col_w, 1.0F, c_dim, 0.18);
	}

	p.fade = smooth(age / 0.35);

	// --- scheda a destra: missione o difficolta'
	if ((is_cards || is_floors) && W > (is_floors ? 1500.0F : 1300.0F) && v.cursor >= 0)
	{
		const auto x = left + col_w + 60.0F;
		const auto w = std::min(900.0F, W - x - left);
		const auto h = w * 0.5625F;

		if ((v.kind == MenuKind::missions && v.cursor < 6) || is_floors)
		{
			const auto mission = is_floors ? v.episode : v.cursor;
			static auto shown = -1;
			static auto since = 0.0;

			if (shown != mission)
			{
				shown = mission;
				since = now;
			}

			const auto& m = missions[mission];
			const auto k = smooth((now - since) / 0.30);
			const auto z = static_cast<float>(0.045 * (1.0 - smooth((now - since) / 6.0)));
			p.bar(x, top, w, h, c_night, 1.0);
			// l'immagine e' 640x400: se ne prende la fascia centrale in 16:9, con un avvicinamento lento
			p.quad(hd_texture_id(m.picture), x, top, w, h, Rgb{255, 255, 255}, k, z, 0.05F + z, 1.0F - z, 0.95F - z);
			p.frame(x, top, w, h, 3.0F, c_gold, 0.9);
			p.bar(x + 3.0F, top + h - 118.0F, w - 6.0F, 115.0F, c_night, 0.78);
			const auto* row = is_floors && v.cursor < static_cast<int>(v.rows.size()) ? &v.rows[static_cast<std::size_t>(v.cursor)] : nullptr;
			p.text(f_text, row != nullptr ? std::string{m.number} + "  /  " + row->label : std::string{m.number}, x + 30.0F, top + h - 112.0F, 28.0F, c_cyan, 1.0, 0, 4.0F);
			const auto text = row != nullptr ? row->value : std::string{m.text};
			p.text(f_item, text, x + 30.0F, top + h - 78.0F, p.fit(f_item, text, 44.0F, w - 60.0F), c_text, 1.0);

			if (v.cursor < static_cast<int>(v.rows.size()) && !v.rows[static_cast<std::size_t>(v.cursor)].enabled)
			{
				p.bar(x + 3.0F, top + 3.0F, w - 6.0F, h - 121.0F, c_night, 0.6);
				p.text(f_item, "LOCKED", x + (w / 2.0F), top + ((h - 118.0F) / 2.0F) - 34.0F, 60.0F, c_red, 1.0, 1, 8.0F);
			}
		}
		else if (v.kind == MenuKind::levels && v.cursor < 4)
		{
			p.bar(x, top, w, 330.0F, c_night, 0.80);
			p.frame(x, top, w, 330.0F, 3.0F, c_gold, 0.9);

			// quattro tacche: quante ne sono accese dice quanto e' dura
			for (auto i = 0; i < 4; ++i)
			{
				const auto bh = 34.0F + (22.0F * static_cast<float>(i));
				p.bar(x + 40.0F + (58.0F * static_cast<float>(i)), top + 152.0F - bh, 44.0F, bh, i <= v.cursor ? (v.cursor == 3 ? c_red : c_gold) : Rgb{44, 54, 72}, 1.0);
			}

			auto ty = top + 186.0F;
			auto line = std::string{};

			for (const auto* s = level_texts[v.cursor];; ++s)
			{
				if (*s == '\n' || *s == '\0')
				{
					p.text(f_item, line, x + 40.0F, ty, p.fit(f_item, line, 42.0F, w - 80.0F), line.empty() ? c_dim : c_text, 1.0);
					ty += 54.0F;
					line.clear();

					if (*s == '\0')
					{
						break;
					}
				}
				else
				{
					line += *s;
				}
			}
		}
	}

	if (v.kind == MenuKind::scores)
	{
		p.text(f_text, "AGENT", left + 70.0F, top - 34.0F, 25.0F, c_dim, 1.0, 0, 3.0F);
		p.text(f_text, "SCORE", left + (col_w * 0.74F), top - 34.0F, 25.0F, c_dim, 1.0, 2, 3.0F);
		p.text(f_text, "MISSION RATIO", left + col_w - 20.0F, top - 34.0F, 25.0F, c_dim, 1.0, 2, 3.0F);
	}

	// --- piede: spiegazione della voce e tasti
	if (!v.description.empty())
	{
		p.bar(left - 22.0F, 938.0F, 4.0F, 40.0F, c_cyan, 1.0);
		p.text(f_text, v.description, left, 936.0F, p.fit(f_text, v.description, 34.0F, W - (2.0F * left)), c_text, 0.95);
	}

	p.bar(left, 1002.0F, W - (2.0F * left), 1.0F, c_dim, 0.35);

	{
		auto x = left;

		static const decltype(v.keys) any_key = {{"ANY KEY", "BACK"}};

		for (const auto& k : v.keys.empty() ? any_key : v.keys)
		{
			const auto w = p.width(f_text, k.first, 25.0F) + 22.0F;
			p.frame(x, 1018.0F, w, 34.0F, 2.0F, c_dim, 0.9);
			p.text(f_text, k.first, x + 11.0F, 1019.0F, 25.0F, c_text, 1.0);
			p.text(f_text, k.second, x + w + 12.0F, 1019.0F, 26.0F, c_dim, 1.0);
			x += w + 46.0F + p.width(f_text, k.second, 26.0F);
		}
	}

	// --- finestra di conferma o messaggio
	if (!v.dialog.empty())
	{
		auto rows = std::vector<std::string>{};
		auto line = std::string{};

		for (const auto ch : v.dialog + "\n")
		{
			if (ch == '\n')
			{
				const auto a = line.find_first_not_of(' ');
				const auto b = line.find_last_not_of(' ');
				rows.push_back(a == std::string::npos ? std::string{} : line.substr(a, b - a + 1));
				line.clear();
			}
			else
			{
				line += ch;
			}
		}

		while (!rows.empty() && rows.back().empty())
		{
			rows.pop_back();
		}

		auto w = 620.0F;

		for (const auto& r : rows)
		{
			w = std::max(w, p.width(f_item, r, 44.0F) + 140.0F);
		}

		w = std::min(w, W - 60.0F);
		const auto h = 110.0F + (54.0F * static_cast<float>(rows.size())) + (v.is_question ? 80.0F : 0.0F);
		const auto x = (W - w) / 2.0F;
		const auto dy = (H - h) / 2.0F;
		p.fade = 1.0;
		p.bar(0.0F, 0.0F, W, H, c_night, 0.72);
		p.bar(x, dy, w, h, Rgb{14, 20, 34}, 1.0);
		p.frame(x, dy, w, h, 3.0F, c_gold, 1.0);
		auto ty = dy + 50.0F;

		for (const auto& r : rows)
		{
			p.text(f_item, r, W / 2.0F, ty, p.fit(f_item, r, 44.0F, w - 60.0F), c_text, 1.0, 1);
			ty += 54.0F;
		}

		if (v.is_question)
		{
			const auto by = dy + h - 92.0F;

			for (const auto yes : {true, false})
			{
				const auto bx = (W / 2.0F) + (yes ? -230.0F : 20.0F);
				const auto on = v.is_yes == yes;

				if (on)
				{
					p.bar(bx, by, 210.0F, 56.0F, c_gold, 1.0);
				}
				else
				{
					p.frame(bx, by, 210.0F, 56.0F, 2.0F, c_dim, 1.0);
				}

				p.text(f_item, yes ? "YES" : "NO", bx + 105.0F, by + 3.0F, 38.0F, on ? c_night : c_text, 1.0, 1, 3.0F);
			}

			p.text(f_text, "ARROWS TO CHOOSE, ENTER TO CONFIRM", W / 2.0F, dy + h + 14.0F, 26.0F, c_dim, 1.0, 1, 1.0F);
		}
	}
}

} // namespace bstone_mod
