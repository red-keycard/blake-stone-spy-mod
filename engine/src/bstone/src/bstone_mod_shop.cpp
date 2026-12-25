/*
BStone mod: supply terminal between floors.

Taking the elevator opens a terminal where you spend the credits
earned with gold, money and points: medkits, ammo, grenades, bolts,
the two powerful weapons of the mod and two upgrades.
*/

#include "bstone_mod.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <string>
#include <vector>

#include "SDL.h"

#include "3d_def.h"
#include "gfxv.h"
#include "id_ca.h"
#include "id_heads.h"
#include "id_in.h"
#include "id_us.h"
#include "id_vh.h"
#include "id_vl.h"

void sys_sleep_for(int milliseconds);
void in_handle_events();
void in_clear_mouse_deltas();
void ComputeAvailWeapons();

namespace bstone_mod {

namespace {

constexpr int sw = 320;
constexpr int sh = 200;

std::uint8_t nearest_pal(int r, int g, int b)
{
	auto best = 1;
	auto best_d = 1 << 30;

	for (auto i = 1; i < 256; ++i)
	{
		const auto pr = vgapal[(i * 3) + 0] * 4;
		const auto pg = vgapal[(i * 3) + 1] * 4;
		const auto pb = vgapal[(i * 3) + 2] * 4;
		const auto d = (3 * (pr - r) * (pr - r)) + (4 * (pg - g) * (pg - g)) + (2 * (pb - b) * (pb - b));

		if (d < best_d)
		{
			best_d = d;
			best = i;
		}
	}

	return static_cast<std::uint8_t>(best);
}

struct Item
{
	const char* name;
	const char* info;
	int price;
	int id;
};

enum ItemId
{
	it_medkit,
	it_ammo,
	it_grenades,
	it_bolts,
	it_shells,
	it_cells,
	it_shotgun,
	it_railgun,
	it_big_mag,
	it_armor,
};

class Shop
{
public:
	void run();

private:
	std::vector<std::uint8_t> fb_ = std::vector<std::uint8_t>(sw * sh, 0);
	std::vector<Item> items_;
	int sel_ = 0;
	std::string status_;
	double status_time_ = 0.0;
	ShopState st_{};
	std::uint8_t c_bg_ = 0, c_panel_ = 0, c_line_ = 0, c_title_ = 0, c_text_ = 0, c_dim_ = 0, c_sel_ = 0, c_gold_ = 0,
		c_red_ = 0, c_green_ = 0, c_black_ = 0;

	void put(int x, int y, std::uint8_t c)
	{
		if (x >= 0 && y >= 0 && x < sw && y < sh)
		{
			fb_[static_cast<std::size_t>((y * sw) + x)] = c;
		}
	}

	void rect(int x0, int y0, int x1, int y1, std::uint8_t c)
	{
		for (auto y = y0; y <= y1; ++y)
		{
			for (auto x = x0; x <= x1; ++x)
			{
				put(x, y, c);
			}
		}
	}

	int text_width(const std::string& s, int font)
	{
		CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + font));
		const auto f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());
		auto w = 0;

		for (const auto ch : s)
		{
			w += f->width[static_cast<std::uint8_t>(ch)];
		}

		return w;
	}

	void text(int x, int y, const std::string& s, std::uint8_t color, int font, int align = 0)
	{
		CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + font));
		const auto f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());

		if (align == 1)
		{
			x -= text_width(s, font) / 2;
		}
		else if (align == 2)
		{
			x -= text_width(s, font);
		}

		for (const auto ch_s : s)
		{
			const auto ch = static_cast<std::uint8_t>(ch_s);
			const auto width = static_cast<int>(f->width[ch]);
			const auto* src = reinterpret_cast<const std::uint8_t*>(f) + f->location[ch];

			for (auto w = 0; w < width; ++w)
			{
				for (auto h = 0; h < f->height; ++h)
				{
					if (src[(h * width) + w] != 0)
					{
						put(x + w + 1, y + h + 1, c_black_);
						put(x + w, y + h, color);
					}
				}
			}

			x += width;
		}
	}

	bool owned(const Item& it) const
	{
		switch (it.id)
		{
			case it_shotgun: return st_.has_shotgun;
			case it_railgun: return st_.has_railgun;
			case it_big_mag: return st_.has_big_mag;
			case it_armor: return st_.has_armor;
			default: return false;
		}
	}

	bool usable(const Item& it) const
	{
		switch (it.id)
		{
			case it_medkit: return gamestate.health < 100;
			case it_ammo: return bstone_mod::ammo_crate_useful();
			case it_grenades: return st_.grenades < 9;
			case it_bolts: return st_.crossbow_bolts < 40;
			case it_shells: return st_.has_shotgun && st_.shells < 40;
			case it_cells: return st_.has_railgun && st_.rail_cells < 16;
			default: return !owned(it);
		}
	}

	void buy()
	{
		const auto& it = items_[static_cast<std::size_t>(sel_)];

		if (!usable(it))
		{
			status_ = owned(it) ? "ALREADY OWNED" : (it.id == it_shells || it.id == it_cells) ? "BUY THE WEAPON FIRST" : "ALREADY FULL";
			status_time_ = 2.0;
			play_effect_gain("shop_deny", 0.6F, 0.0F);
			return;
		}

		if (st_.credits < it.price)
		{
			status_ = "NOT ENOUGH CREDITS";
			status_time_ = 2.0;
			play_effect_gain("shop_deny", 0.6F, 0.0F);
			return;
		}

		st_.credits -= it.price;

		switch (it.id)
		{
			case it_medkit: gamestate.health = static_cast<std::int16_t>(std::min(100, gamestate.health + 25)); break;
			case it_ammo:
			{
				set_shop_state(st_);
				bstone_mod::give_ammo_crate();
				st_ = get_shop_state();
				break;
			}
			case it_grenades: st_.grenades += 2; break;
			case it_bolts: st_.crossbow_bolts += 8; break;
			case it_shells: st_.shells = std::min(40, st_.shells + 8); break;
			case it_cells: st_.rail_cells = std::min(16, st_.rail_cells + 4); break;
			case it_shotgun: st_.has_shotgun = true; st_.shells = std::min(40, st_.shells + 16); break;
			case it_railgun: st_.has_railgun = true; st_.rail_cells = std::min(16, st_.rail_cells + 8); break;
			case it_big_mag: st_.has_big_mag = true; break;
			case it_armor: st_.has_armor = true; break;
			default: break;
		}

		set_shop_state(st_);
		st_ = get_shop_state();
		status_ = std::string{"PURCHASED: "} + it.name;
		status_time_ = 2.0;
		play_effect_gain("shop_buy", 0.7F, 0.0F);
	}

	void show_hd()
	{
		auto v = ShopView{};
		v.credits = st_.credits;
		v.health = gamestate.health;
		v.selected = sel_;
		v.status = status_time_ > 0.0 ? status_ : std::string{};
		v.is_bad = status_.rfind("PURCHASED", 0) != 0;

		for (const auto& it : items_)
		{
			const auto* icon = it.id == it_grenades ? "icon_grenade" : it.id == it_bolts ? "icon_crossbow" : (it.id == it_shells || it.id == it_shotgun) ? "icon_shotgun" :
				(it.id == it_cells || it.id == it_railgun) ? "icon_rail" : it.id == it_big_mag ? "icon_pistol" : "";
			v.rows.push_back(ShopView::Row{it.name, it.info, icon, it.price, owned(it) ? 1 : (usable(it) ? 0 : 2)});
		}

		show_shop(v);
	}

	void render()
	{
		std::fill(fb_.begin(), fb_.end(), c_bg_);

		// striped background like a monitor
		for (auto y = 0; y < sh; y += 3)
		{
			for (auto x = 0; x < sw; ++x)
			{
				put(x, y, c_panel_);
			}
		}

		rect(8, 6, 311, 193, c_panel_);
		rect(8, 6, 311, 7, c_line_);
		rect(8, 192, 311, 193, c_line_);
		rect(8, 6, 9, 193, c_line_);
		rect(310, 6, 311, 193, c_line_);

		text(160, 12, "STAR SUPPLY TERMINAL", c_title_, 1, 1);
		text(20, 32, "CREDITS: " + std::to_string(st_.credits), c_gold_, 2);
		text(300, 32, "HEALTH " + std::to_string(gamestate.health) + "%", c_text_, 2, 2);
		rect(16, 42, 303, 42, c_line_);

		auto y = 48;

		for (auto i = 0; i < static_cast<int>(items_.size()); ++i)
		{
			const auto& it = items_[static_cast<std::size_t>(i)];
			const auto is_sel = i == sel_;
			const auto ok = usable(it);

			if (is_sel)
			{
				rect(14, y - 2, 305, y + 9, c_sel_);
			}

			const auto color = owned(it) ? c_green_ : (ok ? (is_sel ? c_title_ : c_text_) : c_dim_);
			text(20, y, it.name, color, 2);
			text(150, y, it.info, is_sel ? c_text_ : c_dim_, 2);
			text(300, y, owned(it) ? "OWNED" : std::to_string(it.price) + " CR", owned(it) ? c_green_ : (st_.credits >= it.price ? c_gold_ : c_red_), 2, 2);
			y += 12;
		}

		rect(16, 172, 303, 172, c_line_);

		if (status_time_ > 0.0)
		{
			text(160, 176, status_, c_gold_, 2, 1);
		}
		else
		{
			text(160, 176, "UP/DOWN SELECT - ENTER BUY - ESC CONTINUE", c_dim_, 2, 1);
		}
	}

	void present()
	{
		for (auto y = 0; y < sh; ++y)
		{
			for (auto x = 0; x < sw; ++x)
			{
				VL_Plot(x, y, fb_[static_cast<std::size_t>((y * sw) + x)], false);
			}
		}

		VL_RefreshScreen();
	}
};

void Shop::run()
{
	st_ = get_shop_state();

	items_ = {
		{"MEDKIT", "+25 HEALTH", 30, it_medkit},
		{"AMMO CRATE", "+1 MAG EACH WEAPON", 30, it_ammo},
		{"HAND GRENADES", "+2 GRENADES (KEY 8)", 40, it_grenades},
		{"CROSSBOW BOLTS", "+8 BOLTS (KEY 7)", 25, it_bolts},
		{"SHOTGUN SHELLS", "+8 SHELLS", 30, it_shells},
		{"RAIL CELLS", "+4 CELLS", 50, it_cells},
		{"PULSE SHOTGUN", "WIDE BLAST (KEY 9)", 300, it_shotgun},
		{"RAIL RIFLE", "PIERCES ALL (KEY 0)", 600, it_railgun},
		{"EXTENDED MAG", "SILENCED PISTOL 25 RDS", 150, it_big_mag},
		{"KEVLAR VEST", "-25% DAMAGE TAKEN", 250, it_armor},
	};

	c_bg_ = nearest_pal(4, 10, 16);
	c_panel_ = nearest_pal(10, 24, 34);
	c_line_ = nearest_pal(40, 140, 170);
	c_title_ = nearest_pal(120, 230, 255);
	c_text_ = nearest_pal(210, 220, 230);
	c_dim_ = nearest_pal(90, 100, 112);
	c_sel_ = nearest_pal(20, 70, 96);
	c_gold_ = nearest_pal(255, 210, 80);
	c_red_ = nearest_pal(230, 60, 50);
	c_green_ = nearest_pal(80, 230, 110);
	c_black_ = nearest_pal(0, 0, 0);

	const auto old_hud = vid_is_hud;
	vid_is_hud = false;
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;
	IN_ClearKeysDown();

	auto last = SDL_GetTicks();
	auto prev_up = true;
	auto prev_down = true;
	auto prev_buy = true;
	auto done = false;
	const auto is_hd = story_available();

	if (is_hd)
	{
		begin_data_screen();
	}

	while (!done)
	{
		const auto now = SDL_GetTicks();
		const auto dt = std::min(0.05, (now - last) / 1000.0);
		last = now;
		status_time_ = std::max(0.0, status_time_ - dt);

		in_handle_events();
		in_clear_mouse_deltas();

		const auto up = Keyboard[ScanCode::sc_up_arrow] || Keyboard[ScanCode::sc_w] || Keyboard[ScanCode::sc_mouse_wheel_up];
		const auto down = Keyboard[ScanCode::sc_down_arrow] || Keyboard[ScanCode::sc_s] || Keyboard[ScanCode::sc_mouse_wheel_down];
		const auto do_buy = Keyboard[ScanCode::sc_return] || Keyboard[ScanCode::sc_control] || Keyboard[ScanCode::sc_mouse_left];

		if (up && !prev_up)
		{
			sel_ = (sel_ + static_cast<int>(items_.size()) - 1) % static_cast<int>(items_.size());
			play_effect_gain("shop_move", 0.4F, 0.0F);
		}

		if (down && !prev_down)
		{
			sel_ = (sel_ + 1) % static_cast<int>(items_.size());
			play_effect_gain("shop_move", 0.4F, 0.0F);
		}

		if (do_buy && !prev_buy)
		{
			buy();
		}

		prev_up = up;
		prev_down = down;
		prev_buy = do_buy;

		if (Keyboard[ScanCode::sc_escape] || Keyboard[ScanCode::sc_space])
		{
			done = true;
		}

		if (is_hd)
		{
			show_hd();
		}
		else
		{
			render();
			present();
		}

		const auto spent = SDL_GetTicks() - now;

		if (spent < 16)
		{
			sys_sleep_for(static_cast<int>(16 - spent));
		}
	}

	end_data_screen();
	IN_ClearKeysDown();
	vid_is_hud = old_hud;
}


// ==========================================================================
// End of floor report: evaluation of the agent
// ==========================================================================

class TerminalScreen
{
protected:
	std::vector<std::uint8_t> fb_ = std::vector<std::uint8_t>(sw * sh, 0);
	std::uint8_t c_bg_ = 0, c_panel_ = 0, c_line_ = 0, c_title_ = 0, c_text_ = 0, c_dim_ = 0, c_gold_ = 0, c_red_ = 0,
		c_green_ = 0, c_black_ = 0;

	void put(int x, int y, std::uint8_t c)
	{
		if (x >= 0 && y >= 0 && x < sw && y < sh)
		{
			fb_[static_cast<std::size_t>((y * sw) + x)] = c;
		}
	}

	void rect(int x0, int y0, int x1, int y1, std::uint8_t c)
	{
		for (auto y = y0; y <= y1; ++y)
		{
			for (auto x = x0; x <= x1; ++x)
			{
				put(x, y, c);
			}
		}
	}

	int text_width(const std::string& s, int font)
	{
		CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + font));
		const auto f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());
		auto w = 0;

		for (const auto ch : s)
		{
			w += f->width[static_cast<std::uint8_t>(ch)];
		}

		return w;
	}

	void text(int x, int y, const std::string& s, std::uint8_t color, int font, int align = 0)
	{
		CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + font));
		const auto f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());
		x -= align == 1 ? text_width(s, font) / 2 : (align == 2 ? text_width(s, font) : 0);

		for (const auto ch_s : s)
		{
			const auto ch = static_cast<std::uint8_t>(ch_s);
			const auto width = static_cast<int>(f->width[ch]);
			const auto* src = reinterpret_cast<const std::uint8_t*>(f) + f->location[ch];

			for (auto w = 0; w < width; ++w)
			{
				for (auto h = 0; h < f->height; ++h)
				{
					if (src[(h * width) + w] != 0)
					{
						put(x + w + 1, y + h + 1, c_black_);
						put(x + w, y + h, color);
					}
				}
			}

			x += width;
		}
	}

	void present()
	{
		for (auto y = 0; y < sh; ++y)
		{
			for (auto x = 0; x < sw; ++x)
			{
				VL_Plot(x, y, fb_[static_cast<std::size_t>((y * sw) + x)], false);
			}
		}

		VL_RefreshScreen();
	}

	void init_colors()
	{
		c_bg_ = nearest_pal(4, 10, 16);
		c_panel_ = nearest_pal(10, 24, 34);
		c_line_ = nearest_pal(40, 140, 170);
		c_title_ = nearest_pal(120, 230, 255);
		c_text_ = nearest_pal(210, 220, 230);
		c_dim_ = nearest_pal(90, 100, 112);
		c_gold_ = nearest_pal(255, 210, 80);
		c_red_ = nearest_pal(230, 60, 50);
		c_green_ = nearest_pal(80, 230, 110);
		c_black_ = nearest_pal(0, 0, 0);
	}

	void frame_background()
	{
		std::fill(fb_.begin(), fb_.end(), c_bg_);

		for (auto y = 0; y < sh; y += 3)
		{
			for (auto x = 0; x < sw; ++x)
			{
				put(x, y, c_panel_);
			}
		}

		rect(8, 6, 311, 193, c_panel_);
		rect(8, 6, 311, 7, c_line_);
		rect(8, 192, 311, 193, c_line_);
		rect(8, 6, 9, 193, c_line_);
		rect(310, 6, 311, 193, c_line_);
	}
};

class Report : public TerminalScreen
{
public:
	void run(const FloorReport& r);
};

void Report::run(const FloorReport& r)
{
	init_colors();

	// rating
	const auto minutes = static_cast<int>(r.time) / 60;
	const auto seconds = static_cast<int>(r.time) % 60;
	const auto open_kills = r.kills - r.silent_kills;
	auto rating = std::string{"AGENT"};
	auto rating_note = std::string{"A BIT OF EVERYTHING"};
	auto rating_color = c_title_;

	if (r.spotted == 0 && r.alarms == 0)
	{
		rating = "GHOST";
		rating_note = "NOBODY EVER SAW YOU";
		rating_color = c_green_;
	}
	else if (r.alarms == 0 && r.loud_shots == 0)
	{
		rating = "SILENT";
		rating_note = "SEEN, BUT NO ALARM WAS RAISED";
		rating_color = c_green_;
	}
	else if (r.enemies_total > 0 && r.kills * 4 >= r.enemies_total * 3)
	{
		rating = "COMMANDO";
		rating_note = "YOU LEFT NOBODY STANDING";
		rating_color = c_red_;
	}

	// score: rewards both styles
	auto score = 1000;
	score += std::max(0, 600 - static_cast<int>(r.time)) ;                 // speed'
	score += r.spotted == 0 ? 600 : std::max(0, 300 - r.spotted * 100);     // never seen
	score += r.alarms == 0 ? 500 : 0;                                       // no alarm
	score += r.silent_kills * 60 + open_kills * 30;                         // kills
	score += r.allies * 150 + r.traitors_stopped * 250;                     // scientists

	if (rating == "COMMANDO")
	{
		score += 800;
	}
	else if (rating == "GHOST")
	{
		score += 1000;
	}

	const auto lines = std::vector<std::pair<std::string, std::string>>{
		{"TIME", std::to_string(minutes) + ":" + (seconds < 10 ? "0" : "") + std::to_string(seconds)},
		{"TIMES SPOTTED", std::to_string(r.spotted)},
		{"ALARMS RAISED", std::to_string(r.alarms)},
		{"ENEMIES DOWN", std::to_string(r.kills) + " / " + std::to_string(r.enemies_total)},
		{"SILENT TAKEDOWNS", std::to_string(r.silent_kills)},
		{"LOUD SHOTS FIRED", std::to_string(r.loud_shots)},
		{"ALLIES WHO HELPED", std::to_string(r.allies)},
		{"TRAITORS STOPPED", std::to_string(r.traitors_stopped)},
		{"SCIENTISTS KILLED", std::to_string(r.scientists_killed)},
	};

	const auto old_hud = vid_is_hud;
	vid_is_hud = false;
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;
	IN_ClearKeysDown();

	const auto start = SDL_GetTicks();
	auto shown = 0;
	auto done = false;
	auto played_rating = false;
	auto rating_t = 0.0;
	const auto is_hd = story_available();

	if (is_hd)
	{
		begin_data_screen();
	}

	while (!done)
	{
		const auto now = SDL_GetTicks();
		const auto t = (now - start) / 1000.0;
		in_handle_events();
		in_clear_mouse_deltas();

		// the lines appear one at a time, then the rank
		const auto want = std::min(static_cast<int>(lines.size()), static_cast<int>(t / 0.22));

		if (want > shown)
		{
			shown = want;
			play_effect_gain("shop_move", 0.35F, 0.0F);
		}

		const auto show_rating = t > lines.size() * 0.22 + 0.4;

		if (show_rating && !played_rating)
		{
			played_rating = true;
			rating_t = t;
			play_effect_gain("shop_buy", 0.7F, 0.0F);
		}

		if (is_hd)
		{
			auto v = ReportView{};
			v.over = "MISSION " + std::to_string(r.episode + 1) + "  /  " + r.floor_label;
			v.lines = lines;
			v.shown = shown;
			v.rating_age = show_rating ? t - rating_t : -1.0;
			v.rating = rating;
			v.note = rating_note;
			v.score = score;
			v.tone = rating_color == c_green_ ? 1 : (rating_color == c_red_ ? 2 : 0);
			show_report(v);
		}
		else
		{
		std::fill(fb_.begin(), fb_.end(), c_bg_);

		for (auto y = 0; y < sh; y += 3)
		{
			for (auto x = 0; x < sw; ++x)
			{
				put(x, y, c_panel_);
			}
		}

		rect(8, 6, 311, 193, c_panel_);
		rect(8, 6, 311, 7, c_line_);
		rect(8, 192, 311, 193, c_line_);
		rect(8, 6, 9, 193, c_line_);
		rect(310, 6, 311, 193, c_line_);

		text(160, 12, "MISSION REPORT", c_title_, 1, 1);
		text(160, 30, "MISSION " + std::to_string(r.episode + 1) + "  -  " + r.floor_label, c_dim_, 2, 1);
		rect(16, 40, 303, 40, c_line_);

		auto y = 46;

		for (auto i = 0; i < shown; ++i)
		{
			const auto& line = lines[static_cast<std::size_t>(i)];
			text(28, y, line.first, c_text_, 2);
			text(180, y, line.second, c_gold_, 2, 2);
			y += 11;
		}

		if (show_rating)
		{
			rect(196, 52, 300, 140, c_bg_);
			rect(196, 52, 300, 53, c_line_);
			rect(196, 139, 300, 140, c_line_);
			text(248, 60, "RATING", c_dim_, 2, 1);
			text(248, 76, rating, rating_color, 1, 1);
			text(248, 102, "SCORE", c_dim_, 2, 1);
			text(248, 114, std::to_string(score), c_gold_, 1, 1);
		}

		rect(16, 158, 303, 158, c_line_);

		if (show_rating)
		{
			text(160, 164, rating_note, rating_color, 2, 1);
		}

		text(160, 178, "PRESS ENTER TO CONTINUE", c_dim_, 2, 1);
		present();
		}

		if (t > 0.6 && (Keyboard[ScanCode::sc_return] || Keyboard[ScanCode::sc_escape] || Keyboard[ScanCode::sc_space]))
		{
			if (!show_rating)
			{
				// first press: shows everything at once
				shown = static_cast<int>(lines.size());
				IN_ClearKeysDown();
				sys_sleep_for(150);
				continue;
			}

			done = true;
		}

		const auto spent = SDL_GetTicks() - now;

		if (spent < 16)
		{
			sys_sleep_for(static_cast<int>(16 - spent));
		}
	}

	end_data_screen();
	IN_ClearKeysDown();
	vid_is_hud = old_hud;
}


// ==========================================================================
// Mission briefing: intelligence control explains why and where you are going
// ==========================================================================

struct BriefingText
{
	const char* title;
	const char* lines[9];
};

// missions still to finish, written by the game before briefing 7
std::string missing_missions;

const BriefingText briefings[8] = {
	{"OPERATION GOLDEN GATE", {
		"LONDON, 2140. DR. PYRUS GOLDFIRE RUNS THE STAR",
		"INSTITUTE: SCIENCE, CHARITY, GALAS FOR THE RICH.",
		"OUR SOURCES SAY THE LABS BEHIND THE GLASS BREED",
		"SOMETHING THAT ISN'T HUMAN.",
		"",
		"GET INSIDE - FRONT DOOR OR BACK, YOUR CHOICE.",
		"FIND OUT WHAT HE IS BUILDING AND WHERE IT GOES.",
		"OUR FRIENDS IN THE LABS WILL HELP. NOT ALL OF THEM",
		"ARE FRIENDS."}},
	{"OPERATION HIGH TIDE", {
		"THE INSTITUTE WAS A SHOP WINDOW. ITS SHUTTLES",
		"FLY THE SPECIMENS TO THE FLOATING FORTRESS, A",
		"PRIVATE ARMY BASE IN ORBIT.",
		"",
		"YOU STOLE ONE OF THOSE SHUTTLES. THEY THINK YOU",
		"ARE A DELIVERY. KEEP IT THAT WAY AS LONG AS YOU CAN.",
		"",
		"FIND OUT WHO GOLDFIRE IS ARMING - AND WHY.",
		""}},
	{"OPERATION DEEP ROOTS", {
		"THE FORTRESS LOGS POINT DOWN: A NETWORK OF",
		"TUNNELS UNDER THE CITY CONNECTS EVERY STAR SITE.",
		"THAT IS HOW HIS CREATURES MOVE UNSEEN.",
		"",
		"FOLLOW THE SUPPLY LINES. MAP THE NETWORK.",
		"THE DEEPER YOU GO, THE FEWER HUMANS YOU WILL MEET.",
		"",
		"TRUST NOTHING THAT BREATHES DOWN THERE.",
		""}},
	{"OPERATION FAR SHORE", {
		"THE TUNNELS END AT THE STAR PORT. FROM HERE",
		"GOLDFIRE SHIPS HIS 'PRODUCTS' OFF THE PLANET.",
		"",
		"THE PORT IS BUSY: CREWS, GUARDS, CARGO SCANNERS.",
		"A GOOD PLACE TO DISAPPEAR - OR TO BE FOUND.",
		"",
		"FIND THE MANIFESTS. WE NEED TO KNOW WHERE",
		"THE SHIPS ARE GOING.",
		""}},
	{"OPERATION GREENHOUSE", {
		"THE MANIFESTS LEAD TO HABITAT II, A SEALED",
		"COLONY WHERE THE CREATURES ARE BRED AND GROWN.",
		"",
		"FEW GUARDS. MANY THINGS THAT DON'T SLEEP.",
		"THIS IS NO PLACE FOR SUBTLETY.",
		"",
		"SHUT THE HATCHERIES DOWN. ALL OF THEM.",
		"",
		""}},
	{"OPERATION BLIND EYE", {
		"GOLDFIRE IS RUNNING. HIS SATELLITE SHIELD STILL",
		"HIDES HIM FROM US - AND KEEPS OUR FLEET AWAY.",
		"",
		"TAKE DOWN THE SATELLITE DEFENSE AND HE HAS",
		"NOWHERE LEFT TO HIDE.",
		"",
		"THE DOSSIER YOU HAVE BUILT WILL TELL US WHERE",
		"HE GOES NEXT. GOOD LUCK, BLAKE.",
		""}},
	{"OPERATION LAST DANCE", {
		"THE DOSSIER WAS RIGHT: A PRIVATE ISLAND, A VILLA,",
		"AND A PARTY FOR HIS LAST INVESTORS.",
		"",
		"A MOTORBOAT WILL DROP YOU AT THE JETTY. DRESS FOR",
		"DINNER. MIND THE CAMERAS, AND MIND THE DOGS.",
		"",
		"THE CELLARS LEAD INTO THE HOUSE. GOLDFIRE WILL",
		"RUN FOR THE ROOF. DO NOT LET HIM LEAVE IT.",
		""}},
	{"THE LAST PIECE", {
		"GOLDFIRE HAS A HIDING PLACE, BLAKE. A VILLA,",
		"SOMEWHERE ON THE COAST. WE ARE CLOSE.",
		"",
		"BUT WE CANNOT MOVE UNTIL EVERY STAR SITE IS DOWN.",
		"FINISH ALL SIX MISSIONS AND THE INVITATION IS YOURS.",
		"",
		"",
		"",
		""}},
};

class Briefing : public TerminalScreen
{
public:
	void run(int episode, int dossier_count);
};

void Briefing::run(int episode, int dossier_count)
{
	init_colors();
	const auto& b = briefings[std::max(0, std::min(7, episode))];
	static const char* mission_names[8] = {"STAR INSTITUTE", "FLOATING FORTRESS", "UNDERGROUND NETWORK", "STAR PORT", "HABITAT II", "SATELLITE DEFENSE", "VILLA GOLDFIRE", "VILLA GOLDFIRE - LOCKED"};

	const auto old_hud = vid_is_hud;
	vid_is_hud = false;
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;
	IN_ClearKeysDown();

	auto total_chars = 0;

	for (const auto* line : b.lines)
	{
		total_chars += static_cast<int>(std::string{line}.size());
	}

	const auto start = SDL_GetTicks();
	auto skip = false;
	auto done = false;
	auto last_typed = -1;

	while (!done)
	{
		const auto now = SDL_GetTicks();
		const auto t = (now - start) / 1000.0;
		in_handle_events();
		in_clear_mouse_deltas();

		// typewriter: 55 characters per second
		const auto typed = skip ? total_chars : static_cast<int>(t * 55.0);
		const auto finished = typed >= total_chars;

		if (typed / 6 != last_typed / 6 && !finished)
		{
			play_effect_gain("shop_move", 0.12F, 0.0F);
		}

		last_typed = typed;

		frame_background();
		text(160, 12, "CLASSIFIED", c_red_, 2, 1);
		text(160, 22, b.title, c_title_, 1, 1);
		text(160, 40, (episode < 6 ? "MISSION " + std::to_string(episode + 1) + ": " : std::string{"EPILOGUE: "}) + mission_names[std::max(0, std::min(7, episode))], c_gold_, 2, 1);
		rect(16, 50, 303, 50, c_line_);

		auto left = typed;
		auto y = 56;

		for (const auto* line_c : b.lines)
		{
			const auto line = std::string{line_c};

			if (left <= 0)
			{
				break;
			}

			text(22, y, line.substr(0, static_cast<std::size_t>(std::min<int>(left, static_cast<int>(line.size())))), c_text_, 2);
			left -= static_cast<int>(line.size());
			y += 11;
		}

		if (episode == 7 && finished)
		{
			text(22, 134, "STILL TO FINISH: " + missing_missions, c_gold_, 2);
		}

		rect(16, 160, 303, 160, c_line_);
		text(22, 165, "BRITISH INTELLIGENCE - CONTROL", c_dim_, 2);
		text(300, 165, "DOSSIER " + std::to_string(dossier_count) + "/6", c_gold_, 2, 2);
		text(160, 178, finished ? "PRESS ENTER TO BEGIN" : "PRESS ENTER TO SKIP", c_dim_, 2, 1);
		present();

		if (t > 0.4 && (Keyboard[ScanCode::sc_return] || Keyboard[ScanCode::sc_escape] || Keyboard[ScanCode::sc_space]))
		{
			IN_ClearKeysDown();

			if (!finished)
			{
				skip = true;
				sys_sleep_for(150);
				continue;
			}

			done = true;
		}

		const auto spent = SDL_GetTicks() - now;

		if (spent < 16)
		{
			sys_sleep_for(static_cast<int>(16 - spent));
		}
	}

	IN_ClearKeysDown();
	vid_is_hud = old_hud;
}


// ==========================================================================
// Developer area: jump to mission and floor, helpers to test changes
// ==========================================================================

class DevMenu : public TerminalScreen
{
public:
	DevResult run(DevMenuState& st, std::vector<DevFloor> (*floors_of)(int));
};

DevResult DevMenu::run(DevMenuState& st, std::vector<DevFloor> (*floors_of)(int))
{
	init_colors();
	static const char* mission_names[6] = {"STAR INSTITUTE", "FLOATING FORTRESS", "UNDERGROUND NETWORK", "STAR PORT", "HABITAT II", "SATELLITE DEFENSE"};

	const auto old_hud = vid_is_hud;
	vid_is_hud = false;
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;
	IN_ClearKeysDown();

	auto result = DevResult{};
	auto done = false;
	auto prev = std::array<bool, 7>{true, true, true, true, true, true, true};

	while (!done)
	{
		const auto now = SDL_GetTicks();
		in_handle_events();
		in_clear_mouse_deltas();

		const auto floors = floors_of(st.episode);
		const std::vector<std::string> actions = {
			std::string{"GOD MODE: "} + (st.god ? "ON" : "OFF"),
			"FULL HEALTH",
			"ALL WEAPONS + AMMO",
			"ALL ACCESS CARDS",
			"+1000 CREDITS",
			"DOSSIER + ALL MISSIONS",
			std::string{"SKIP BRIEFING/FLIGHT: "} + (st.skip_intros ? "ON" : "OFF"),
			"BACK TO GAME",
		};

		const auto rows = st.column == 0 ? static_cast<int>(floors.size()) : static_cast<int>(actions.size());
		st.row = std::max(0, std::min(rows - 1, st.row));

		const bool keys[7] = {
			Keyboard[ScanCode::sc_up_arrow] || Keyboard[ScanCode::sc_w],
			Keyboard[ScanCode::sc_down_arrow] || Keyboard[ScanCode::sc_s],
			Keyboard[ScanCode::sc_left_arrow] || Keyboard[ScanCode::sc_a],
			Keyboard[ScanCode::sc_right_arrow] || Keyboard[ScanCode::sc_d],
			Keyboard[ScanCode::sc_q] || Keyboard[ScanCode::sc_page_up],
			Keyboard[ScanCode::sc_e] || Keyboard[ScanCode::sc_page_down],
			Keyboard[ScanCode::sc_return] || Keyboard[ScanCode::sc_space],
		};

		auto pressed = [&](int i) { return keys[i] && !prev[static_cast<std::size_t>(i)]; };

		if (pressed(0)) { st.row = (st.row + rows - 1) % rows; play_effect_gain("shop_move", 0.35F, 0.0F); }
		if (pressed(1)) { st.row = (st.row + 1) % rows; play_effect_gain("shop_move", 0.35F, 0.0F); }
		if (pressed(2) || pressed(3)) { st.column = 1 - st.column; st.row = 0; play_effect_gain("shop_move", 0.35F, 0.0F); }
		if (pressed(4)) { st.episode = (st.episode + 5) % 6; st.column = 0; st.row = 0; play_effect_gain("shop_move", 0.35F, 0.0F); }
		if (pressed(5)) { st.episode = (st.episode + 1) % 6; st.column = 0; st.row = 0; play_effect_gain("shop_move", 0.35F, 0.0F); }

		if (pressed(6))
		{
			if (st.column == 0)
			{
				result.action = DevAction::warp;
				result.episode = st.episode;
				result.map = floors[static_cast<std::size_t>(st.row)].map;
			}
			else
			{
				static const DevAction map_actions[] = {DevAction::toggle_god, DevAction::full_health, DevAction::give_all, DevAction::give_keys,
					DevAction::give_credits, DevAction::full_dossier, DevAction::toggle_skip, DevAction::back};
				result.action = map_actions[st.row];
			}

			play_effect_gain("shop_buy", 0.6F, 0.0F);
			done = true;
		}

		if (Keyboard[ScanCode::sc_escape] || Keyboard[ScanCode::sc_f12])
		{
			if (!prev[6] || true)
			{
				result.action = DevAction::back;
				done = true;
			}
		}

		for (auto i = 0; i < 7; ++i)
		{
			prev[static_cast<std::size_t>(i)] = keys[i];
		}

		frame_background();
		text(160, 12, "DEVELOPMENT AREA", c_title_, 1, 1);
		text(160, 30, "<<  MISSION " + std::to_string(st.episode + 1) + ": " + mission_names[st.episode] + "  >>", c_gold_, 2, 1);
		rect(16, 40, 303, 40, c_line_);
		text(22, 44, "GO TO FLOOR", c_dim_, 2);
		text(170, 44, "TOOLS", c_dim_, 2);

		for (auto i = 0; i < static_cast<int>(floors.size()); ++i)
		{
			const auto sel = st.column == 0 && st.row == i;
			const auto y = 56 + i * 9;

			if (sel)
			{
				rect(18, y - 1, 156, y + 7, c_panel_ == c_line_ ? c_bg_ : nearest_pal(20, 70, 96));
			}

			text(22, y, floors[static_cast<std::size_t>(i)].label, sel ? c_title_ : c_text_, 2);
		}

		for (auto i = 0; i < static_cast<int>(actions.size()); ++i)
		{
			const auto sel = st.column == 1 && st.row == i;
			const auto y = 56 + i * 11;

			if (sel)
			{
				rect(166, y - 2, 304, y + 8, nearest_pal(20, 70, 96));
			}

			text(170, y, actions[static_cast<std::size_t>(i)], sel ? c_title_ : c_text_, 2);
		}

		rect(16, 168, 303, 168, c_line_);
		text(160, 172, st.status.empty() ? "ARROWS MOVE - Q/E MISSION - ENTER GO - ESC CLOSE" : st.status, st.status.empty() ? c_dim_ : c_green_, 2, 1);
		present();

		const auto spent = SDL_GetTicks() - now;

		if (spent < 16)
		{
			sys_sleep_for(static_cast<int>(16 - spent));
		}
	}

	IN_ClearKeysDown();
	vid_is_hud = old_hud;
	return result;
}

} // namespace

DevResult run_dev_menu(DevMenuState& state, std::vector<DevFloor> (*floors_of)(int))
{
	auto menu = DevMenu{};
	return menu.run(state, floors_of);
}

void run_locked_villa_briefing(const std::string& missing, int dossier_count)
{
	missing_missions = missing;
	run_briefing(7, dossier_count);
}

void run_briefing(int episode, int dossier_count)
{
	if (SDL_getenv("BSTONE_MOD_NO_SHOP") != nullptr || !get_assets_info().is_aog())
	{
		return;
	}

	if (story_available())
	{
		run_story_briefing(episode, missing_missions);
		return;
	}

	auto briefing = Briefing{};
	briefing.run(episode, dossier_count);
}

void run_mission_report()
{
	const auto& r = get_floor_report();

	if (SDL_getenv("BSTONE_MOD_NO_SHOP") != nullptr || !get_assets_info().is_aog() || (r.time < 15.0 && SDL_getenv("BSTONE_MOD_REPORT_TEST") == nullptr))
	{
		return;
	}

	auto report = Report{};
	report.run(r);
}

void run_shop()
{
	if (SDL_getenv("BSTONE_MOD_NO_SHOP") != nullptr || !get_assets_info().is_aog())
	{
		return;
	}

	auto shop = Shop{};
	shop.run();
}

} // namespace bstone_mod
