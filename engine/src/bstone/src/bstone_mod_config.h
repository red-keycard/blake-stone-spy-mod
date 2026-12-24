/*
Mod per BStone - parametri di bilanciamento.
Tutti i valori di gioco modificati dal mod sono raccolti qui,
cosi' si possono ritoccare senza cercare nel codice.
*/

#ifndef BSTONE_MOD_CONFIG_INCLUDED
#define BSTONE_MOD_CONFIG_INCLUDED

namespace bstone_mod {

// --- Nemici piu' aggressivi --------------------------------------------

// Tempo di reazione quando un nemico ti avvista, in percentuale.
// 100 = originale, 50 = reagiscono in meta' del tempo.
constexpr int enemy_reaction_percent = 75;

// Probabilita' di sparare durante l'inseguimento, in percentuale.
// 100 = originale, 200 = il doppio.
constexpr int enemy_fire_rate_percent = 135;

// Penalita' di precisione per ogni casella di distanza (originale 16 e 8).
// Valori piu' bassi = mirano meglio da lontano.
constexpr int enemy_accuracy_penalty_visible = 14;
constexpr int enemy_accuracy_penalty_hidden = 7;

// "Udito": se ti muovi entro questa distanza (in caselle) un nemico
// nella stessa zona ti sente anche senza vederti. 0 = disattivato.
// Camminando fai meno rumore che correndo.
constexpr int enemy_hearing_distance_walk_tiles = 1;
constexpr int enemy_hearing_distance_run_tiles = 3;

// Moltiplicatore extra della velocita' quando un nemico ti insegue
// (in percentuale, 100 = originale).
constexpr int enemy_chase_speed_percent = 110;

// --- Rigenerazione salute -----------------------------------------------

// Secondi senza subire danni prima che la salute inizi a risalire.
constexpr double regen_delay_seconds = 5.0;

// Punti salute recuperati al secondo.
constexpr double regen_points_per_second = 4.0;

// Fino a quanto risale la salute da sola (100 = piena).
constexpr int regen_max_health = 100;

// --- Armi -----------------------------------------------------------------

// Danno delle armi da fuoco del giocatore, in percentuale (100 = originale).
constexpr int player_weapon_damage_percent = 160;

// Moltiplicatore danni delle armi silenziate contro nemici che non
// ti hanno ancora scoperto (attacco furtivo).
constexpr int stealth_sneak_damage_multiplier = 3;

} // namespace bstone_mod

#endif // BSTONE_MOD_CONFIG_INCLUDED
