/*
Mod per BStone: creature, veicoli e meccaniche dei livelli della mod.

- Attori nuovi (obclass = blakeobj, mai usata dal gioco; il tipo sta in ob->ammo): cani da guardia,
  droni armati, topi, muletto in movimento, Ufficiale di Rotta, Goldfire e Goldfire mutato.
  Si mettono in mappa con i codici 800-819 (vedi notes/MAPPE.md). Un solo stato del motore
  (s_mod_actor, registrato in states_list) cosi' i salvataggi funzionano.
- Passaggi tra livelli (scale, portelli): maps/map_<n>_exits.txt.
- Passeggiata sullo scafo: ossigeno, micrometeoriti, ripetitori.
- Cargo: oblo' con le stelle che scorrono, console del ponte.
- Tetto della villa: kit medici che ricompaiono, barra della vita del boss.
- Suoni d'ambiente per livello.
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <vector>

#include "SDL.h"

#include "3d_def.h"
#include "id_heads.h"
#include "id_ca.h"
#include "id_in.h"
#include "id_us.h"
#include "id_vl.h"
#include "gfxv.h"
#include "audio.h"

extern objtype* new_actor;
extern bool nevermark;

void SpawnNewObj(std::uint16_t tilex, std::uint16_t tiley, statetype* state);
void SelectChaseDir(objtype* ob);
void MoveObj(objtype* ob, const double move);
bool CheckLine(objtype* from_obj, objtype* to_obj);
void TakeDamage(std::int16_t points, objtype* attacker);
void OpenDoor(std::int16_t door);
void AddTotalEnemy(std::uint16_t enemies);
void PlaceItemType(std::int16_t itemtype, std::int16_t tilex, std::int16_t tiley);
void bstone_mod_spawn_fx(double x, double y, int first_sprite, int frames, int wait);
const std::uint8_t* bstone_mod_page(int page);

void T_ModActor(objtype* ob);
statetype s_mod_actor = {0, -1, 0, T_ModActor, nullptr, &s_mod_actor};

namespace bstone_mod {

void bstone_mod_autosave_for_test();

namespace {

enum Kind
{
	mk_dog = 1,
	mk_drone,
	mk_rat,
	mk_officer,
	mk_goldfire,
	mk_beast,
	mk_forklift,
};

// fasi (ob->temp2)
enum Phase
{
	ph_idle,
	ph_chase,
	ph_attack,
	ph_pain,
	ph_dying,
	ph_dead,
	ph_talk,
	ph_drink,
	ph_morph,
};

constexpr int key_engine = 9102;
constexpr int code_first = 800;     // codici mappa degli attori
constexpr int street_code_first = 830;
constexpr int spr_street_first = 1040;
constexpr int heal_code = 819;      // kit medico che ricompare

constexpr int spr_dog_run = 1000;
constexpr int spr_dog_bite = 1004;
constexpr int spr_dog_die = 1006;
constexpr int spr_dog_dead = 1008;
constexpr int spr_dog_idle = 1009;
constexpr int spr_drone = 1010;
constexpr int spr_drone_shoot = 1012;
constexpr int spr_drone_die = 1013;
constexpr int spr_rat = 1015;       // destra 1015-1016, sinistra 1017-1018
constexpr int spr_fork = 1019;      // fronte, retro, sinistra, destra
constexpr int spr_beast = 1023;
constexpr int spr_beast_throw = 1027;
constexpr int spr_beast_pain = 1029;
constexpr int spr_beast_die = 1030;
constexpr int spr_beast_dead = 1032;
constexpr int spr_console = 975;
constexpr int spr_dossier = 1037;
constexpr int spr_rotary = 1035;
constexpr int spr_rotary_belt = 1036;
constexpr int spr_o2 = 977;
constexpr int spr_repeater_on = 978;
constexpr int spr_repeater_off = 979;

constexpr int spr_clamp_on = 1060;      // comandi dell'hangar: acceso = da fare, +1 = fatto
constexpr int spr_pump_on = 1062;
constexpr int spr_gate_on = 1064;

constexpr int lv_hangar = 13;
constexpr int lv_bay = 26;
constexpr int lv_metro = 41;
constexpr int lv_freight = 56;
constexpr int lv_cargo = 71;
constexpr int lv_hull = 86;
constexpr int lv_villa_grounds = 87;
constexpr int lv_villa_floor = 88;
constexpr int lv_villa_roof = 89;

struct ExitZone
{
	int x0, y0, x1, y1;
	int target;          // piano della stessa missione
	int need_key;        // -1 = nessuna condizione, altrimenti indice della tessera
};

std::vector<ExitZone> exits;
std::vector<int> shelters;               // aree al riparo (scafo)
std::vector<std::pair<int, int>> heals;  // kit che ricompaiono
std::vector<double> heal_timers;
std::vector<int> star_pages;             // pagine dei muri con gli oblo'

int level = -1;
double level_time = 0.0;
double oxygen = 100.0;
double suffocate = 0.0;
double meteor_timer = 0.0;
double meteor_fall = 0.0;
double meteor_hit = 0.0;
bool meteor_warned = false;
double ambient_timer = 0.0;
double star_timer = 0.0;
double star_offset = 0.0;
bool use_held = false;
int boss_max = 0;
objtype* boss = nullptr;
std::string boss_name;
double victory_timer = -1.0;
double officer_call = 0.0;
bool console_ready = false;
bool intro_shown = false;
double exit_msg_cd = 0.0;
std::string prompt;
double gate_lift = 0.0;
double clamp_lift[2] = {0.0, 0.0};
double launch_timer = -1.0;             // secondi al decollo
bool launch_second_squad = false;
bool take_off = false;
bool ship_left = false;                 // baia: Blake e' uscito dalla nave

double rnd()
{
	return static_cast<double>(US_RndT()) / 255.0;
}

double dist_to_player(const objtype* ob)
{
	return std::hypot(player->x - ob->x, player->y - ob->y);
}

// suono posizionato: volume con la distanza, lato in base a dove guarda il giocatore
void sound_at(const char* name, double x, double y, double gain, double range = 14.0)
{
	const auto dx = x - player->x;
	const auto dy = y - player->y;
	const auto d = std::hypot(dx, dy);
	const auto k = std::max(0.0, 1.0 - (d / range));

	if (k <= 0.01)
	{
		return;
	}

	const auto a = player->angle * 3.14159265358979 / 180.0;
	const auto side = d < 0.3 ? 0.0 : ((dx * std::sin(a)) + (dy * std::cos(a))) / d;
	play_effect_gain(name, static_cast<float>(gain * k * k), static_cast<float>(std::max(-1.0, std::min(1.0, side * 0.8))));
}

void message(const char* text, int seconds_k = 3)
{
	DisplayInfoMsg(text, MP_INTERROGATE, static_cast<std::int16_t>(DISPLAY_MSG_STD_TIME * seconds_k), MT_GENERAL);
}

int hp_scaled(int base)
{
	static const double k[] = {0.55, 0.8, 1.0, 1.35};
	return static_cast<int>(base * k[std::max(0, std::min(3, static_cast<int>(gamestate.difficulty)))]);
}

int dmg_scaled(int base)
{
	static const double k[] = {0.7, 0.85, 1.0, 1.25};
	return std::max(1, static_cast<int>(base * k[std::max(0, std::min(3, static_cast<int>(gamestate.difficulty)))]));
}

void set_phase(objtype* ob, int phase)
{
	ob->temp2 = static_cast<std::int16_t>(phase);
	ob->temp3 = 0;
}

// animazione: fotogramma n-esimo a "wait" tic l'uno
int frame_of(const objtype* ob, int wait, int count)
{
	return (static_cast<int>(ob->temp3) / wait) % count;
}

// inseguimento a caselle, stesso schema di T_Chase
bool chase(objtype* ob, double speed)
{
	auto move = speed * tics;

	if (ob->dir == nodir)
	{
		SelectChaseDir(ob);

		if (ob->dir == nodir)
		{
			return false;
		}
	}

	while (move > 0.0)
	{
		if (ob->distance < 0.0)
		{
			const auto door = static_cast<int>(-ob->distance - 1.0);
			OpenDoor(static_cast<std::int16_t>(door));

			if (doorobjlist[door].action != dr_open)
			{
				return false;
			}

			ob->distance = 1.0;
		}

		if (move < ob->distance)
		{
			MoveObj(ob, move);
			break;
		}

		ob->x = ob->tilex + 0.5;
		ob->y = ob->tiley + 0.5;
		move -= ob->distance;
		SelectChaseDir(ob);

		if (ob->dir == nodir)
		{
			return false;
		}
	}

	return true;
}

bool noise_heard(const objtype* ob)
{
	return player_is_alarming() && dist_to_player(ob) < 11.0;
}

// ----------------------------------------------------------------- cani

void think_dog(objtype* ob)
{
	const auto d = dist_to_player(ob);
	const auto sees = d < 14.0 && CheckLine(ob, player) != 0;

	switch (ob->temp2)
	{
		case ph_idle:
			ob->temp1 = spr_dog_idle;

			// il cane ti fiuta da vicino anche al buio; da lontano deve vederti
			if ((sees && d < (player_hidden() ? 3.5 : 8.5)) || d < 1.8 || (sees && noise_heard(ob)))
			{
				ob->flags |= FL_ATTACKMODE;
				ob->active = ac_yes;
				sound_at("dog_bark", ob->x, ob->y, 0.9, 20.0);
				alert_guards(ob->x, ob->y, 7.0);
				set_phase(ob, ph_chase);
			}
			break;

		case ph_chase:
			ob->temp1 = static_cast<std::int16_t>(spr_dog_run + frame_of(ob, 5, 4));

			if (sees && d < 1.25)
			{
				set_phase(ob, ph_attack);
				sound_at("dog_growl", ob->x, ob->y, 0.8);
				break;
			}

			chase(ob, 0.052);

			if (rnd() < 0.004 * tics)
			{
				sound_at("dog_bark", ob->x, ob->y, 0.7, 18.0);
			}
			break;

		case ph_attack:
			ob->temp1 = static_cast<std::int16_t>(spr_dog_bite + (ob->temp3 > 10 && ob->temp3 < 32 ? 1 : 0));

			if (ob->temp3 >= 18 && (ob->flags2 & 1) == 0)
			{
				ob->flags2 |= 1;

				if (d < 1.5 && sees)
				{
					sound_at("dog_bite", ob->x, ob->y, 0.8);
					TakeDamage(static_cast<std::int16_t>(dmg_scaled(7 + static_cast<int>(rnd() * 7))), ob);
				}
			}

			if (ob->temp3 > 48)
			{
				ob->flags2 &= ~1;
				set_phase(ob, ph_chase);
			}
			break;

		case ph_pain:
			ob->temp1 = spr_dog_die;

			if (ob->temp3 > 10)
			{
				set_phase(ob, ph_chase);
			}
			break;

		case ph_dying:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 9 ? spr_dog_die : spr_dog_die + 1);

			if (ob->temp3 > 18)
			{
				set_phase(ob, ph_dead);
			}
			break;

		default:
			ob->temp1 = spr_dog_dead;
			break;
	}
}

// ----------------------------------------------------------------- droni

void think_drone(objtype* ob)
{
	const auto d = dist_to_player(ob);
	const auto sees = d < 18.0 && CheckLine(ob, player) != 0;

	switch (ob->temp2)
	{
		case ph_idle:
			ob->temp1 = static_cast<std::int16_t>(spr_drone + frame_of(ob, 24, 2));

			if ((sees && d < (player_hidden() ? 5.0 : 12.0)) || (sees && noise_heard(ob)))
			{
				ob->flags |= FL_ATTACKMODE;
				ob->active = ac_yes;
				sound_at("drone_alert", ob->x, ob->y, 0.8, 18.0);
				set_phase(ob, ph_chase);
				ob->angle = 40;
			}
			break;

		case ph_chase:
			ob->temp1 = static_cast<std::int16_t>(spr_drone + frame_of(ob, 14, 2));
			ob->angle = static_cast<std::int16_t>(ob->angle - tics);

			// resta a mezza distanza: si avvicina se sei lontano o nascosto
			if (!sees || d > 4.0)
			{
				chase(ob, 0.026);
			}

			if (sees && ob->angle <= 0)
			{
				set_phase(ob, ph_attack);
			}
			break;

		case ph_attack:
			ob->temp1 = static_cast<std::int16_t>((ob->temp3 / 6) % 2 == 0 ? spr_drone_shoot : spr_drone);

			// due colpi ravvicinati
			for (auto k = 0; k < 2; ++k)
			{
				if (ob->temp3 >= 8 + (k * 12) && (ob->flags2 & (1 << k)) == 0)
				{
					ob->flags2 |= static_cast<std::uint16_t>(1 << k);
					sound_at("drone_shot", ob->x, ob->y, 0.7, 18.0);
					on_enemy_shot(ob->x, ob->y);
					enemy_hitscan(ob, dmg_scaled(6 + static_cast<int>(rnd() * 5)), rnd() < (d < 5.0 ? 0.75 : 0.5));
				}
			}

			if (ob->temp3 > 34)
			{
				ob->flags2 &= ~3;
				set_phase(ob, ph_chase);
				ob->angle = static_cast<std::int16_t>(60 + (rnd() * 50.0));
			}
			break;

		case ph_pain:
			ob->temp1 = spr_drone + 1;

			if (ob->temp3 > 8)
			{
				set_phase(ob, ph_chase);
			}
			break;

		case ph_dying:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 8 ? spr_drone_die : spr_drone_die + 1);

			if (ob->temp3 > 16)
			{
				ob->state = nullptr; // esploso: sparisce
			}
			break;

		default:
			break;
	}
}

// ----------------------------------------------------------------- topi

bool open_floor(double x, double y)
{
	const auto tx = static_cast<int>(x);
	const auto ty = static_cast<int>(y);
	return tx > 0 && ty > 0 && tx < MAPSIZE - 1 && ty < MAPSIZE - 1 && tilemap[tx][ty] == 0 &&
		reinterpret_cast<std::uintptr_t>(actorat[tx][ty]) != 1;
}

void think_rat(objtype* ob)
{
	const auto d = dist_to_player(ob);
	const auto running = ob->temp2 == ph_chase;

	if (!running)
	{
		// fermo ad annusare; scappa se ti avvicini
		if (d < 2.6 || ob->temp3 > ob->hitpoints)
		{
			auto a = rnd() * 6.2832;

			if (d < 3.5)
			{
				a = std::atan2(ob->y - player->y, ob->x - player->x) + ((rnd() - 0.5) * 1.6);
				sound_at("rat_squeak", ob->x, ob->y, 0.55, 7.0);
			}

			ob->angle = static_cast<std::int16_t>(a * 57.29578);
			ob->hitpoints = static_cast<std::int16_t>(25 + (rnd() * 60.0));
			set_phase(ob, ph_chase);
		}
	}
	else
	{
		const auto a = ob->angle / 57.29578;
		const auto step = (d < 3.5 ? 0.055 : 0.038) * tics;
		const auto nx = ob->x + (std::cos(a) * step);
		const auto ny = ob->y + (std::sin(a) * step);

		// tiene il muso lontano dai muri
		if (open_floor(nx + (std::cos(a) * 0.25), ny + (std::sin(a) * 0.25)))
		{
			ob->x = nx;
			ob->y = ny;
			ob->tilex = static_cast<std::uint8_t>(nx);
			ob->tiley = static_cast<std::uint8_t>(ny);
		}
		else
		{
			ob->angle = static_cast<std::int16_t>(ob->angle + 70 + (rnd() * 120.0));
		}

		if (ob->temp3 > ob->hitpoints)
		{
			ob->hitpoints = static_cast<std::int16_t>(40 + (rnd() * 220.0));
			set_phase(ob, ph_idle);
		}
	}

	// profilo: destra o sinistra rispetto a chi guarda
	const auto pa = player->angle * 3.14159265358979 / 180.0;
	const auto a = ob->angle / 57.29578;
	const auto right = (std::cos(a) * std::sin(pa)) + (std::sin(a) * std::cos(pa));
	const auto f = ob->temp2 == ph_chase ? frame_of(ob, 4, 2) : 0;
	ob->temp1 = static_cast<std::int16_t>(spr_rat + (right >= 0.0 ? 0 : 2) + f);
}

// ----------------------------------------------------------------- muletto

void think_forklift(objtype* ob)
{
	static const int dxs[4] = {1, 0, -1, 0};
	static const int dys[4] = {0, -1, 0, 1};
	const auto q = ob->angle & 3;
	const auto fx = dxs[q];
	const auto fy = dys[q];

	if (ob->temp2 == ph_chase)
	{
		// procede verso la casella (tilex, tiley); si ferma se hai Blake davanti
		const auto ax = player->x - ob->x;
		const auto ay = player->y - ob->y;
		const auto along = (ax * fx) + (ay * fy);
		const auto side = std::abs((ax * fy) - (ay * fx));
		const auto blocked = along > 0.0 && along < 1.7 && side < 0.8;

		if (!blocked)
		{
			auto move = 0.020 * tics;

			if (move >= ob->distance)
			{
				ob->x = ob->tilex + 0.5;
				ob->y = ob->tiley + 0.5;
				ob->distance = 0.0;
				const auto nx = ob->tilex + fx;
				const auto ny = ob->tiley + fy;

				if (tilemap[nx][ny] == 0 && actorat[nx][ny] == nullptr && GetAreaNumber(static_cast<std::int8_t>(nx), static_cast<std::int8_t>(ny)) == ob->areanumber)
				{
					ob->tilex = static_cast<std::uint8_t>(nx);
					ob->tiley = static_cast<std::uint8_t>(ny);
					ob->distance = 1.0;
				}
				else
				{
					set_phase(ob, ph_idle);
				}
			}
			else
			{
				ob->x += fx * move;
				ob->y += fy * move;
				ob->distance -= move;
			}

			if (static_cast<int>(ob->temp3) % 200 < tics)
			{
				sound_at("forklift_engine", ob->x, ob->y, 0.55, 12.0);
			}
		}
		else if (static_cast<int>(ob->temp3) % 90 < tics)
		{
			sound_at("forklift_horn", ob->x, ob->y, 0.6, 14.0);
		}
	}
	else if (ob->temp3 > 110)
	{
		// fine corsa: scarica, si gira e riparte con il cicalino di retromarcia
		ob->angle = static_cast<std::int16_t>((ob->angle + 2) & 3);
		set_phase(ob, ph_chase);
		sound_at("forklift_beep", ob->x, ob->y, 0.5, 14.0);
	}

	const auto d = std::max(0.01, dist_to_player(ob));
	const auto nx = (player->x - ob->x) / d;
	const auto ny = (player->y - ob->y) / d;
	const auto q2 = ob->angle & 3;
	const auto dot = (nx * dxs[q2]) + (ny * dys[q2]);
	const auto cross = (dxs[q2] * ny) - (dys[q2] * nx);
	ob->temp1 = static_cast<std::int16_t>(spr_fork + (dot > 0.75 ? 0 : (dot < -0.75 ? 1 : (cross > 0.0 ? 3 : 2))));
}

// ----------------------------------------------------------------- Ufficiale di Rotta

void think_officer(objtype* ob)
{
	const auto d = dist_to_player(ob);
	const auto sees = d < 20.0 && CheckLine(ob, player) != 0;

	switch (ob->temp2)
	{
		case ph_idle:
			ob->temp1 = SPR_PRO_S_1;

			if (sees && d < 11.0)
			{
				ob->flags |= FL_ATTACKMODE;
				ob->active = ac_yes;
				boss = ob;
				boss_name = "ROUTE OFFICER";
				boss_max = std::max(1, hp_scaled(520));
				message("ROUTE OFFICER:\r A STOWAWAY ON MY BRIDGE?\r YOU WILL LEAVE THROUGH THE AIRLOCK.", 3);
				play_effect_gain("officer_call", 0.8F, 0.0F);
				set_phase(ob, ph_chase);
				ob->angle = 60;
			}
			break;

		case ph_chase:
			ob->temp1 = static_cast<std::int16_t>(SPR_PRO_W1_1 + (8 * frame_of(ob, 9, 4)));
			ob->angle = static_cast<std::int16_t>(ob->angle - tics);

			if (!sees || d > 3.0)
			{
				chase(ob, 0.030);
			}

			if (sees && ob->angle <= 0)
			{
				set_phase(ob, ph_attack);
			}
			break;

		case ph_attack:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 14 ? SPR_PRO_SHOOT1 : ((ob->temp3 / 5) % 2 == 0 ? SPR_PRO_SHOOT3 : SPR_PRO_SHOOT2));

			for (auto k = 0; k < 5; ++k)
			{
				if (ob->temp3 >= 16 + (k * 9) && (ob->flags2 & (1 << k)) == 0)
				{
					ob->flags2 |= static_cast<std::uint16_t>(1 << k);
					sound_at("officer_shot", ob->x, ob->y, 0.85, 20.0);
					on_enemy_shot(ob->x, ob->y);
					enemy_hitscan(ob, dmg_scaled(7 + static_cast<int>(rnd() * 5)), rnd() < 0.55);
				}
			}

			if (ob->temp3 > 66)
			{
				ob->flags2 &= ~31;
				set_phase(ob, ph_chase);
				ob->angle = static_cast<std::int16_t>(50 + (rnd() * 60.0));
			}
			break;

		case ph_pain:
			ob->temp1 = SPR_PRO_PAIN_1;

			if (ob->temp3 > 9)
			{
				set_phase(ob, ph_chase);
			}
			break;

		case ph_dying:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 14 ? SPR_PRO_DIE_1 : (ob->temp3 < 28 ? SPR_PRO_DIE_2 : SPR_PRO_DIE_3));

			if (ob->temp3 > 42)
			{
				set_phase(ob, ph_dead);
			}
			break;

		default:
			ob->temp1 = SPR_PRO_DEAD;
			break;
	}
}

// ----------------------------------------------------------------- Goldfire

void spawn_reinforcements(int count);

void think_goldfire(objtype* ob)
{
	const auto d = dist_to_player(ob);

	switch (ob->temp2)
	{
		case ph_idle:
			ob->temp1 = SPR_GOLD_S_1;

			if (d < 9.0 && CheckLine(ob, player))
			{
				ob->active = ac_yes;
				set_phase(ob, ph_talk);
				message("DR. GOLDFIRE:\r MR. STONE. YOU HAVE RUINED\r MY PARTY, AND MY CARPET.", 3);
				play_effect_gain("goldfire_laugh", 0.9F, 0.0F);
			}
			break;

		case ph_talk:
			ob->temp1 = SPR_GOLD_S_1;

			if (ob->temp3 > 330)
			{
				set_phase(ob, ph_drink);
				message("DR. GOLDFIRE:\r THIRTY YEARS OF WORK IN ONE GLASS.\r TO YOUR HEALTH.", 3);
			}
			break;

		case ph_drink:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 60 ? SPR_GOLD_WRIST_1 : SPR_GOLD_WRIST_2);

			if (ob->temp3 > 70 && (ob->flags2 & 1) == 0)
			{
				ob->flags2 |= 1;
				play_effect_gain("serum_drink", 0.9F, 0.0F);
			}

			if (ob->temp3 > 230)
			{
				ob->flags2 = 0;
				set_phase(ob, ph_morph);
				play_effect_gain("beast_roar", 1.0F, 0.0F);
			}
			break;

		case ph_morph:
		{
			// lampi: l'uomo e la bestia si alternano sempre piu' in fretta
			const auto t = static_cast<int>(ob->temp3);
			const auto beat = std::max(4, 22 - (t / 10));
			ob->temp1 = static_cast<std::int16_t>((t / beat) % 2 == 0 ? SPR_GOLD_PAIN_1 : spr_beast_throw);
			add_light(ob->x, ob->y, 7.0, 1.6, 0.35F, 1.0F, 0.15F, 0.08);

			if (t % 25 < tics)
			{
				bstone_mod_spawn_fx(ob->x + ((rnd() - 0.5) * 0.8), ob->y + ((rnd() - 0.5) * 0.8), 939, 4, 5);
			}

			if (t > 190)
			{
				ob->ammo = mk_beast;
				ob->flags |= FL_SHOOTABLE | FL_SOLID | FL_ATTACKMODE;
				ob->hitpoints = static_cast<std::int16_t>(hp_scaled(1700));
				ob->flags2 = 0;
				ob->angle = 60;
				ob->dir = nodir;
				ob->distance = 0.0;
				boss = ob;
				boss_max = ob->hitpoints;
				boss_name = "DR. GOLDFIRE";
				set_phase(ob, ph_chase);
				message("USE THE COVER!\r MEDICAL KITS ARE DROPPED\r AT THE EDGES OF THE ROOF.", 3);
			}
			break;
		}

		default:
			break;
	}
}

void think_beast(objtype* ob)
{
	const auto d = dist_to_player(ob);
	const auto sees = CheckLine(ob, player) != 0;
	const auto life = static_cast<double>(ob->hitpoints) / std::max(1, boss_max);
	const auto rage = life < 0.35 ? 1.45 : (life < 0.7 ? 1.2 : 1.0);

	switch (ob->temp2)
	{
		case ph_chase:
			ob->temp1 = static_cast<std::int16_t>(spr_beast + frame_of(ob, rage > 1.3 ? 6 : 9, 4));
			ob->angle = static_cast<std::int16_t>(ob->angle - tics);

			if (static_cast<int>(ob->temp3) % 27 < tics)
			{
				sound_at("beast_step", ob->x, ob->y, 0.8, 22.0);
			}

			if (sees && d < 1.6)
			{
				ob->flags2 = 0;
				ob->linc = 1; // artigli
				set_phase(ob, ph_attack);
				break;
			}

			chase(ob, 0.026 * rage);

			if (sees && ob->angle <= 0)
			{
				ob->flags2 = 0;
				ob->linc = 0; // acido
				set_phase(ob, ph_attack);
				play_effect_gain("beast_roar", 0.55F, 0.0F);
			}
			break;

		case ph_attack:
			if (ob->linc != 0)
			{
				ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 16 ? spr_beast_throw : spr_beast_throw + 1);

				if (ob->temp3 >= 16 && (ob->flags2 & 1) == 0)
				{
					ob->flags2 |= 1;
					sound_at("beast_claw", ob->x, ob->y, 0.9);

					if (d < 2.0 && sees)
					{
						TakeDamage(static_cast<std::int16_t>(dmg_scaled(16 + static_cast<int>(rnd() * 10))), ob);
					}
				}

				if (ob->temp3 > 40)
				{
					set_phase(ob, ph_chase);
				}
			}
			else
			{
				// tre o cinque globi di acido a ventaglio: lenti, si schivano o ci si ripara
				ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 26 ? spr_beast_throw : spr_beast_throw + 1);
				const auto volleys = rage > 1.3 ? 2 : 1;

				for (auto k = 0; k < volleys; ++k)
				{
					if (ob->temp3 >= 28 + (k * 22) && (ob->flags2 & (1 << k)) == 0)
					{
						ob->flags2 |= static_cast<std::uint16_t>(1 << k);
						const auto n = rage > 1.1 ? 2 : 1;
						sound_at("acid_throw", ob->x, ob->y, 0.95, 26.0);

						for (auto i = -n; i <= n; ++i)
						{
							spawn_acid(ob, i * 0.16, 9.5, dmg_scaled(13));
						}
					}
				}

				if (ob->temp3 > 38 + (volleys * 22))
				{
					set_phase(ob, ph_chase);
					ob->angle = static_cast<std::int16_t>((95 + (rnd() * 70.0)) / rage);
				}
			}

			// a due terzi e a un terzo della vita chiama rinforzi
			break;

		case ph_pain:
			ob->temp1 = spr_beast_pain;

			if (ob->temp3 > 7)
			{
				set_phase(ob, ph_chase);
			}
			break;

		case ph_dying:
			ob->temp1 = static_cast<std::int16_t>(ob->temp3 < 50 ? spr_beast_pain : (ob->temp3 < 90 ? spr_beast_die : spr_beast_die + 1));

			if (static_cast<int>(ob->temp3) % 12 < tics)
			{
				bstone_mod_spawn_fx(ob->x + ((rnd() - 0.5) * 0.9), ob->y + ((rnd() - 0.5) * 0.9), 939, 4, 5);
				add_light(ob->x, ob->y, 8.0, 1.5, 0.35F, 1.0F, 0.15F, 0.15);
			}

			if (ob->temp3 > 130)
			{
				set_phase(ob, ph_dead);
				on_explosion(ob->x, ob->y);
				play_effect_gain("fl_explode", 0.8F, 0.0F);
				victory_timer = 6.0;
				message("GOLDFIRE IS DEAD.\r MISSION ACCOMPLISHED, BLAKE.\r THE SEA IS VERY QUIET TONIGHT.", 4);
			}
			break;

		default:
			ob->temp1 = spr_beast_dead;
			break;
	}

	// rinforzi: una volta sotto il 66% e una volta sotto il 33%
	if (ob->temp2 != ph_dying && ob->temp2 != ph_dead)
	{
		const auto stage = life < 0.33 ? 2 : (life < 0.66 ? 1 : 0);

		if (stage > ob->s_tilex)
		{
			ob->s_tilex = static_cast<std::uint8_t>(stage);
			spawn_reinforcements(1 + stage);
		}
	}
}

// ----------------------------------------------------------------- comparsa

objtype* spawn_actor(int kind, int x, int y, int arg)
{
	auto* const saved = new_actor;
	const auto is_floating = kind == mk_rat;
	const auto old_nevermark = nevermark;
	nevermark = is_floating;
	SpawnNewObj(static_cast<std::uint16_t>(x), static_cast<std::uint16_t>(y), &s_mod_actor);
	nevermark = old_nevermark;
	auto* ob = new_actor;
	new_actor = saved;
	ob->obclass = blakeobj;
	ob->ammo = static_cast<std::uint8_t>(kind);
	ob->ticcount = 0;
	ob->temp2 = ph_idle;
	ob->temp3 = static_cast<std::uint16_t>(rnd() * 100.0);
	ob->flags = 0;
	ob->flags2 = 0;
	ob->s_tilex = 0;
	ob->speed = 0.0;

	switch (kind)
	{
		case mk_dog:
			ob->flags = FL_SHOOTABLE | FL_SOLID;
			ob->hitpoints = static_cast<std::int16_t>(hp_scaled(34));
			ob->temp1 = spr_dog_idle;
			AddTotalEnemy(1);
			break;

		case mk_drone:
			ob->flags = FL_SHOOTABLE | FL_SOLID;
			ob->hitpoints = static_cast<std::int16_t>(hp_scaled(46));
			ob->temp1 = spr_drone;
			AddTotalEnemy(1);
			break;

		case mk_rat:
			ob->flags = FL_NONMARK | FL_NEVERMARK;
			ob->hitpoints = static_cast<std::int16_t>(40 + (rnd() * 200.0));
			ob->temp1 = spr_rat;
			ob->angle = static_cast<std::int16_t>(rnd() * 360.0);
			break;

		case mk_officer:
			ob->flags = FL_SHOOTABLE | FL_SOLID;
			ob->hitpoints = static_cast<std::int16_t>(hp_scaled(520));
			ob->temp1 = SPR_PRO_S_1;
			AddTotalEnemy(1);
			break;

		case mk_goldfire:
			ob->flags = FL_SOLID;
			ob->hitpoints = 1;
			ob->temp1 = SPR_GOLD_S_1;
			AddTotalEnemy(1);
			break;

		case mk_forklift:
			ob->flags = FL_SOLID;
			ob->hitpoints = 1;
			ob->temp1 = spr_fork;
			ob->angle = static_cast<std::int16_t>(arg);
			ob->temp2 = ph_chase;
			ob->distance = 0.0;
			break;

		default:
			break;
	}

	return ob;
}

void spawn_reinforcements(int count)
{
	// droni dai bordi del tetto, lontano dal giocatore
	message("GOLDFIRE CALLS\r HIS SECURITY DRONES!", 2);
	play_effect_gain("alarm_klaxon", 0.5F, 0.0F);
	auto done = 0;

	for (const auto& h : heals)
	{
		if (done >= count)
		{
			break;
		}

		if (std::hypot(h.first - player->x, h.second - player->y) < 5.0 || actorat[h.first][h.second] != nullptr)
		{
			continue;
		}

		auto* ob = spawn_actor(mk_drone, h.first, h.second, 0);
		ob->flags |= FL_ATTACKMODE;
		ob->active = ac_yes;
		ob->angle = 60;
		set_phase(ob, ph_chase);
		++done;
	}
}

// ----------------------------------------------------------------- livelli

std::string map_file(const char* suffix)
{
	return get_mod_dir() + "maps/map_" + std::to_string(level) + "_" + suffix + ".txt";
}

std::vector<int> read_ints(const char* suffix)
{
	auto out = std::vector<int>{};

	if (auto* f = open_file(map_file(suffix), "rb"))
	{
		int v;

		while (std::fscanf(f, "%d", &v) == 1)
		{
			out.push_back(v);
		}

		std::fclose(f);
	}

	return out;
}

statobj_t* find_static(int shape, double radius, bool must_face)
{
	const auto a = player->angle * 3.14159265358979 / 180.0;

	for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->shapenum != shape)
		{
			continue;
		}

		const auto dx = s->tilex + 0.5 - player->x;
		const auto dy = s->tiley + 0.5 - player->y;
		const auto d = std::hypot(dx, dy);

		if (d > radius)
		{
			continue;
		}

		if (must_face && d > 0.3 && ((dx * std::cos(a)) - (dy * std::sin(a))) / d < 0.6)
		{
			continue;
		}

		return s;
	}

	return nullptr;
}

int count_static(int shape)
{
	auto n = 0;

	for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		n += s->shapenum == shape ? 1 : 0;
	}

	return n;
}

bool is_sheltered()
{
	return std::find(shelters.begin(), shelters.end(), static_cast<int>(player->areanumber)) != shelters.end();
}

void warp_to(int target)
{
	if (target == 1)
	{
		// piano classico: si arriva come da un viaggio
		log_text("passaggio al piano 1");
	}

	for (auto& k : gamestate.numkeys)
	{
		k = 0; // le tessere valgono solo nel livello in cui si trovano
	}

	request_warp(target);
}

void update_rotary()
{
	if (auto* s = find_static(spr_dossier, 0.75, false))
	{
		s->shapenum = -1;
		vid_hw_on_remove_static(*s);
		take_dossier_folder();
	}

	for (const auto shape : {spr_rotary, spr_rotary_belt})
	{
		auto* s = find_static(shape, 0.75, false);

		if (s == nullptr)
		{
			continue;
		}

		const auto got = give_rotary(shape == spr_rotary);

		if (got == 0)
		{
			continue;
		}

		s->shapenum = -1;
		vid_hw_on_remove_static(*s);
		play_effect_gain(got == 2 ? "rotary_spin" : "reload_in", 0.9F, 0.0F);
		message(got == 2 ? "GOLDFIRE ROTARY CANNON\r HOLD FIRE TO SPIN IT UP.\r KEY V TO SELECT IT." : "CANNON BELT\r +120 ROUNDS", got == 2 ? 3 : 1);
	}
}

double exit_wait = 0.0;

void update_exits(double dt)
{
	exit_msg_cd = std::max(0.0, exit_msg_cd - dt);

	for (const auto& e : exits)
	{
		if (player->tilex < e.x0 || player->tilex > e.x1 || player->tiley < e.y0 || player->tiley > e.y1)
		{
			continue;
		}

		if (e.need_key >= 0 && gamestate.numkeys[e.need_key] == 0)
		{
			if (exit_msg_cd <= 0.0)
			{
				exit_msg_cd = 6.0;
				message("THE WAY AHEAD IS LOCKED.\r FIND THE ACCESS CARD.", 2);
			}

			return;
		}

		// cabina dell'ascensore: si parte dopo un attimo, senza premere niente
		if (exit_wait <= 0.0)
		{
			play_effect_gain(level == lv_hull ? "hatch_open" : "elevator_go", 0.9F, 0.0F);

			if (level != lv_hull)
			{
				message(level == lv_villa_grounds ? "SERVICE ELEVATOR\r GOING UP: THE HOUSE" : "TOWER ELEVATOR\r GOING UP: PRIVATE APARTMENTS", 2);
			}
		}

		exit_wait += dt;

		if (exit_wait > 1.3)
		{
			exit_wait = 0.0;
			warp_to(e.target);
		}

		return;
	}

	exit_wait = 0.0;
}

// scafo esterno: ossigeno, micrometeoriti, ripetitori
void update_hull(double dt, bool use_pressed)
{
	static const double minutes[] = {4.0, 3.2, 2.5, 2.0};
	const auto inside = is_sheltered();
	const auto drain = 100.0 / (minutes[std::max(0, std::min(3, static_cast<int>(gamestate.difficulty)))] * 60.0);

	if (inside)
	{
		oxygen = std::min(100.0, oxygen + (dt * 22.0)); // camere stagne: aria
	}
	else
	{
		const auto before = oxygen;
		oxygen = std::max(0.0, oxygen - (dt * drain));

		if (before >= 25.0 && oxygen < 25.0)
		{
			message("OXYGEN LOW!\r FIND A TANK OR AN AIRLOCK", 2);
			play_effect_gain("o2_alarm", 0.8F, 0.0F);
		}

		if (oxygen <= 0.0)
		{
			suffocate += dt;

			if (suffocate > 1.0)
			{
				suffocate = 0.0;
				play_effect_gain("o2_alarm", 0.5F, 0.0F);
				TakeDamage(5, nullptr);
			}
		}
	}

	if (auto* s = find_static(spr_o2, 0.8, false))
	{
		if (oxygen < 97.0)
		{
			s->shapenum = -1;
			vid_hw_on_remove_static(*s);
			oxygen = std::min(100.0, oxygen + 45.0);
			play_effect_gain("o2_refill", 0.8F, 0.0F);
			message("OXYGEN TANK\r +45%", 1);
		}
	}

	if (auto* r = find_static(spr_repeater_on, 1.7, true))
	{
		prompt = "[SPACE] SHUT DOWN THE REPEATER";

		if (use_pressed)
		{
			r->shapenum = spr_repeater_off;
			play_effect_gain("repeater_off", 0.9F, 0.0F);
			const auto left = count_static(spr_repeater_on);

			if (left > 0)
			{
				message(left == 2 ? "REPEATER OFFLINE\r TWO MORE TO GO" : "REPEATER OFFLINE\r ONE MORE TO GO", 2);
			}
			else
			{
				gamestate.numkeys[0] = 1;
				message("ALL REPEATERS OFFLINE.\r THE MAIN HATCH IS UNLOCKED:\r FOLLOW THE RED LIGHTS.", 3);
				play_effect_gain("hatch_open", 0.9F, 0.0F);
			}
		}
	}

	// --- pioggia di micrometeoriti
	if (meteor_fall > 0.0)
	{
		meteor_fall -= dt;
		meteor_hit -= dt;

		// impatti tutt'attorno
		if (rnd() < 0.35 * tics / 3.0)
		{
			const auto x = player->x + ((rnd() - 0.5) * 11.0);
			const auto y = player->y + ((rnd() - 0.5) * 11.0);

			if (open_floor(x, y))
			{
				bstone_mod_spawn_fx(x, y, 943, 4, 3);
				add_light(x, y, 2.4, 1.0, 1.0F, 0.75F, 0.35F, 0.1);

				if (rnd() < 0.4)
				{
					sound_at("meteor_hit", x, y, 0.8, 9.0);
				}
			}
		}

		if (!inside && meteor_hit <= 0.0)
		{
			meteor_hit = 0.55;

			if (rnd() < 0.55)
			{
				play_effect_gain("meteor_hit", 0.9F, 0.0F);
				TakeDamage(static_cast<std::int16_t>(dmg_scaled(6)), nullptr);
			}
		}

		if (meteor_fall <= 0.0)
		{
			meteor_timer = 32.0 + (rnd() * 16.0);
			meteor_warned = false;
		}
	}
	else
	{
		meteor_timer -= dt;

		if (!meteor_warned && meteor_timer < 6.0)
		{
			meteor_warned = true;
			play_effect_gain("o2_alarm", 0.7F, 0.0F);
			message("MICROMETEOROID SHOWER!\r GET UNDER COVER", 2);
		}

		if (meteor_timer <= 0.0)
		{
			meteor_fall = 7.0;
			meteor_hit = 0.8;
		}
	}
}

void update_cargo(double dt, bool use_pressed)
{
	// oblo': stelle che scorrono
	star_timer += dt;

	if (star_timer > 0.07)
	{
		star_offset += star_timer * 9.0;
		star_timer = 0.0;

		for (const auto page : star_pages)
		{
			auto* px = const_cast<std::uint8_t*>(bstone_mod_page(page));

			if (px == nullptr)
			{
				continue;
			}

			// il vetro e' il cerchio di raggio 20 al centro della piastra; memorizzato per colonne
			static const auto bg = nearest_palette(4, 6, 16);
			static const auto s1 = nearest_palette(250, 250, 255);
			static const auto s2 = nearest_palette(130, 140, 170);
			static const auto s3 = nearest_palette(255, 210, 150);

			for (auto x = 11; x <= 52; ++x)
			{
				for (auto y = 9; y <= 50; ++y)
				{
					const auto ddx = x - 31.5;
					const auto ddy = y - 29.5;

					if ((ddx * ddx) + (ddy * ddy) > 19.0 * 19.0)
					{
						continue;
					}

					const auto far = static_cast<int>(x + star_offset) & 1023;
					const auto near = static_cast<int>(x + (star_offset * 2.6)) & 1023;
					const auto h1 = ((far * 73856093) ^ (y * 19349663)) & 0x3FF;
					const auto h2 = ((near * 83492791) ^ (y * 29349679)) & 0x7FF;
					px[(x * 64) + y] = h2 < 5 ? (h2 == 0 ? s3 : s1) : (h1 < 7 ? s2 : bg);
				}
			}

			mark_wall_page(page);
		}
	}

	if (find_static(spr_console, 1.8, true) != nullptr)
	{
		if (console_ready)
		{
			prompt = "[SPACE] TAKE THE HELM AND START THE LANDING";

			if (use_pressed)
			{
				play_effect_gain("console_ok", 0.9F, 0.0F);

				// il viaggio finale: si pilota il cargo fino ad Habitat II
				run_transition(3);
				warp_to(1);
			}
		}
		else
		{
			prompt = "THE HELM IS LOCKED BY THE ROUTE OFFICER";
		}
	}
}

constexpr int ship_area = 6;            // la nave ha un'area sua in tutti e due gli hangar
constexpr double gate_open_height = 2.92;
constexpr double launch_seconds = 40.0;

bool aboard()
{
	return static_cast<int>(player->areanumber) == ship_area;
}

// un comando da azionare: true se in questo momento lo si aziona
bool use_control(int shape, const char* text, bool use_pressed)
{
	auto* s = find_static(shape, 1.7, true);

	if (s == nullptr)
	{
		return false;
	}

	prompt = text;

	if (!use_pressed)
	{
		return false;
	}

	s->shapenum = static_cast<std::int16_t>(shape + 1); // resta scritto nei salvataggi
	play_effect_gain("console_ok", 0.9F, 0.0F);
	return true;
}

int clamps_left()
{
	return count_static(spr_clamp_on);
}

void slide(double& value, double target, double step)
{
	value = value < target ? std::min(target, value + step) : std::max(target, value - step);
}

// morse: quella a ovest e quella a est si sbloccano ognuna dal suo quadro
bool clamp_locked(bool is_east)
{
	for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->shapenum == spr_clamp_on && (s->tilex > 31) == is_east)
		{
			return true;
		}
	}

	return false;
}

void update_hangar(double dt, bool use_pressed)
{
	const auto gate_open = count_static(spr_gate_on) == 0;
	const auto fueled = count_static(spr_pump_on) == 0;

	if (level_time < 0.5)
	{
		// appena entrati o dopo un caricamento: tutto e' gia' al suo posto
		gate_lift = gate_open ? gate_open_height : 0.0;
		clamp_lift[0] = clamp_locked(false) ? 0.0 : -0.95;
		clamp_lift[1] = clamp_locked(true) ? 0.0 : -0.95;
	}

	slide(gate_lift, gate_open ? gate_open_height : 0.0, dt * 0.42);
	slide(clamp_lift[0], clamp_locked(false) ? 0.0 : -0.95, dt * 0.35);
	slide(clamp_lift[1], clamp_locked(true) ? 0.0 : -0.95, dt * 0.35);

	if (use_control(spr_gate_on, "[SPACE] OPEN THE HANGAR GATE", use_pressed))
	{
		play_effect_gain("siren", 0.7F, 0.0F);
		play_effect_gain("container_clang", 0.8F, -0.3F);
		message("HANGAR GATE OPENING.\r THEY KNOW YOU ARE HERE!", 3);
		call_squad_now(7.0, 12);
	}

	if (use_control(spr_clamp_on, "[SPACE] RELEASE THE DOCKING CLAMP", use_pressed))
	{
		play_effect_gain("hatch_open", 0.9F, 0.0F);
		message(clamps_left() > 0 ? "CLAMP RELEASED.\r ONE MORE, ON THE OTHER SIDE" : "BOTH CLAMPS RELEASED", 2);
	}

	if (use_control(spr_pump_on, "[SPACE] START THE FUEL PUMP", use_pressed))
	{
		play_effect_gain("o2_refill", 0.9F, 0.0F);
		message("FUEL LINE OPEN.\r THE KESTREL IS TANKING UP", 2);
	}

	// posto di pilotaggio: tra le due poltrone, guardando avanti
	const auto at_helm = aboard() && player->tiley <= 13;

	if (at_helm && launch_timer < 0.0 && !take_off)
	{
		if (!gate_open)
		{
			prompt = "THE HANGAR GATE IS CLOSED: CONTROL ROOM, EAST SIDE";
		}
		else if (clamps_left() > 0)
		{
			prompt = "DOCKING CLAMPS STILL LOCKED";
		}
		else if (!fueled)
		{
			prompt = "NO FUEL: START THE PUMP AT THE TANK, EAST SIDE OF THE HANGAR";
		}
		else
		{
			prompt = "[SPACE] START THE ENGINES";

			if (use_pressed)
			{
				launch_timer = launch_seconds;
				launch_second_squad = false;
				play_effect_gain("console_ok", 0.9F, 0.0F);
				play_effect_gain("alarm_klaxon", 0.6F, 0.0F);
				loop_effect("fl_engine", key_engine, 0.25F, false);
				message("ENGINES WARMING UP: 40 SECONDS.\r HOLD THE SHIP!", 3);
				call_squad_now(1.0, 24);
			}
		}
	}

	if (launch_timer >= 0.0)
	{
		launch_timer = std::max(0.0, launch_timer - dt);
		const auto power = 1.0 - (launch_timer / launch_seconds);

		// bagliore dei motori, sempre piu' forte
		for (const auto& e : {std::pair<double, double>{30.1, 23.8}, {32.9, 23.8}, {26.5, 23.0}, {36.5, 23.0}})
		{
			add_light(e.first, e.second, 1.6 + (2.4 * power), 0.25 + (0.9 * power * (0.85 + (0.15 * rnd()))), 0.25F, 0.6F, 1.0F, 0.06);
		}

		if (!launch_second_squad && launch_timer < 21.0)
		{
			launch_second_squad = true;
			loop_effect("fl_engine", key_engine, 0.5F, false);
			call_squad_now(0.5, 24);
		}

		if (launch_timer <= 0.0)
		{
			if (aboard())
			{
				launch_timer = -1.0;
				stop_effect_key(key_engine);
				take_off = true;
			}
			else if (exit_msg_cd <= 0.0)
			{
				exit_msg_cd = 5.0;
				message("ENGINES READY!\r GET BACK ABOARD", 2);
			}
		}
	}
}

// baia d'attracco: appena la nave si apre qualcuno viene a controllare chi e' arrivato
void update_bay(double dt)
{
	static_cast<void>(dt);
	gate_lift = gate_open_height; // qui il portellone e' aperto: c'e' il campo di forza

	if (level_time < 1.0)
	{
		ship_left = !aboard(); // partita ripresa da fuori: l'ispezione c'e' gia' stata
	}
	else if (!ship_left && !aboard())
	{
		ship_left = true;
		play_effect_gain("en_radio_2", 0.9F, 0.0F);
		message("UNSCHEDULED ARRIVAL IN DOCK 3.\r INSPECTION TEAM ON THE WAY", 3);
		call_squad_now(9.0, 14);
	}
}

void update_heals(double dt)
{
	for (auto i = std::size_t{0}; i < heals.size(); ++i)
	{
		auto present = false;

		for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
		{
			if (s->shapenum != -1 && s->tilex == heals[i].first && s->tiley == heals[i].second)
			{
				present = true;
				break;
			}
		}

		if (present)
		{
			heal_timers[i] = 0.0;
			continue;
		}

		heal_timers[i] += dt;

		if (heal_timers[i] > 22.0 && std::hypot(heals[i].first + 0.5 - player->x, heals[i].second + 0.5 - player->y) > 1.5)
		{
			heal_timers[i] = 0.0;
			static_cast<void>(SpawnStatic(heals[i].first, heals[i].second, 52 - 23));
			sound_at("o2_refill", heals[i].first + 0.5, heals[i].second + 0.5, 0.5, 20.0);
		}
	}
}

struct Ambient
{
	int level;
	const char* loop;       // suono continuo
	float gain;
	const char* one_shot;   // suono occasionale
	float shot_gain;
	double min_wait;
	double max_wait;
	const char* intro;
};

const Ambient ambients[] = {
	{lv_hangar, "harbor_hum", 0.34F, "container_clang", 0.30F, 18.0, 42.0,
		"STAR HANGAR\r STEAL THE KESTREL. YOU NEED\r THE GATE, THE CLAMPS AND FUEL."},
	{lv_bay, "cargo_hum", 0.40F, "hull_creak", 0.40F, 18.0, 40.0,
		"FLOATING FORTRESS\r YOU ARE INSIDE. LEAVE THE SHIP\r AND REACH THE ELEVATOR."},
	{lv_metro, "metro_wind", 0.40F, "metro_train_distant", 0.45F, 35.0, 75.0,
		"ABANDONED STATION\r THE SERVICE ELEVATOR NEEDS\r THE RED CARD. STAY IN THE DARK."},
	{lv_freight, "harbor_hum", 0.32F, "container_clang", 0.40F, 14.0, 34.0,
		"FREIGHT YARD\r MIND THE FORKLIFT AND\r REACH THE SERVICE ELEVATOR"},
	{lv_cargo, "cargo_hum", 0.42F, "hull_creak", 0.45F, 16.0, 38.0,
		"CARGO SHIP 'AURIGA'\r NOBODY KNOWS YOU ARE ABOARD.\r REACH THE BRIDGE AND LAND HER."},
	{lv_hull, "space_breath", 0.55F, "radio_chatter", 0.35F, 24.0, 50.0,
		"OUTER HULL\r SHUT DOWN 3 REPEATERS TO OPEN\r THE HATCH. WATCH YOUR OXYGEN."},
	{lv_villa_grounds, "sea_waves", 0.42F, "owl", 0.30F, 18.0, 45.0,
		"VILLA GOLDFIRE\r THE FRONT GATE IS A DEATH TRAP.\r FIND THE GRATE TO THE CELLARS."},
	{lv_villa_floor, "gramophone", 0.38F, "villa_clock", 0.35F, 45.0, 90.0,
		"VILLA GOLDFIRE\r THE GUESTS HAVE LEFT.\r THE SECURITY HAS NOT."},
	{lv_villa_roof, "roof_wind", 0.40F, nullptr, 0.0F, 0.0, 0.0,
		"VILLA GOLDFIRE\r PRIVATE APARTMENTS.\r THE ROOF IS THE ONLY WAY OUT."},
};

constexpr int key_ambient = 9101;

const Ambient* ambient()
{
	for (const auto& a : ambients)
	{
		if (a.level == level)
		{
			return &a;
		}
	}

	return nullptr;
}

// Prova automatica (BSTONE_MOD_WORLD_TEST=1): raggiunge da sola gli obiettivi dei livelli della mod
// usando le stesse regole del gioco. La lancia scripts/test/objectives.sh.
bool test_use = false;

void test_place(double x, double y, int angle)
{
	player->x = x;
	player->y = y;
	player->tilex = static_cast<std::uint8_t>(x);
	player->tiley = static_cast<std::uint8_t>(y);
	player->angle = static_cast<std::int16_t>(angle);
	player->areanumber = static_cast<std::uint8_t>(GetAreaNumber(player->tilex, player->tiley));
}

void find_and_kill_repeater_for_test()
{
	for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->shapenum == (level == lv_hangar ? spr_clamp_on : spr_repeater_on))
		{
			++s->shapenum; // lo sprite "spento" e' sempre il successivo
			return;
		}
	}
}

void run_world_test()
{
	static const auto enabled = SDL_getenv("BSTONE_MOD_WORLD_TEST") != nullptr;

	if (!enabled || level_time < 3.0 || playstate != ex_stillplaying)
	{
		return;
	}

	// BSTONE_MOD_WORLD_TEST=2: salvataggio e caricamento sullo scafo (il tasto lo preme save-load.sh)
	static const auto test_mode = std::atoi(SDL_getenv("BSTONE_MOD_WORLD_TEST"));
	static auto save_step = 0;

	if (test_mode == 2)
	{
		gamestate.health = 100;
		const auto on = count_static(level == lv_hangar ? spr_clamp_on : spr_repeater_on);

		if (save_step == 0)
		{
			find_and_kill_repeater_for_test();
			oxygen = 55.0;
			save_step = 1;
		}
		else if (save_step == 1 && level_time > 4.0)
		{
			bstone_mod_autosave_for_test();
			log_text("prova: salvato, ripetitori accesi " + std::to_string(count_static(level == lv_hangar ? spr_clamp_on : spr_repeater_on)) + ", ossigeno " + std::to_string(static_cast<int>(oxygen)));
			save_step = 2;
		}
		else if (save_step == 2 && level_time > 5.0)
		{
			find_and_kill_repeater_for_test();
			oxygen = 90.0;
			log_text("prova: dopo il salvataggio, ripetitori accesi " + std::to_string(count_static(level == lv_hangar ? spr_clamp_on : spr_repeater_on)));
			save_step = 3;
		}
		else if (save_step == 3 && level_time < 4.0)
		{
			log_text("prova: caricato, ripetitori accesi " + std::to_string(on) + ", ossigeno " + std::to_string(static_cast<int>(oxygen)));
			save_step = 4;
		}

		return;
	}

	gamestate.health = 100;
	static auto next = 0.0;
	static auto last_level = -1;

	if (last_level != level)
	{
		last_level = level;
		next = level_time;
	}

	if (level_time < next)
	{
		return;
	}

	next = level_time + 1.0;

	switch (level)
	{
		case lv_hangar:
		{
			gamestate.numkeys[0] = 1;
			static const int shapes[3] = {spr_gate_on, spr_clamp_on, spr_pump_on};

			for (const auto shape : shapes)
			{
				for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
				{
					static const int d[4][3] = {{1, 0, 180}, {-1, 0, 0}, {0, 1, 90}, {0, -1, 270}};

					for (const auto& q : d)
					{
						if (s->shapenum == shape && open_floor(s->tilex + q[0] + 0.5, s->tiley + q[1] + 0.5))
						{
							test_place(s->tilex + q[0] + 0.5, s->tiley + q[1] + 0.5, q[2]);
							test_use = true;
							log_text("prova: comando " + std::to_string(shape) + ", " + world_objective());
							return;
						}
					}
				}
			}

			test_place(31.5, 12.5, 90);

			if (launch_timer < 0.0)
			{
				test_use = true;
				log_text("prova: ai comandi, " + world_objective());
			}
			else if (launch_timer > 3.0 && launch_timer < 18.0)
			{
				launch_timer = 2.0; // la prova non aspetta tutto il conto alla rovescia
				log_text("prova: conto alla rovescia, " + world_objective());
			}
			break;
		}

		case lv_cargo:
			for (auto* ob = player->next; ob != nullptr; ob = ob->next)
			{
				if (mod_actor_kind(ob) == mk_officer && (ob->flags & FL_SHOOTABLE) != 0)
				{
					log_text("prova: colpo all'Ufficiale, vita " + std::to_string(ob->hitpoints));
					damage_mod_actor(ob, 200);
					return;
				}
			}

			test_place(60.3, 32.5, 0);
			test_use = true;
			log_text("prova: timone sbloccato " + std::to_string(console_ready));
			break;

		case lv_hull:
			for (auto* s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
			{
				if (s->shapenum == spr_repeater_on)
				{
					// accanto al ripetitore, guardandolo, da una casella libera
					static const int d[4][3] = {{1, 0, 180}, {-1, 0, 0}, {0, 1, 90}, {0, -1, 270}};

					for (const auto& q : d)
					{
						if (open_floor(s->tilex + q[0] + 0.5, s->tiley + q[1] + 0.5))
						{
							test_place(s->tilex + q[0] + 0.5, s->tiley + q[1] + 0.5, q[2]);
							test_use = true;
							log_text("prova: ripetitore in " + std::to_string(s->tilex) + "," + std::to_string(s->tiley) + ", ossigeno " + std::to_string(oxygen));
							return;
						}
					}
				}
			}

			log_text("prova: ripetitori spenti, tessera rossa " + std::to_string(static_cast<int>(gamestate.numkeys[0])));
			test_place(exits[0].x0 + 0.5, exits[0].y0 + 0.5, 0);
			break;

		case lv_villa_grounds:
		case lv_villa_floor:
			log_text("prova: scala verso il piano " + std::to_string(exits[0].target));
			test_place(exits[0].x0 + 0.5, exits[0].y0 + 0.5, 0);
			break;

		case lv_villa_roof:
			for (auto* ob = player->next; ob != nullptr; ob = ob->next)
			{
				const auto k = mod_actor_kind(ob);

				if (k == mk_goldfire && ob->temp2 == ph_idle)
				{
					test_place(ob->x, ob->y + 6.0, 90);
					return;
				}

				if (k == mk_beast && (ob->flags & FL_SHOOTABLE) != 0)
				{
					log_text("prova: Goldfire mutato, vita " + std::to_string(ob->hitpoints));
					damage_mod_actor(ob, 260);
					return;
				}
			}
			break;

		default:
			break;
	}
}

} // namespace

// ----------------------------------------------------------------- interfaccia con il motore

bool spawn_map_actor(int code, int x, int y)
{
	// arredi aggiunti dal 1040 in poi: codice mappa 830 + (id - 1040), i primi 16 bloccano il passo
	if (code >= street_code_first && code < street_code_first + 26)
	{
		if (auto* st = SpawnStatic(x, y, 0))
		{
			st->shapenum = static_cast<std::int16_t>(spr_street_first + code - street_code_first);
			st->flags = 0;
			st->itemnumber = dressing;

			if (code < street_code_first + 16 || code >= street_code_first + 20) // i comandi dell'hangar bloccano
			{
				actorat[x][y] = reinterpret_cast<objtype*>(static_cast<std::uintptr_t>(1));
			}
		}

		return true;
	}

	if (code < code_first || code > heal_code)
	{
		return false;
	}

	const auto d = static_cast<int>(gamestate.difficulty);

	if (code == heal_code)
	{
		if (std::find(heals.begin(), heals.end(), std::make_pair(x, y)) == heals.end())
		{
			heals.emplace_back(x, y);
			heal_timers.push_back(0.0);
		}

		static_cast<void>(SpawnStatic(x, y, 52 - 23));
		return true;
	}

	switch (code)
	{
		case 800: case 801: case 802:
			if (d >= code - 800 + (code > 800 ? 1 : 0)) { spawn_actor(mk_dog, x, y, 0); }
			break;

		case 803: case 804: case 805:
			if (d >= code - 803 + (code > 803 ? 1 : 0)) { spawn_actor(mk_drone, x, y, 0); }
			break;

		case 806: spawn_actor(mk_rat, x, y, 0); break;
		case 807: spawn_actor(mk_officer, x, y, 0); break;
		case 808: spawn_actor(mk_goldfire, x, y, 0); break;
		case 814: case 815: case 816:
			// cannone rotante e nastro: statici con uno sprite della mod
			if (auto* s = SpawnStatic(x, y, 0))
			{
				s->shapenum = static_cast<std::int16_t>(code == 814 ? spr_rotary : (code == 815 ? spr_rotary_belt : spr_dossier));
				s->flags = 0;
				s->itemnumber = dressing;
			}
			break;
		case 810: case 811: case 812: case 813: spawn_actor(mk_forklift, x, y, code - 810); break;
		default: break;
	}

	return true;
}

int mod_actor_kind(const objtype* ob)
{
	return ob != nullptr && ob->obclass == blakeobj ? static_cast<int>(ob->ammo) : 0;
}

bool mod_actor_is_human(const objtype* ob)
{
	const auto k = mod_actor_kind(ob);
	return k == mk_officer || k == mk_dog;
}

bool mod_actor_is_machine(const objtype* ob)
{
	return mod_actor_kind(ob) == mk_drone;
}

// Colpo ricevuto: true = gestito qui (DamageActor non deve fare altro)
bool damage_mod_actor(objtype* ob, int damage)
{
	if (ob->obclass != blakeobj)
	{
		return false;
	}

	if ((ob->flags & FL_ATTACKMODE) == 0)
	{
		damage *= 2; // colto di sorpresa
	}

	ob->hitpoints = static_cast<std::int16_t>(std::max(-1000, ob->hitpoints - damage));

	if (ob->hitpoints > 0)
	{
		ob->flags |= FL_ATTACKMODE;
		ob->active = ac_yes;
		const auto kind = static_cast<int>(ob->ammo);

		if (kind == mk_officer && boss != ob)
		{
			boss = ob;
			boss_name = "ROUTE OFFICER";
			boss_max = hp_scaled(520);
		}

		if (ob->temp2 == ph_idle || (ob->temp2 == ph_chase && (kind == mk_dog || kind == mk_drone || rnd() < 0.18)))
		{
			set_phase(ob, ph_pain);
			ob->angle = std::max<std::int16_t>(ob->angle, 10);

			if (kind == mk_dog)
			{
				sound_at("dog_yelp", ob->x, ob->y, 0.7);
			}
		}

		return true;
	}

	// --- abbattuto
	on_actor_killed(ob);
	ob->flags &= ~(FL_SHOOTABLE | FL_SOLID);
	ob->flags |= FL_NONMARK | FL_NEVERMARK | FL_DEADGUY;

	if (actorat[ob->tilex][ob->tiley] == ob)
	{
		actorat[ob->tilex][ob->tiley] = nullptr;
	}

	ob->tilex = static_cast<std::uint8_t>(ob->x);
	ob->tiley = static_cast<std::uint8_t>(ob->y);
	gamestuff.level[gamestate.mapon].stats.accum_enemy++;
	ob->flags2 = 0;
	set_phase(ob, ph_dying);

	switch (static_cast<int>(ob->ammo))
	{
		case mk_dog:
			sound_at("dog_yelp", ob->x, ob->y, 0.9);
			GivePoints(400, false);
			break;

		case mk_drone:
			sound_at("fl_explode", ob->x, ob->y, 0.7, 20.0);
			on_explosion(ob->x, ob->y);
			GivePoints(800, false);
			PlaceItemType(bo_clip2, ob->tilex, ob->tiley);
			break;

		case mk_officer:
			GivePoints(5000, false);
			sound_at("officer_down", ob->x, ob->y, 0.9);
			console_ready = true;
			boss = nullptr;
			message("THE ROUTE OFFICER IS DOWN.\r THE HELM IS UNLOCKED.", 3);
			break;

		case mk_beast:
			GivePoints(25000, false);
			play_effect_gain("beast_roar", 1.0F, 0.0F);
			boss = nullptr;
			break;

		default:
			break;
	}

	return true;
}

void world_on_level(int global_index)
{
	level = global_index;
	level_time = 0.0;
	oxygen = 100.0;
	suffocate = 0.0;
	meteor_timer = 40.0;
	meteor_fall = 0.0;
	meteor_warned = false;
	ambient_timer = 12.0;
	boss = nullptr;
	victory_timer = -1.0;
	console_ready = false;
	intro_shown = false;
	gate_lift = 0.0;
	clamp_lift[0] = 0.0;
	clamp_lift[1] = 0.0;
	launch_timer = -1.0;
	take_off = false;
	ship_left = false;
	stop_effect_key(key_engine);
	exits.clear();
	shelters.clear();
	heals.clear();
	heal_timers.clear();
	star_pages.clear();
	stop_effect_key(key_ambient);

	if (level < 0)
	{
		return;
	}

	const auto e = read_ints("exits");

	for (auto i = std::size_t{0}; i + 5 < e.size(); i += 6)
	{
		exits.push_back(ExitZone{e[i], e[i + 1], e[i + 2], e[i + 3], e[i + 4], e[i + 5]});
	}

	shelters = read_ints("shelter");
	star_pages = read_ints("stars");
}

void world_update(double dt)
{
	prompt.clear();

	if (level < 0 || player == nullptr || playstate != ex_stillplaying)
	{
		return;
	}

	level_time += dt;
	const auto use_down = buttonstate[bt_use];
	const auto use_pressed = (use_down && !use_held) || test_use;
	use_held = use_down;
	test_use = false;
	const auto* a = ambient();

	if (a != nullptr)
	{
		if (!intro_shown && level_time > 1.0)
		{
			intro_shown = true;
			loop_effect(a->loop, key_ambient, a->gain, level == lv_villa_floor);
			message(a->intro, 4);
		}

		ambient_timer -= dt;

		if (a->one_shot != nullptr && ambient_timer <= 0.0)
		{
			ambient_timer = a->min_wait + (rnd() * (a->max_wait - a->min_wait));
			play_effect_gain(a->one_shot, a->shot_gain, static_cast<float>((rnd() - 0.5) * 1.6));
		}
	}

	// se si riprende un salvataggio dopo aver battuto l'Ufficiale il timone resta sbloccato
	if (level == lv_cargo && !console_ready && level_time > 0.5)
	{
		auto alive = false;

		for (auto* ob = player->next; ob != nullptr; ob = ob->next)
		{
			alive = alive || (mod_actor_kind(ob) == mk_officer && (ob->flags & FL_SHOOTABLE) != 0);
		}

		console_ready = !alive;
	}

	// boss ritrovato dopo un caricamento
	if (boss == nullptr)
	{
		for (auto* ob = player->next; ob != nullptr; ob = ob->next)
		{
			const auto k = mod_actor_kind(ob);

			if ((k == mk_beast || k == mk_officer) && (ob->flags & FL_SHOOTABLE) != 0 && (ob->flags & FL_ATTACKMODE) != 0)
			{
				boss = ob;
				boss_max = hp_scaled(k == mk_beast ? 1700 : 520);
				boss_name = k == mk_beast ? "DR. GOLDFIRE" : "ROUTE OFFICER";
			}
		}
	}

	// partita salvata mentre Goldfire era gia' a terra: il finale parte lo stesso
	if (level == lv_villa_roof && victory_timer < 0.0 && level_time > 1.0)
	{
		for (auto* ob = player->next; ob != nullptr; ob = ob->next)
		{
			if (mod_actor_kind(ob) == mk_beast && (ob->flags & FL_SHOOTABLE) == 0 && ob->temp2 != ph_dying && ob->hitpoints <= 0)
			{
				victory_timer = 4.0;
			}
		}
	}

	if (level == lv_hangar)
	{
		update_hangar(dt, use_pressed);
	}
	else if (level == lv_bay)
	{
		update_bay(dt);
	}
	else if (level == lv_hull)
	{
		update_hull(dt, use_pressed);
	}
	else if (level == lv_cargo)
	{
		update_cargo(dt, use_pressed);
	}

	if (!heals.empty())
	{
		update_heals(dt);
	}

	update_rotary();

	if (playstate == ex_stillplaying)
	{
		update_exits(dt);
	}

	run_world_test();

	if (victory_timer > 0.0)
	{
		victory_timer -= dt;

		if (victory_timer <= 0.0)
		{
			playstate = ex_victorious;
		}
	}
}

// si parte adesso: vale una volta sola
bool world_take_off()
{
	const auto now = take_off;
	take_off = false;
	return now;
}

float mesh_lift(const std::string& tag)
{
	return static_cast<float>(tag == "gate" ? gate_lift : (tag == "clampW" ? clamp_lift[0] : (tag == "clampE" ? clamp_lift[1] : 0.0)));
}

double world_oxygen()
{
	return oxygen;
}

void set_world_oxygen(double value)
{
	oxygen = std::max(0.0, std::min(100.0, value));
}

std::string world_objective()
{
	if (player == nullptr || level < 0)
	{
		return {};
	}

	const auto red = gamestate.numkeys[0] != 0;
	const auto yellow = gamestate.numkeys[1] != 0;

	switch (level)
	{
		case lv_hangar:
		{
			if (launch_timer >= 0.0)
			{
				return launch_timer > 0.0 ? "TAKE-OFF IN " + std::to_string(static_cast<int>(std::ceil(launch_timer))) + " S: HOLD THE SHIP" : "GET BACK ABOARD";
			}

			const auto clamps = clamps_left();
			const auto fuel = count_static(spr_pump_on) > 0;

			if (count_static(spr_gate_on) > 0)
			{
				return yellow ? "OPEN THE GATE: CONTROL ROOM, EAST SIDE" : "FIND THE YELLOW CARD: BARRACKS, SOUTH-WEST";
			}

			if (!red)
			{
				return "FIND THE RED CARD: CONTROL ROOM";
			}

			if (clamps > 0 || fuel)
			{
				return std::string{clamps > 0 ? "RELEASE THE CLAMPS, SIDES OF THE SHIP: " + std::to_string(2 - clamps) + "/2" : ""} + (clamps > 0 && fuel ? "  -  " : "") + (fuel ? "FUEL PUMP: AT THE TANK, EAST SIDE" : "");
			}

			return aboard() ? "COCKPIT: START THE ENGINES" : "BOARD THE KESTREL: REAR DOOR";
		}
		case lv_bay:
			if (aboard()) { return "LEAVE THE SHIP: REAR DOOR"; }
			return yellow ? "TAKE THE ELEVATOR: ENGINE ROOM, SOUTH-EAST" : "FIND THE YELLOW CARD: CREW QUARTERS, SOUTH-WEST";
		case lv_metro:
			return !yellow && !red ? "FIND THE YELLOW CARD: CONTROL ROOM" : (!red ? "FIND THE RED CARD" : "TAKE THE SERVICE ELEVATOR");
		case lv_cargo:
			if (console_ready) { return "TAKE THE HELM ON THE BRIDGE"; }
			return yellow ? "BRIDGE: DEFEAT THE ROUTE OFFICER" : (red ? "FIND THE YELLOW CARD: CAPTAIN'S CABIN" : "FIND THE RED CARD: ENGINE ROOM");
		case lv_hull:
			return count_static(spr_repeater_on) > 0 ? "SHUT DOWN THE 3 REPEATERS" : "ENTER THE MAIN HATCH, EAST SIDE";
		case lv_villa_grounds:
		{
			const auto a = static_cast<int>(player->areanumber);
			const auto inside = a == 5 || (a >= 8 && a <= 12);
			return inside ? "TAKE THE SERVICE ELEVATOR, NORTH-EAST CORNER" :
				(red ? "ENTER THE HOUSE: FRONT GATE, END OF THE AVENUE" : "GET IN: GRATE IN THE MAZE (WEST) OR RED CARD (GATEHOUSE, EAST)");
		}
		case lv_villa_floor:
			return yellow ? "TAKE THE TOWER ELEVATOR, NORTH-WEST CORNER" :
				(red ? "GRAND STAIRCASE, THEN YELLOW CARD: GOLDFIRE'S STUDY" : "FIND THE RED CARD: BALLROOM, EAST SIDE");
		case lv_villa_roof:
			return player->tiley < 34 ? std::string{} : (red ? "TAKE THE STAIRS TO THE ROOF" : "FIND THE RED CARD: PRIVATE LAB, EAST SIDE");
		default:
			return {};
	}
}

const std::string* world_prompt()
{
	return prompt.empty() ? nullptr : &prompt;
}

const char* level_footsteps()
{
	switch (level)
	{
		case lv_hangar:
		case lv_bay: return "step_metal_";
		case lv_metro: return "step_echo_";
		case lv_cargo: return "step_metal_";
		case lv_hull: return "step_mag_";
		default: return nullptr;
	}
}

const char* level_door_sound(bool is_opening)
{
	switch (level)
	{
		case lv_metro:
		case lv_freight:
			return is_opening ? "door_rusty_open" : "door_rusty_close";
		case lv_villa_grounds:
		case lv_villa_floor:
		case lv_villa_roof:
			return is_opening ? "door_wood_open" : "door_wood_close";
		default:
			return nullptr;
	}
}

const std::vector<int>& animated_wall_pages()
{
	return star_pages;
}

WorldHud world_hud()
{
	auto h = WorldHud{};

	if (level == lv_hull)
	{
		h.oxygen = oxygen;
		h.repeaters_total = 3;
		h.repeaters_done = 3 - count_static(spr_repeater_on);
		h.meteor = meteor_fall > 0.0 ? 2 : (meteor_warned ? 1 : 0);
		h.sheltered = is_sheltered();
	}

	if (boss != nullptr && boss_max > 0 && boss->hitpoints > 0)
	{
		h.boss_name = boss_name;
		h.boss_life = std::max(0.0, std::min(1.0, static_cast<double>(boss->hitpoints) / boss_max));
	}

	return h;
}

} // namespace bstone_mod

// pensiero di tutti gli attori della mod: una chiamata per fotogramma
void T_ModActor(objtype* ob)
{
	using namespace bstone_mod;

	if (player == nullptr)
	{
		return;
	}

	ob->temp3 = static_cast<std::uint16_t>(ob->temp3 + tics);

	if (ob->temp3 > 60000)
	{
		ob->temp3 = 0;
	}

	switch (static_cast<int>(ob->ammo))
	{
		case mk_dog: think_dog(ob); break;
		case mk_drone: think_drone(ob); break;
		case mk_rat: think_rat(ob); break;
		case mk_officer: think_officer(ob); break;
		case mk_goldfire: think_goldfire(ob); break;
		case mk_beast: think_beast(ob); break;
		case mk_forklift: think_forklift(ob); break;
		default: break;
	}
}
