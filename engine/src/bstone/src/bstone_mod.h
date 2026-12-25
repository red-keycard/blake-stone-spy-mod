/*
BStone mod: modern audio, footsteps, casings, health regeneration.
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

// Returns true if the sound was replaced by a mod file.
bool sfx_try_play(int sound_index, bool is_ui, double left_gain, double right_gain);
void sfx_stop_all();
void sfx_pause_scene(bool is_pause);
void set_sfx_gain(double gain);

// Returns true if the music is handled by the mod.
bool music_try_start(int music_index, bool is_looping);
void music_stop();
void music_pause(bool is_pause);
bool music_is_playing();
void set_music_gain(double gain);

void mute(bool is_mute);

// Recorded voice for an informant/scientist message (if present).
bool play_voice(const char* message);

// --- Gameplay -----------------------------------------------------------

void on_player_spawned();
void on_player_damaged();
// Blake's voice: keys, secret passages
void on_key_picked(int keynum);
void on_secret_found();
void on_frame();
// bullet that hit no enemy: sparks/dust on the wall
void on_shot_missed();
void on_plasma_shot();
bool play_heavy_pistol_shot();
double view_kick(); // view recoil, as a fraction of the screen height
void on_player_shot(int weapon);

// Sneak attack: damage multiplier for silenced weapons on unaware enemies.
int adjust_player_damage(int weapon, bool target_is_alerted, int damage);
bool is_silenced_weapon(int weapon);

// --- Mod weapons (knife, crossbow, redrawn pistol) --------------

bool is_mod_weapon_active();
bool hides_engine_weapon();
// [mod] full screen 3D view (no frame): wanted and active (HW renderer only)
bool fullview_wanted();
// [mod] the HD overlay is drawn only in frames with the 3D game scene
void note_3d_refresh();
bool hd_overlay_frame();
void hd_hide_until_refresh();

// [mod] HD layer: quads drawn at screen resolution above the scene
// (coordinates in screen pixels, origin at the top left; uv in the original image).
struct HdQuad
{
	int tex;
	float x0, y0, x1, y1;
	float u0, v0, u1, v1;
	std::uint8_t r, g, b, a;
	// optional: four free corners (pixels, origin at the top left), in the order
	// (u0,v1) (u1,v1) (u1,v0) (u0,v0); if false the rectangle x0..x1, y0..y1 is used
	bool has_corners = false;
	float cx[4] = {};
	float cy[4] = {};
};

// images computed at startup from the player's original data (not files of the mod)
bool hd_texture_pending(int id); // true until the background computation is finished
bool hd_make_texture(int id, int& width, int& height, std::vector<std::uint8_t>& rgba);
int hd_texture_count();
int hd_texture_id(const char* name);

// [mod] textures on the floor of single tiles (e.g. red carpet)
// Modern menu (bstone_mod_menu.cpp): 3d_menu.cpp describes the screen here, the mod draws it
enum class MenuKind { list, home, missions, floors, levels, slots, binds, scores };

struct MenuRow
{
	std::string label;
	std::string sub;            // small note
	std::string value;          // chosen value, save name, score
	std::string keys[2];
	int active_key = -1;
	int toggle = -1;            // -1 = not a switch
	double slider = -1.0;       // 0..1, -1 = not a slider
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
	bool is_yes = false;        // button chosen in the question
	bool is_typing = false;
	std::string typing;
	int cursor = 0;
	int episode = 0;            // mission of the floors shown
	std::vector<MenuRow> rows;
	std::vector<std::pair<std::string, std::string>> keys; // keys at the bottom: key, what it does
};

// Floors of a mission, to choose them from the menu
struct MenuFloor
{
	int map;                    // floor within the mission (0..14)
	std::string label;          // FLOOR 3, HANGAR...
	std::string name;           // place name
	bool is_open;
};

std::vector<MenuFloor> menu_floors(int episode);
void set_start_floor(int map);  // -1 = from the start of the mission
void equip_for_start_floor();
void unlock_start_floors();

MenuView& menu_view();
void menu_view_begin();
void menu_view_settle(); // finishes the animations on screens that then stay still
double portrait_ready_at();

// The story (bstone_mod_story.cpp): introduction, dossier, debriefs, manual, death and ending
bool story_available();         // needs the hardware renderer with the full view
bool ui_layer_hidden();         // the 320x200 layer is not drawn
void hide_ui_layer(bool is_hidden);
void story_loading(int kind);  // 0 = floor, 1 = saved game, 2 = saving
//         // loading card, stays until story_loading_end()
void story_loading_end();
bool story_active();            // a story screen is showing
void build_story_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out);
void run_story_intro(bool from_menu);
void run_story_outro();
void run_dossier_screen();
void run_mission_debrief(int episode, int missions_done);
void run_field_manual();
void run_story_briefing(int episode, const std::string& missing);
void run_death_screen(int lives_left);
bool run_question(const char* text, bool is_yes_first);               // yes or no, over the game or over black
void run_pause_screen();                          // P: the game frozen under the card
void run_map_screen();                            // Tab: floor map and results
int run_elevator_screen();                        // floor choice: -1 to stay
std::vector<std::string> floor_names(int episode); // floor names of a mission, by index

struct ShopView
{
	struct Row
	{
		std::string name;
		std::string info;
		std::string icon;
		int price;
		int state; // 0 can be bought, 1 already owned, 2 not needed
	};

	int credits = 0;
	int health = 0;
	int selected = 0;
	std::string status;
	bool is_bad = false;
	std::vector<Row> rows;
};

struct ReportView
{
	std::string over;
	std::vector<std::pair<std::string, std::string>> lines;
	int shown = 0;
	double rating_age = -1.0;
	std::string rating;
	std::string note;
	int score = 0;
	int tone = 0; // 0 gold, 1 green, 2 red
};

void begin_data_screen();
void end_data_screen();
void show_shop(const ShopView& view);
void show_report(const ReportView& view);
void run_game_over(int score);
bool villa_finished();          // the game ended on the roof of the villa
int dossier_pieces();           // one bit per mission

// Quick weapon selection
void quick_pistol();            // silenced pistol; again = previous weapon
void quick_grenade();           // throws a grenade at once and goes back to the previous weapon
void note_weapon_cycle();       // shows the weapon strip

void build_menu_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out);

struct FloorDecal
{
	int x, y;
	int tex;
	bool is_ceiling = false;
	bool is_overlay = false;  // drawing above the floor (puddles, carpets): backgrounds are called fl_*
	bool is_secret = false;   // line in front of a secret passage: can be turned off in EXTRAS
};

const std::vector<FloorDecal>& floor_decals();

// 3D models in the map (maps/map_<n>.mesh, written by tools/blender/kestrel.py and by the generators):
// triangles with one HD texture per group. x east, y south, z up; 1 = one tile.
struct MeshVertex
{
	float x, y, z, u, v;
};

struct MeshGroup
{
	std::string tag;      // "" = fixed; otherwise mesh_lift() moves it
	int tex = -1;
	std::vector<MeshVertex> vertices;
};

struct LevelMesh
{
	int serial = 0;        // changes at every level
	bool hides_ceiling = false; // the ceiling is drawn by the tiles (ceil:) and by the model: used for tall halls
	std::vector<MeshGroup> groups;
};

const LevelMesh& level_mesh();
void load_level_mesh(int global_index);
void apply_mesh_blocks();
bool mesh_tile_taken(int x, int y); // tile taken by a model (engines, clamps, furniture)
bool wall_side_hidden(int x, int y, int side); // side: 0 north, 1 east, 2 south, 3 west
float mesh_lift(const std::string& tag);
bool line_hits_glass(double x0, double y0, double x1, double y1); // glass: you can see through it, not shoot
std::string hd_texture_path(int id);
void build_hd_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out);
// [mod] visible bullets
void on_player_shot_hit(double x, double y);
// [mod] stealth of human guards
bool stealth_guard(objtype* ob);
bool stealth_update(objtype* ob);
// 0 = normal, 1 = standing and watching, 2 = walks towards (tx, ty)
int stealth_behavior(objtype* ob, int& tx, int& ty, bool is_standing);
void stealth_arrived(objtype* ob);
// [mod] living patrols: pause at path corners and chats in pairs
bool patrol_corner_arrived(objtype* ob, int arrived_tx, int arrived_ty); // corner reached: true = it stops
bool patrol_hold(objtype* ob);           // true = the guard stays still
int scientist_behavior(objtype* ob, int& tx, int& ty, bool is_standing);
void scientist_arrived(objtype* ob);
void on_actor_killed(objtype* ob);
void enemy_hitscan(objtype* attacker, int damage, bool is_hit);
bool fullview_active();
void on_ammo_given(int amount);

// Modern effects of the hardware renderer
bool render_fx_enabled();
void on_actor_hit(objtype* ob, int damage);
void on_explosion(double x, double y);
void get_render_fx(float fx[19][4], float screen_w, float screen_h);

// Ammo per weapon (magazine + reserve)
bool redirect_give_ammo(int amount);       // true = handled by the mod
bool on_weapon_given(int weapon);         // true = magazine given by the mod
int on_ammo_pickup(int shapenum, bool small); // -1 not handled, 0 full, 1 collected
void adjust_avail_weapons();
bool on_mag_empty();                      // true = the reload starts instead of changing weapon
bool block_engine_fire();
bool ammo_crate_useful();
void give_ammo_crate();

// --- New level: Floor 0 (outside the STAR Institute) ----------------

// Starting mission: returns the floor to start from.
int get_start_level(int episode, int default_level);
// Replaces the data of a map with that of the mod, if present.
void override_map(int global_map_index, std::uint16_t* plane0, std::uint16_t* plane1);
void on_level_loading(int episode, int map_on);
bool is_mod_level();

// Additional sprites and objects (cars, lamp posts, ...)
const void* get_mod_sprite_data(int sprite_id);
bool is_lit_sprite(int sprite_id);
void append_static_infos(std::vector<stattype>& infos);
int map_code_to_static_type(int map_code);

// Mod sound effect by name (e.g. "door_locked"); false if the file is missing.
bool play_effect(const char* name);
void play_effect_gain(const char* name, float gain, float pan);
void loop_effect(const char* name, int key, float gain, bool is_music);
void stop_effect_key(int key);
std::string get_mod_dir();

// --- Link between missions -------------------------------------------

// Name of the place and floor for mod levels (nullptr = original level).
const char* mod_level_location();
std::string mod_level_place();   // name of place and floor, for classic levels too
const char* mod_level_floor_label();
bool mod_level_has_elevator_shortcut();
// End of mission: 0 = nothing, 1 = go to the hangar (mapon already set),
// 2 = go to the next mission (episode/mapon already set).
int mission_victory_action();
// Flight minigame between missions: true = arrived, false = shuttle destroyed.
bool run_flight_minigame(int theme = 0);
// Trip between missions with a new attempt if the vehicle is destroyed.
bool run_transition(int theme);
// Wall page changed by a mod level (hardware renderer: must be reloaded).
bool take_dirty_wall_page(int page);
// Effects: storm lightning (0..1) and the player shading option.
double lightning_level();
void set_shading_option(bool is_enabled);
void on_enemy_shot(double x, double y);

// Credits (gold and money collected), shop between floors, mod data in saves.
void on_new_game();
void on_points_given(int points);
void run_shop();

// [mod] end of floor report
struct FloorReport
{
	int episode = -1;
	int floor = -1;
	std::string floor_label;
	double time = 0.0;
	int spotted = 0;          // times a guard spotted you
	int alarms = 0;           // alarms (cameras, traitors, bodies found)
	int kills = 0;
	int silent_kills = 0;     // enemies removed before they spotted you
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
void add_missions_done(int mask); // classic chapters finished: all six are needed for the villa

// [mod] developer area (F12 with BSTONE_MOD_DEV=1): direct jump to mission and floor, test helpers
struct DevFloor
{
	int map;             // index of the floor within the mission (0..14)
	std::string label;
};

struct DevMenuState
{
	int episode = 0;
	int column = 0;      // 0 = floors, 1 = actions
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

// Weapon cycle (mouse wheel / Q-E): mod slots 0 knife, 1 crossbow, 2 grenades.
bool mod_weapons_available();
int active_weapon_slot();
void select_weapon_slot(int slot);
// Slot 3 pulse shotgun, 4 rail gun (only if bought).
bool weapon_slot_available(int slot);

// Dark areas (grey stone walls): red siren and flashlight.
int siren_red_level(int max_level);
bool force_shading() noexcept;

// Enemies in different positions in every game.
void randomize_enemies(std::uint16_t* plane0, std::uint16_t* plane1);

// --- Overlay --------------------------------------------------------------

void draw_overlay();

// --- [mod] Creatures and mechanics of the levels (bstone_mod_world.cpp) --------
struct WorldHud
{
	double oxygen = -1.0;        // < 0 = do not show
	int repeaters_done = 0;
	int repeaters_total = 0;
	int meteor = 0;              // 1 = coming, 2 = in progress
	bool sheltered = false;
	std::string boss_name;
	double boss_life = -1.0;     // < 0 = no boss
};

bool spawn_map_actor(int code, int x, int y);        // map codes 800-819
int mod_actor_kind(const objtype* ob);
bool mod_actor_is_human(const objtype* ob);
bool mod_actor_is_machine(const objtype* ob);
bool damage_mod_actor(objtype* ob, int damage);      // true = hit handled by the mod
void world_on_level(int global_index);
void world_update(double dt);
const std::string* world_prompt();
std::string world_objective(); // what to do now, in mod levels
int give_rotary(bool is_weapon); // 0 = full, 1 = ammo, 2 = new weapon
void take_dossier_folder(); // folder found in a secret room
bool squad_direction(objtype* ob, int& dir); // alarm soldiers: shortest way to the player
bool uses_magazines(); // weapons with a magazine (Aliens of Gold)
double world_oxygen(); // saves: the oxygen of the walk on the hull
void set_world_oxygen(double value);
WorldHud world_hud();
const char* level_footsteps();
const char* level_door_sound(bool is_opening);
bool play_door_sound(bool is_opening, int tile_x, int tile_y); // true = mod sound instead of the original
const std::vector<int>& animated_wall_pages();

// services of bstone_mod.cpp used by bstone_mod_world.cpp and by the flight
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

// [mod] high definition yoke in the flight minigame
struct FlightHands
{
	bool active = false;
	float x = 0.0F;        // offset in 1080p pixels
	float y = 0.0F;
	float tilt = 0.0F;     // radians
	bool firing = false;
};

FlightHands& flight_hands();
bool flight_hands_ready();

} // namespace bstone_mod

#endif // BSTONE_MOD_INCLUDED
