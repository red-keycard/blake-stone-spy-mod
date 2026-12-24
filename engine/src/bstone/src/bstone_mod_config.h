/*
BStone mod - balance settings.
All game values changed by the mod are collected here,
so they can be adjusted without searching the code.
*/

#ifndef BSTONE_MOD_CONFIG_INCLUDED
#define BSTONE_MOD_CONFIG_INCLUDED

namespace bstone_mod {

// --- More aggressive enemies --------------------------------------------

// Reaction time when an enemy spots you, as a percentage.
// 100 = original, 50 = they react in half the time.
constexpr int enemy_reaction_percent = 75;

// Chance of shooting during a chase, as a percentage.
// 100 = original, 200 = double.
constexpr int enemy_fire_rate_percent = 135;

// Accuracy penalty for each tile of distance (original 16 and 8).
// Lower values = better aim from far away.
constexpr int enemy_accuracy_penalty_visible = 14;
constexpr int enemy_accuracy_penalty_hidden = 7;

// "Hearing": if you move within this distance (in tiles) an enemy
// in the same area hears you even without seeing you. 0 = off.
// Walking makes less noise than running.
constexpr int enemy_hearing_distance_walk_tiles = 1;
constexpr int enemy_hearing_distance_run_tiles = 3;

// Extra speed multiplier when an enemy chases you
// (as a percentage, 100 = original).
constexpr int enemy_chase_speed_percent = 110;

// --- Health regeneration -----------------------------------------------

// Seconds without damage before health starts to rise again.
constexpr double regen_delay_seconds = 5.0;

// Health points recovered per second.
constexpr double regen_points_per_second = 4.0;

// How far health rises by itself (100 = full).
constexpr int regen_max_health = 100;

// --- Weapons -----------------------------------------------------------------

// Damage of the player's firearms, as a percentage (100 = original).
constexpr int player_weapon_damage_percent = 160;

// Damage multiplier of silenced weapons against enemies that
// have not spotted you yet (sneak attack).
constexpr int stealth_sneak_damage_multiplier = 3;

// Slow Fire Protector (key 2): like a modern .50 calibre pistol. Damage as a percentage
// of the other weapons, minimum damage of a hit. It is loud and alerts the guards.
constexpr int heavy_pistol_damage_percent = 280;
constexpr int heavy_pistol_min_damage = 70;

} // namespace bstone_mod

#endif // BSTONE_MOD_CONFIG_INCLUDED
