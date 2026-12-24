/*
Mod per BStone: audio moderno, passi, bossoli, rigenerazione salute.
*/

#ifndef BSTONE_MOD_INCLUDED
#define BSTONE_MOD_INCLUDED

#include <cstdint>
#include <string>
#include <utility>
#include <vector>

struct stattype;

struct objtype;

namespace bstone_mod {

// --- Audio --------------------------------------------------------------

void audio_startup();
void audio_shutdown();

// Ritorna true se il suono e' stato sostituito da un file del mod.
bool sfx_try_play(int sound_index, bool is_ui, double left_gain, double right_gain);
void sfx_stop_all();
void sfx_pause_scene(bool is_pause);
void set_sfx_gain(double gain);

// Ritorna true se la musica e' gestita dal mod.
bool music_try_start(int music_index, bool is_looping);
void music_stop();
void music_pause(bool is_pause);
bool music_is_playing();
void set_music_gain(double gain);

void mute(bool is_mute);

// Voce registrata per un messaggio di informatore/scienziato (se presente).
bool play_voice(const char* message);

// --- Gameplay -----------------------------------------------------------

void on_player_spawned();
void on_player_damaged();
// Voce di Blake: chiavi, passaggi segreti
void on_key_picked(int keynum);
void on_secret_found();
void on_frame();
// proiettile che non ha colpito nessun nemico: scintille/polvere sul muro
void on_shot_missed();
void on_player_shot(int weapon);

// Sneak attack: moltiplicatore danni per armi silenziate su nemici ignari.
int adjust_player_damage(int weapon, bool target_is_alerted, int damage);
bool is_silenced_weapon(int weapon);

// --- Armi del mod (coltello, balestra, pistola ridisegnata) --------------

bool is_mod_weapon_active();
bool hides_engine_weapon();
// [mod] visuale 3D a tutto schermo (niente cornice): richiesta e attiva (solo renderer HW)
bool fullview_wanted();
// [mod] l'overlay HD va disegnato solo nei frame con scena 3D di gioco
void note_3d_refresh();
bool hd_overlay_frame();
void hd_hide_until_refresh();

// [mod] strato HD: quadrilateri disegnati alla risoluzione dello schermo sopra la scena
// (coordinate in pixel dello schermo, origine in alto a sinistra; uv nell'immagine originale).
struct HdQuad
{
	int tex;
	float x0, y0, x1, y1;
	float u0, v0, u1, v1;
	std::uint8_t r, g, b, a;
	// facoltativo: quattro angoli liberi (pixel, origine in alto a sinistra), nell'ordine
	// (u0,v1) (u1,v1) (u1,v0) (u0,v0); se false si usa il rettangolo x0..x1, y0..y1
	bool has_corners = false;
	float cx[4] = {};
	float cy[4] = {};
};

int hd_texture_count();
int hd_texture_id(const char* name);

// [mod] texture sul pavimento di singole caselle (es. tappeto rosso)
// Menu moderno (bstone_mod_menu.cpp): 3d_menu.cpp descrive qui la schermata, la mod la disegna
enum class MenuKind { list, home, missions, floors, levels, slots, binds, scores };

struct MenuRow
{
	std::string label;
	std::string sub;            // annotazione piccola
	std::string value;          // valore scelto, nome del salvataggio, punteggio
	std::string keys[2];
	int active_key = -1;
	int toggle = -1;            // -1 = non e' un interruttore
	double slider = -1.0;       // 0..1, -1 = non e' un cursore
	bool enabled = true;
	bool is_gap = false;
	bool is_header = false;
	bool is_assigning = false;
};

struct MenuView
{
	bool active = false;
	MenuKind kind = MenuKind::list;
	std::string title;
	std::string description;
	std::string dialog;
	bool is_question = false;
	bool is_yes = false;        // pulsante scelto nella domanda
	bool is_typing = false;
	std::string typing;
	int cursor = 0;
	int episode = 0;            // missione dei piani mostrati
	std::vector<MenuRow> rows;
	std::vector<std::pair<std::string, std::string>> keys; // tasti in basso: tasto, cosa fa
};

// Piani di una missione, per sceglierli dal menu
struct MenuFloor
{
	int map;                    // piano nella missione (0..14)
	std::string label;          // FLOOR 3, HANGAR...
	std::string name;           // nome del luogo
	bool is_open;
};

std::vector<MenuFloor> menu_floors(int episode);
void set_start_floor(int map);  // -1 = dall'inizio della missione
void equip_for_start_floor();
void unlock_start_floors();

MenuView& menu_view();
void menu_view_begin();
void menu_view_settle(); // porta a termine le animazioni nelle schermate che poi restano ferme
void build_menu_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out);

struct FloorDecal
{
	int x, y;
	int tex;
	bool is_ceiling = false;
	bool is_overlay = false;  // disegno sopra il pavimento (pozzanghere, tappeti): i fondi si chiamano fl_*
};

const std::vector<FloorDecal>& floor_decals();

// Modelli 3D nella mappa (maps/map_<n>.mesh, scritti da tools/blender/kestrel.py e dai generatori):
// triangoli con una texture HD per gruppo. x verso est, y verso sud, z in alto; 1 = una casella.
struct MeshVertex
{
	float x, y, z, u, v;
};

struct MeshGroup
{
	std::string tag;      // "" = fermo; altrimenti lo sposta mesh_lift()
	int tex = -1;
	std::vector<MeshVertex> vertices;
};

struct LevelMesh
{
	int serial = 0;        // cambia a ogni livello
	bool hides_ceiling = false; // il soffitto lo disegnano le caselle (ceil:) e il modello: serve alle sale alte
	std::vector<MeshGroup> groups;
};

const LevelMesh& level_mesh();
void load_level_mesh(int global_index);
void apply_mesh_blocks();
bool wall_side_hidden(int x, int y, int side); // side: 0 nord, 1 est, 2 sud, 3 ovest
float mesh_lift(const std::string& tag);
bool line_hits_glass(double x0, double y0, double x1, double y1); // vetri: si vede attraverso, non si spara
std::string hd_texture_path(int id);
void build_hd_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out);
// [mod] proiettili visibili
void on_player_shot_hit(double x, double y);
// [mod] stealth delle guardie umane
bool stealth_guard(objtype* ob);
bool stealth_update(objtype* ob);
// 0 = normale, 1 = fermo a guardare, 2 = cammina verso (tx, ty)
int stealth_behavior(objtype* ob, int& tx, int& ty, bool is_standing);
void stealth_arrived(objtype* ob);
// [mod] ronde vive: pausa agli angoli del percorso e chiacchiere a coppie
bool patrol_corner_arrived(objtype* ob, int arrived_tx, int arrived_ty); // angolo raggiunto: true = si ferma
bool patrol_hold(objtype* ob);           // true = la guardia resta ferma
int scientist_behavior(objtype* ob, int& tx, int& ty, bool is_standing);
void scientist_arrived(objtype* ob);
void on_actor_killed(objtype* ob);
void enemy_hitscan(objtype* attacker, int damage, bool is_hit);
bool fullview_active();
void on_ammo_given(int amount);

// Effetti moderni del renderer hardware
bool render_fx_enabled();
void on_actor_hit(objtype* ob, int damage);
void on_explosion(double x, double y);
void get_render_fx(float fx[19][4], float screen_w, float screen_h);

// Munizioni per arma (caricatore + riserva)
bool redirect_give_ammo(int amount);       // true = gestito dal mod
bool on_weapon_given(int weapon);         // true = caricatore dato dal mod
int on_ammo_pickup(int shapenum, bool small); // -1 non gestito, 0 pieno, 1 raccolto
void adjust_avail_weapons();
bool on_mag_empty();                      // true = parte la ricarica invece di cambiare arma
bool block_engine_fire();
bool ammo_crate_useful();
void give_ammo_crate();

// --- Livello nuovo: Piano 0 (esterno dello STAR Institute) ----------------

// Missione di partenza: ritorna il piano da cui iniziare.
int get_start_level(int episode, int default_level);
// Sostituisce i dati di una mappa con quella del mod, se presente.
void override_map(int global_map_index, std::uint16_t* plane0, std::uint16_t* plane1);
void on_level_loading(int episode, int map_on);
bool is_mod_level();

// Sprite e oggetti aggiuntivi (auto, lampioni, ...)
const void* get_mod_sprite_data(int sprite_id);
bool is_lit_sprite(int sprite_id);
void append_static_infos(std::vector<stattype>& infos);
int map_code_to_static_type(int map_code);

// Effetto sonoro del mod per nome (es. "door_locked"); false se manca il file.
bool play_effect(const char* name);
void play_effect_gain(const char* name, float gain, float pan);
void loop_effect(const char* name, int key, float gain, bool is_music);
void stop_effect_key(int key);
std::string get_mod_dir();

// --- Collegamento tra missioni -------------------------------------------

// Nome del luogo e del piano per i livelli del mod (nullptr = livello originale).
const char* mod_level_location();
const char* mod_level_floor_label();
bool mod_level_has_elevator_shortcut();
// Fine missione: 0 = niente, 1 = va all'hangar (mapon gia' impostato),
// 2 = passa alla missione successiva (episode/mapon gia' impostati).
int mission_victory_action();
// Minigioco di volo tra le missioni: true = arrivati, false = navetta distrutta.
bool run_flight_minigame(int theme = 0);
// Viaggio tra le missioni con nuovo tentativo se il mezzo viene distrutto.
bool run_transition(int theme);
// Pagina di muro modificata da un livello del mod (renderer hardware: va ricaricata).
bool take_dirty_wall_page(int page);
// Effetti: lampi del temporale (0..1) e opzione di ombreggiatura del giocatore.
double lightning_level();
void set_shading_option(bool is_enabled);
void on_enemy_shot(double x, double y);

// Crediti (oro e soldi raccolti), negozio tra i piani, dati del mod nei salvataggi.
void on_new_game();
void on_points_given(int points);
void run_shop();

// [mod] rapporto di fine piano
struct FloorReport
{
	int episode = -1;
	int floor = -1;
	std::string floor_label;
	double time = 0.0;
	int spotted = 0;          // volte in cui una guardia ti ha scoperto
	int alarms = 0;           // allarmi (telecamere, traditori, corpi trovati)
	int kills = 0;
	int silent_kills = 0;     // nemici eliminati prima che ti scoprissero
	int enemies_total = 0;
	int loud_shots = 0;
	int allies = 0;
	int traitors_stopped = 0;
	int traitor_alarms = 0;
	int scientists_killed = 0;
};

const FloorReport& get_floor_report();
void run_mission_report();
void run_briefing(int episode, int dossier_count);
void run_locked_villa_briefing(const std::string& missing, int dossier_count);
void add_missions_done(int mask); // capitoli classici finiti: servono tutti e sei per la villa

// [mod] area di sviluppo (F12 con BSTONE_MOD_DEV=1): salto diretto a missione e piano, aiuti per i test
struct DevFloor
{
	int map;             // indice del piano nella missione (0..14)
	std::string label;
};

struct DevMenuState
{
	int episode = 0;
	int column = 0;      // 0 = piani, 1 = azioni
	int row = 0;
	bool god = false;
	bool skip_intros = false;
	std::string status;
};

enum class DevAction
{
	back,
	warp,
	toggle_god,
	give_all,
	give_keys,
	give_credits,
	full_dossier,
	toggle_skip,
	full_health,
};

struct DevResult
{
	DevAction action = DevAction::back;
	int episode = 0;
	int map = 0;
};

DevResult run_dev_menu(DevMenuState& state, std::vector<DevFloor> (*floors_of)(int));
bool dev_enabled();
void open_dev_menu();
void give_dossier_piece();
int dossier_count();
void save_state(const std::string& path);
void load_state(const std::string& path);
int scale_incoming_damage(int points);

struct ShopState
{
	int credits = 0;
	int crossbow_bolts = 0;
	int grenades = 0;
	int shells = 0;
	int rail_cells = 0;
	bool has_shotgun = false;
	bool has_railgun = false;
	bool has_big_mag = false;
	bool has_armor = false;
};

ShopState get_shop_state();
void set_shop_state(const ShopState& state);

// Ciclo armi (rotella del mouse / Q-E): slot del mod 0 coltello, 1 balestra, 2 granate.
bool mod_weapons_available();
int active_weapon_slot();
void select_weapon_slot(int slot);
// Slot 3 fucile a impulsi, 4 fucile a rotaia (solo se acquistati).
bool weapon_slot_available(int slot);

// Zone buie (muri di pietra grigia): sirena rossa e torcia.
int siren_red_level(int max_level);
bool force_shading() noexcept;

// Nemici in posizioni diverse a ogni partita.
void randomize_enemies(std::uint16_t* plane0, std::uint16_t* plane1);

// --- Overlay --------------------------------------------------------------

void draw_overlay();

// --- [mod] Creature e meccaniche dei livelli (bstone_mod_world.cpp) --------
struct WorldHud
{
	double oxygen = -1.0;        // < 0 = non mostrare
	int repeaters_done = 0;
	int repeaters_total = 0;
	int meteor = 0;              // 1 = in arrivo, 2 = in corso
	bool sheltered = false;
	std::string boss_name;
	double boss_life = -1.0;     // < 0 = nessun boss
};

bool spawn_map_actor(int code, int x, int y);        // codici mappa 800-819
int mod_actor_kind(const objtype* ob);
bool mod_actor_is_human(const objtype* ob);
bool mod_actor_is_machine(const objtype* ob);
bool damage_mod_actor(objtype* ob, int damage);      // true = colpo gestito dalla mod
void world_on_level(int global_index);
void world_update(double dt);
const std::string* world_prompt();
std::string world_objective(); // cosa fare adesso, nei livelli della mod
int give_rotary(bool is_weapon); // 0 = pieno, 1 = munizioni, 2 = arma nuova
void take_dossier_folder(); // cartella trovata in una stanza segreta
bool squad_direction(objtype* ob, int& dir); // soldati dell'allarme: strada piu' breve verso il giocatore
bool uses_magazines(); // armi con caricatore (Aliens of Gold)
double world_oxygen(); // salvataggi: l'ossigeno della passeggiata sullo scafo
void set_world_oxygen(double value);
WorldHud world_hud();
const char* level_footsteps();
const char* level_door_sound(bool is_opening);
bool play_door_sound(bool is_opening, int tile_x, int tile_y); // true = suono della mod al posto dell'originale
const std::vector<int>& animated_wall_pages();

// servizi di bstone_mod.cpp usati da bstone_mod_world.cpp e dal volo
void log_text(const std::string& text);
void add_light(double x, double y, double radius, double intensity, float r, float g, float b, double life);
bool player_hidden();
bool player_is_alarming();
void alert_guards(double x, double y, double radius);
void spawn_acid(objtype* attacker, double angle_offset, double speed, int damage);
void request_warp(int map);
void call_squad_now(double delay, int min_steps);
bool world_take_off();
std::uint8_t nearest_palette(int r, int g, int b);
void mark_wall_page(int page);

// [mod] cloche in alta definizione nel minigioco di volo
struct FlightHands
{
	bool active = false;
	float x = 0.0F;        // scostamento in pixel 1080p
	float y = 0.0F;
	float tilt = 0.0F;     // radianti
	bool firing = false;
};

FlightHands& flight_hands();
bool flight_hands_ready();

} // namespace bstone_mod

#endif // BSTONE_MOD_INCLUDED
