/*
Mod per BStone: minigioco di volo tra le missioni.

Dalla navetta nell'hangar dello STAR Institute si vola verso la Floating
Fortress. I caccia di Goldfire arrivano da dietro e attaccano: il mouse (o le
frecce) muove il mirino e la navetta, il tasto di fuoco spara raffiche di
proiettili. Le mani di Stone, disegnate sulla cloche in basso, seguono il mirino.
Gli scudi della navetta sono la salute del giocatore.
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "SDL.h"

#include "3d_def.h"
#include "id_heads.h"
#include "id_ca.h"
#include "id_in.h"
#include "id_vh.h"
#include "id_vl.h"
#include "id_us.h"
#include "gfxv.h"

void sys_sleep_for(int milliseconds);
void in_handle_events();
void in_get_mouse_deltas(int& dx, int& dy);
void in_clear_mouse_deltas();

namespace bstone_mod {

namespace {

constexpr int sw = 320;
constexpr int sh = 200;
constexpr int view_bottom = 150;   // sotto c'e' il cruscotto
constexpr double focal = 150.0;
constexpr double horizon_x = 160.0;
constexpr double horizon_y = 78.0;

constexpr int key_engine = 9001;
constexpr int key_music = 9002;

struct Img
{
	int w = 0;
	int h = 0;
	std::vector<std::uint8_t> px;
};

bool load_bsm(const std::string& path, Img& img)
{
	auto file = open_file(path, "rb");

	if (file == nullptr)
	{
		return false;
	}

	char magic[4]{};
	std::uint16_t wh[2]{};
	auto ok = std::fread(magic, 1, 4, file) == 4 && std::memcmp(magic, "BSM1", 4) == 0 && std::fread(wh, 2, 2, file) == 2;

	if (ok)
	{
		img.w = wh[0];
		img.h = wh[1];
		img.px.resize(static_cast<std::size_t>(img.w * img.h));
		ok = std::fread(img.px.data(), 1, img.px.size(), file) == img.px.size();
	}

	std::fclose(file);
	return ok;
}

std::uint8_t nearest(int r, int g, int b)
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

double frand()
{
	return static_cast<double>(US_RndT()) / 255.0;
}

// Registro di debug (BSTONE_MOD_DEBUG): righe "[mod] volo: ..." nel file di debug
// del mod e in game.log, con difficolta' e navette di ogni ondata.
void flight_debug(const std::string& text)
{
	if (SDL_getenv("BSTONE_MOD_DEBUG") == nullptr)
	{
		return;
	}

	std::fprintf(stderr, "[mod] volo: %s\n", text.c_str());
	std::fflush(stderr);
}

// Un tema per ogni passaggio tra le missioni
struct FlightTheme
{
	const char* background;     // gfx/<nome>.bsm, scorre in orizzontale
	const char* start_object;   // oggetto che si allontana all'inizio (vuoto = nessuno)
	const char* destination;    // oggetto d'arrivo che si avvicina
	const char* intro1;
	const char* intro2;
	const char* enemies1;
	const char* enemies2;
	const char* heavy;
	const char* arrival1;
	const char* arrival2;
	const char* done;
	int streak_r, streak_g, streak_b;   // colore delle scie (stelle / luci del tunnel)
	bool start_below;           // l'oggetto iniziale e' sotto (pianeta) o davanti che rimpicciolisce
};

const FlightTheme flight_themes[] = {
	// 0: STAR Institute -> Floating Fortress
	{"fl_space", "fl_planet", "fl_fortress", "LIFT-OFF FROM STAR INSTITUTE", "COURSE: FLOATING FORTRESS",
		"GOLDFIRE FIGHTERS ON YOUR TAIL!", "MORE FIGHTERS INCOMING!", "WARNING: HEAVY GUNSHIP!",
		"FLOATING FORTRESS IN SIGHT", "DOCKING SEQUENCE ENGAGED", "DOCKING COMPLETE", 255, 255, 255, true},
	// 1: Floating Fortress -> Underground Network (capsula di discesa)
	{"fl_sky", "fl_fortress", "fl_shaft", "DROP POD RELEASED", "TARGET: UNDERGROUND NETWORK",
		"SECURITY DRONES ON INTERCEPT!", "MORE DRONES INCOMING!", "WARNING: ARMORED INTERCEPTOR!",
		"ENTRY SHAFT IN SIGHT", "BRACE FOR IMPACT", "TOUCHDOWN", 200, 220, 255, false},
	// 2: Underground Network -> STAR Port (treno a levitazione nel tunnel)
	{"fl_tunnel", "", "fl_station", "MAGLEV TRAIN HIJACKED", "DESTINATION: STAR PORT",
		"PURSUIT BIKES BEHIND US!", "MORE BIKES ON THE TRACK!", "WARNING: ARMORED RAIL CAR!",
		"STAR PORT TERMINAL AHEAD", "EMERGENCY BRAKING", "ARRIVED AT STAR PORT", 255, 190, 80, false},
	// 3: STAR Port -> Habitat II
	{"fl_space", "fl_planet", "fl_habitat", "LAUNCH FROM STAR PORT", "COURSE: HABITAT II",
		"GOLDFIRE FIGHTERS ON YOUR TAIL!", "MORE FIGHTERS INCOMING!", "WARNING: HEAVY GUNSHIP!",
		"HABITAT II IN SIGHT", "DOCKING SEQUENCE ENGAGED", "DOCKING COMPLETE", 255, 255, 255, true},
	// 4: Habitat II -> Satellite Defense
	{"fl_space", "fl_habitat", "fl_satellite", "ESCAPE POD LAUNCHED", "COURSE: SATELLITE DEFENSE",
		"ORBITAL FIGHTERS ON YOUR TAIL!", "MORE FIGHTERS INCOMING!", "WARNING: DEFENSE PLATFORM!",
		"SATELLITE IN SIGHT", "DOCKING SEQUENCE ENGAGED", "DOCKING COMPLETE", 255, 255, 255, false},
};

// Difficolta' del minigioco, legata a gamestate.difficulty: quante navette per
// ondata e quanti colpi servono per abbatterle.
struct FlightDifficulty
{
	int wave1;      // navette della prima ondata
	int wave2;      // navette della seconda ondata
	int wave3;      // navette della terza ondata (piu' l'incrociatore)
	int hp;         // colpi per abbattere un caccia
	int heavy_hp;   // colpi per abbattere l'incrociatore
	const char* name;
};

// gd_baby, gd_easy, gd_medium, gd_hard (indice = gamestate.difficulty)
const FlightDifficulty flight_difficulties[] = {
	{2, 2, 2, 1, 6, "baby"},
	{3, 3, 3, 2, 8, "easy"},
	{3, 4, 3, 3, 10, "medium"},
	{4, 5, 4, 4, 14, "hard"},
};

struct Enemy
{
	double x = 0.0;
	double y = 0.0;
	double z = -30.0;
	double base_x = 0.0;
	double base_y = 0.0;
	double target_z = 40.0;
	double phase = 0.0;
	double fire_cd = 2.0;
	double flash = 0.0;
	double vx = 0.0;
	int hp = 3;
	bool heavy = false;
	bool attacking = false;
	bool flyby_played = false;
	bool fleeing = false;
	bool alive = true;
};

struct Bolt
{
	double x = 0.0;
	double y = 0.0;
	double z = 0.0;
	double vx = 0.0;
	double vy = 0.0;
	double vz = 0.0;
	bool heavy = false;
};

// Colpo della navetta: parte da un lato della cabina e viaggia verso il mirino.
struct Shot
{
	double x0 = 0.0;      // partenza (schermo)
	double y0 = 0.0;
	double tx = 0.0;      // mira al momento dello sparo
	double ty = 0.0;
	double t = 0.0;       // tempo di volo
	double travel = 0.1;
	int hit = -1;         // indice del nemico inquadrato (-1 = colpo a vuoto)
};

// Lampo arancione dell'impatto.
struct Flash
{
	double x = 0.0;
	double y = 0.0;
	double t = 0.0;
	double max_t = 0.12;
	double size = 1.0;
};

struct Particle
{
	double x = 0.0;
	double y = 0.0;
	double vx = 0.0;
	double vy = 0.0;
	double life = 0.0;
	double max_life = 1.0;
	int size = 1;
};

struct Star
{
	double x = 0.0;
	double y = 0.0;
	double z = 1.0;
};

class Flight
{
public:
	explicit Flight(int theme) : th_{flight_themes[std::max(0, std::min(4, theme))]} {}
	bool run();

private:
	const FlightTheme& th_;
	std::vector<std::uint8_t> fb_ = std::vector<std::uint8_t>(sw * sh, 0);
	Img space_;
	Img cockpit_;
	Img yoke_;      // cloche con le mani di Stone
	Img planet_;
	Img fortress_;
	std::array<Img, 3> fighter_;

	std::vector<Enemy> enemies_;
	std::vector<Bolt> bolts_;
	std::vector<Shot> shots_;
	std::vector<Flash> flashes_;
	std::vector<Particle> particles_;
	std::vector<Star> stars_;

	double t_ = 0.0;
	double ship_x_ = 0.0;
	double ship_y_ = 0.0;
	double aim_x_ = 160.0;
	double aim_y_ = 80.0;
	double hand_x_ = 0.0;      // scostamento della cloche dal centro (segue il mirino, piu' lenta)
	double hand_y_ = 0.0;
	double fire_cd_ = 0.0;
	int shot_side_ = 0;        // da quale lato parte il prossimo colpo
	double shake_ = 0.0;
	double damage_flash_ = 0.0;
	int wave_ = 0;
	double wave_time_ = 0.0;
	int difficulty_ = gd_medium;     // copiata da gamestate.difficulty quando parte il volo
	int kills_ = 0;
	double fortress_t_ = -1.0;
	double message_time_ = 0.0;
	std::string message_;
	std::string message2_;
	bool destroyed_ = false;
	double destroyed_t_ = 0.0;
	double alarm_cd_ = 0.0;

	// colori
	std::uint8_t c_white_ = 0, c_grey_ = 0, c_dgrey_ = 0, c_red_ = 0, c_orange_ = 0, c_yellow_ = 0;
	std::uint8_t c_cyan_ = 0, c_green_ = 0, c_blue_ = 0, c_dred_ = 0, c_black_ = 0;
	std::array<std::uint8_t, 6> fire_ramp_{};
	std::array<std::uint8_t, 4> star_ramp_{};

	bool load();
	void init_colors();
	void spawn_wave(int count, bool with_heavy);
	const FlightDifficulty& diff() const
	{
		return flight_difficulties[std::max(0, std::min(3, difficulty_))];
	}
	void update(double dt, double mouse_dx, double mouse_dy, bool firing);
	void explode(double sx, double sy, double scale, int count);
	void kill_enemy(Enemy& e);
	void render();
	void draw_hands();
	void draw_hud();
	void present();

	void put(int x, int y, std::uint8_t c)
	{
		if (x >= 0 && y >= 0 && x < sw && y < sh)
		{
			fb_[static_cast<std::size_t>((y * sw) + x)] = c;
		}
	}

	void put_view(int x, int y, std::uint8_t c)
	{
		if (x >= 0 && y >= 0 && x < sw && y < view_bottom)
		{
			fb_[static_cast<std::size_t>((y * sw) + x)] = c;
		}
	}

	void fill_rect(int x0, int y0, int x1, int y1, std::uint8_t c)
	{
		for (auto y = y0; y <= y1; ++y)
		{
			for (auto x = x0; x <= x1; ++x)
			{
				put(x, y, c);
			}
		}
	}

	void line(int x0, int y0, int x1, int y1, std::uint8_t c)
	{
		const auto n = std::max(std::abs(x1 - x0), std::abs(y1 - y0)) + 1;

		for (auto i = 0; i <= n; ++i)
		{
			put_view(x0 + (((x1 - x0) * i) / n), y0 + (((y1 - y0) * i) / n), c);
		}
	}

	void disc(int cx, int cy, int r, std::uint8_t c)
	{
		for (auto y = -r; y <= r; ++y)
		{
			for (auto x = -r; x <= r; ++x)
			{
				if ((x * x) + (y * y) <= (r * r) + r)
				{
					put_view(cx + x, cy + y, c);
				}
			}
		}
	}

	// immagine scalata, centrata in (cx, cy); white = lampo bianco (colpito)
	void blit_scaled(const Img& img, double cx, double cy, double scale, bool white, int clip_bottom)
	{
		if (img.w == 0 || scale <= 0.0)
		{
			return;
		}

		const auto dw = static_cast<int>(img.w * scale);
		const auto dh = static_cast<int>(img.h * scale);

		if (dw <= 0 || dh <= 0)
		{
			return;
		}

		const auto x0 = static_cast<int>(cx - (dw / 2.0));
		const auto y0 = static_cast<int>(cy - (dh / 2.0));

		for (auto y = std::max(0, y0); y < std::min(clip_bottom, y0 + dh); ++y)
		{
			const auto sy = ((y - y0) * img.h) / dh;

			for (auto x = std::max(0, x0); x < std::min(sw, x0 + dw); ++x)
			{
				const auto sx = ((x - x0) * img.w) / dw;
				const auto c = img.px[static_cast<std::size_t>((sy * img.w) + sx)];

				if (c != 0)
				{
					fb_[static_cast<std::size_t>((y * sw) + x)] = white ? c_white_ : c;
				}
			}
		}
	}

	bool project(double x, double y, double z, double& sx, double& sy) const
	{
		if (z < 0.5)
		{
			return false;
		}

		const auto shake_x = shake_ > 0.0 ? (frand() - 0.5) * shake_ * 10.0 : 0.0;
		const auto shake_y = shake_ > 0.0 ? (frand() - 0.5) * shake_ * 10.0 : 0.0;
		sx = horizon_x + ((x - ship_x_) * focal / z) + shake_x;
		sy = horizon_y + ((y - ship_y_) * focal / z) + shake_y;
		return true;
	}

	void text(int x, int y, const std::string& s, std::uint8_t color, int font, bool centered);
	int text_width(const std::string& s, int font);
	void show_message(const std::string& a, const std::string& b, double seconds)
	{
		message_ = a;
		message2_ = b;
		message_time_ = seconds;
	}
};

bool Flight::load()
{
	const auto dir = get_mod_dir() + "gfx/";
	auto ok = load_bsm(dir + th_.background + ".bsm", space_);
	ok = load_bsm(dir + "fl_cockpit.bsm", cockpit_) && ok;
	load_bsm(dir + "fl_yoke.bsm", yoke_); // solo decorativa: se manca si vola lo stesso
	ok = load_bsm(dir + th_.destination + ".bsm", fortress_) && ok;

	if (th_.start_object[0] != '\0')
	{
		load_bsm(dir + th_.start_object + ".bsm", planet_);
	}

	for (auto i = 0; i < 3; ++i)
	{
		ok = load_bsm(dir + "fl_fighter_" + std::to_string(i) + ".bsm", fighter_[static_cast<std::size_t>(i)]) && ok;
	}

	return ok;
}

void Flight::init_colors()
{
	c_white_ = nearest(255, 255, 255);
	c_grey_ = nearest(150, 154, 166);
	c_dgrey_ = nearest(60, 62, 72);
	c_red_ = nearest(255, 40, 30);
	c_dred_ = nearest(120, 10, 8);
	c_orange_ = nearest(255, 140, 30);
	c_yellow_ = nearest(255, 240, 120);
	c_cyan_ = nearest(80, 230, 255);
	c_green_ = nearest(60, 255, 90);
	c_blue_ = nearest(60, 110, 255);
	c_black_ = nearest(0, 0, 0);
	fire_ramp_ = {nearest(255, 255, 220), nearest(255, 230, 110), nearest(255, 160, 40), nearest(220, 70, 20), nearest(120, 40, 20), nearest(60, 56, 60)};
	const auto sr = th_.streak_r;
	const auto sg = th_.streak_g;
	const auto sb = th_.streak_b;
	star_ramp_ = {nearest(sr, sg, sb), nearest(sr * 3 / 4, sg * 3 / 4, sb * 3 / 4), nearest(sr / 2, sg / 2, sb / 2), nearest(sr / 4, sg / 4, sb / 4)};
}

int Flight::text_width(const std::string& s, int font)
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

void Flight::text(int x, int y, const std::string& s, std::uint8_t color, int font, bool centered)
{
	CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + 1));
	CA_CacheGrChunk(static_cast<std::int16_t>(STARTFONT + 2));
	auto f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());

	// font 1 = grande, font 2 = piccolo: i testi lunghi passano al piccolo
	if (font == 1 && text_width(s, 1) > 250)
	{
		font = 2;
		f = reinterpret_cast<const fontstruct*>(grsegs[STARTFONT + font].data());
	}

	if (centered)
	{
		x -= text_width(s, font) / 2;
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
					put(x + w + 1, y + h + 1, c_black_); // ombra
					put(x + w, y + h, color);
				}
			}
		}

		x += width;
	}
}

void Flight::spawn_wave(int count, bool with_heavy)
{
	for (auto i = 0; i < count; ++i)
	{
		auto e = Enemy{};
		e.base_x = ((i - ((count - 1) / 2.0)) * 7.0) + ((frand() - 0.5) * 3.0);
		e.base_y = ((frand() - 0.5) * 6.0) - 1.0;
		e.x = ship_x_ + ((frand() - 0.5) * 8.0);
		e.y = ship_y_ + ((frand() - 0.5) * 4.0);
		e.z = -25.0 - (i * 9.0);
		e.target_z = 32.0 + (frand() * 26.0);
		e.phase = frand() * 6.28;
		e.fire_cd = 2.5 + (frand() * 2.0);
		e.hp = diff().hp;
		enemies_.emplace_back(e);
	}

	if (with_heavy)
	{
		auto e = Enemy{};
		e.heavy = true;
		e.hp = diff().heavy_hp;
		e.base_x = 0.0;
		e.base_y = -3.0;
		e.x = ship_x_;
		e.y = ship_y_ - 4.0;
		e.z = -60.0;
		e.target_z = 55.0;
		e.fire_cd = 3.0;
		enemies_.emplace_back(e);
	}

	flight_debug("ondata " + std::to_string(wave_) + ": " + std::to_string(count) + " navette, " +
		std::to_string(diff().hp) + " colpi per abbatterle" + (with_heavy ? " + incrociatore" : ""));

	play_effect_gain("fl_alarm", 0.6F, 0.0F);
}

void Flight::explode(double sx, double sy, double scale, int count)
{
	for (auto i = 0; i < count; ++i)
	{
		auto p = Particle{};
		const auto a = frand() * 6.2832;
		const auto v = (20.0 + (frand() * 90.0)) * scale;
		p.x = sx;
		p.y = sy;
		p.vx = std::cos(a) * v;
		p.vy = std::sin(a) * v;
		p.max_life = 0.4 + (frand() * 0.8);
		p.life = p.max_life;
		p.size = frand() < 0.3 ? 2 : 1;
		particles_.emplace_back(p);
	}
}

// Nemico abbattuto: esplosione, punti e suono.
void Flight::kill_enemy(Enemy& e)
{
	e.alive = false;
	++kills_;
	gamestate.score += e.heavy ? 5000 : 1000;
	double sx = 0.0;
	double sy = 0.0;
	project(e.x, e.y, e.z, sx, sy);
	const auto scale = std::max(0.4, std::min(2.5, 25.0 / e.z)) * (e.heavy ? 1.8 : 1.0);
	explode(sx, sy, scale, e.heavy ? 140 : 70);
	const auto pan = static_cast<float>(std::max(-1.0, std::min(1.0, (e.x - ship_x_) / 15.0)));
	play_effect_gain("fl_explode", e.heavy ? 1.0F : 0.75F, pan);
}

void Flight::update(double dt, double mouse_dx, double mouse_dy, bool firing)
{
	t_ += dt;
	wave_time_ += dt;
	shake_ = std::max(0.0, shake_ - dt);
	damage_flash_ = std::max(0.0, damage_flash_ - dt);
	message_time_ = std::max(0.0, message_time_ - dt);
	fire_cd_ -= dt;
	alarm_cd_ -= dt;

	// --- mirino e navetta ---
	const auto key_speed = 160.0 * dt;
	aim_x_ += mouse_dx * 0.55;
	aim_y_ += mouse_dy * 0.55;

	if (Keyboard[ScanCode::sc_left_arrow] || Keyboard[ScanCode::sc_a]) { aim_x_ -= key_speed; }
	if (Keyboard[ScanCode::sc_right_arrow] || Keyboard[ScanCode::sc_d]) { aim_x_ += key_speed; }
	if (Keyboard[ScanCode::sc_up_arrow] || Keyboard[ScanCode::sc_w]) { aim_y_ -= key_speed; }
	if (Keyboard[ScanCode::sc_down_arrow] || Keyboard[ScanCode::sc_s]) { aim_y_ += key_speed; }

	aim_x_ = std::max(62.0, std::min(258.0, aim_x_));
	aim_y_ = std::max(24.0, std::min(136.0, aim_y_));

	// --- cloche: segue il mirino con un ritardo, cosi' il movimento si legge ---
	const auto hand_target_x = std::max(-26.0, std::min(26.0, (aim_x_ - horizon_x) * 0.55));
	const auto hand_target_y = std::max(-8.0, std::min(5.0, (aim_y_ - horizon_y) * 0.35));
	const auto hand_k = std::min(1.0, dt * 4.5);
	hand_x_ += (hand_target_x - hand_x_) * hand_k;
	hand_y_ += (hand_target_y - hand_y_) * hand_k;

	if (!destroyed_)
	{
		ship_x_ += ((aim_x_ - horizon_x) / 100.0) * 11.0 * dt;
		ship_y_ += ((aim_y_ - horizon_y) / 60.0) * 7.0 * dt;
		ship_x_ = std::max(-14.0, std::min(14.0, ship_x_));
		ship_y_ = std::max(-9.0, std::min(9.0, ship_y_));
	}

	// --- stelle ---
	const auto speed = t_ < 5.0 ? (8.0 + (t_ * 9.0)) : 55.0;

	for (auto& s : stars_)
	{
		s.z -= speed * dt;

		if (s.z < 1.0)
		{
			s.z += 60.0;
			s.x = ship_x_ + ((frand() - 0.5) * 120.0);
			s.y = ship_y_ + ((frand() - 0.5) * 80.0);
		}
	}

	// --- ondate ---
	if (wave_ == 0 && t_ > 6.0)
	{
		wave_ = 1;
		wave_time_ = 0.0;
		spawn_wave(diff().wave1, false);
		show_message(th_.enemies1, "AIM WITH THE MOUSE - HOLD FIRE TO SHOOT", 4.5);
	}

	const auto alive_count = std::count_if(enemies_.cbegin(), enemies_.cend(), [](const Enemy& e) { return e.alive && !e.fleeing; });

	if (wave_ == 1 && (alive_count == 0 || wave_time_ > 40.0))
	{
		wave_ = 2;
		wave_time_ = 0.0;
		spawn_wave(diff().wave2, false);
		show_message(th_.enemies2, "", 3.0);
	}
	else if (wave_ == 2 && (alive_count == 0 || wave_time_ > 40.0))
	{
		wave_ = 3;
		wave_time_ = 0.0;
		spawn_wave(diff().wave3, true);
		show_message(th_.heavy, "", 3.5);
	}
	else if (wave_ == 3 && ((alive_count == 0 && wave_time_ > 4.0) || wave_time_ > 70.0))
	{
		wave_ = 4;
		fortress_t_ = 0.0;
		show_message(th_.arrival1, th_.arrival2, 5.0);

		for (auto& e : enemies_)
		{
			e.fleeing = true;
		}
	}

	if (fortress_t_ >= 0.0)
	{
		fortress_t_ += dt;
	}

	// --- nemici ---
	for (auto& e : enemies_)
	{
		if (!e.alive)
		{
			continue;
		}

		e.flash = std::max(0.0, e.flash - dt);
		e.phase += dt * (e.heavy ? 0.6 : 1.1);
		const auto old_x = e.x;

		if (e.fleeing)
		{
			e.z += 70.0 * dt;
			e.y -= 6.0 * dt;

			if (e.z > 160.0)
			{
				e.alive = false;
			}
		}
		else if (!e.attacking)
		{
			// arriva da dietro e ci supera
			e.z += (e.heavy ? 30.0 : 42.0) * dt;
			e.x += (e.base_x - e.x) * std::min(1.0, dt * 0.8);
			e.y += (e.base_y - e.y) * std::min(1.0, dt * 0.8);

			if (!e.flyby_played && e.z > -2.0)
			{
				e.flyby_played = true;
				const auto pan = static_cast<float>(std::max(-1.0, std::min(1.0, (e.x - ship_x_) / 8.0)));
				play_effect_gain("fl_flyby", 0.7F, pan);
			}

			if (e.z >= e.target_z)
			{
				e.attacking = true;
			}
		}
		else
		{
			// attacco: movimenti a otto davanti alla navetta
			const auto wx = e.heavy ? 4.0 : 9.0;
			const auto wy = e.heavy ? 2.0 : 4.0;
			const auto tx = e.base_x + (std::sin(e.phase) * wx) + (ship_x_ * 0.5);
			const auto ty = e.base_y + (std::sin(e.phase * 1.7) * wy) + (ship_y_ * 0.4);
			e.x += (tx - e.x) * std::min(1.0, dt * 1.5);
			e.y += (ty - e.y) * std::min(1.0, dt * 1.5);
			e.z = e.target_z + (std::sin(e.phase * 0.5) * 6.0);

			e.fire_cd -= dt;

			if (e.fire_cd <= 0.0 && !destroyed_)
			{
				e.fire_cd = e.heavy ? (1.4 + frand()) : (2.4 + (frand() * 2.2));

				const auto shots = e.heavy ? 2 : 1;

				for (auto k = 0; k < shots; ++k)
				{
					auto b = Bolt{};
					b.x = e.x + (e.heavy ? (k == 0 ? -2.5 : 2.5) : 0.0);
					b.y = e.y;
					b.z = e.z - 1.0;
					const auto travel = b.z / 38.0;
					b.vx = ((ship_x_ - b.x) + ((frand() - 0.5) * 3.0)) / travel;
					b.vy = ((ship_y_ - b.y) + ((frand() - 0.5) * 2.0)) / travel;
					b.vz = -38.0;
					b.heavy = e.heavy;
					bolts_.emplace_back(b);
				}

				const auto pan = static_cast<float>(std::max(-1.0, std::min(1.0, (e.x - ship_x_) / 15.0)));
				play_effect_gain("fl_enemy_shot", 0.45F, pan);
			}
		}

		e.vx = (e.x - old_x) / std::max(dt, 0.001);
	}

	// --- colpi nemici ---
	for (auto& b : bolts_)
	{
		b.x += b.vx * dt;
		b.y += b.vy * dt;
		b.z += b.vz * dt;

		if (b.z <= 1.2 && b.z > -100.0)
		{
			if (!destroyed_ && std::abs(b.x - ship_x_) < 2.4 && std::abs(b.y - ship_y_) < 1.8)
			{
				const auto damage = b.heavy ? 9 : 6;
				gamestate.health = static_cast<std::int16_t>(std::max(0, gamestate.health - damage));
				shake_ = 0.35;
				damage_flash_ = 0.25;
				play_effect_gain("fl_hit", 0.8F, 0.0F);

				if (gamestate.health <= 25 && alarm_cd_ <= 0.0)
				{
					alarm_cd_ = 3.0;
					play_effect_gain("fl_alarm", 0.5F, 0.0F);
					show_message("SHIELDS CRITICAL!", "", 2.0);
				}
			}

			b.z = -1000.0; // eliminato
		}
	}

	bolts_.erase(std::remove_if(bolts_.begin(), bolts_.end(), [](const Bolt& b) { return b.z < -100.0; }), bolts_.end());

	// --- raffiche del giocatore: proiettili verso il mirino ---
	if (firing && fire_cd_ <= 0.0 && !destroyed_ && t_ > 1.0)
	{
		fire_cd_ = 0.14;
		shot_side_ ^= 1;
		play_effect_gain("fl_laser", 0.5F, shot_side_ == 0 ? -0.4F : 0.4F);

		// bersaglio: il nemico piu' vicino sotto il mirino (indice stabile nel vettore)
		auto best = -1;

		for (auto i = 0; i < static_cast<int>(enemies_.size()); ++i)
		{
			auto& e = enemies_[static_cast<std::size_t>(i)];

			if (!e.alive || e.z < 2.0)
			{
				continue;
			}

			double sx = 0.0;
			double sy = 0.0;

			if (!project(e.x, e.y, e.z, sx, sy))
			{
				continue;
			}

			const auto half_w = ((e.heavy ? 14.0 : 8.0) * focal / e.z) / 2.0 + 3.0;
			const auto half_h = half_w * 0.5 + 2.0;

			if (std::abs(sx - aim_x_) <= half_w && std::abs(sy - aim_y_) <= half_h &&
				(best < 0 || e.z < enemies_[static_cast<std::size_t>(best)].z))
			{
				best = i;
			}
		}

		Shot s;
		s.x0 = shot_side_ == 0 ? 64.0 : 256.0;   // dai due lati della navetta
		s.y0 = 146.0;
		s.tx = aim_x_;
		s.ty = aim_y_;
		s.hit = best;
		shots_.emplace_back(s);

		// lampo alla bocca di fuoco
		Flash f;
		f.x = s.x0;
		f.y = s.y0;
		f.max_t = 0.08;
		f.size = 0.6;
		flashes_.emplace_back(f);
	}

	// --- volo dei proiettili e impatti ---
	for (auto& s : shots_)
	{
		s.t += dt;

		if (s.t < s.travel)
		{
			continue;
		}

		s.t = s.travel;
		Flash f;
		f.x = s.tx;
		f.y = s.ty;
		f.max_t = 0.13;
		f.size = 1.0;
		flashes_.emplace_back(f);

		if (s.hit >= 0 && s.hit < static_cast<int>(enemies_.size()))
		{
			auto& e = enemies_[static_cast<std::size_t>(s.hit)];

			if (e.alive)
			{
				e.hp -= 1;
				e.flash = 0.08;

				if (e.hp <= 0)
				{
					kill_enemy(e);
				}
			}
		}
	}

	shots_.erase(std::remove_if(shots_.begin(), shots_.end(), [](const Shot& s) { return s.t >= s.travel; }), shots_.end());

	for (auto& f : flashes_)
	{
		f.t += dt;
	}

	flashes_.erase(std::remove_if(flashes_.begin(), flashes_.end(), [](const Flash& f) { return f.t >= f.max_t; }), flashes_.end());

	// --- particelle ---
	for (auto& p : particles_)
	{
		p.x += p.vx * dt;
		p.y += p.vy * dt;
		p.vx *= 1.0 - std::min(1.0, dt * 1.5);
		p.vy *= 1.0 - std::min(1.0, dt * 1.5);
		p.life -= dt;
	}

	particles_.erase(std::remove_if(particles_.begin(), particles_.end(), [](const Particle& p) { return p.life <= 0.0; }), particles_.end());

	// --- distruzione della navetta ---
	if (!destroyed_ && gamestate.health <= 0)
	{
		destroyed_ = true;
		destroyed_t_ = 0.0;
		explode(160.0, 110.0, 3.0, 220);
		shake_ = 1.5;
		play_effect_gain("fl_explode", 1.0F, 0.0F);
		show_message("SHUTTLE DESTROYED", "", 10.0);
	}

	if (destroyed_)
	{
		destroyed_t_ += dt;
	}
}

void Flight::render()
{
	// --- sfondo spaziale (scorre leggermente con la navetta) ---
	const auto off_x = static_cast<int>((ship_x_ * 3.0) + (t_ * 2.0) + 4096.0);
	const auto off_y = static_cast<int>(ship_y_ * 2.0);

	for (auto y = 0; y < view_bottom; ++y)
	{
		const auto sy = std::max(0, std::min(space_.h - 1, y + 25 + off_y));

		for (auto x = 0; x < sw; ++x)
		{
			const auto sx = (x + off_x) % std::max(1, space_.w);
			fb_[static_cast<std::size_t>((y * sw) + x)] = space_.px.empty() ? c_black_ : space_.px[static_cast<std::size_t>((sy * space_.w) + sx)];
		}
	}

	// --- oggetto di partenza che si allontana ---
	if (t_ < 14.0 && !planet_.px.empty())
	{
		const auto k = t_ / 14.0;

		if (th_.start_below)
		{
			const auto scale = 2.6 - (k * 2.0);
			blit_scaled(planet_, 160.0 - (ship_x_ * 2.0), 210.0 + (k * 140.0) - (ship_y_ * 2.0), scale, false, view_bottom);
		}
		else
		{
			// visto nello specchietto: rimpicciolisce in alto
			const auto scale = 1.4 * (1.0 - k) + 0.05;
			blit_scaled(planet_, 160.0 - (ship_x_ * 1.5), 40.0 - (k * 30.0), scale, false, view_bottom);
		}
	}

	// --- Floating Fortress ---
	if (fortress_t_ >= 0.0)
	{
		const auto k = std::min(1.0, fortress_t_ / 12.0);
		const auto scale = 0.15 + (k * k * 2.6);
		blit_scaled(fortress_, 160.0 - (ship_x_ * (1.0 - k)), 70.0 - (ship_y_ * (1.0 - k)), scale, false, view_bottom);
	}

	// --- stelle (scie) ---
	for (const auto& s : stars_)
	{
		double sx = 0.0;
		double sy = 0.0;
		double px = 0.0;
		double py = 0.0;

		if (!project(s.x, s.y, s.z, sx, sy) || !project(s.x, s.y, s.z + 2.5, px, py))
		{
			continue;
		}

		const auto shade = std::min(3, static_cast<int>(s.z / 15.0));
		line(static_cast<int>(px), static_cast<int>(py), static_cast<int>(sx), static_cast<int>(sy), star_ramp_[static_cast<std::size_t>(shade)]);
	}

	// --- nemici (dal piu' lontano) ---
	std::vector<const Enemy*> order;

	for (const auto& e : enemies_)
	{
		if (e.alive && e.z > 1.5)
		{
			order.emplace_back(&e);
		}
	}

	std::sort(order.begin(), order.end(), [](const Enemy* a, const Enemy* b) { return a->z > b->z; });

	for (const auto* e : order)
	{
		double sx = 0.0;
		double sy = 0.0;

		if (!project(e->x, e->y, e->z, sx, sy))
		{
			continue;
		}

		const auto width = (e->heavy ? 14.0 : 8.0) * focal / e->z;
		const auto frame = e->vx > 3.0 ? 2 : (e->vx < -3.0 ? 1 : 0);
		const auto& img = fighter_[static_cast<std::size_t>(frame)];
		blit_scaled(img, sx, sy, width / std::max(1, img.w), e->flash > 0.0, view_bottom);
	}

	// --- colpi nemici: sfere di plasma rosso ---
	for (const auto& b : bolts_)
	{
		double sx = 0.0;
		double sy = 0.0;

		if (!project(b.x, b.y, b.z, sx, sy))
		{
			continue;
		}

		const auto r = std::max(1, std::min(14, static_cast<int>((b.heavy ? 1.0 : 0.7) * focal / b.z)));
		disc(static_cast<int>(sx), static_cast<int>(sy), r + 1, c_dred_);
		disc(static_cast<int>(sx), static_cast<int>(sy), r, c_red_);
		disc(static_cast<int>(sx), static_cast<int>(sy), std::max(0, r / 2), c_yellow_);
	}

	// --- esplosioni ---
	for (const auto& p : particles_)
	{
		const auto k = 1.0 - (p.life / p.max_life);
		const auto c = fire_ramp_[static_cast<std::size_t>(std::min(5, static_cast<int>(k * 6.0)))];

		for (auto dy = 0; dy < p.size; ++dy)
		{
			for (auto dx = 0; dx < p.size; ++dx)
			{
				put_view(static_cast<int>(p.x) + dx, static_cast<int>(p.y) + dy, c);
			}
		}
	}

	// --- proiettili del giocatore: pallini giallo/arancione con una scia breve ---
	for (const auto& s : shots_)
	{
		const auto k = std::min(1.0, s.t / std::max(0.001, s.travel));

		// scia: quattro blocchi sempre piu' scuri alle spalle del colpo
		for (auto i = 4; i >= 1; --i)
		{
			const auto kb = std::max(0.0, k - (i * 0.05));
			const auto bx = s.x0 + ((s.tx - s.x0) * kb);
			const auto by = s.y0 + ((s.ty - s.y0) * kb);
			put_view(static_cast<int>(bx), static_cast<int>(by), fire_ramp_[static_cast<std::size_t>(std::min(5, i))]);
			put_view(static_cast<int>(bx) + 1, static_cast<int>(by), fire_ramp_[static_cast<std::size_t>(std::min(5, i + 1))]);
		}

		const auto bx = s.x0 + ((s.tx - s.x0) * k);
		const auto by = s.y0 + ((s.ty - s.y0) * k);
		disc(static_cast<int>(bx), static_cast<int>(by), 2, c_orange_);
		disc(static_cast<int>(bx), static_cast<int>(by), 1, c_yellow_);
		put_view(static_cast<int>(bx), static_cast<int>(by), c_white_);
	}

	// --- lampi arancioni degli impatti ---
	for (const auto& f : flashes_)
	{
		const auto k = std::min(1.0, f.t / std::max(0.001, f.max_t));
		const auto r = std::max(1, static_cast<int>((1.0 + (k * 3.0)) * f.size));
		disc(static_cast<int>(f.x), static_cast<int>(f.y), r, c_orange_);

		if (r > 1)
		{
			disc(static_cast<int>(f.x), static_cast<int>(f.y), r - 1, c_yellow_);
		}

		put_view(static_cast<int>(f.x), static_cast<int>(f.y), c_white_);
	}

	// --- colpo subito: bordo rosso ---
	if (damage_flash_ > 0.0)
	{
		for (auto i = 0; i < 4; ++i)
		{
			for (auto x = 0; x < sw; ++x)
			{
				put_view(x, 13 + i, c_red_);
				put_view(x, view_bottom - 1 - i, c_red_);
			}

			for (auto y = 0; y < view_bottom; ++y)
			{
				put_view(i + 40, y, c_red_);
				put_view(sw - 41 - i, y, c_red_);
			}
		}
	}

	// --- cabina ---
	if (!cockpit_.px.empty())
	{
		for (auto y = 0; y < std::min(sh, cockpit_.h); ++y)
		{
			for (auto x = 0; x < std::min(sw, cockpit_.w); ++x)
			{
				const auto c = cockpit_.px[static_cast<std::size_t>((y * cockpit_.w) + x)];

				if (c != 0)
				{
					fb_[static_cast<std::size_t>((y * sw) + x)] = c;
				}
			}
		}
	}

	// --- cloche e mani, davanti al cruscotto ---
	draw_hands();

	// --- mirino ---
	if (!destroyed_)
	{
		const auto ax = static_cast<int>(aim_x_);
		const auto ay = static_cast<int>(aim_y_);

		for (auto i = 3; i <= 7; ++i)
		{
			put_view(ax - i, ay, c_cyan_);
			put_view(ax + i, ay, c_cyan_);
			put_view(ax, ay - i, c_cyan_);
			put_view(ax, ay + i, c_cyan_);
		}

		put_view(ax, ay, c_white_);
	}

	draw_hud();

	// --- messaggi ---
	if (message_time_ > 0.0 && !message_.empty())
	{
		const auto blink = message_time_ > 1.0 || std::fmod(message_time_, 0.3) < 0.2;

		if (blink)
		{
			text(160, 26, message_, c_yellow_, 1, true);

			if (!message2_.empty())
			{
				text(160, 44, message2_, c_white_, 2, true);
			}
		}
	}
}

// Cloche e mani di Stone in basso al centro: scostamento e inclinazione seguono
// il mirino (hand_x_, hand_y_), limitati perche' non escano dallo schermo.
void Flight::draw_hands()
{
	// cloche in alta definizione: la disegna lo strato HD sopra al cruscotto
	if (flight_hands_ready())
	{
		auto& fh = flight_hands();
		fh.active = !destroyed_;
		fh.x = static_cast<float>(hand_x_ * 2.6);
		fh.y = static_cast<float>(hand_y_ * 4.0);
		fh.tilt = static_cast<float>(hand_x_ * 0.0085);
		fh.firing = fire_cd_ > 0.0;
		return;
	}

	if (yoke_.w == 0 || yoke_.h == 0)
	{
		return;
	}

	const auto bottom = 152.0 + hand_y_;                  // appoggiata sul cruscotto
	const auto left = 160.0 + hand_x_ - (yoke_.w / 2.0);
	const auto tilt = hand_x_ * 0.09;                     // la cloche ruota col mirino
	const auto top = static_cast<int>(bottom) - yoke_.h;

	for (auto y = 0; y < yoke_.h; ++y)
	{
		// scorrimento orizzontale: cresce salendo, cosi' la cloche sembra inclinata
		const auto shear = static_cast<int>(tilt * (yoke_.h - 1 - y) / 8.0);

		for (auto x = 0; x < yoke_.w; ++x)
		{
			const auto c = yoke_.px[static_cast<std::size_t>((y * yoke_.w) + x)];

			if (c != 0)
			{
				put(static_cast<int>(left) + x + shear, top + y, c);
			}
		}
	}
}

void Flight::draw_hud()
{
	// con la cloche HD gli strumenti si stringono ai lati e il radar sale sul montante, cosi' le mani non li coprono
	const auto hd = flight_hands_ready();
	const auto bar_end = hd ? 68 : 92;
	const auto right_x = hd ? 253 : 228;
	const auto right_w = hd ? 49 : 74;

	// schermo sinistro: scudi
	text(18, 163, "SHIELDS", c_cyan_, 2, false);
	const auto hp = std::max(0, std::min(100, static_cast<int>(gamestate.health)));
	const auto bar_color = hp > 50 ? c_green_ : (hp > 25 ? c_yellow_ : c_red_);
	fill_rect(18, 176, bar_end, 186, c_dgrey_);
	fill_rect(18, 176, 18 + (((bar_end - 18) * hp) / 100), 186, bar_color);

	// Le tre spie sul cruscotto dicono quanto sei in pericolo (prima erano solo dipinte):
	// verde = cielo libero, giallo = nemici in arrivo, rosso = colpi diretti contro di te.
	{
		auto threat = 0;

		for (const auto& e : enemies_)
		{
			threat = e.alive && !e.fleeing ? std::max(threat, 1) : threat;
		}

		for (const auto& b : bolts_)
		{
			threat = b.z > 0.0 && b.z < 26.0 ? 2 : threat;
		}

		const auto blink = std::fmod(t_, 0.3) < 0.18;
		const auto off_r = nearest(58, 14, 12);
		const auto off_y = nearest(58, 50, 12);
		const auto off_g = nearest(12, 48, 16);
		const auto lx = hd ? 218 : 98;
		const auto ly = hd ? 5 : 184;

		if (hd)
		{
			fill_rect(98, 184, 116, 188, c_dgrey_); // quelle dipinte sul cruscotto restano dietro le mani
		}

		fill_rect(lx, ly, lx + 4, ly + 4, threat == 2 && blink ? c_red_ : off_r);
		fill_rect(lx + 7, ly, lx + 11, ly + 4, threat == 1 ? c_yellow_ : off_y);
		fill_rect(lx + 14, ly, lx + 18, ly + 4, threat == 0 ? c_green_ : off_g);
	}

	// schermo destro: abbattuti e distanza
	text(right_x, 163, "KILLS: " + std::to_string(kills_), c_cyan_, 2, false);
	text(right_x, 186, "COURSE", c_grey_, 2, false);
	auto progress = 0.0;

	if (fortress_t_ >= 0.0)
	{
		progress = 0.85 + (std::min(1.0, fortress_t_ / 12.0) * 0.15);
	}
	else
	{
		progress = std::min(0.85, (wave_ * 0.25) + (std::min(1.0, wave_time_ / 40.0) * 0.05));
	}

	fill_rect(right_x, 175, right_x + right_w, 181, c_dgrey_);
	fill_rect(right_x, 175, right_x + static_cast<int>(right_w * progress), 181, c_blue_);

	// radar centrale: navetta al centro, nemici davanti (su) e dietro (giu')
	const auto rx = 160;
	const auto ry = hd ? 7 : 176;
	const auto range_z = hd ? 5.0 : 16.0;

	if (hd)
	{
		fill_rect(109, 0, 211, 14, c_dgrey_);
		fill_rect(110, 1, 210, 13, c_black_);
	}

	put(rx, ry, c_white_);
	put(rx - 1, ry, c_white_);
	put(rx + 1, ry, c_white_);

	for (const auto& e : enemies_)
	{
		if (!e.alive)
		{
			continue;
		}

		const auto dx = static_cast<int>(std::max(-48.0, std::min(48.0, (e.x - ship_x_) * 2.0)));
		const auto dz = static_cast<int>(std::max(-range_z, std::min(range_z, e.z * range_z / 64.0)));
		const auto c = e.z < 0.0 ? c_red_ : c_orange_;
		put(rx + dx, ry - dz, c);
		put(rx + dx + 1, ry - dz, c);
		put(rx + dx, ry - dz + 1, c);
	}
}

void Flight::present()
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

bool Flight::run()
{
	if (!load())
	{
		return true; // grafica mancante: si salta direttamente all'arrivo
	}

	init_colors();
	difficulty_ = static_cast<int>(gamestate.difficulty); // il volo segue la difficolta' della partita

	// prova: BSTONE_MOD_FLIGHT_DIFF=0..3 forza la difficolta' (baby, easy, medium, hard)
	if (const auto* forced = SDL_getenv("BSTONE_MOD_FLIGHT_DIFF"))
	{
		difficulty_ = std::max(0, std::min(3, std::atoi(forced)));
	}

	flight_debug("difficolta' " + std::string{diff().name} + " (" + std::to_string(difficulty_) + "): navette per ondata " +
		std::to_string(diff().wave1) + "/" + std::to_string(diff().wave2) + "/" + std::to_string(diff().wave3) +
		", colpi per caccia " + std::to_string(diff().hp) + ", incrociatore " + std::to_string(diff().heavy_hp));

	for (auto i = 0; i < 140; ++i)
	{
		auto s = Star{};
		s.x = (frand() - 0.5) * 120.0;
		s.y = (frand() - 0.5) * 80.0;
		s.z = 1.0 + (frand() * 59.0);
		stars_.emplace_back(s);
	}

	const auto old_hud = vid_is_hud;
	vid_is_hud = false;

	StopMusic();
	loop_effect("fl_engine", key_engine, 0.45F, false);
	loop_effect("fl_music", key_music, 0.55F, true);
	show_message(th_.intro1, th_.intro2, 4.5);

	in_clear_mouse_deltas();
	IN_ClearKeysDown();

	// palette normale del gioco (niente lampi rossi o schermo sfumato)
	VL_SetPalette(0, 256, vgapal);
	screenfaded = false;

	const auto autopilot = SDL_getenv("BSTONE_MOD_FLIGHT_AUTO") != nullptr;
	auto last = SDL_GetTicks();
	auto arrived = false;
	auto fade = 0.0;

	while (true)
	{
		const auto now = SDL_GetTicks();
		const auto dt = std::min(0.05, (now - last) / 1000.0);
		last = now;

		in_handle_events();
		auto mdx = 0;
		auto mdy = 0;
		in_get_mouse_deltas(mdx, mdy);
		in_clear_mouse_deltas();

		const auto firing =
			in_is_binding_pressed(e_bi_attack) ||
			Keyboard[ScanCode::sc_mouse_left] ||
			Keyboard[ScanCode::sc_control] ||
			Keyboard[ScanCode::sc_space];

		auto auto_fire = false;

		if (autopilot)
		{
			// prova automatica: il mirino insegue il nemico piu' vicino
			for (const auto& e : enemies_)
			{
				double sx = 0.0;
				double sy = 0.0;

				if (e.alive && !e.fleeing && e.z > 3.0 && project(e.x, e.y, e.z, sx, sy))
				{
					mdx = static_cast<int>((sx - aim_x_) * 0.9 / 0.55);
					mdy = static_cast<int>((sy - aim_y_) * 0.9 / 0.55);
					auto_fire = true;
					break;
				}
			}
		}

		update(dt, mdx, mdy, firing || auto_fire);
		render();

		// dissolvenza finale
		if (fortress_t_ > 12.0 && !destroyed_)
		{
			if (fade == 0.0)
			{
				play_effect_gain("fl_dock", 0.9F, 0.0F);
			}

			fade += dt;
		}

		if (fade > 0.0 || (destroyed_ && destroyed_t_ > 2.5))
		{
			const auto k = destroyed_ ? std::min(1.0, (destroyed_t_ - 2.5) / 1.5) : std::min(1.0, fade / 2.5);
			const auto threshold = static_cast<int>(k * 16.0);

			for (auto y = 0; y < sh; ++y)
			{
				for (auto x = 0; x < sw; ++x)
				{
					// dissolvenza "a scacchiera" (la palette resta quella del gioco)
					if (((x * 7) + (y * 13)) % 16 < threshold)
					{
						fb_[static_cast<std::size_t>((y * sw) + x)] = c_black_;
					}
				}
			}

			if (!destroyed_ && fade > 1.0)
			{
				text(160, 70, th_.done, c_yellow_, 1, true);
			}
		}

		present();

		if (!destroyed_ && fade > 3.2)
		{
			arrived = true;
			break;
		}

		if (destroyed_ && destroyed_t_ > 4.2)
		{
			break;
		}

		const auto spent = SDL_GetTicks() - now;

		if (spent < 16)
		{
			sys_sleep_for(static_cast<int>(16 - spent));
		}
	}

	flight_hands().active = false;
	stop_effect_key(key_engine);
	stop_effect_key(key_music);
	IN_ClearKeysDown();
	in_clear_mouse_deltas();
	vid_is_hud = old_hud;
	return arrived;
}

} // namespace

bool run_flight_minigame(int theme)
{
	if (SDL_getenv("BSTONE_MOD_LEVEL_SOAK") != nullptr || SDL_getenv("BSTONE_MOD_WORLD_TEST") != nullptr)
	{
		return true; // test automatico dei passaggi: niente volo
	}

	auto flight = Flight{theme};
	return flight.run();
}

} // namespace bstone_mod
