/*
BStone mod: modern audio (external OGG/WAV files), footsteps, shell casings,
health regeneration, silenced weapons.

Audio files go in the "bstone_mod" folder next to the executable:
  bstone_mod/sfx/NNN.ogg        replaces game sound number NNN
  bstone_mod/sfx/footstep_N.ogg footsteps (N = 1, 2, ...)
  bstone_mod/sfx/casing_N.ogg   falling shell casings
  bstone_mod/music/track_N.ogg  game music
.wav files are accepted too.
*/

#include "bstone_mod_file.h"
#include "bstone_mod.h"

#include <cctype>
#include <unordered_map>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <array>
#include <atomic>
#include <map>
#include <memory>
#include <string>
#include <vector>

#include "SDL.h"

#include "3d_def.h"
#include "bstone_mod_config.h"
#include "bstone_ref_values.h"
#include "id_heads.h"
#include "id_ca.h"
#include <random>
#include "id_in.h"
#include "id_us.h"
#include "id_vh.h"
#include "id_vl.h"

// stb_vorbis (public domain) to decode OGG files.
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wall"
#pragma GCC diagnostic ignored "-Wextra"
#pragma GCC diagnostic ignored "-Wshadow"
#pragma GCC diagnostic ignored "-Wconversion"
#pragma GCC diagnostic ignored "-Wsign-conversion"
#pragma GCC diagnostic ignored "-Wold-style-cast"
#pragma GCC diagnostic ignored "-Wcast-qual"
#pragma GCC diagnostic ignored "-Wimplicit-fallthrough"
#pragma GCC diagnostic ignored "-Wunused-value"
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#endif
#define STB_VORBIS_NO_PUSHDATA_API
#include "bstone_mod_stb_vorbis.inl"
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif
// stb_vorbis defines short macros: remove them so they do not disturb the rest.
#undef L
#undef C
#undef R

#include "bstone_globals.h"
#include "bstone_page_mgr.h"

extern const std::uint8_t vgapal[768];
void TakeDamage(std::int16_t points, objtype* attacker);
void T_Path(objtype* ob);
bool Interrogate(objtype* ob);
int InputFloor();

namespace bstone_mod {
bool fullview_wanted()
{
	static const auto wanted = SDL_getenv("BSTONE_MOD_CLASSIC_VIEW") == nullptr;
	return wanted;
}

bool fullview_active()
{
	return fullview_wanted() && vid_is_hw();
}

namespace {
bool refresh_since_present = false;
int presents_without_refresh = 100;
} // namespace

void note_3d_refresh()
{
	refresh_since_present = true;
	story_loading_end();
}

void hd_hide_until_refresh()
{
	refresh_since_present = false;
	presents_without_refresh = 100;
}

bool hd_overlay_frame()
{
	// Shown only if ThreeDRefresh ran recently: elevator, map,
	// pause and information screens present without redrawing the scene.
	if (refresh_since_present)
	{
		presents_without_refresh = 0;
	}
	else if (presents_without_refresh < 100)
	{
		++presents_without_refresh;
	}
	refresh_since_present = false;
	return presents_without_refresh < 2;
}
} // namespace bstone_mod

namespace {
// In full view the 3D scene fills the whole height of the 320x200 layer.
int mod_view_top_y() { return bstone_mod::fullview_active() ? 0 : ref_3d_view_top_y; }
int mod_view_bottom_y() { return bstone_mod::fullview_active() ? vga_ref_height - 1 : ref_3d_view_bottom_y; }
int mod_view_height() { return bstone_mod::fullview_active() ? vga_ref_height : ref_3d_view_height; }
} // namespace
#define ref_3d_view_top_y (mod_view_top_y())
#define ref_3d_view_bottom_y (mod_view_bottom_y())
#define ref_3d_view_height (mod_view_height())

namespace {

const std::uint8_t* globals_page_mgr_get_impl(int page)
{
	if (bstone::globals::page_mgr == nullptr || page < 0 || page >= bstone::globals::page_mgr->get_wall_count())
	{
		return nullptr;
	}

	return bstone::globals::page_mgr->get(page);
}

} // namespace

const std::uint8_t* (*const globals_page_mgr_get)(int) = globals_page_mgr_get_impl;
void HealSelf(std::int16_t points);
void DrawWeapon();
objtype* bstone_mod_find_target(double max_distance);
void bstone_mod_throw_grenade();
void bstone_mod_spawn_impact(double x, double y);
void bstone_mod_spawn_fx(double x, double y, int first_sprite, int frames, int wait);
int bstone_mod_find_targets(double max_distance, double half_width, double cone, objtype** out, int max_out);
void bstone_mod_alert_noise();
void mod_autosave(const char* description);
void FirstSighting(objtype* ob);
void ConnectAreas();
bool ElevatorFloor(std::int8_t x, std::int8_t y);
void GiveWeapon(int weapon);
void ComputeAvailWeapons();
bool bstone_mod_is_aog();
void DrawAmmo(bool ForceRefresh);
extern std::string bonus_msg7;

namespace bstone_mod {

namespace {

// ==========================================================================
// Audio
// ==========================================================================

struct Sound
{
	std::vector<float> samples; // stereo interleaved
	int frames = 0;
};

using SoundPtr = std::shared_ptr<const Sound>;

enum class VoiceGroup
{
	ui,
	scene,
	music,
};

struct Voice
{
	SoundPtr sound;
	int position = 0;
	int delay = 0;
	float left_gain = 1.0F;
	float right_gain = 1.0F;
	bool is_looping = false;
	VoiceGroup group = VoiceGroup::scene;
	int key = -1; // same key = replaces the previous entry
};

SDL_AudioDeviceID audio_device = 0;
int audio_rate = 44100;
bool audio_is_ready = false;

std::vector<Voice> voices; // protected by SDL_LockAudioDevice

std::atomic<float> sfx_gain{1.0F};
std::atomic<float> music_gain{1.0F};
std::atomic<bool> is_muted{false};
std::atomic<bool> is_scene_paused{false};
std::atomic<bool> is_music_paused{false};

std::string mod_dir;
bool current_is_mod_level = false;
double gun_flash = 0.0;          // muzzle light (1 = maximum)

// flash in front of the muzzle (hd/flash_*.png)
// (BSTONE_MOD_FLASH_MS makes it longer, for test screenshots)
const auto muzzle_flash_ms = SDL_getenv("BSTONE_MOD_FLASH_MS") != nullptr ? static_cast<unsigned int>(std::atoi(SDL_getenv("BSTONE_MOD_FLASH_MS"))) : 60U;
unsigned int muzzle_flash_at = 0;
bool muzzle_flash_on = false;
bool muzzle_flash_shown = false; // visible for at least one frame, even on a slow PC
double muzzle_flash_turn = 0.0;
int muzzle_flash_shape = 0;

void start_muzzle_flash()
{
	if (SDL_getenv("BSTONE_MOD_FIRE_LOG") != nullptr)
	{
		std::printf("[mod] shot %u\n", static_cast<unsigned int>(SDL_GetTicks()));
		std::fflush(stdout);
	}

	muzzle_flash_at = SDL_GetTicks();
	muzzle_flash_on = true;
	muzzle_flash_shown = false;
	muzzle_flash_turn = (std::rand() % 360) * 3.14159265 / 180.0;
	muzzle_flash_shape = (muzzle_flash_shape + 1 + (std::rand() % 3)) % 4;
}

// temporary dynamic lights (muzzle flashes, sparks, explosions)
struct DynLight
{
	double x;
	double y;
	double radius;
	double intensity;
	float r;
	float g;
	float b;
	double life;
	double max_life;
};

std::vector<DynLight> dyn_lights;

void add_dyn_light(double x, double y, double radius, double intensity, float r, float g, float b, double life)
{
	if (dyn_lights.size() > 48)
	{
		dyn_lights.erase(dyn_lights.begin());
	}

	dyn_lights.push_back(DynLight{x, y, radius, intensity, r, g, b, life, life});
}

void update_dyn_lights(double dt)
{
	for (auto& l : dyn_lights)
	{
		l.life -= dt;
	}

	dyn_lights.erase(std::remove_if(dyn_lights.begin(), dyn_lights.end(), [](const DynLight& l) { return l.life <= 0.0; }),
		dyn_lights.end());
}
bool shading_option = true;      // shading enabled in the player options
bool pending_mission_switch = false;
bool dev_warp_pending = false;   // [mod] developer area: jump requested
int dev_warp_episode = 0;
int dev_warp_map = 0;
DevMenuState dev_state;
bool level_intro_pending = false;
bool autosave_pending = false;
double autosave_delay = 0.0;
int start_transition_theme = -1;   // mission chosen from the menu: start with the arrival trip

void update_lighting(double dt);
void compute_dark_areas();

std::map<int, SoundPtr> sfx_replacements;
std::vector<SoundPtr> footstep_sounds;
std::map<std::string, SoundPtr> named_sounds;
std::vector<SoundPtr> casing_sounds;
std::vector<std::string> music_paths;
std::map<int, SoundPtr> combat_cache;
constexpr int key_music_explore = 7000;
constexpr int key_music_combat = 7001;
double combat_mix = 0.0;          // 0 = exploration, 1 = combat

std::map<int, SoundPtr> music_cache;

int current_music_track = -1;

void ensure_mod_dir()
{
	if (!mod_dir.empty())
	{
		return;
	}

	auto base_path = SDL_GetBasePath();

	if (base_path != nullptr)
	{
		mod_dir = std::string{base_path} + "bstone_mod/";
		SDL_free(base_path);
	}
	else
	{
		mod_dir = "bstone_mod/";
	}
}

bool debug_enabled()
{
	static const auto is_enabled = SDL_getenv("BSTONE_MOD_DEBUG") != nullptr;
	return is_enabled;
}

std::FILE* debug_file()
{
#ifdef _WIN32
	constexpr auto null_device = "NUL";
#else
	constexpr auto null_device = "/dev/null";
#endif
	static auto file = std::fopen(SDL_getenv("BSTONE_MOD_DEBUG") ? SDL_getenv("BSTONE_MOD_DEBUG") : null_device, "w");
	return file != nullptr ? file : stderr;
}

void log_line(const std::string& text)
{
	std::fprintf(stderr, "[mod] %s\n", text.c_str());
}

bool file_exists(const std::string& path)
{
	auto file = open_file(path, "rb");

	if (file == nullptr)
	{
		return false;
	}

	std::fclose(file);
	return true;
}

// Resamples (linear) an interleaved stereo signal to "audio_rate".
SoundPtr make_sound(const float* data, int frames, int channels, int rate)
{
	if (data == nullptr || frames <= 0 || channels <= 0 || rate <= 0)
	{
		return nullptr;
	}

	auto sound = std::make_shared<Sound>();
	const auto ratio = static_cast<double>(rate) / static_cast<double>(audio_rate);
	const auto dst_frames = static_cast<int>(static_cast<double>(frames) / ratio);

	sound->frames = std::max(dst_frames, 1);
	sound->samples.resize(static_cast<std::size_t>(sound->frames) * 2);

	for (auto i = 0; i < sound->frames; ++i)
	{
		const auto src_pos = static_cast<double>(i) * ratio;
		const auto i0 = std::min(static_cast<int>(src_pos), frames - 1);
		const auto i1 = std::min(i0 + 1, frames - 1);
		const auto t = static_cast<float>(src_pos - i0);

		for (auto c = 0; c < 2; ++c)
		{
			const auto src_c = std::min(c, channels - 1);
			const auto a = data[(i0 * channels) + src_c];
			const auto b = data[(i1 * channels) + src_c];
			sound->samples[(static_cast<std::size_t>(i) * 2) + c] = a + ((b - a) * t);
		}
	}

	return sound;
}

SoundPtr load_ogg(const std::string& path)
{
	auto channels = 0;
	auto rate = 0;
	short* output = nullptr;

	auto bytes = std::vector<unsigned char>{};

	if (auto* file = open_file(path, "rb"))
	{
		std::fseek(file, 0, SEEK_END);
		bytes.resize(static_cast<std::size_t>(std::max(0L, std::ftell(file))));
		std::fseek(file, 0, SEEK_SET);
		bytes.resize(std::fread(bytes.data(), 1, bytes.size(), file));
		std::fclose(file);
	}

	const auto frames = bytes.empty() ? 0 : stb_vorbis_decode_memory(bytes.data(), static_cast<int>(bytes.size()), &channels, &rate, &output);

	if (frames <= 0 || output == nullptr)
	{
		if (output != nullptr)
		{
			std::free(output);
		}

		return nullptr;
	}

	std::vector<float> data(static_cast<std::size_t>(frames) * channels);

	for (std::size_t i = 0; i < data.size(); ++i)
	{
		data[i] = static_cast<float>(output[i]) / 32768.0F;
	}

	std::free(output);
	return make_sound(data.data(), frames, channels, rate);
}

SoundPtr load_wav(const std::string& path)
{
	SDL_AudioSpec spec{};
	Uint8* buffer = nullptr;
	Uint32 length = 0;

	if (SDL_LoadWAV(path.c_str(), &spec, &buffer, &length) == nullptr)
	{
		return nullptr;
	}

	SDL_AudioCVT cvt{};
	const auto build_result = SDL_BuildAudioCVT(&cvt, spec.format, spec.channels, spec.freq, AUDIO_F32SYS, spec.channels, spec.freq);

	if (build_result < 0)
	{
		SDL_FreeWAV(buffer);
		return nullptr;
	}

	std::vector<Uint8> converted(static_cast<std::size_t>(length) * static_cast<std::size_t>(cvt.len_mult));
	std::copy(buffer, buffer + length, converted.begin());
	SDL_FreeWAV(buffer);

	cvt.buf = converted.data();
	cvt.len = static_cast<int>(length);

	if (build_result > 0 && SDL_ConvertAudio(&cvt) != 0)
	{
		return nullptr;
	}

	const auto byte_count = build_result > 0 ? cvt.len_cvt : cvt.len;
	const auto channels = static_cast<int>(spec.channels);
	const auto frames = byte_count / static_cast<int>(sizeof(float) * channels);
	return make_sound(reinterpret_cast<const float*>(converted.data()), frames, channels, spec.freq);
}

SoundPtr load_sound(const std::string& base_path)
{
	if (file_exists(base_path + ".ogg"))
	{
		return load_ogg(base_path + ".ogg");
	}

	if (file_exists(base_path + ".wav"))
	{
		return load_wav(base_path + ".wav");
	}

	return nullptr;
}

std::vector<SoundPtr> load_numbered(const std::string& base_path)
{
	auto result = std::vector<SoundPtr>{};

	for (auto i = 1; i <= 16; ++i)
	{
		auto sound = load_sound(base_path + std::to_string(i));

		if (sound == nullptr)
		{
			break;
		}

		result.emplace_back(std::move(sound));
	}

	return result;
}

void audio_callback(void*, Uint8* stream, int length)
{
	auto out = reinterpret_cast<float*>(stream);
	const auto frames = length / static_cast<int>(sizeof(float) * 2);
	std::fill(out, out + (frames * 2), 0.0F);

	if (is_muted)
	{
		return;
	}

	const auto sg = sfx_gain.load();
	const auto mg = music_gain.load();
	const auto scene_paused = is_scene_paused.load();
	const auto music_paused = is_music_paused.load();

	for (auto& voice : voices)
	{
		if (voice.sound == nullptr)
		{
			continue;
		}

		if ((voice.group == VoiceGroup::scene && scene_paused) ||
			(voice.group == VoiceGroup::music && music_paused))
		{
			continue;
		}

		const auto group_gain = voice.group == VoiceGroup::music ? mg : sg;
		const auto gl = voice.left_gain * group_gain;
		const auto gr = voice.right_gain * group_gain;
		const auto& samples = voice.sound->samples;
		const auto sound_frames = voice.sound->frames;

		for (auto i = 0; i < frames; ++i)
		{
			if (voice.delay > 0)
			{
				--voice.delay;
				continue;
			}

			if (voice.position >= sound_frames)
			{
				if (!voice.is_looping)
				{
					voice.sound = nullptr;
					break;
				}

				voice.position = 0;
			}

			const auto index = static_cast<std::size_t>(voice.position) * 2;
			out[(i * 2) + 0] += samples[index + 0] * gl;
			out[(i * 2) + 1] += samples[index + 1] * gr;
			++voice.position;
		}
	}

	voices.erase(
		std::remove_if(voices.begin(), voices.end(), [](const Voice& v) { return v.sound == nullptr; }),
		voices.end());

	for (auto i = 0; i < frames * 2; ++i)
	{
		// Soft limiter to avoid distortion when many sounds play together.
		const auto x = out[i];
		out[i] = x / (1.0F + std::abs(x) * 0.25F);
	}
}

void add_voice(Voice voice)
{
	if (!audio_is_ready || voice.sound == nullptr)
	{
		return;
	}

	SDL_LockAudioDevice(audio_device);

	if (voice.key >= 0)
	{
		for (auto& other : voices)
		{
			if (other.key == voice.key)
			{
				other.sound = nullptr;
			}
		}
	}

	if (voices.size() < 64)
	{
		voices.emplace_back(std::move(voice));
	}

	SDL_UnlockAudioDevice(audio_device);
}

void stop_group(VoiceGroup group)
{
	if (!audio_is_ready)
	{
		return;
	}

	SDL_LockAudioDevice(audio_device);

	for (auto& voice : voices)
	{
		if (voice.group == group)
		{
			voice.sound = nullptr;
		}
	}

	SDL_UnlockAudioDevice(audio_device);
}

void play_named(const char* name, float gain = 0.8F, int delay_ms = 0)
{
	const auto it = named_sounds.find(name);

	if (it == named_sounds.cend())
	{
		return;
	}

	auto voice = Voice{};
	voice.sound = it->second;
	voice.group = VoiceGroup::scene;
	voice.left_gain = gain;
	voice.right_gain = gain;
	voice.delay = (audio_rate * delay_ms) / 1000;
	add_voice(std::move(voice));
}

// Key of the guard chat voices: one line at a time,
// and it can stop at once if either guard is alerted.
constexpr int key_patrol_chat = 7002;

void play_named_keyed(const char* name, float gain, int key)
{
	const auto it = named_sounds.find(name);

	if (it == named_sounds.cend())
	{
		return;
	}

	auto voice = Voice{};
	voice.sound = it->second;
	voice.group = VoiceGroup::scene;
	voice.left_gain = gain;
	voice.right_gain = gain;
	voice.key = key;
	add_voice(std::move(voice));
}

void stop_named_key(int key)
{
	if (!audio_is_ready)
	{
		return;
	}

	SDL_LockAudioDevice(audio_device);

	for (auto& voice : voices)
	{
		if (voice.key == key)
		{
			voice.sound = nullptr;
		}
	}

	SDL_UnlockAudioDevice(audio_device);
}

const SoundPtr& pick_random(const std::vector<SoundPtr>& sounds)
{
	return sounds[static_cast<std::size_t>(US_RndT()) % sounds.size()];
}

float random_unit()
{
	return static_cast<float>(US_RndT()) / 255.0F;
}

// ==========================================================================
// Gameplay state
// ==========================================================================

double regen_idle_seconds = 0.0;
double regen_accumulator = 0.0;

bool has_last_position = false;
double last_x = 0.0;
double last_y = 0.0;
double step_distance = 0.0;
bool step_is_left = false;

// ==========================================================================
// Shell casings (screen overlay)
// ==========================================================================

struct Casing
{
	double x;
	double y;
	double vx;
	double vy;
	double age;
	int spin;
};

std::vector<Casing> casings;
std::vector<int> drawn_pixels; // offsets in the UI buffer drawn in the previous frame

std::uint8_t color_brass_light = 0;
std::uint8_t color_brass = 0;
std::uint8_t color_brass_dark = 0;
bool colors_ready = false;

std::uint8_t nearest_color(int r, int g, int b)
{
	auto best = 0;
	auto best_distance = 1 << 30;

	for (auto i = 1; i < 256; ++i)
	{
		const auto pr = vgapal[(i * 3) + 0] * 4;
		const auto pg = vgapal[(i * 3) + 1] * 4;
		const auto pb = vgapal[(i * 3) + 2] * 4;
		const auto distance = ((pr - r) * (pr - r) * 3) + ((pg - g) * (pg - g) * 4) + ((pb - b) * (pb - b) * 2);

		if (distance < best_distance)
		{
			best_distance = distance;
			best = i;
		}
	}

	return static_cast<std::uint8_t>(best);
}

void ensure_colors()
{
	if (colors_ready)
	{
		return;
	}

	color_brass_light = nearest_color(250, 220, 120);
	color_brass = nearest_color(205, 160, 60);
	color_brass_dark = nearest_color(120, 85, 25);
	colors_ready = true;
}

void plot(int x, int y, std::uint8_t color)
{
	if (x < 0 || x >= vga_ref_width || y < ref_3d_view_top_y || y > ref_3d_view_bottom_y)
	{
		return;
	}

	VL_Plot(x, y, color, false);
	drawn_pixels.emplace_back((y * vga_ref_width) + x);
}

void erase_previous_overlay()
{
	for (const auto offset : drawn_pixels)
	{
		const auto x = offset % vga_ref_width;
		const auto y = offset / vga_ref_width;
		VL_Plot(x, y, 0, true);
	}

	drawn_pixels.clear();
}

// ==========================================================================
// Mod weapons
// ==========================================================================

struct Sprite
{
	int w = 0;
	int h = 0;
	std::vector<std::uint8_t> px; // palette indices, 0 = transparent
};

std::map<std::string, Sprite> sprites;
bool sprites_loaded = false;

// prefix of the redrawn sprites for the game weapons
const char* engine_weapon_prefix(int weapon)
{
	switch (weapon)
	{
		case wp_autocharge: return "pistol";
		case wp_pistol: return "sfp";
		case wp_burst_rifle: return "rifle";
		case wp_ion_cannon: return "ion";
		case wp_grenade: return "pdu";
		default: return nullptr;
	}
}

const Sprite* get_sprite(const std::string& name)
{
	static std::map<std::string, bool> tried;
	const auto found = sprites.find(name);

	if (found != sprites.cend())
	{
		return &found->second;
	}

	if (tried[name])
	{
		return nullptr;
	}

	tried[name] = true;
	ensure_mod_dir();
	const auto path = mod_dir + "gfx/" + name + ".bsm";
	auto file = open_file(path, "rb");

	if (file == nullptr)
	{
		return nullptr;
	}

	char magic[4]{};
	std::uint16_t size[2]{};
	auto sprite = Sprite{};
	const Sprite* result = nullptr;

	if (std::fread(magic, 1, 4, file) == 4 &&
		std::string(magic, 4) == "BSM1" &&
		std::fread(size, 2, 2, file) == 2 &&
		size[0] > 0 && size[0] <= 320 && size[1] > 0 && size[1] <= 200)
	{
		sprite.w = size[0];
		sprite.h = size[1];
		sprite.px.resize(static_cast<std::size_t>(sprite.w * sprite.h));

		if (std::fread(sprite.px.data(), 1, sprite.px.size(), file) == sprite.px.size())
		{
			sprites[name] = std::move(sprite);
			result = &sprites[name];
		}
	}

	std::fclose(file);
	return result;
}

// Draws a sprite with its bottom edge at "bottom_y" and centred on
// "center_x" (320x200 coordinates). scale = size of one sprite pixel.
void draw_weapon_sprite(const Sprite& sprite, int center_x, int bottom_y, int scale = 1)
{
	const auto x0 = center_x - ((sprite.w * scale) / 2);
	const auto y0 = bottom_y - (sprite.h * scale);

	for (auto y = 0; y < sprite.h; ++y)
	{
		for (auto x = 0; x < sprite.w; ++x)
		{
			const auto color = sprite.px[static_cast<std::size_t>((y * sprite.w) + x)];

			if (color == 0)
			{
				continue;
			}

			for (auto sy = 0; sy < scale; ++sy)
			{
				for (auto sx = 0; sx < scale; ++sx)
				{
					plot(x0 + (x * scale) + sx, y0 + (y * scale) + sy, color);
				}
			}
		}
	}
}

enum class ModWeapon
{
	none,
	knife,
	crossbow,
	grenade,
	shotgun,
	railgun,
	rotary,
};

ModWeapon mod_weapon = ModWeapon::none;
double weapon_time = 0.0;      // time since the attack started (< 0 = idle)
bool weapon_hit_done = false;
double draw_progress = 1.0;    // draw animation (0 -> 1)
int crossbow_bolts = 20;
int grenades = 3;

// powerful weapons and upgrades (shop)
int credits = 0;
int dossier_mask = 0;          // [mod] pieces of the Goldfire dossier (one bit per mission)
int briefed_episode = -1;      // briefing already shown in this session
bool has_shotgun = false;
bool has_railgun = false;
bool has_rotary = false;         // Goldfire's rotary cannon: found in the villa
double rotary_spin = 0.0;        // 0 = still, 1 = full speed
double rotary_phase = 0.0;       // barrel turns, for the animation
bool has_big_mag = false;
bool has_armor = false;
double rail_beam = 0.0;          // time left for the visible beam

// --------------------------------------------------------------------------
// Magazine of the silenced pistol (15 shots, then a magazine change)
// --------------------------------------------------------------------------

int pistol_mag_capacity()
{
	return has_big_mag ? 25 : 15;
}

constexpr double pistol_reload_duration = 1.45; // animation times
constexpr double pistol_reload_speed = 1.7;    // ... played faster: 0.85 s
int pistol_rounds = 15;
double pistol_reload_t = -1.0;    // < 0 = not reloading

// [mod] high definition weapon (full view): frame and offset to draw in the HD layer
std::string hd_gun_frame;
double hd_gun_dx = 0.0;   // reference pixels (1920x1080 screen)
double hd_gun_dy = 0.0;
bool hd_gun_active = false;
bool hd_weapon_ready(const std::string& prefix);
std::string hd_weapon_frame(const std::string& prefix, bool& is_hidden);
std::string floor_display_name();

FloorReport floor_report;
int pistol_reload_events = 0;     // bits: 1 = ejected, 2 = inserted, 4 = slide
double empty_mag_y = 0.0;
double empty_mag_vy = 0.0;
bool empty_mag_active = false;
Sprite mag_full;
Sprite mag_empty;

void build_mag_sprites()
{
	if (!mag_full.px.empty())
	{
		return;
	}

	const auto dark = nearest_color(38, 40, 46);
	const auto mid = nearest_color(70, 74, 82);
	const auto light = nearest_color(120, 124, 134);
	const auto brass = nearest_color(205, 160, 60);
	const auto brass_light = nearest_color(250, 220, 120);

	for (auto* m : {&mag_full, &mag_empty})
	{
		m->w = 7;
		m->h = 14;
		m->px.assign(static_cast<std::size_t>(m->w * m->h), 0);

		for (auto y = 0; y < m->h; ++y)
		{
			for (auto x = 0; x < m->w; ++x)
			{
				auto c = x == 0 ? light : (x == m->w - 1 ? dark : mid);

				if (y == m->h - 1 || y == m->h - 2)
				{
					c = y == m->h - 1 ? dark : light; // base plate
				}

				if (y < 2)
				{
					if (m == &mag_full)
					{
						c = (x >= 2 && x <= 4) ? (y == 0 ? brass_light : brass) : 0; // cartridge on top
					}
					else
					{
						c = (x == 0 || x == m->w - 1) ? mid : 0; // empty lips
					}
				}

				m->px[static_cast<std::size_t>((y * m->w) + x)] = c;
			}
		}
	}
}

void draw_sprite_clipped(const Sprite& sprite, int center_x, int bottom_y, int min_y)
{
	const auto x0 = center_x - (sprite.w / 2);
	const auto y0 = bottom_y - sprite.h;

	for (auto y = 0; y < sprite.h; ++y)
	{
		if (y0 + y < min_y)
		{
			continue;
		}

		for (auto x = 0; x < sprite.w; ++x)
		{
			const auto color = sprite.px[static_cast<std::size_t>((y * sprite.w) + x)];

			if (color != 0)
			{
				plot(x0 + x, y0 + y, color);
			}
		}
	}
}

void start_pistol_reload()
{
	if (pistol_reload_t >= 0.0)
	{
		return;
	}

	pistol_reload_t = 0.0;
	pistol_reload_events = 0;
}

void cancel_pistol_reload()
{
	if (pistol_reload_t >= 0.0)
	{
		pistol_reload_t = -1.0;
		gamestate.weapon_wait = 0;
	}
}

// pistol lift during the magazine change (pixels, negative = up)
int pistol_reload_lift()
{
	const auto t = pistol_reload_t;

	if (t < 0.0)
	{
		return 0;
	}

	const auto up = -16.0;

	if (t < 0.2)
	{
		return static_cast<int>(up * (t / 0.2));
	}

	if (t < 1.1)
	{
		return static_cast<int>(up);
	}

	return static_cast<int>(up * (1.0 - std::min(1.0, (t - 1.1) / 0.3)));
}

void update_pistol_reload(double dt)
{
	if (gamestate.weapon != wp_autocharge || mod_weapon != ModWeapon::none)
	{
		cancel_pistol_reload();
		empty_mag_active = false;
		return;
	}

	// R key: manual reload
	static auto was_r_down = false;
	const auto is_r_down = Keyboard[ScanCode::sc_r] && !Keyboard[ScanCode::sc_backspace];

	if (is_r_down && !was_r_down && pistol_rounds < pistol_mag_capacity())
	{
		start_pistol_reload();
	}

	was_r_down = is_r_down;

	if (empty_mag_active)
	{
		empty_mag_vy += 900.0 * dt;
		empty_mag_y += empty_mag_vy * dt;

		if (empty_mag_y > 60.0)
		{
			empty_mag_active = false;
		}
	}

	if (pistol_reload_t < 0.0)
	{
		return;
	}

	pistol_reload_t += dt * pistol_reload_speed;

	// no shots until it is finished (the indicator shows WAIT)
	gamestate.weapon_wait = 20;

	if (pistol_reload_t >= 0.22 && (pistol_reload_events & 1) == 0)
	{
		pistol_reload_events |= 1;
		empty_mag_active = true;
		empty_mag_y = 0.0;
		empty_mag_vy = 40.0;
		play_named("reload_out", 0.7F);
	}

	if (pistol_reload_t >= 0.82 && (pistol_reload_events & 2) == 0)
	{
		pistol_reload_events |= 2;
		pistol_rounds = pistol_mag_capacity();
		play_named("reload_in", 0.75F);
	}

	if (pistol_reload_t >= 0.98 && (pistol_reload_events & 4) == 0)
	{
		pistol_reload_events |= 4;
		play_named("reload_rack", 0.7F);
	}

	if (pistol_reload_t >= pistol_reload_duration)
	{
		pistol_reload_t = -1.0;
		gamestate.weapon_wait = 0;
	}
}

void draw_pistol_extras(int pistol_bottom_y)
{
	const auto grip_y = pistol_bottom_y - 1;
	const auto mag_x = ref_center_x + 1;

	if (empty_mag_active)
	{
		draw_sprite_clipped(mag_empty, mag_x, grip_y + mag_empty.h + static_cast<int>(empty_mag_y), grip_y + 1);
	}

	const auto t = pistol_reload_t;

	if (t >= 0.45 && t < 0.82)
	{
		// full magazine sliding up into the grip
		const auto k = (t - 0.45) / 0.37;
		const auto depth = static_cast<int>((1.0 - k) * 34.0);
		draw_sprite_clipped(mag_full, mag_x, grip_y + mag_full.h + depth - 2, grip_y + 1);
	}

	if (bstone_mod::fullview_active())
	{
		return; // the HD interface shows the shots
	}

	// shots left: small cartridges at the bottom right
	const auto brass = nearest_color(205, 160, 60);
	const auto brass_light = nearest_color(250, 220, 120);
	const auto empty = nearest_color(50, 52, 58);
	const auto base_x = vga_ref_width - 8 - (pistol_mag_capacity() * 3);
	const auto base_y = ref_3d_view_bottom_y - 3;

	for (auto i = 0; i < pistol_mag_capacity(); ++i)
	{
		const auto full = i < pistol_rounds;
		const auto x = base_x + (i * 3);

		for (auto y = 0; y < 5; ++y)
		{
			plot(x, base_y - y, full ? (y >= 3 ? brass_light : brass) : empty);
			plot(x + 1, base_y - y, full ? brass : empty);
		}
	}
}
constexpr int max_grenades = 9;
int ammo_pickups = 0;
constexpr double grenade_duration = 0.66;
constexpr double grenade_release_time = 0.36;   // the pin comes out first
constexpr int crossbow_max_bolts = 40;
double bob_phase = 0.0;
double bob_amount = 0.0;
double weapon_sway_x = 0.0;
double sway_last_angle = 0.0;
bool weapon_icon_drawn = false;

constexpr double knife_duration = 0.30;
constexpr double knife_hit_time = 0.12;
constexpr double crossbow_fired_time = 0.14;
constexpr double crossbow_reload_time = 0.70;
constexpr double shotgun_speed = 1.5;      // the animation lasts 0.75 s: this gives one shot every 0.5
constexpr double rail_speed = 1.55;        // da 1,5 a 0,97 s
constexpr double rotary_rate = 20.0;       // shots per second (was 13)

bool weapon_buttons_pressed(int first, int last)
{
	for (auto i = first; i <= last; ++i)
	{
		if (buttonstate[i] && !buttonheld[i])
		{
			return true;
		}
	}

	return false;
}

void select_mod_weapon(ModWeapon weapon)
{
	if (mod_weapon == weapon)
	{
		return;
	}

	mod_weapon = weapon;
	weapon_time = -1.0;
	draw_progress = 0.0;
	weapon_icon_drawn = false;

	if (weapon == ModWeapon::none)
	{
		DrawWeapon(); // redraws the original icon in the status bar
	}
	else
	{
		play_named("weapon_draw", 0.55F);
	}
}

// --------------------------------------------------------------------------
// Quick selection and weapon strip
// --------------------------------------------------------------------------

// weapons as numbers: 0..4 the engine ones, 100 + slot the mod ones (as in cycle_weapon)
int last_weapon_id = 0;        // weapon held in the previous frame
int previous_weapon_id = -1;   // the previous one, to go back to it
int grenade_return_id = -1;    // grenade thrown on the fly: weapon to go back to
double weapon_strip_at = -10.0;
bool quick_draw = false;       // the pistol is drawn faster

int current_weapon_id()
{
	const auto slot = bstone_mod::active_weapon_slot();
	return slot >= 0 ? 100 + slot : static_cast<int>(gamestate.weapon);
}

void set_engine_weapon(int w)
{
	select_mod_weapon(ModWeapon::none);

	if (gamestate.weapon != w)
	{
		gamestate.weapon = static_cast<std::int8_t>(w);
		gamestate.chosenweapon = static_cast<std::int8_t>(w);
		draw_progress = 0.0;
		DrawWeapon();
	}
}

bool weapon_id_usable(int id)
{
	if (id >= 100)
	{
		return bstone_mod::weapon_slot_available(id - 100);
	}

	return id >= 0 && (gamestate.weapons & gamestate.useable_weapons & (1 << id)) != 0;
}

void set_weapon_id(int id)
{
	if (!weapon_id_usable(id))
	{
		id = wp_autocharge;
	}

	if (id >= 100)
	{
		bstone_mod::select_weapon_slot(id - 100);
	}
	else
	{
		set_engine_weapon(id);
	}
}

// empty magazine: the silenced pistol comes up by itself
bool switch_to_pistol()
{
	if (!gp_auto_pistol() || current_weapon_id() == wp_autocharge)
	{
		return false;
	}

	set_engine_weapon(wp_autocharge);
	quick_draw = true;
	weapon_strip_at = SDL_GetTicks() / 1000.0;
	log_line("empty magazine: switching to the pistol");
	return true;
}

void knife_strike()
{
	auto* target = bstone_mod_find_target(1.6);

	if (target == nullptr)
	{
		return;
	}

	const auto is_unaware = (target->flags & FL_ATTACKMODE) == 0;
	// from behind it is lethal; in a fight it hurts but does not always kill
	const auto damage = is_unaware ? 400 : 35 + (US_RndT() % 40);
	play_named("knife_hit", 0.8F);
	DamageActor(target, static_cast<std::uint16_t>(damage), player);
}

void crossbow_shoot()
{
	auto* target = bstone_mod_find_target(40.0);

	if (target == nullptr)
	{
		return;
	}

	const auto dx = std::abs(target->tilex - player->tilex);
	const auto dy = std::abs(target->tiley - player->tiley);
	const auto distance = dx > dy ? dx : dy;

	// accurate up to 8 tiles, then less and less
	if (distance > 8 && (US_RndT() % 24) < (distance - 8))
	{
		return;
	}

	const auto is_unaware = (target->flags & FL_ATTACKMODE) == 0;
	const auto damage = is_unaware ? 300 : 70 + (US_RndT() % 50);
	DamageActor(target, static_cast<std::uint16_t>(damage), player);
}

// Pulse shotgun: spread of pellets, devastating at close range
void shotgun_blast()
{
	objtype* targets[8];
	const auto count = bstone_mod_find_targets(10.0, 0.45, 0.16, targets, 8);

	for (auto i = 0; i < count; ++i)
	{
		const auto d = std::hypot(targets[i]->x - player->x, targets[i]->y - player->y);
		const auto damage = std::max(25, static_cast<int>(150.0 * (1.0 - (d / 11.0))) + (US_RndT() % 30));
		DamageActor(targets[i], static_cast<std::uint16_t>(damage), player);
	}

	if (count == 0)
	{
		on_shot_missed();
	}

	bstone_mod_alert_noise();
}

// Rail gun: the beam goes through every enemy on the line of fire
void rotary_shot()
{
	objtype* targets[1];
	// dense, slightly wide burst: hits the first enemy near the sight, full damage at any range
	const auto count = bstone_mod_find_targets(34.0, 0.42, 0.012, targets, 1);

	if (count > 0)
	{
		const auto d = std::hypot(targets[0]->x - player->x, targets[0]->y - player->y);
		DamageActor(targets[0], static_cast<std::uint16_t>((d < 14.0 ? 34 : 24) + (US_RndT() % 16)), player);
	}
	else
	{
		on_shot_missed();
	}

	bstone_mod_alert_noise();
}

void rail_shot()
{
	objtype* targets[16];
	const auto count = bstone_mod_find_targets(48.0, 0.55, 0.0, targets, 16);

	for (auto i = 0; i < count; ++i)
	{
		DamageActor(targets[i], static_cast<std::uint16_t>(240 + (US_RndT() % 60)), player);
	}

	on_shot_missed(); // sparks on the far wall
	bstone_mod_alert_noise();
}


// 3x5 font for the number of bolts in the status bar.
const char* const digit_font[10] = {
	"111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
	"111100111001111", "111100111101111", "111001010010010", "111101111101111", "111101111001111",
};

// ==========================================================================
// Ammo per weapon: every weapon has its own magazine and reserve.
// Magazines are found in the levels (in place of the old "charge packs")
// and dropped by enemies. The silenced pistol keeps infinite shots.
// ==========================================================================

enum AmmoKind
{
	ak_sfp,
	ak_rifle,
	ak_ion,
	ak_pdu,
	ak_shells,
	ak_rail,
	ak_rotary,
	ak_count,
};

struct AmmoDef
{
	const char* label;     // message shown when collected
	const char* unit;      // unit in the message
	const char* prefix;    // weapon sprite (for the reload animation)
	int capacity;          // shots in the magazine
	int reserve_max;       // maximum shots in reserve
	double reload;         // reload time (s)
};

const AmmoDef ammo_defs[ak_count] = {
	{"SFP MAGAZINE", "ROUNDS", "sfp", 12, 72, 0.80},
	{"RIFLE MAGAZINE", "ROUNDS", "rifle", 30, 180, 0.95},
	{"ION CELL", "CHARGES", "ion", 20, 100, 1.00},
	{"PLASMA CANISTER", "SHOTS", "pdu", 3, 15, 1.20},
	{"SHOTGUN SHELLS", "SHELLS", "shotgun", 8, 40, 0.24},
	{"RAIL CELL", "CHARGES", "rail", 4, 16, 1.05},
	{"CANNON BELT", "ROUNDS", "rotary", 120, 480, 1.40},
};

int ammo_mag[ak_count]{};
int ammo_reserve[ak_count]{};

// pickups: 0..5 as AmmoKind, 6 = bolts, 7 = grenades
constexpr int pickup_kind_count = 8;
constexpr int pickup_bolts = 6;
constexpr int pickup_grenades = 7;
constexpr int pickup_sprite_first = 927;

int engine_weapon_kind(int weapon)
{
	switch (weapon)
	{
		case wp_pistol: return ak_sfp;
		case wp_burst_rifle: return ak_rifle;
		case wp_ion_cannon: return ak_ion;
		case wp_grenade: return ak_pdu;
		default: return -1;
	}
}

int kind_engine_weapon(int kind)
{
	switch (kind)
	{
		case ak_sfp: return wp_pistol;
		case ak_rifle: return wp_burst_rifle;
		case ak_ion: return wp_ion_cannon;
		case ak_pdu: return wp_grenade;
		default: return -1;
	}
}

bool kind_owned(int kind)
{
	if (kind == ak_shells)
	{
		return has_shotgun;
	}

	if (kind == ak_rail)
	{
		return has_railgun;
	}

	if (kind == ak_rotary)
	{
		return has_rotary;
	}

	if (kind >= ak_count)
	{
		return true; // bolts and grenades
	}

	const auto w = kind_engine_weapon(kind);
	return w >= 0 && (gamestate.weapons & (1 << w)) != 0;
}

int current_ammo_kind()
{
	if (mod_weapon == ModWeapon::shotgun)
	{
		return ak_shells;
	}

	if (mod_weapon == ModWeapon::railgun)
	{
		return ak_rail;
	}

	if (mod_weapon == ModWeapon::rotary)
	{
		return ak_rotary;
	}

	if (mod_weapon != ModWeapon::none)
	{
		return -1;
	}

	return engine_weapon_kind(gamestate.weapon);
}

// --- reload --------------------------------------------------------------

struct ReloadInfo
{
	int dx = 0;      // magazine centre relative to the weapon centre
	int dyb = 0;     // bottom of the magazine above the bottom of the sprite
	int clip = 0;    // row (from the sprite bottom) above which the magazine is inside the weapon
	double dir_x = 0.0; // direction in which the magazine leaves on screen
	double dir_y = 1.0;
	bool ok = false;
};

std::map<std::string, ReloadInfo> reload_infos;
bool reload_infos_loaded = false;

const ReloadInfo* reload_info(const std::string& prefix)
{
	if (!reload_infos_loaded)
	{
		reload_infos_loaded = true;
		ensure_mod_dir();
		auto file = open_file((mod_dir + "gfx/reload.txt"), "rb");

		if (file != nullptr)
		{
			char name[32]{};
			auto info = ReloadInfo{};
			int dir[2]{};

			while (std::fscanf(file, "%31s %d %d %d %d %d", name, &info.dx, &info.dyb, &info.clip, &dir[0], &dir[1]) == 6)
			{
				info.dir_x = dir[0] / 100.0;
				info.dir_y = dir[1] / 100.0;
				info.ok = true;
				reload_infos[name] = info;
			}

			std::fclose(file);
		}
	}

	const auto it = reload_infos.find(prefix);
	return it != reload_infos.cend() ? &it->second : nullptr;
}

int reload_kind = -1;
double reload_t = -1.0;
int reload_events = 0;
double old_mag_y = 0.0;
double old_mag_vy = 0.0;
bool old_mag_falling = false;

bool weapon_reloading()
{
	return reload_t >= 0.0;
}

void sync_engine_ammo_now()
{
	const auto kind = engine_weapon_kind(gamestate.weapon);

	if (kind >= 0)
	{
		gamestate.ammo = static_cast<std::int16_t>(ammo_mag[kind]);
	}
}

bool start_reload(int kind)
{
	if (kind < 0 || kind >= ak_count || reload_t >= 0.0)
	{
		return false;
	}

	if (ammo_mag[kind] >= ammo_defs[kind].capacity || ammo_reserve[kind] <= 0)
	{
		return false;
	}

	reload_kind = kind;
	reload_t = 0.0;
	reload_events = 0;
	old_mag_falling = false;
	return true;
}

void cancel_reload()
{
	reload_t = -1.0;
	reload_kind = -1;
	old_mag_falling = false;
}

void refill_from_reserve(int kind, int max_rounds)
{
	const auto need = std::min(max_rounds, ammo_defs[kind].capacity - ammo_mag[kind]);
	const auto take = std::max(0, std::min(need, ammo_reserve[kind]));
	ammo_mag[kind] += take;
	ammo_reserve[kind] -= take;

	if (engine_weapon_kind(gamestate.weapon) == kind)
	{
		gamestate.ammo = static_cast<std::int16_t>(ammo_mag[kind]);
	}

	ComputeAvailWeapons();
	weapon_icon_drawn = false;
}

void update_reload(double dt)
{
	if (old_mag_falling)
	{
		old_mag_vy += 700.0 * dt;
		old_mag_y += old_mag_vy * dt;

		if (old_mag_y > 90.0)
		{
			old_mag_falling = false;
		}
	}

	if (reload_t < 0.0)
	{
		return;
	}

	if (current_ammo_kind() != reload_kind)
	{
		cancel_reload(); // weapon change: the reload is interrupted
		return;
	}

	reload_t += dt;
	const auto kind = reload_kind;
	const auto& def = ammo_defs[kind];

	if (kind == ak_shells)
	{
		// shotgun: one shell at a time, you can fire at any moment
		const auto per_shell = def.reload;
		const auto inserted = static_cast<int>((reload_t - 0.25) / per_shell);

		while (reload_events < inserted && ammo_mag[kind] < def.capacity && ammo_reserve[kind] > 0)
		{
			++reload_events;
			refill_from_reserve(kind, 1);
			play_named("reload_in", 0.45F);
		}

		if (ammo_mag[kind] >= def.capacity || ammo_reserve[kind] <= 0)
		{
			if (reload_t >= 0.25 + (reload_events * per_shell) + 0.15)
			{
				play_named("shotgun_pump", 0.55F);
				cancel_reload();
			}
		}

		return;
	}

	const auto d = def.reload;

	if (reload_t >= 0.15 * d && (reload_events & 1) == 0)
	{
		reload_events |= 1;
		old_mag_falling = true;
		old_mag_y = 0.0;
		old_mag_vy = 30.0;
		play_named("reload_out", 0.7F);
	}

	if (reload_t >= 0.75 * d && (reload_events & 2) == 0)
	{
		reload_events |= 2;
		refill_from_reserve(kind, 1000);
		play_named("reload_in", 0.75F);
	}

	if (reload_t >= 0.86 * d && (reload_events & 4) == 0)
	{
		reload_events |= 4;

		if (kind == ak_ion || kind == ak_rail || kind == ak_pdu)
		{
			play_named("rail_charge", 0.35F);
		}
		else
		{
			play_named("reload_rack", 0.7F);
		}
	}

	if (reload_t >= d)
	{
		cancel_reload();
	}
}

// weapon pose while reloading:
//   0 = normal, 1 = tilted with the magazine, 2 = tilted without magazine
// the weapon goes down, comes back tilted, then straightens
void reload_offsets(int& ox, int& oy, int& pose, double& mag_depth, bool& mag_visible)
{
	ox = 0;
	oy = 0;
	pose = 0;
	mag_visible = false;
	mag_depth = 0.0;

	if (reload_t < 0.0 || reload_kind < 0)
	{
		return;
	}

	if (reload_kind == ak_shells)
	{
		pose = reload_t < 0.12 ? 0 : 1;
		oy = reload_t < 0.12 ? static_cast<int>((reload_t / 0.12) * 30.0) : 0;
		const auto per_shell = ammo_defs[ak_shells].reload;
		const auto local = std::fmod(std::max(0.0, reload_t - 0.25), per_shell) / per_shell;
		mag_visible = reload_t >= 0.25 && ammo_mag[ak_shells] < ammo_defs[ak_shells].capacity && ammo_reserve[ak_shells] > 0;
		mag_depth = (1.0 - std::min(1.0, local * 1.4)) * 22.0;
		return;
	}

	const auto k = reload_t / ammo_defs[reload_kind].reload;

	if (k < 0.08)
	{
		pose = 0;
		oy = static_cast<int>((k / 0.08) * 45.0);           // straight weapon down
	}
	else if (k < 0.16)
	{
		pose = 1;
		oy = static_cast<int>((1.0 - ((k - 0.08) / 0.08)) * 45.0); // tilted weapon up
	}
	else if (k < 0.86)
	{
		pose = (k >= 0.2 && k < 0.75) ? 2 : 1;
		oy = static_cast<int>(std::sin(k * 40.0) * 0.8);     // slight hand tremor
	}
	else if (k < 0.93)
	{
		pose = 1;
		oy = static_cast<int>(((k - 0.86) / 0.07) * 45.0);
	}
	else
	{
		pose = 0;
		oy = static_cast<int>((1.0 - ((k - 0.93) / 0.07)) * 45.0);
	}

	if (k >= 0.45 && k < 0.75)
	{
		mag_visible = true;
		mag_depth = (1.0 - ((k - 0.45) / 0.30)) * 36.0;
	}
}

// --- pickups ---------------------------------------------------------------

int choose_pickup_kind()
{
	static const int base[pickup_kind_count] = {20, 24, 12, 6, 10, 4, 14, 10};
	int weights[pickup_kind_count]{};
	auto total = 0;

	for (auto i = 0; i < pickup_kind_count; ++i)
	{
		weights[i] = base[i] * (i >= pickup_bolts || kind_owned(i) ? 3 : 1);
		total += weights[i];
	}

	auto r = static_cast<int>((static_cast<unsigned>(US_RndT()) * 256U + static_cast<unsigned>(US_RndT())) % static_cast<unsigned>(total));

	for (auto i = 0; i < pickup_kind_count; ++i)
	{
		if (r < weights[i])
		{
			return i;
		}

		r -= weights[i];
	}

	return ak_rifle;
}

void retype_ammo_statics()
{
	for (auto sp = statobjlist.data(); sp != laststatobj; ++sp)
	{
		if (sp->shapenum == -1)
		{
			continue;
		}

		if ((sp->itemnumber == bo_clip || sp->itemnumber == bo_clip2) &&
			(sp->shapenum == SPR_STAT_26 || sp->shapenum == SPR_STAT_31))
		{
			sp->shapenum = static_cast<std::int16_t>(pickup_sprite_first + choose_pickup_kind());
		}
	}
}

void set_pickup_message(const char* label, int amount, const char* unit)
{
	bonus_msg7 = "^SH006^FC57\r     AMMO:\r^FCA6 ";
	bonus_msg7 += label;
	bonus_msg7 += "\r   +" + std::to_string(amount) + " " + unit;
}

int give_pickup(int kind, bool small)
{
	if (kind == pickup_bolts)
	{
		if (crossbow_bolts >= crossbow_max_bolts)
		{
			return 0;
		}

		const auto n = small ? 3 : 6;
		crossbow_bolts = std::min(crossbow_max_bolts, crossbow_bolts + n);
		set_pickup_message("CROSSBOW BOLTS", n, "BOLTS");
		weapon_icon_drawn = false;
		return 1;
	}

	if (kind == pickup_grenades)
	{
		if (grenades >= max_grenades)
		{
			return 0;
		}

		const auto n = small ? 1 : 2;
		grenades = std::min(max_grenades, grenades + n);
		set_pickup_message("HAND GRENADES", n, "GRENADES");
		weapon_icon_drawn = false;
		return 1;
	}

	const auto& def = ammo_defs[kind];

	if (ammo_reserve[kind] >= def.reserve_max)
	{
		return 0;
	}

	const auto n = small ? std::max(1, (def.capacity + 1) / 2) : def.capacity;
	ammo_reserve[kind] = std::min(def.reserve_max, ammo_reserve[kind] + n);
	set_pickup_message(def.label, n, def.unit);
	ComputeAvailWeapons();
	weapon_icon_drawn = false;

	// empty weapon: automatic reload as soon as a magazine is collected
	if (current_ammo_kind() == kind && ammo_mag[kind] == 0)
	{
		start_reload(kind);
	}

	return 1;
}

// --- ammo indicator (bottom right of the view) -----------

void draw_digits(const std::string& text, int x, int y, std::uint8_t color, int scale)
{
	for (std::size_t i = 0; i < text.size(); ++i)
	{
		const auto ch = text[i];

		for (auto gy = 0; gy < 5; ++gy)
		{
			for (auto gx = 0; gx < 3; ++gx)
			{
				auto on = false;

				if (ch >= '0' && ch <= '9')
				{
					on = digit_font[ch - '0'][(gy * 3) + gx] == '1';
				}
				else if (ch == '/')
				{
					on = (gx == 2 && gy <= 1) || (gx == 1 && gy == 2) || (gx == 0 && gy >= 3);
				}

				if (!on)
				{
					continue;
				}

				for (auto sy = 0; sy < scale; ++sy)
				{
					for (auto sx = 0; sx < scale; ++sx)
					{
						plot(x + (static_cast<int>(i) * 4 * scale) + (gx * scale) + sx, y + (gy * scale) + sy, color);
					}
				}
			}
		}
	}
}

void draw_ammo_counter()
{
	if (bstone_mod::fullview_active())
	{
		return; // replaced by the HD interface
	}

	const auto kind = current_ammo_kind();

	if (kind < 0)
	{
		return;
	}

	ensure_colors();
	const auto mag = std::to_string(ammo_mag[kind]);
	const auto res = "/" + std::to_string(ammo_reserve[kind]);
	const auto right = vga_ref_width - 6;
	const auto y = ref_3d_view_bottom_y - 13;
	const auto res_w = static_cast<int>(res.size()) * 4;
	const auto mag_w = static_cast<int>(mag.size()) * 8;
	const auto shadow = nearest_color(10, 10, 12);
	const auto low = ammo_mag[kind] <= std::max(1, ammo_defs[kind].capacity / 4);
	const auto mag_color = low ? nearest_color(255, 90, 60) : color_brass_light;
	const auto res_color = nearest_color(170, 175, 185);

	draw_digits(res, right - res_w + 1, y + 6, shadow, 1);
	draw_digits(res, right - res_w, y + 5, res_color, 1);
	draw_digits(mag, right - res_w - mag_w - 1, y + 1, shadow, 2);
	draw_digits(mag, right - res_w - mag_w - 2, y, mag_color, 2);

	if (ammo_mag[kind] == 0 && ammo_reserve[kind] == 0)
	{
		// no shots left: blinks
		if ((SDL_GetTicks() / 300) % 2 == 0)
		{
			draw_digits("0", right - res_w - 10, y, nearest_color(255, 40, 30), 2);
		}
	}
}

// --- synchronisation with the counter of the original engine -----------------
//     gamestate.ammo = shots in the magazine of the original weapon in hand

int synced_weapon = -2;
int synced_ammo = 0;

void sync_engine_ammo()
{
	if (!bstone_mod_is_aog())
	{
		return;
	}

	const auto w = static_cast<int>(gamestate.weapon);

	if (w != synced_weapon)
	{
		const auto old_kind = engine_weapon_kind(synced_weapon);

		if (old_kind >= 0)
		{
			ammo_mag[old_kind] = synced_ammo;
		}

		synced_weapon = w;
		const auto kind = engine_weapon_kind(w);

		if (kind >= 0)
		{
			gamestate.ammo = static_cast<std::int16_t>(ammo_mag[kind]);
		}

		ComputeAvailWeapons();
	}
	else
	{
		const auto kind = engine_weapon_kind(w);

		if (kind >= 0)
		{
			ammo_mag[kind] = std::max(0, static_cast<int>(gamestate.ammo));
		}
	}

	if (w == wp_autocharge && mod_weapon == ModWeapon::none)
	{
		gamestate.ammo = static_cast<std::int16_t>(std::max(1, pistol_rounds)); // status bar indicator
	}

	synced_ammo = gamestate.ammo;
}

void update_mod_weapons(double dt, double moved)
{
	if (!bstone_mod_is_aog())
	{
		return;
	}

	// selection: key 6 = knife, key 7 = crossbow (free in Aliens of Gold)
	static auto was_key_7_down = false;
	const auto is_key_7_down = Keyboard[ScanCode::sc_7];
	const auto key_7_pressed = is_key_7_down && !was_key_7_down;
	was_key_7_down = is_key_7_down;

	static auto was_key_8_down = false;
	const auto is_key_8_down = Keyboard[ScanCode::sc_8];
	const auto key_8_pressed = is_key_8_down && !was_key_8_down;
	was_key_8_down = is_key_8_down;

	static auto was_key_9_down = false;
	const auto is_key_9_down = Keyboard[ScanCode::sc_9];
	const auto key_9_pressed = is_key_9_down && !was_key_9_down;
	was_key_9_down = is_key_9_down;

	static auto was_key_0_down = false;
	const auto is_key_0_down = Keyboard[ScanCode::sc_0];
	const auto key_0_pressed = is_key_0_down && !was_key_0_down;
	was_key_0_down = is_key_0_down;

	static auto was_key_v_down = false;
	const auto is_key_v_down = Keyboard[ScanCode::sc_v];
	const auto key_v_pressed = is_key_v_down && !was_key_v_down;
	was_key_v_down = is_key_v_down;

	if (key_v_pressed && has_rotary)
	{
		select_mod_weapon(ModWeapon::rotary);
	}
	else if (key_9_pressed && has_shotgun)
	{
		select_mod_weapon(ModWeapon::shotgun);
	}
	else if (key_0_pressed && has_railgun)
	{
		select_mod_weapon(ModWeapon::railgun);
	}
	else if (key_8_pressed)
	{
		select_mod_weapon(ModWeapon::grenade);
	}
	else

	if (buttonstate[bt_ready_bfg_cannon] && !buttonheld[bt_ready_bfg_cannon])
	{
		select_mod_weapon(ModWeapon::knife);
	}
	else if (key_7_pressed || (buttonstate[bt_ready_plasma_detonators] && !buttonheld[bt_ready_plasma_detonators]))
	{
		select_mod_weapon(ModWeapon::crossbow);
	}
	else if (mod_weapon != ModWeapon::none && weapon_buttons_pressed(bt_ready_autocharge, bt_ready_grenade))
	{
		select_mod_weapon(ModWeapon::none);
	}

	draw_progress = std::min(1.0, draw_progress + (dt / (quick_draw ? 0.08 : 0.22)));

	if (draw_progress >= 1.0)
	{
		quick_draw = false;
	}

	// weapon changed: show the strip, and reload if the magazine was left empty
	{
		const auto id = current_weapon_id();

		if (id != last_weapon_id)
		{
			if (last_weapon_id >= 0 && grenade_return_id < 0)
			{
				previous_weapon_id = last_weapon_id;
				weapon_strip_at = SDL_GetTicks() / 1000.0;
			}

			last_weapon_id = id;
			const auto kind = current_ammo_kind();

			if (kind >= 0 && ammo_mag[kind] == 0)
			{
				start_reload(kind);
			}
		}
	}
	rail_beam = std::max(0.0, rail_beam - dt);

	// sway while walking
	const auto target_bob = moved > 0.002 ? 1.0 : 0.0;
	bob_amount += (target_bob - bob_amount) * std::min(1.0, dt * 8.0);
	bob_phase += dt * 9.0;

	// inertia: when turning, the weapon lags behind and then realigns
	if (player != nullptr)
	{
		auto turn = player->angle - sway_last_angle;
		sway_last_angle = player->angle;

		if (turn > 180.0) { turn -= 360.0; }
		if (turn < -180.0) { turn += 360.0; }

		const auto target = std::max(-9.0, std::min(9.0, (turn / std::max(dt, 0.001)) * 0.035));
		weapon_sway_x += (target - weapon_sway_x) * std::min(1.0, dt * 7.0);
	}

	if (mod_weapon == ModWeapon::none)
	{
		return;
	}

	if (weapon_time >= 0.0)
	{
		weapon_time += dt;
	}

	const auto wants_attack = buttonstate[bt_attack] && draw_progress >= 1.0;

	switch (mod_weapon)
	{
		case ModWeapon::knife:
			if (weapon_time < 0.0 && wants_attack)
			{
				weapon_time = 0.0;
				weapon_hit_done = false;
				play_named("knife_swing", 0.6F);
			}

			if (weapon_time >= knife_hit_time && !weapon_hit_done)
			{
				weapon_hit_done = true;
				knife_strike();
			}

			if (weapon_time >= knife_duration)
			{
				weapon_time = -1.0;
			}
			break;

		case ModWeapon::crossbow:
			if (weapon_time < 0.0 && wants_attack && !buttonheld[bt_attack])
			{
				if (crossbow_bolts > 0)
				{
					--crossbow_bolts;
					weapon_time = 0.0;
					weapon_icon_drawn = false;
					play_named("crossbow_fire", 0.8F);
					crossbow_shoot();

					if (crossbow_bolts > 0)
					{
						play_named("crossbow_reload", 0.6F, 230);
					}
				}
				else
				{
					play_named("crossbow_dry", 0.6F);
				}
			}

			if (weapon_time >= crossbow_reload_time || (crossbow_bolts == 0 && weapon_time >= crossbow_fired_time))
			{
				weapon_time = crossbow_bolts > 0 ? -1.0 : 1000.0;

				if (crossbow_bolts == 0)
				{
					switch_to_pistol();
				}
			}
			break;

		case ModWeapon::shotgun:
			if (weapon_time < 0.0 && wants_attack)
			{
				if (ammo_mag[ak_shells] > 0)
				{
					cancel_reload(); // you can fire even halfway through a reload
					--ammo_mag[ak_shells];
					weapon_time = 0.0;
					weapon_icon_drawn = false;
					play_named("shotgun_fire", 0.9F);
					play_named("shotgun_pump", 0.6F, 220);
					gun_flash = 1.0;
					start_muzzle_flash();
					add_dyn_light(player->x + (std::cos(bstone::math::deg_to_rad(player->angle)) * 0.7),
						player->y - (std::sin(bstone::math::deg_to_rad(player->angle)) * 0.7), 6.5, 1.8, 1.0F, 0.6F, 0.25F, 0.09);
					shotgun_blast();
				}
				else if (!weapon_reloading() && !start_reload(ak_shells) && !buttonheld[bt_attack])
				{
					play_named("crossbow_dry", 0.6F);
				}
			}

			if (weapon_time >= 0.75 / shotgun_speed)
			{
				weapon_time = -1.0;

				if (ammo_mag[ak_shells] == 0 && !switch_to_pistol())
				{
					start_reload(ak_shells);
				}
			}
			break;

		case ModWeapon::railgun:
			if (weapon_time < 0.0 && wants_attack && (!buttonheld[bt_attack] || ammo_mag[ak_rail] > 0) && !weapon_reloading())
			{
				if (ammo_mag[ak_rail] > 0)
				{
					weapon_time = 0.0;
					weapon_hit_done = false;
					play_named("rail_charge", 0.7F);
				}
				else if (!start_reload(ak_rail))
				{
					play_named("crossbow_dry", 0.6F);
				}
			}

			if (weapon_time >= 0.3 / rail_speed && !weapon_hit_done)
			{
				weapon_hit_done = true;
				--ammo_mag[ak_rail];
				weapon_icon_drawn = false;
				play_named("rail_fire", 0.95F);
				gun_flash = 1.0;
				start_muzzle_flash();
				add_dyn_light(player->x + (std::cos(bstone::math::deg_to_rad(player->angle)) * 1.5),
					player->y - (std::sin(bstone::math::deg_to_rad(player->angle)) * 1.5), 8.0, 2.0, 0.35F, 0.85F, 1.0F, 0.25);
				rail_beam = 0.18;
				rail_shot();
			}

			if (weapon_time >= 1.5 / rail_speed)
			{
				weapon_time = -1.0;

				if (ammo_mag[ak_rail] == 0 && !switch_to_pistol())
				{
					start_reload(ak_rail);
				}
			}
			break;

		case ModWeapon::rotary:
		{
			// the barrels spin up (0.3 s), then 20 shots per second while the trigger is held
			const auto firing = wants_attack && ammo_mag[ak_rotary] > 0 && !weapon_reloading();
			const auto was_still = rotary_spin <= 0.02;
			rotary_spin = std::max(0.0, std::min(1.0, rotary_spin + (firing ? dt / 0.3 : -dt / 0.7)));
			rotary_phase += rotary_spin * dt * 26.0;

			if (firing && was_still)
			{
				play_named("rotary_spin", 0.55F);
			}

			if (weapon_time < 0.0 && wants_attack)
			{
				if (firing && rotary_spin >= 1.0)
				{
					weapon_time = 0.0;
					--ammo_mag[ak_rotary];
					weapon_icon_drawn = false;
					play_named("rotary_shot", 0.62F);
					gun_flash = 1.0;
					start_muzzle_flash();
					add_dyn_light(player->x + (std::cos(bstone::math::deg_to_rad(player->angle)) * 0.8),
						player->y - (std::sin(bstone::math::deg_to_rad(player->angle)) * 0.8), 6.0, 1.5, 1.0F, 0.68F, 0.28F, 0.07);
					rotary_shot();
				}
				else if (ammo_mag[ak_rotary] == 0 && !weapon_reloading() && !start_reload(ak_rotary) && !buttonheld[bt_attack])
				{
					play_named("crossbow_dry", 0.6F);
				}
			}

			if (weapon_time >= (1.0 / rotary_rate) - dt)
			{
				weapon_time = -1.0;

				if (ammo_mag[ak_rotary] == 0 && !switch_to_pistol())
				{
					start_reload(ak_rotary);
				}
			}
			break;
		}

		case ModWeapon::grenade:
			if (weapon_time < 0.0 && wants_attack && !buttonheld[bt_attack] && grenades > 0)
			{
				weapon_time = 0.0;
				weapon_hit_done = false;
			}

			if (weapon_time >= grenade_release_time && !weapon_hit_done)
			{
				weapon_hit_done = true;
				--grenades;
				play_named("grenade_throw", 0.7F);
				bstone_mod_throw_grenade();
			}

			if (weapon_time >= grenade_duration)
			{
				weapon_time = -1.0;

				if (grenade_return_id >= 0 || grenades == 0)
				{
					const auto back = grenade_return_id >= 0 ? grenade_return_id : previous_weapon_id;
					grenade_return_id = -1;
					set_weapon_id(back);
					quick_draw = true;
				}
			}
			break;

		default:
			break;
	}
}


void plot_ui(int x, int y, std::uint8_t color)
{
	if (x >= 0 && x < vga_ref_width && y >= 0 && y < vga_ref_height)
	{
		VL_Plot(x, y, color, false);
	}
}

void draw_status_icon()
{
	if (mod_weapon == ModWeapon::none || bstone_mod::fullview_active())
	{
		return;
	}

	const auto* icon = get_sprite(
		mod_weapon == ModWeapon::knife ? "icon_knife" :
		mod_weapon == ModWeapon::crossbow ? "icon_crossbow" :
		mod_weapon == ModWeapon::shotgun ? "icon_shotgun" :
		mod_weapon == ModWeapon::railgun || mod_weapon == ModWeapon::rotary ? "icon_rail" : "icon_grenade");

	if (icon == nullptr)
	{
		return;
	}

	// weapon box in the status bar (Aliens of Gold): 176,152
	constexpr auto box_x = 177;
	constexpr auto box_y = 153;
	constexpr auto box_w = 54;
	constexpr auto box_h = 40;
	static auto background = std::uint8_t{0};
	static auto has_background = false;

	if (!has_background)
	{
		background = vl_get_pixel(0, box_x + 1, box_y + 1);
		has_background = true;
	}

	for (auto y = 0; y < box_h; ++y)
	{
		for (auto x = 0; x < box_w; ++x)
		{
			plot_ui(box_x + x, box_y + y, background);
		}
	}

	const auto ix = box_x + ((box_w - (icon->w * 2)) / 2);
	const auto iy = box_y + 6;

	for (auto y = 0; y < icon->h; ++y)
	{
		for (auto x = 0; x < icon->w; ++x)
		{
			const auto color = icon->px[static_cast<std::size_t>((y * icon->w) + x)];

			if (color != 0)
			{
				plot_ui(ix + (x * 2), iy + (y * 2), color);
				plot_ui(ix + (x * 2) + 1, iy + (y * 2), color);
				plot_ui(ix + (x * 2), iy + (y * 2) + 1, color);
				plot_ui(ix + (x * 2) + 1, iy + (y * 2) + 1, color);
			}
		}
	}

	if (mod_weapon != ModWeapon::knife)
	{
		ensure_colors();
		const auto text = std::to_string(
			mod_weapon == ModWeapon::crossbow ? crossbow_bolts :
			mod_weapon == ModWeapon::shotgun ? ammo_mag[ak_shells] :
			mod_weapon == ModWeapon::railgun ? ammo_mag[ak_rail] :
			mod_weapon == ModWeapon::rotary ? ammo_mag[ak_rotary] : grenades);
		const auto tx = box_x + ((box_w - (static_cast<int>(text.size()) * 4)) / 2);
		const auto ty = box_y + box_h - 8;

		for (std::size_t i = 0; i < text.size(); ++i)
		{
			const auto* glyph = digit_font[text[i] - '0'];

			for (auto gy = 0; gy < 5; ++gy)
			{
				for (auto gx = 0; gx < 3; ++gx)
				{
					if (glyph[(gy * 3) + gx] == '1')
					{
						plot_ui(tx + (static_cast<int>(i) * 4) + gx, ty + gy, color_brass_light);
					}
				}
			}
		}
	}

	weapon_icon_drawn = true;
}

void draw_mod_weapon()
{
	hd_gun_active = false;
	if (SDL_getenv("BSTONE_MOD_NO_WEAPON") != nullptr) { return; }
	const Sprite* sprite = nullptr;
	auto offset_x = 0;
	auto offset_y = 0;

	if (mod_weapon == ModWeapon::knife)
	{
		const char* name = "knife_idle";

		if (weapon_time >= 0.0)
		{
			if (weapon_time < 0.07)
			{
				name = "knife_wind";
			}
			else if (weapon_time < 0.17)
			{
				name = "knife_slash1";
			}
			else if (weapon_time < 0.27)
			{
				name = "knife_slash2";
			}
			else
			{
				name = "knife_idle";
				offset_y = static_cast<int>((knife_duration - weapon_time) * 25.0);
			}
		}

		sprite = get_sprite(name);
		offset_x += 0;
	}
	else if (mod_weapon == ModWeapon::crossbow)
	{
		auto is_loaded = crossbow_bolts > 0 || weapon_time < 0.0;

		if (weapon_time >= 0.0)
		{
			if (weapon_time < crossbow_fired_time)
			{
				is_loaded = false;
				offset_y = -3; // recoil
			}
			else if (weapon_time < crossbow_reload_time)
			{
				// lower, reload, raise
				const auto t = (weapon_time - crossbow_fired_time) / (crossbow_reload_time - crossbow_fired_time);
				offset_y = static_cast<int>(std::sin(t * 3.14159) * 34.0);
				is_loaded = t > 0.5 && crossbow_bolts > 0;
			}
			else
			{
				is_loaded = crossbow_bolts > 0;
			}
		}

		sprite = get_sprite(is_loaded ? "crossbow_loaded" : "crossbow_fired");
		offset_x += 0;
		offset_y /= 2;
	}
	else if (mod_weapon == ModWeapon::grenade)
	{
		const char* name = grenades > 0 ? "grenade_idle" : "grenade_empty";

		if (weapon_time >= 0.0)
		{
			if (weapon_time < grenade_release_time)
			{
				name = "grenade_throw";
				offset_y = -static_cast<int>(weapon_time * 30.0);
			}
			else
			{
				name = "grenade_empty";
				offset_y = static_cast<int>((weapon_time - grenade_release_time) * 60.0);
			}
		}

		sprite = get_sprite(name);
	}
	else if (mod_weapon == ModWeapon::shotgun)
	{
		const auto t = weapon_time;
		sprite = get_sprite(t >= 0.0 && t < 0.09 ? "shotgun_1" : (t >= 0.3 && t < 0.6 ? "shotgun_2" : "shotgun_0"));
		offset_y = t >= 0.0 && t < 0.2 ? 5 - static_cast<int>(t * 25.0) : 0;
	}
	else if (mod_weapon == ModWeapon::railgun || mod_weapon == ModWeapon::rotary)
	{
		const auto t = weapon_time;
		sprite = get_sprite(t >= 0.0 && t < 0.3 ? "rail_1" : (t >= 0.3 && t < 0.45 ? "rail_2" : "rail_0"));
		offset_y = t >= 0.3 && t < 0.5 ? 6 - static_cast<int>((t - 0.3) * 30.0) : 0;
	}
	else if (gamestate.weapon == wp_autocharge)
	{
		auto frame = std::max(0, std::min(4, static_cast<int>(gamestate.weaponframe)));

		if (pistol_reload_t >= 0.98 && pistol_reload_t < 1.1)
		{
			frame = 2; // slide back
		}

		sprite = get_sprite("pistol_" + std::to_string(frame));
		offset_x = 0;
		offset_y = pistol_reload_lift();
	}
	else if (const auto* prefix = engine_weapon_prefix(gamestate.weapon))
	{
		const auto frame = std::max(0, std::min(4, static_cast<int>(gamestate.weaponframe)));
		sprite = get_sprite(std::string{prefix} + "_" + std::to_string(frame));
		offset_x = 0;
		offset_y = frame == 2 ? 3 : (frame == 3 ? 1 : 0);   // recoil
	}

	if (sprite == nullptr)
	{
		return;
	}

	// reload: weapon lowered, empty magazine dropping, full one going in
	auto reload_ox = 0;
	auto reload_oy = 0;
	auto reload_pose = 0;
	auto mag_depth = 0.0;
	auto mag_visible = false;
	const Sprite* mag_sprite = nullptr;
	const ReloadInfo* rinfo = nullptr;

	if (weapon_reloading() && reload_kind >= 0 && reload_kind == current_ammo_kind())
	{
		reload_offsets(reload_ox, reload_oy, reload_pose, mag_depth, mag_visible);
		const auto prefix = std::string{ammo_defs[reload_kind].prefix};
		rinfo = reload_info(prefix);

		if (reload_pose == 2 && get_sprite(prefix + "_nomag") != nullptr)
		{
			sprite = get_sprite(prefix + "_nomag");
		}
		else if (reload_pose >= 1 && get_sprite(prefix + "_tilt") != nullptr)
		{
			sprite = get_sprite(prefix + "_tilt");
		}
		else if (get_sprite(prefix + "_0") != nullptr)
		{
			sprite = get_sprite(prefix + "_0");
		}

		if (reload_pose >= 1)
		{
			mag_sprite = get_sprite(prefix + "_mag");
		}

		offset_x += reload_ox;
		offset_y += reload_oy;
	}

	// weapon draw and sway while walking
	offset_y += static_cast<int>((1.0 - draw_progress) * 40.0);
	offset_x += static_cast<int>(std::sin(bob_phase) * 2.5 * bob_amount + weapon_sway_x);
	offset_y += static_cast<int>(std::abs(std::cos(bob_phase)) * 2.5 * bob_amount + std::abs(weapon_sway_x) * 0.25);

	// rail gun beam: from the barrel to the centre of the view
	if (rail_beam > 0.0)
	{
		const auto core = nearest_color(230, 255, 255);
		const auto glow = nearest_color(60, 200, 255);
		const auto cy = ref_3d_view_top_y + (ref_3d_view_height / 2);
		const auto y0 = ref_3d_view_bottom_y - 52 + offset_y;

		for (auto y = cy; y <= y0; ++y)
		{
			const auto k = static_cast<double>(y - cy) / std::max(1, y0 - cy);
			const auto half = static_cast<int>(k * 2.5);

			for (auto x = -half - 1; x <= half + 1; ++x)
			{
				plot(ref_center_x + 1 + offset_x + x, y, std::abs(x) <= half / 2 ? core : glow);
			}
		}
	}

	// [mod] high definition weapons: drawn by the HD layer (tools/blender/fpw.py)
	if (bstone_mod::fullview_active())
	{
		const char* prefix = nullptr;

		switch (mod_weapon)
		{
			case ModWeapon::knife: prefix = "knife"; break;
			case ModWeapon::crossbow: prefix = "crossbow"; break;
			case ModWeapon::grenade: prefix = "grenade"; break;
			case ModWeapon::shotgun: prefix = "shotgun"; break;
			case ModWeapon::railgun: prefix = "rail"; break;
			case ModWeapon::rotary: prefix = "rotary"; break;
			default: prefix = engine_weapon_prefix(gamestate.weapon); break;
		}

		if (prefix != nullptr && hd_weapon_ready(prefix))
		{
			auto is_hidden = false;
			hd_gun_frame = std::string{prefix} + "/" + hd_weapon_frame(prefix, is_hidden);
			// draw, step and inertia (320x200) -> 1080p pixels, plus a light breath when still
			constexpr auto k = 1080.0 / 200.0;
			const auto t = SDL_GetTicks() / 1000.0;
			hd_gun_dx = (std::sin(bob_phase) * 2.5 * bob_amount + weapon_sway_x) * k + (std::sin(t * 0.9) * 2.2);
			hd_gun_dy = ((1.0 - draw_progress) * 60.0 + std::abs(std::cos(bob_phase)) * 2.5 * bob_amount + std::abs(weapon_sway_x) * 0.25) * k +
				3.0 + (std::sin(t * 1.7) * 3.0);
			hd_gun_active = !is_hidden;
			return;
		}
	}

	draw_weapon_sprite(*sprite, ref_center_x + 1 + offset_x, ref_3d_view_bottom_y + 1 + offset_y);

	if (mag_sprite != nullptr && rinfo != nullptr && rinfo->ok)
	{
		const auto cx = ref_center_x + 1 + offset_x + rinfo->dx;
		const auto bottom = ref_3d_view_bottom_y + 1 + offset_y - rinfo->dyb;
		const auto clip_y = ref_3d_view_bottom_y + 1 + offset_y - rinfo->clip;

		if (old_mag_falling && reload_kind != ak_shells)
		{
			draw_sprite_clipped(*mag_sprite, cx + static_cast<int>(rinfo->dir_x * old_mag_y),
				bottom + static_cast<int>(rinfo->dir_y * old_mag_y), clip_y);
		}

		if (mag_visible)
		{
			draw_sprite_clipped(*mag_sprite, cx + static_cast<int>(rinfo->dir_x * mag_depth),
				bottom + static_cast<int>(rinfo->dir_y * mag_depth), clip_y);
		}
	}

	draw_ammo_counter();

	if (gamestate.weapon == wp_autocharge && mod_weapon == ModWeapon::none)
	{
		build_mag_sprites();
		draw_pistol_extras(ref_3d_view_bottom_y + 1 + offset_y);
	}
}

double last_moved = 0.0;

} // namespace

// ==========================================================================
// Audio API
// ==========================================================================

void audio_startup()
{
	if (audio_is_ready)
	{
		return;
	}

	ensure_mod_dir();

	if (SDL_InitSubSystem(SDL_INIT_AUDIO) != 0)
	{
		log_line(std::string{"audio not available: "} + SDL_GetError());
		return;
	}

	SDL_AudioSpec desired{};
	desired.freq = 44100;
	desired.format = AUDIO_F32SYS;
	desired.channels = 2;
	desired.samples = 1024;
	desired.callback = audio_callback;

	SDL_AudioSpec obtained{};
	audio_device = SDL_OpenAudioDevice(nullptr, 0, &desired, &obtained, SDL_AUDIO_ALLOW_FREQUENCY_CHANGE);

	if (audio_device == 0)
	{
		log_line(std::string{"cannot open the audio device: "} + SDL_GetError());
		SDL_QuitSubSystem(SDL_INIT_AUDIO);
		return;
	}

	audio_rate = obtained.freq;

	for (auto i = 0; i < 256; ++i)
	{
		char name[16];
		std::snprintf(name, sizeof(name), "%03d", i);
		auto sound = load_sound(mod_dir + "sfx/" + name);

		if (sound != nullptr)
		{
			sfx_replacements[i] = std::move(sound);
		}
	}

	for (const auto* name : {"knife_swing", "knife_hit", "crossbow_fire", "crossbow_reload", "crossbow_dry", "weapon_draw", "grenade_throw",
		"door_locked", "flashlight_on", "flashlight_off", "siren",
		"impact_1", "impact_2", "impact_3", "impact_4",
		"reload_out", "reload_in", "reload_rack",
		"fl_laser", "fl_enemy_shot", "fl_explode", "fl_flyby", "fl_hit", "fl_alarm", "fl_engine", "fl_music", "fl_dock",
		"camera_beep", "camera_break", "alarm_klaxon",
		"blake_spotted", "blake_red", "blake_yellow", "blake_blue", "blake_secret", "blake_hurt1", "blake_hurt2", "blake_camera",
		"rain_loop", "thunder_1", "thunder_2",
		"shotgun_fire", "sfp_fire", "shotgun_pump", "rail_charge", "rail_fire", "shop_buy", "shop_deny", "shop_move",
		"en_radio_1", "en_radio_2", "en_radio_3", "en_down_1", "en_down_2", "en_down_3",
		"en_chat_1a", "en_chat_1b", "en_chat_2a", "en_chat_2b", "en_chat_3a", "en_chat_3b", "en_chat_4a", "en_chat_4b",
		"en_mutter_1", "en_mutter_2"})
	{
		auto sound = load_sound(mod_dir + "sfx/" + name);

		if (sound != nullptr)
		{
			named_sounds[name] = std::move(sound);
		}
	}

	footstep_sounds = load_numbered(mod_dir + "sfx/footstep_");
	casing_sounds = load_numbered(mod_dir + "sfx/casing_");

	for (auto i = 1; i <= 16; ++i)
	{
		const auto base = mod_dir + "music/track_" + std::to_string(i);

		if (file_exists(base + ".ogg"))
		{
			music_paths.emplace_back(base + ".ogg");
		}
		else if (file_exists(base + ".wav"))
		{
			music_paths.emplace_back(base + ".wav");
		}
		else
		{
			break;
		}
	}

	audio_is_ready = true;
	SDL_PauseAudioDevice(audio_device, 0);

	log_line(
		"audio pronto: " + std::to_string(sfx_replacements.size()) + " sounds, " +
		std::to_string(footstep_sounds.size()) + " footsteps, " +
		std::to_string(casing_sounds.size()) + " casings, " +
		std::to_string(music_paths.size()) + " tracks");
}

void audio_shutdown()
{
	if (!audio_is_ready)
	{
		return;
	}

	audio_is_ready = false;
	SDL_CloseAudioDevice(audio_device);
	audio_device = 0;
	voices.clear();
	sfx_replacements.clear();
	footstep_sounds.clear();
	named_sounds.clear();
	casing_sounds.clear();
	music_cache.clear();
	music_paths.clear();
	SDL_QuitSubSystem(SDL_INIT_AUDIO);
}

bool sfx_try_play(int sound_index, bool is_ui, double left_gain, double right_gain)
{
	if (!audio_is_ready)
	{
		return false;
	}

	const auto it = sfx_replacements.find(sound_index);

	if (it == sfx_replacements.cend())
	{
		return false;
	}

	auto voice = Voice{};
	voice.sound = it->second;
	voice.group = is_ui ? VoiceGroup::ui : VoiceGroup::scene;
	voice.left_gain = static_cast<float>(left_gain);
	voice.right_gain = static_cast<float>(right_gain);
	add_voice(std::move(voice));
	return true;
}

void sfx_stop_all()
{
	stop_group(VoiceGroup::ui);
	stop_group(VoiceGroup::scene);
}

void sfx_pause_scene(bool is_pause)
{
	is_scene_paused = is_pause;
}

void set_sfx_gain(double gain)
{
	sfx_gain = static_cast<float>(gain);
}

bool music_try_start(int music_index, bool is_looping)
{
	// Non-looping music (Apogee jingle, fanfares) stays original:
	// the game waits for its end.
	if (!audio_is_ready || music_paths.empty() || !is_looping)
	{
		return false;
	}

	const auto track = static_cast<int>(static_cast<unsigned>(music_index * 7 + 3) % music_paths.size());

	auto& sound = music_cache[track];

	if (sound == nullptr)
	{
		const auto& path = music_paths[static_cast<std::size_t>(track)];
		const auto is_ogg = path.size() > 4 && path.compare(path.size() - 4, 4, ".ogg") == 0;
		sound = is_ogg ? load_ogg(path) : load_wav(path);

		if (sound == nullptr)
		{
			log_line("cannot load " + path);
			return false;
		}
	}

	stop_group(VoiceGroup::music);

	auto voice = Voice{};
	voice.sound = sound;
	voice.group = VoiceGroup::music;
	voice.is_looping = is_looping;
	voice.key = key_music_explore;
	voice.left_gain = voice.right_gain = static_cast<float>(1.0 - (0.8 * combat_mix));
	add_voice(std::move(voice));

	// combat track in the same key: starts silent and rises when needed
	auto& combat = combat_cache[track];

	if (combat == nullptr)
	{
		combat = load_ogg(mod_dir + "music/combat_" + std::to_string(track + 1) + ".ogg");
	}

	if (combat != nullptr)
	{
		auto cv = Voice{};
		cv.sound = combat;
		cv.group = VoiceGroup::music;
		cv.is_looping = true;
		cv.key = key_music_combat;
		cv.left_gain = cv.right_gain = static_cast<float>(combat_mix);
		add_voice(std::move(cv));
	}

	current_music_track = track;
	is_music_paused = false;
	return true;
}

void set_key_gain(int key, float gain)
{
	if (!audio_is_ready)
	{
		return;
	}

	SDL_LockAudioDevice(audio_device);

	for (auto& v : voices)
	{
		if (v.key == key)
		{
			v.left_gain = gain;
			v.right_gain = gain;
		}
	}

	SDL_UnlockAudioDevice(audio_device);
}

void music_stop()
{
	stop_group(VoiceGroup::music);
	current_music_track = -1;
}

void music_pause(bool is_pause)
{
	is_music_paused = is_pause;
}

bool music_is_playing()
{
	if (!audio_is_ready)
	{
		return false;
	}

	auto result = false;
	SDL_LockAudioDevice(audio_device);

	for (const auto& voice : voices)
	{
		if (voice.group == VoiceGroup::music && voice.sound != nullptr)
		{
			result = true;
			break;
		}
	}

	SDL_UnlockAudioDevice(audio_device);
	return result;
}

void set_music_gain(double gain)
{
	music_gain = static_cast<float>(gain);
}

void mute(bool mute_value)
{
	is_muted = mute_value;
}

bool play_voice(const char* message)
{
	if (!audio_is_ready || message == nullptr)
	{
		return false;
	}

	// key = FNV-1a of the uppercase letters/digits of the text only
	auto hash = std::uint32_t{0x811C9DC5U};

	for (auto p = message; *p != '\0' && *p != '^'; ++p) // "^XX" = end of message
	{
		auto c = static_cast<unsigned char>(*p);

		if (c >= 'a' && c <= 'z')
		{
			c = static_cast<unsigned char>(c - 'a' + 'A');
		}

		if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'))
		{
			hash ^= c;
			hash *= 0x01000193U;
		}
	}

	static std::map<std::uint32_t, SoundPtr> voice_cache;
	auto& sound = voice_cache[hash];

	if (sound == nullptr)
	{
		char name[16];
		std::snprintf(name, sizeof(name), "%08x", hash);
		sound = load_sound(mod_dir + "voices/" + name);

		if (sound == nullptr)
		{
			return false;
		}
	}

	auto voice = Voice{};
	voice.sound = sound;
	voice.group = VoiceGroup::scene;
	voice.left_gain = 1.0F;
	voice.right_gain = 1.0F;
	voice.key = 2000; // one voice at a time
	add_voice(std::move(voice));

	if (debug_enabled())
	{
		std::fprintf(debug_file(), "[mod] voice %08x\n", hash);
		std::fflush(debug_file());
	}

	return true;
}

// ==========================================================================
// Gameplay API
// ==========================================================================


// ==========================================================================
// [mod] Stealth: guard suspicion (sight with cone and distance, footstep noise)
// ==========================================================================

struct Suspicion
{
	double value = 0.0;
	double updated_at = -100.0;
	bool sees = false;
	// behaviour
	bool has_target = false;     // point to check (last position seen, or body)
	int target_tx = 0;
	int target_ty = 0;
	bool corpse_alarm = false;   // reached the body -> alarm
	bool has_origin = false;     // post it started from
	int origin_tx = 0;
	int origin_ty = 0;
	int origin_dir = 0;
	bool has_saved_dir = false;  // walking direction suspended while it watches
	int saved_dir = 0;
	double search_until = -100.0;
};

struct Corpse
{
	double x, y;
	bool found = false;
};

std::vector<Corpse> corpses;

namespace {
bool player_hidden_in_dark();
}

std::unordered_map<const objtype*, Suspicion> suspicion;
double stealth_clock = 0.0;     // seconds of play
double stealth_alert_until = 0.0;

namespace {
void clear_scientists();
void update_scientists();
void update_squad(double dt);
void squad_test();
void clear_patrol_behavior();
}

void clear_stealth()
{
	suspicion.clear();
	corpses.clear();
	clear_scientists();
	clear_patrol_behavior();
	stealth_alert_until = 0.0;
}

bool stealth_enabled()
{
	static const auto off = SDL_getenv("BSTONE_MOD_NO_STEALTH") != nullptr;
	return !off && bstone_mod_is_aog();
}

// does the guard see the player? 110 degree cone in front, maximum distance, free line
bool stealth_sees(objtype* ob, double& dist)
{
	const auto dx = player->x - ob->x;
	const auto dy = player->y - ob->y;
	dist = std::hypot(dx, dy);

	if (dist > (player_hidden_in_dark() ? 5.0 : 13.0))
	{
		return false;
	}

	if (dist > 1.3)
	{
		static const double dir_x[] = {1, 0.7071, 0, -0.7071, -1, -0.7071, 0, 0.7071};
		static const double dir_y[] = {0, -0.7071, -1, -0.7071, 0, 0.7071, 1, 0.7071};

		if (ob->dir >= 0 && ob->dir < 8)
		{
			const auto c = (dx * dir_x[ob->dir] + dy * dir_y[ob->dir]) / dist;

			if (c < 0.57) // ~55 degrees per side
			{
				return false;
			}
		}
	}

	return CheckSight(ob, player);
}

void clear_tracers();

void on_player_spawned()
{
	clear_tracers();
	clear_stealth();
	if (SDL_getenv("BSTONE_MOD_GIVE_ALL") != nullptr)
	{
		// test: all weapons and ammo
		for (auto w = 0; w < wp_bfg_cannon; ++w)
		{
			GiveWeapon(w);
		}

		gamestate.ammo = MAX_AMMO;
		gamestate.plasma_detonators = 5;
		has_shotgun = true;
		has_railgun = true;
		has_rotary = true;

		for (const auto k : {ak_shells, ak_rail, ak_rotary})
		{
			ammo_mag[k] = ammo_defs[k].capacity;
			ammo_reserve[k] = ammo_defs[k].reserve_max;
		}

		ComputeAvailWeapons();
	}

	if (SDL_getenv("BSTONE_MOD_VOICE_TEST") != nullptr)
	{
		// test: the same text LoadMsg() makes for the first hint
		const auto ok = play_voice(" ELECTRO-SPHERES\r CAN BE A NUISANCE.\r^XX");
		std::fprintf(debug_file(), "[mod] voice test %s\n", ok ? "OK" : "FAIL");
		std::fflush(debug_file());
	}

	pistol_rounds = pistol_mag_capacity(); // full magazine at the start of the floor
	pistol_reload_t = -1.0;
	empty_mag_active = false;

	regen_idle_seconds = 0.0;
	regen_accumulator = 0.0;
	has_last_position = false;
	step_distance = 0.0;
	casings.clear();
	drawn_pixels.clear();
}

namespace {
void update_weather(double dt);
void update_enemy_ai(double dt);
extern bool enemy_ai_reset;
void update_cameras(double dt);
void update_combat_music(double dt);
double combat_hold = 0.0;
void play_blake_line(const char* name, double cooldown);
double blake_busy_until = 0.0;   // seconds of play
double blake_clock = 0.0;
std::map<std::string, double> blake_last;
} // namespace

void update_patrol_chat(); // [mod] patrols: chats in pairs

void on_player_damaged()
{
	regen_idle_seconds = 0.0;
	regen_accumulator = 0.0;
	combat_hold = std::max(combat_hold, 6.0);

	if (player != nullptr && gamestate.health > 0 && gamestate.health <= 25)
	{
		play_blake_line((US_RndT() & 1) ? "blake_hurt1" : "blake_hurt2", 40.0);
	}
}

void on_key_picked(int keynum)
{
	static const char* const lines[] = {"blake_red", "blake_yellow", "blake_blue"};

	if (keynum >= 0 && keynum < 3)
	{
		play_blake_line(lines[keynum], 0.0);
	}
}

void on_secret_found()
{
	play_blake_line("blake_secret", 20.0);
}

void check_boarding();
void show_level_intro();
void do_autosave_if_pending(double dt);
void autosave_now();


// ==========================================================================
// [mod] Visible bullets: tracers of the player shots and enemy bullets you can dodge
// ==========================================================================

struct Tracer
{
	// position in tiles (x, y) and height (z: 0 floor, 1 ceiling)
	double sx, sy, sz;     // start
	double ex, ey, ez;     // arrival
	double dist;           // path length
	double head = 0.0;     // distance covered by the head
	double speed;          // tiles per second
	double length;         // tracer length
	std::uint8_t r, g, b, a;
	double width;          // thickness (tiles)
	// enemy bullet
	bool is_enemy = false;
	bool can_hit = false;
	bool done_hit = false;
	int damage = 0;
	objtype* attacker = nullptr;
	float lr = 1.0F, lg = 0.6F, lb = 0.2F;
};

std::vector<Tracer> tracers;

void clear_tracers()
{
	tracers.clear();
}

// distance along a ray to a wall, closed door or solid object
double trace_distance(double x, double y, double dx, double dy, double max_dist)
{
	const auto step = 0.03;
	auto d = 0.0;

	while (d < max_dist)
	{
		const auto nx = x + dx * d;
		const auto ny = y + dy * d;
		const auto tx = static_cast<int>(nx);
		const auto ty = static_cast<int>(ny);

		if (tx < 0 || ty < 0 || tx >= MAPSIZE || ty >= MAPSIZE)
		{
			return d;
		}

		const auto tile = tilemap[tx][ty];

		if (tile != 0)
		{
			if ((tile & 0x80) != 0)
			{
				const auto door = tile & 0x3F;
				const auto& dr = doorobjlist[door];
				const auto open = doorposition[door] > 0.7;
				const auto on_plane = dr.vertical ? std::abs(nx - (tx + 0.5)) < 0.04 : std::abs(ny - (ty + 0.5)) < 0.04;

				if (!open && on_plane)
				{
					return d;
				}
			}
			else
			{
				return d;
			}
		}
		else if (actorat[tx][ty] == reinterpret_cast<objtype*>(1))
		{
			if (std::abs(nx - (tx + 0.5)) < 0.3 && std::abs(ny - (ty + 0.5)) < 0.3)
			{
				return d;
			}
		}

		d += step;
	}

	return max_dist;
}

// screen projection used by the HW renderer in full view: tan(half vertical opening)
double hd_tan_half_vfov()
{
	const auto ref_r_ratio = 240.0 / 320.0;
	auto half = std::tan(bstone::math::deg_to_rad(49.0 / 2.0)) * ref_r_ratio;
	half = std::atan(std::tan(half) * (200.0 / 130.0));
	return std::tan(half);
}

void spawn_player_tracer(int weapon)
{
	if (player == nullptr || !fullview_active())
	{
		return;
	}

	const auto th = bstone::math::deg_to_rad(player->angle);
	const auto fx = std::cos(th);
	const auto fy = -std::sin(th);
	const auto rx = std::sin(th);
	const auto ry = std::cos(th);
	// the tracer starts at the muzzle: screen point (1080p) projected at 0.35 tiles
	const auto t = hd_tan_half_vfov();
	const auto f = 540.0 / t;
	const auto is_handgun = weapon == wp_autocharge || weapon == wp_pistol;
	const auto muzzle_x = is_handgun ? 16.0 : 10.0;   // muzzles of the weapons modelled in fpw.py
	const auto muzzle_y = is_handgun ? 118.0 : 132.0;
	const auto d0 = 0.35;
	const auto lat = muzzle_x / f * d0;
	const auto up = -muzzle_y / f * d0;

	auto tr = Tracer{};
	tr.sx = player->x + fx * d0 + rx * lat;
	tr.sy = player->y + fy * d0 + ry * lat;
	tr.sz = 0.5 + up;
	const auto dist = trace_distance(player->x, player->y, fx, fy, 40.0);
	tr.ex = player->x + fx * dist;
	tr.ey = player->y + fy * dist;
	tr.ez = 0.5;
	tr.dist = std::hypot(tr.ex - tr.sx, tr.ey - tr.sy);
	const auto silenced = is_silenced_weapon(weapon);
	tr.speed = 70.0;
	tr.length = silenced ? 2.2 : 3.5;
	tr.width = silenced ? 0.012 : 0.016;

	if (silenced)
	{
		tr.r = 225; tr.g = 235; tr.b = 255; tr.a = 165;
	}
	else
	{
		tr.r = 255; tr.g = 200; tr.b = 120; tr.a = 220;
	}

	tracers.push_back(tr);
}

void update_tracers(double dt)
{
	if (player == nullptr)
	{
		tracers.clear();
		return;
	}

	for (auto& tr : tracers)
	{
		const auto prev = tr.head;
		tr.head += tr.speed * dt;

		if (tr.dist <= 0.0)
		{
			continue;
		}

		const auto k = std::min(1.0, tr.head / tr.dist);
		const auto hx = tr.sx + (tr.ex - tr.sx) * k;
		const auto hy = tr.sy + (tr.ey - tr.sy) * k;

		if (tr.head < tr.dist + tr.length)
		{
			if (tr.is_enemy && tr.head < tr.dist)
			{
				add_dyn_light(hx, hy, 1.6, 0.55, tr.lr, tr.lg, tr.lb, 0.05);
			}
		}

		if (!tr.is_enemy || tr.done_hit)
		{
			continue;
		}

		// does the bullet pass near the player? (closest point of the path covered in this frame)
		const auto k0 = std::min(1.0, prev / tr.dist);
		const auto ax = tr.sx + (tr.ex - tr.sx) * k0;
		const auto ay = tr.sy + (tr.ey - tr.sy) * k0;
		const auto bx = hx - ax;
		const auto by = hy - ay;
		const auto len2 = bx * bx + by * by;
		auto u = 0.0;

		if (len2 > 1e-9)
		{
			u = std::max(0.0, std::min(1.0, ((player->x - ax) * bx + (player->y - ay) * by) / len2));
		}

		const auto px = ax + bx * u;
		const auto py = ay + by * u;
		const auto miss = std::hypot(player->x - px, player->y - py);

		if (miss < 0.32)
		{
			tr.done_hit = true;

			if (tr.can_hit && playstate == ex_stillplaying && gamestate.health > 0)
			{
				TakeDamage(static_cast<std::int16_t>(tr.damage), tr.attacker);
			}

			tr.head = std::max(tr.head, tr.dist + tr.length); // the shot stops at you
		}
		else if (k >= 1.0)
		{
			tr.done_hit = true;
		}
	}

	tracers.erase(std::remove_if(tracers.begin(), tracers.end(),
		[](const Tracer& tr) { return tr.head >= tr.dist + tr.length; }), tracers.end());
}

void enemy_hitscan_impl(objtype* attacker, int damage, bool is_hit)
{
	if (player == nullptr || attacker == nullptr)
	{
		return;
	}

	if (!fullview_active())
	{
		// without full view the shots stay instant as in the original
		if (is_hit)
		{
			TakeDamage(static_cast<std::int16_t>(damage), attacker);
		}

		return;
	}

	auto tr = Tracer{};
	const auto dx = player->x - attacker->x;
	const auto dy = player->y - attacker->y;
	const auto d = std::max(0.01, std::hypot(dx, dy));
	const auto nx = dx / d;
	const auto ny = dy / d;
	tr.sx = attacker->x + nx * 0.35;
	tr.sy = attacker->y + ny * 0.35;
	tr.sz = 0.52;
	// missed shots graze the player, to one side
	auto off = 0.0;

	if (!is_hit)
	{
		off = (US_RndT() & 1 ? 1.0 : -1.0) * (0.55 + (US_RndT() / 255.0) * 0.5);
	}

	const auto target_x = player->x - ny * off;
	const auto target_y = player->y + nx * off;
	const auto tx = target_x - tr.sx;
	const auto ty = target_y - tr.sy;
	const auto td = std::max(0.01, std::hypot(tx, ty));
	// past the target up to the wall
	const auto far = trace_distance(tr.sx, tr.sy, tx / td, ty / td, 40.0);
	tr.ex = tr.sx + tx / td * far;
	tr.ey = tr.sy + ty / td * far;
	tr.ez = 0.42;
	tr.dist = far;
	tr.speed = attacker->obclass == swatobj || attacker->obclass == proguardobj ? 22.0 : 17.0;
	tr.length = 1.3;
	tr.width = 0.018;
	tr.r = 255; tr.g = 190; tr.b = 90; tr.a = 235;
	tr.is_enemy = true;
	tr.can_hit = is_hit;
	tr.damage = damage;
	tr.attacker = attacker;
	tracers.push_back(tr);
}

void on_frame()
{
	// floor report (at the start of the frame, before any early exit): reset when the floor changes
	if (floor_report.floor != gamestate.mapon || floor_report.episode != gamestate.episode)
	{
		floor_report = FloorReport{};
		floor_report.floor = gamestate.mapon;
		floor_report.episode = gamestate.episode;
		floor_report.floor_label = floor_display_name();

		for (auto* ob = player != nullptr ? player->next : nullptr; ob != nullptr; ob = ob->next)
		{
			if ((ob->flags & FL_SHOOTABLE) != 0 && (ob->flags & FL_FRIENDLY) == 0 && ob->obclass != gen_scientistobj)
			{
				++floor_report.enemies_total;
			}
		}
	}

	if (player == nullptr || playstate != ex_stillplaying)
	{
		if (debug_enabled())
		{
			std::fprintf(debug_file(), "[mod] skip frame playstate=%d\n", static_cast<int>(playstate));
		}

		return;
	}

	const auto dt = static_cast<double>(tics) / TickBase;
	blake_clock += dt;

	{
		// automatic test: every floor of every mission, returns to floors already visited
		// (loaded from the temporary file) and mission changes (BSTONE_MOD_LEVEL_SOAK)
		static auto soak_t = 0.0;
		static auto soak_step = 0;
		static auto soak_last_level = -1;
		static auto soak_last_episode = -1;

		// test: go to a floor and stay (BSTONE_MOD_GOTO=floor)
		if (const auto* goto_env = SDL_getenv("BSTONE_MOD_GOTO"))
		{
			static auto goto_done = false;
			const auto target = std::atoi(goto_env);

			if (!goto_done && playstate == ex_stillplaying && gamestate.mapon != target &&
				floor_report.time >= (SDL_getenv("BSTONE_MOD_GOTO_DELAY") != nullptr ? std::atof(SDL_getenv("BSTONE_MOD_GOTO_DELAY")) : 0.0))
			{
				goto_done = true;
				gamestate.lastmapon = gamestate.mapon;
				gamestate.mapon = static_cast<std::int16_t>(target);
				gamestuff.level[target].locked = false;
				playstate = ex_completed;
			}
		}

		// test: the player is moved next to each informant scientist in turn (BSTONE_MOD_SCI_TOUR)
		if (SDL_getenv("BSTONE_MOD_SCI_TOUR") != nullptr && playstate == ex_stillplaying)
		{
			static auto tour_t = 0.0;
			static auto tour_i = 0;
			tour_t += dt;
			gamestate.health = 100;

			if (tour_t > 9.0)
			{
				tour_t = 0.0;
				auto idx = 0;

				for (auto* ob = player->next; ob != nullptr; ob = ob->next)
				{
					if (ob->obclass != gen_scientistobj || (ob->flags & FL_INFORMANT) == 0 || (ob->flags & FL_SHOOTABLE) == 0)
					{
						continue;
					}

					if (idx++ != tour_i)
					{
						continue;
					}

					++tour_i;
					auto placed = false;

					for (auto r = 3; r <= 5 && !placed; ++r)
					{
						for (auto k = 0; k < 4 && !placed; ++k)
						{
							const auto px = ob->tilex + (k == 0 ? r : (k == 1 ? -r : 0));
							const auto py = ob->tiley + (k == 2 ? r : (k == 3 ? -r : 0));

							if (px > 0 && py > 0 && px < MAPSIZE - 1 && py < MAPSIZE - 1 && tilemap[px][py] == 0 && actorat[px][py] == nullptr)
							{
								player->tilex = static_cast<std::uint8_t>(px);
								player->tiley = static_cast<std::uint8_t>(py);
								player->x = px + 0.5;
								player->y = py + 0.5;
								player->areanumber = ob->areanumber;
								placed = CheckLine(ob, player);
								log_line("tour: scientist " + std::to_string(tour_i) + " in " + std::to_string(ob->tilex) + "," +
									std::to_string(ob->tiley) + (placed ? " visible" : " not visible"));
							}
						}
					}

					break;
				}
			}
		}

		if (SDL_getenv("BSTONE_MOD_LEVEL_SOAK") != nullptr && playstate == ex_stillplaying)
		{
			if (gamestate.mapon != soak_last_level || gamestate.episode != soak_last_episode)
			{
				soak_last_level = gamestate.mapon;
				soak_last_episode = gamestate.episode;
				soak_t = 0.0;
				log_line("soak: mission " + std::to_string(gamestate.episode + 1) + " floor " + std::to_string(gamestate.mapon) +
					" barriers ok");
			}

			soak_t += dt;
			gamestate.health = 100;

			if (soak_t > 1.2)
			{
				soak_t = 0.0;
				// path for each mission: floors 1..9, then 3 and 1 again (return), then 9 and end of mission
				static const int plan[] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 3, 1, 9, -1};
				const auto n = static_cast<int>(sizeof(plan) / sizeof(plan[0]));
				const auto target = plan[soak_step % n];
				++soak_step;

				if (target < 0)
				{
					if (gamestate.episode >= 5 && gamestate.mapon < 14 && file_exists(mod_dir + "maps/map_87.flr"))
					{
						--soak_step; // the villa: grounds, house, roof

						if (gamestate.mapon < 12)
						{
							playstate = ex_victorious;
						}
						else
						{
							request_warp(gamestate.mapon + 1);
						}
					}
					else if (gamestate.episode >= 5)
					{
						log_line("soak: COMPLETED");
						playstate = ex_abort;
					}
					else
					{
						if (gamestate.episode == 0 && gamestate.mapon != 13) // 13 = hangar
						{
							--soak_step; // the hangar first, then the shuttle
						}
						else if (gamestate.episode == 0)
						{
							pending_mission_switch = true;
						}

						playstate = ex_victorious;
					}
				}
				else if (target != gamestate.mapon)
				{
					gamestate.lastmapon = gamestate.mapon;
					gamestate.mapon = static_cast<std::int16_t>(target);
					gamestuff.level[target].locked = false;
					playstate = ex_completed;
				}
			}
		}
	}

	{
		// test: the player is moved onto a magazine (BSTONE_MOD_PICKUP_TEST)
		static auto pickup_t = 0.0;
		static auto pickups_done = 0;

		if (SDL_getenv("BSTONE_MOD_PICKUP_TEST") != nullptr && pickups_done < 3)
		{
			pickup_t += dt;

			if (pickup_t > 2.5)
			{
				pickup_t = 0.0;

				for (auto sp = statobjlist.data(); sp != laststatobj; ++sp)
				{
					if (sp->shapenum >= pickup_sprite_first && sp->shapenum < pickup_sprite_first + pickup_kind_count &&
						(sp->itemnumber == bo_clip || sp->itemnumber == bo_clip2))
					{
						log_line("pickup test: type " + std::to_string(sp->shapenum - pickup_sprite_first));
						player->x = sp->tilex + 0.5;
						player->y = sp->tiley + 0.5;
						player->tilex = sp->tilex;
						player->tiley = sp->tiley;
						++pickups_done;
						break;
					}
				}
			}
		}
	}

	{
		// test: guard spawned in front of the player after the level start (BSTONE_MOD_SPAWN_TEST)
		static auto spawn_test_done = false;
		static auto spawn_test_t = 0.0;

		// test: enemy positions every 2 seconds (BSTONE_MOD_ACTOR_LOG)
		if (SDL_getenv("BSTONE_MOD_ACTOR_LOG") != nullptr && playstate == ex_stillplaying)
		{
			static auto last = 0.0;
			if (floor_report.time - last > 2.0 || floor_report.time < last)
			{
				last = floor_report.time;
				for (auto* ob = player->next; ob != nullptr; ob = ob->next)
				{
					if ((ob->flags & FL_SHOOTABLE) != 0 && ob->obclass >= rentacopobj && ob->obclass <= swatobj)
					{
						std::fprintf(stderr, "[mod] actor t=%.1f cls=%d tile=%d,%d dir=%d dist=%.2f spd=%.4f solid=%d flags=%08x think=%p\n",
							floor_report.time, ob->obclass, ob->tilex, ob->tiley, ob->dir, ob->distance, ob->speed,
							static_cast<int>((tilemap[ob->tilex][ob->tiley] != 0 && (tilemap[ob->tilex][ob->tiley] & 0x80) == 0) || mesh_tile_taken(ob->tilex, ob->tiley)),
							static_cast<unsigned>(ob->flags), reinterpret_cast<void*>(ob->state ? ob->state->think : nullptr));
					}
				}
			}
		}

		// test: opens the elevator panel (BSTONE_MOD_ELEV_TEST)
		if (SDL_getenv("BSTONE_MOD_ELEV_TEST") != nullptr && gamestate.mapon < 11 && playstate == ex_stillplaying && floor_report.time > 3.0)
		{
			static auto elev_done = false;
			if (!elev_done)
			{
				elev_done = true;
				static_cast<void>(InputFloor());
				DrawPlayScreen(false);
			}
		}

		if (!spawn_test_done && SDL_getenv("BSTONE_MOD_SPAWN_TEST") != nullptr)
		{
			spawn_test_t += dt;

			if (spawn_test_t > 2.0)
			{
				spawn_test_done = true;
				const auto ang = player->angle * 3.14159265 / 180.0;

				for (auto d = 3; d <= 6; ++d)
				{
					const auto x = player->tilex + static_cast<int>(std::lround(std::cos(ang) * d));
					const auto y = player->tiley - static_cast<int>(std::lround(std::sin(ang) * d));

					if (x > 1 && y > 1 && x < 62 && y < 62 && tilemap[x][y] == 0 && actorat[x][y] == nullptr)
					{
						if (std::string{SDL_getenv("BSTONE_MOD_SPAWN_TEST")} == "sci")
						{
							SpawnPatrol(en_gen_scientist, static_cast<std::int16_t>(x), static_cast<std::int16_t>(y), 0);
							new_actor->flags |= FL_INFORMANT | FL_FRIENDLY;
						}
						else if (std::string{SDL_getenv("BSTONE_MOD_SPAWN_TEST")} == "patrol")
						{
							SpawnPatrol(en_rentacop, static_cast<std::int16_t>(x), static_cast<std::int16_t>(y), 0);
						}
						else
						{
							SpawnStand(std::string{SDL_getenv("BSTONE_MOD_SPAWN_TEST")} == "swat" ? en_swat : en_proguard, static_cast<std::int16_t>(x), static_cast<std::int16_t>(y), 0);
						}
						log_line("spawn test at " + std::to_string(x) + "," + std::to_string(y));
						break;
					}
				}
			}
		}
	}

	{
		// shop test (BSTONE_MOD_SHOP_TEST)
		static auto shop_test_done = false;

		if (!shop_test_done && SDL_getenv("BSTONE_MOD_SHOP_TEST") != nullptr)
		{
			shop_test_done = true;
			credits += 2000;
			run_shop();
		}
	}

	{
		// flight minigame test (BSTONE_MOD_FLIGHT_TEST)
		static auto flight_test_done = false;

		if (!flight_test_done && SDL_getenv("BSTONE_MOD_FLIGHT_TEST") != nullptr)
		{
			flight_test_done = true;
			const auto ok = run_flight_minigame(std::atoi(SDL_getenv("BSTONE_MOD_FLIGHT_TEST")));
			log_line(std::string("flight test: ") + (ok ? "arrived" : "destroyed"));
		}
	}

	show_level_intro();
	do_autosave_if_pending(dt);

	{
		// test: Blake dies after a few seconds (BSTONE_MOD_DIE_TEST=seconds)
		if (const auto* die = SDL_getenv("BSTONE_MOD_DIE_TEST"))
		{
			static auto die_time = 0.0;
			die_time += dt;

			if (die_time > std::atof(die) && playstate == ex_stillplaying)
			{
				die_time = 0.0;
				gamestate.health = 0;
				playstate = ex_died;
				return;
			}
		}

		// test: mission victory after a few seconds (BSTONE_MOD_WIN_TEST)
		static auto win_test_time = 0.0;
		static auto win_test_done = false;

		if (!win_test_done && SDL_getenv("BSTONE_MOD_WIN_TEST") != nullptr)
		{
			win_test_time += dt;

			if (win_test_time > 3.0)
			{
				win_test_done = true;
				playstate = ex_victorious;
				return;
			}
		}
	}

	check_boarding();
	world_update(dt);

	if (playstate != ex_stillplaying)
	{
		return;
	}

	update_mod_weapons(dt, last_moved);
	update_pistol_reload(dt);
	update_tracers(dt);
	stealth_clock += dt;
	update_scientists();
	update_squad(dt);

	squad_test();

	// [mod] the STAR Institute doorman (Floor 0): greets you and hints at the three ways in
	if (gamestate.episode == 0 && gamestate.mapon == 11 && is_mod_level())
	{
		static auto last_talk = -100.0;
		static auto line = 0;

		if (std::hypot(player->x - 41.5, player->y - 49.5) < 1.9 && stealth_clock - last_talk > 6.0)
		{
			static const char* lines[] = {
				"DOORMAN:\r GOOD EVENING, SIR.\r THE GALA IS BY INVITATION ONLY.",
				"DOORMAN:\r FUNNY THING, SIR. THAT VENT GRILLE\r LEFT OF THE DOOR HAS BEEN LOOSE FOR WEEKS.",
				"DOORMAN:\r THE STAFF USE THE SERVICE DOOR\r IN THE BACK YARD... NOT THAT I SAID SO.",
				"DOORMAN:\r NO RED CARD, NO ENTRY, SIR.\r SECURITY KEEPS THEM AT THE CHECKPOINT.",
			};
			last_talk = stealth_clock;
			DisplayInfoMsg(lines[line % 4], MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 3, MT_GENERAL);
			++line;
		}
	}

	if (SDL_getenv("BSTONE_MOD_DOSSIER_TEST") != nullptr)
	{
		static auto given = false;

		if (!given && stealth_clock > 3.0)
		{
			given = true;
			give_dossier_piece();
		}
	}

	if (playstate == ex_stillplaying)
	{
		floor_report.time += dt;
	}

	// test: no character inside a wall (BSTONE_MOD_WALL_CHECK)
	if (SDL_getenv("BSTONE_MOD_WALL_CHECK") != nullptr)
	{
		for (auto* ob = player->next; ob != nullptr; ob = ob->next)
		{
			if ((ob->flags & FL_SHOOTABLE) == 0)
			{
				continue;
			}

			const auto tx = static_cast<int>(ob->x);
			const auto ty = static_cast<int>(ob->y);

			if (tx >= 0 && ty >= 0 && tx < MAPSIZE && ty < MAPSIZE && tilemap[tx][ty] != 0 && (tilemap[tx][ty] & 0x80) == 0)
			{
				log_line("WALL: class " + std::to_string(static_cast<int>(ob->obclass)) + " in " + std::to_string(tx) + "," +
					std::to_string(ty) + " floor " + std::to_string(gamestate.mapon));
			}
		}
	}

	// test: the nearest guard "heard something" where you are (BSTONE_MOD_STEALTH_TEST)
	if (SDL_getenv("BSTONE_MOD_STEALTH_TEST") != nullptr)
	{
		static auto done = false;

		if (!done && stealth_clock > 3.0)
		{
			done = true;
			objtype* best = nullptr;
			auto best_d = 1e9;

			for (auto* ob = player->next; ob != nullptr; ob = ob->next)
			{
				if (stealth_guard(ob) && (ob->flags & FL_ATTACKMODE) == 0 && (ob->flags & FL_SHOOTABLE) != 0 &&
					ob->state != nullptr && ob->state->think == T_Path)
				{
					const auto d = std::hypot(ob->x - player->x, ob->y - player->y);

					if (d < best_d)
					{
						best_d = d;
						best = ob;
					}
				}
			}

			if (best != nullptr)
			{
				auto& s = suspicion[best];
				s.value = 0.6;
				s.has_target = true;
				s.target_tx = player->tilex + 2;
				s.target_ty = player->tiley;
				log_line("stealth test: guard at " + std::to_string(best_d) + " tiles goes to check");
			}
		}
	}
	sync_engine_ammo();
	update_reload(dt);
	update_dyn_lights(dt);

	if (SDL_getenv("BSTONE_MOD_GOD") != nullptr || dev_state.god)
	{
		gamestate.health = 100; // automatic tests and developer area
	}

	// [mod] (debug) player position every 2 seconds: used by the floor change tests
	if (debug_enabled() && player != nullptr)
	{
		static auto ultimo_debug = 0.0;
		ultimo_debug += dt;

		if (ultimo_debug >= 2.0)
		{
			ultimo_debug = 0.0;
			log_line("player at " + std::to_string(static_cast<int>(player->tilex)) + "," +
				std::to_string(static_cast<int>(player->tiley)) + " angle " + std::to_string(static_cast<int>(player->angle)) +
				" area " + std::to_string(static_cast<int>(player->areanumber)));
		}
	}

	// [mod] developer area: F12
	if (dev_enabled())
	{
		static auto was_f12 = false;
		const auto is_f12 = Keyboard[ScanCode::sc_f12];

		if (is_f12 && !was_f12)
		{
			open_dev_menu();
		}

		was_f12 = is_f12;
	}

	{
		// R key: reloads the weapon in hand (the silenced pistol has its own)
		static auto was_r_down = false;
		const auto is_r_down = Keyboard[ScanCode::sc_r] && !Keyboard[ScanCode::sc_backspace];

		if (is_r_down && !was_r_down && !(gamestate.weapon == wp_autocharge && mod_weapon == ModWeapon::none))
		{
			start_reload(current_ammo_kind());
		}

		was_r_down = is_r_down;

		// magazines in the levels and those dropped by enemies: type and sprite per weapon
		static auto retype_t = 0.0;
		retype_t += dt;

		if (retype_t > 0.4)
		{
			retype_t = 0.0;
			retype_ammo_statics();
		}
	}

	update_lighting(dt);
	update_cameras(dt);
	update_combat_music(dt);
	update_weather(dt);
	update_enemy_ai(dt);
	update_patrol_chat(); // [mod] patrols: chats in pairs

	// --- Health regeneration ---
	if (gamestate.health > 0 && gamestate.health < regen_max_health)
	{
		regen_idle_seconds += dt;

		if (regen_idle_seconds >= regen_delay_seconds)
		{
			regen_accumulator += dt * regen_points_per_second;

			if (regen_accumulator >= 1.0)
			{
				const auto points = static_cast<int>(regen_accumulator);
				regen_accumulator -= points;
				const auto max_points = regen_max_health - gamestate.health;
				HealSelf(static_cast<std::int16_t>(std::min(points, max_points)));
			}
		}
	}
	else
	{
		regen_accumulator = 0.0;
	}

	// --- Footsteps ---
	if (!has_last_position)
	{
		has_last_position = true;
		last_x = player->x;
		last_y = player->y;
		return;
	}

	const auto dx = player->x - last_x;
	const auto dy = player->y - last_y;
	last_x = player->x;
	last_y = player->y;

	const auto moved = std::sqrt((dx * dx) + (dy * dy));
	last_moved = moved / std::max(1, static_cast<int>(tics));

	if (debug_enabled() && moved > 0.0)
	{
		std::fprintf(debug_file(), "[mod] moved=%.4f step=%.3f tics=%d\n", moved, step_distance, static_cast<int>(tics));
		std::fflush(debug_file());
	}

	// A teleport (elevator, loading) is not a step.
	if (moved > 1.0)
	{
		step_distance = 0.0;
		return;
	}

	if (moved < 0.0005 * std::max(static_cast<int>(tics), 1))
	{
		// Standing: the next step comes early.
		step_distance = std::min(step_distance, 0.25);
		return;
	}

	// Timed cadence (the engine moves the player very fast,
	// so counting tiles would give too many steps).
	const auto is_running = thrustspeed >= RUNSPEED;
	const auto step_interval = is_running ? 0.34 : 0.48;
	step_distance -= dt / step_interval;

	if (step_distance <= 0.0 && !footstep_sounds.empty())
	{
		step_distance += 1.0;
		step_is_left = !step_is_left;

		// in mod levels the floor has its own sound (station, metal deck, magnetic boots)
		if (const auto* prefix = level_footsteps())
		{
			static auto n = 0;
			n = (n + 1 + (US_RndT() % 2)) % 4;
			play_effect_gain((std::string{prefix} + std::to_string(n + 1)).c_str(), is_running ? 0.75F : 0.42F, step_is_left ? -0.15F : 0.15F);
			return;
		}

		auto voice = Voice{};
		voice.sound = pick_random(footstep_sounds);
		voice.group = VoiceGroup::scene;
		const auto base = (is_running ? 0.75F : 0.45F) * (0.85F + (0.15F * random_unit()));
		voice.left_gain = base * (step_is_left ? 1.0F : 0.8F);
		voice.right_gain = base * (step_is_left ? 0.8F : 1.0F);
		voice.key = 1000;
		add_voice(std::move(voice));

		if (debug_enabled())
		{
			std::fprintf(debug_file(), "[mod] footstep run=%d\n", is_running ? 1 : 0);
			std::fflush(debug_file());
		}
	}
}

bool is_silenced_weapon(int weapon)
{
	return weapon == wp_autocharge;
}

int adjust_player_damage(int weapon, bool target_is_alerted, int damage)
{
	damage = (damage * player_weapon_damage_percent) / 100;

	if (weapon == wp_pistol)
	{
		damage = std::max(heavy_pistol_min_damage, (damage * heavy_pistol_damage_percent) / 100);
	}

	if (is_silenced_weapon(weapon) && !target_is_alerted)
	{
		return damage * stealth_sneak_damage_multiplier;
	}

	return damage;
}

// Heavy pistol recoil: jumps up and comes back down in about a third of a second
unsigned int heavy_kick_at = 0;
bool heavy_kick_on = false;

double heavy_kick()
{
	// for test screenshots: recoil fixed at one value
	static const auto* const test = SDL_getenv("BSTONE_MOD_KICK_TEST");

	if (test != nullptr)
	{
		return std::atof(test);
	}

	if (!heavy_kick_on)
	{
		return 0.0;
	}

	const auto t = (SDL_GetTicks() - heavy_kick_at) / 1000.0;

	if (t > 0.34)
	{
		heavy_kick_on = false;
		return 0.0;
	}

	return t < 0.035 ? t / 0.035 : std::pow(1.0 - ((t - 0.035) / 0.305), 2.0);
}

double view_kick()
{
	return heavy_kick() * 0.038;
}

bool play_heavy_pistol_shot()
{
	if (!bstone_mod_is_aog())
	{
		return false;
	}

	heavy_kick_at = SDL_GetTicks();
	heavy_kick_on = true;

	if (named_sounds.find("sfp_fire") == named_sounds.cend())
	{
		return false;
	}

	play_named("sfp_fire", 0.95F);
	return true;
}

void on_plasma_shot()
{
	gun_flash = 1.0;
	start_muzzle_flash();
}

void on_player_shot(int weapon)
{
	const auto ejects_casing =
		weapon == wp_autocharge ||
		weapon == wp_pistol ||
		weapon == wp_burst_rifle ||
		weapon == wp_ion_cannon;

	if (!ejects_casing)
	{
		return;
	}

	const auto is_rifle = weapon == wp_burst_rifle || weapon == wp_ion_cannon;

	if (weapon != wp_ion_cannon)
	{
		spawn_player_tracer(weapon);
	}

	if (!is_silenced_weapon(weapon))
	{
		++floor_report.loud_shots;
	}

	// muzzle light (weak for silenced weapons)
	gun_flash = std::max(gun_flash, is_silenced_weapon(weapon) ? 0.35 : 1.0);
	start_muzzle_flash();

	if (player != nullptr)
	{
		const auto th = bstone::math::deg_to_rad(player->angle);
		const auto is_ion = weapon == wp_ion_cannon;
		add_dyn_light(player->x + (std::cos(th) * 0.7), player->y - (std::sin(th) * 0.7), is_silenced_weapon(weapon) ? 3.0 : 5.5,
			is_silenced_weapon(weapon) ? 0.45 : 1.5, is_ion ? 0.4F : 1.0F, is_ion ? 0.9F : 0.72F, is_ion ? 1.0F : 0.38F, 0.07);
	}

	if (weapon == wp_autocharge && bstone_mod_is_aog())
	{
		pistol_rounds = std::max(0, pistol_rounds - 1);

		if (pistol_rounds == 0)
		{
			start_pistol_reload();
		}
	}

	auto casing = Casing{};
	casing.x = ref_center_x + (is_rifle ? 26.0 : 18.0) + (random_unit() * 4.0);
	casing.y = ref_3d_view_bottom_y - (is_rifle ? 44.0 : 38.0);

	if (weapon == wp_autocharge && hides_engine_weapon())
	{
		// ejection port of the redrawn pistol
		// (recalibrated after the last revisions of the HD sprite: the casings
		// came out too low and too far left of the slide)
		casing.x = ref_center_x + 49.0 + (random_unit() * 2.0);
		casing.y = ref_3d_view_bottom_y - 58.0;
	}
	casing.vx = 45.0 + (random_unit() * 35.0);
	casing.vy = -(85.0 + (random_unit() * 35.0));
	casing.age = 0.0;
	casing.spin = US_RndT() & 3;

	if (casings.size() < 24)
	{
		casings.emplace_back(casing);
	}

	if (!casing_sounds.empty())
	{
		auto voice = Voice{};
		voice.sound = pick_random(casing_sounds);
		voice.group = VoiceGroup::scene;
		voice.delay = static_cast<int>(audio_rate * (0.32 + (0.25 * random_unit())));
		voice.left_gain = 0.22F;
		voice.right_gain = 0.32F;
		add_voice(std::move(voice));
	}
}

bool play_effect(const char* name)
{
	if (named_sounds.find(name) == named_sounds.cend())
	{
		return false;
	}

	play_named(name, 0.8F);
	return true;
}

void play_effect_gain(const char* name, float gain, float pan)
{
	const auto it = named_sounds.find(name);

	if (it == named_sounds.cend())
	{
		return;
	}

	auto voice = Voice{};
	voice.sound = it->second;
	voice.group = VoiceGroup::scene;
	voice.left_gain = gain * std::min(1.0F, 1.0F - pan);
	voice.right_gain = gain * std::min(1.0F, 1.0F + pan);
	add_voice(std::move(voice));
}

void loop_effect(const char* name, int key, float gain, bool is_music)
{
	const auto it = named_sounds.find(name);

	if (it == named_sounds.cend())
	{
		return;
	}

	auto voice = Voice{};
	voice.sound = it->second;
	voice.group = is_music ? VoiceGroup::music : VoiceGroup::scene;
	voice.left_gain = gain;
	voice.right_gain = gain;
	voice.is_looping = true;
	voice.key = key;
	add_voice(std::move(voice));
}

void stop_effect_key(int key)
{
	if (!audio_is_ready)
	{
		return;
	}

	SDL_LockAudioDevice(audio_device);

	for (auto& v : voices)
	{
		if (v.key == key)
		{
			v.sound = nullptr;
		}
	}

	SDL_UnlockAudioDevice(audio_device);
}

std::string get_mod_dir()
{
	ensure_mod_dir();
	return mod_dir;
}

void note_weapon_cycle()
{
	weapon_strip_at = SDL_GetTicks() / 1000.0;
}

void quick_pistol()
{
	if (current_weapon_id() == wp_autocharge)
	{
		set_weapon_id(previous_weapon_id);
	}
	else
	{
		set_engine_weapon(wp_autocharge);
	}

	quick_draw = true;
}

void quick_grenade()
{
	if (mod_weapon == ModWeapon::grenade)
	{
		return; // already in hand: throw it with the fire button
	}

	if (grenades <= 0)
	{
		play_named("crossbow_dry", 0.6F);
		DisplayInfoMsg("NO GRENADES LEFT", MP_WEAPON_AVAIL, DISPLAY_MSG_STD_TIME, MT_GENERAL);
		return;
	}

	if (weapon_time >= 0.0 && mod_weapon != ModWeapon::none)
	{
		return; // already using a weapon
	}

	grenade_return_id = current_weapon_id();
	select_mod_weapon(ModWeapon::grenade);
	draw_progress = 1.0;
	weapon_time = 0.0;
	weapon_hit_done = false;
}

bool mod_weapons_available()
{
	return bstone_mod_is_aog();
}

int active_weapon_slot()
{
	switch (mod_weapon)
	{
		case ModWeapon::knife: return 0;
		case ModWeapon::crossbow: return 1;
		case ModWeapon::grenade: return 2;
		case ModWeapon::shotgun: return 3;
		case ModWeapon::railgun: return 4;
		case ModWeapon::rotary: return 5;
		default: return -1;
	}
}

void select_weapon_slot(int slot)
{
	select_mod_weapon(
		slot == 0 ? ModWeapon::knife :
		slot == 1 ? ModWeapon::crossbow :
		slot == 2 ? ModWeapon::grenade :
		slot == 3 && has_shotgun ? ModWeapon::shotgun :
		slot == 4 && has_railgun ? ModWeapon::railgun :
		slot == 5 && has_rotary ? ModWeapon::rotary : ModWeapon::none);
}


std::string dossier_path()
{
	return get_profile_dir() + "bstone_mod_dossier.txt";
}

// the pieces found stay in the file across all games, so you can go back for the ones left behind
int load_dossier()
{
	auto mask = 0;

	if (auto* file = open_file(dossier_path(), "rb"))
	{
		if (std::fscanf(file, "DOSSIER %d", &mask) != 1)
		{
			mask = 0;
		}

		std::fclose(file);
	}

	return mask & 0x3F;
}

void store_dossier()
{
	dossier_mask |= load_dossier();

	if (auto* file = open_file(dossier_path(), "wb"))
	{
		std::fprintf(file, "DOSSIER %d\n", dossier_mask);
		std::fclose(file);
	}
}

// [mod] Goldfire dossier: one piece per mission, from the first allied scientist who helps you
const char* dossier_texts[6] = {
	"DOSSIER: THE MONEY\rGOLDFIRE PAYS FOR A PRIVATE ISLAND",
	"DOSSIER: THE PLANS\rA VILLA WITH CELLARS AND NO WINDOWS",
	"DOSSIER: THE BOATS\rSUPPLIES LEAVE EVERY FRIDAY NIGHT",
	"DOSSIER: THE MANIFESTS\rFURNITURE THAT EATS ONCE A DAY",
	"DOSSIER: THE MEDICAL NOTES\rGOLDFIRE TESTS THE SERUM ON HIMSELF",
	"DOSSIER: THE COORDINATES\rVILLA GOLDFIRE",
};

void give_dossier_piece()
{
	const auto ep = std::max(0, std::min(5, static_cast<int>(gamestate.episode)));
	const auto bit = 1 << ep;

	if ((dossier_mask & bit) != 0)
	{
		return;
	}

	dossier_mask |= bit;
	auto count = 0;

	for (auto i = 0; i < 6; ++i)
	{
		count += (dossier_mask >> i) & 1;
	}

	store_dossier();
	const auto text = std::string{dossier_texts[ep]} + "\r" + std::to_string(count) + " OF 6 - PRESS J TO READ IT";
	DisplayInfoMsg(text.c_str(), MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 4, MT_GENERAL);
	play_named("shop_buy", 0.6F);
	log_line("dossier: " + std::to_string(count) + "/6");
}

void take_dossier_folder_impl()
{
	const auto bit = 1 << std::max(0, std::min(5, static_cast<int>(gamestate.episode)));

	if ((dossier_mask & bit) != 0)
	{
		// a scientist already gave the piece of this mission
		credits += 200;
		play_named("shop_buy", 0.6F);
		DisplayInfoMsg("DOSSIER COPY\rYOU ALREADY HAVE THIS PIECE\r+200 CREDITS", MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 3, MT_GENERAL);
		return;
	}

	give_dossier_piece();
}

int dossier_pieces()
{
	return dossier_mask | load_dossier();
}

int dossier_count()
{
	const auto dossier_mask = dossier_pieces();
	auto count = 0;

	for (auto i = 0; i < 6; ++i)
	{
		count += (dossier_mask >> i) & 1;
	}

	return count;
}

void on_new_game()
{
	dossier_mask = load_dossier();
	briefed_episode = -1;
	credits = 0;
	crossbow_bolts = 20;
	grenades = 3;
	for (auto k = 0; k < ak_count; ++k)
	{
		ammo_mag[k] = 0;
		ammo_reserve[k] = 0;
	}

	cancel_reload();
	synced_weapon = -2;
	has_shotgun = false;
	has_railgun = false;
	has_rotary = false;
	has_big_mag = false;
	has_armor = false;
	pistol_rounds = 15;
}

void on_points_given(int points)
{
	if (points > 0 && bstone_mod_is_aog())
	{
		credits += std::max(1, points / 10);
	}
}

int scale_incoming_damage(int points)
{
	return has_armor ? std::max(1, (points * 3) / 4) : points;
}

void save_state(const std::string& path)
{
	auto file = open_file(path, "wb");

	if (file == nullptr)
	{
		return;
	}

	sync_engine_ammo();
	std::fprintf(file, "BSTONEMOD2\n%d %d %d %d %d %d %d %d %d %d\n", credits, crossbow_bolts, grenades,
		ammo_reserve[ak_shells], ammo_reserve[ak_rail],
		has_shotgun ? 1 : 0, has_railgun ? 1 : 0, has_big_mag ? 1 : 0, has_armor ? 1 : 0, pistol_rounds);

	for (auto k = 0; k < ak_count; ++k)
	{
		std::fprintf(file, "%d %d\n", ammo_mag[k], ammo_reserve[k]);
	}

	std::fprintf(file, "DOSSIER %d\n", dossier_mask);
	std::fprintf(file, "OXYGEN %d\n", static_cast<int>(world_oxygen()));
	std::fprintf(file, "ROTARY %d\n", has_rotary ? 1 : 0);
	std::fprintf(file, "PROGRESS 1\n");
	std::fclose(file);
}

void load_state(const std::string& path)
{
	auto file = open_file(path, "rb");

	if (file == nullptr)
	{
		return; // save made before the mod: current values are kept
	}

	char magic[16]{};
	int v[10]{};

	if (std::fscanf(file, "%15s %d %d %d %d %d %d %d %d %d %d", magic, &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7], &v[8], &v[9]) == 11 &&
		(std::string{magic} == "BSTONEMOD1" || std::string{magic} == "BSTONEMOD2"))
	{
		credits = v[0];
		crossbow_bolts = v[1];
		grenades = v[2];
		has_shotgun = v[5] != 0;
		has_railgun = v[6] != 0;
		has_big_mag = v[7] != 0;
		has_armor = v[8] != 0;
		pistol_rounds = std::max(0, std::min(pistol_mag_capacity(), v[9]));
		cancel_reload();

		if (std::string{magic} == "BSTONEMOD2")
		{
			for (auto k = 0; k < ak_count; ++k)
			{
				int m = 0;
				int r = 0;

				if (std::fscanf(file, "%d %d", &m, &r) == 2)
				{
					ammo_mag[k] = std::max(0, std::min(ammo_defs[k].capacity, m));
					ammo_reserve[k] = std::max(0, std::min(ammo_defs[k].reserve_max, r));
				}
			}

			char tag[16]{};
			int mask = 0;
			dossier_mask = (std::fscanf(file, "%15s %d", tag, &mask) == 2 && std::string{tag} == "DOSSIER") ? (mask & 0x3F) : 0;
			dossier_mask |= load_dossier();

			int air = 0;

			if (std::fscanf(file, "%15s %d", tag, &air) == 2 && std::string{tag} == "OXYGEN")
			{
				set_world_oxygen(air);
			}

			int rotary = 0;
			has_rotary = std::fscanf(file, "%15s %d", tag, &rotary) == 2 && std::string{tag} == "ROTARY" && rotary != 0;

			// game started before missions were counted: the previous ones count as finished
			int progress = 0;

			if ((std::fscanf(file, "%15s %d", tag, &progress) != 2 || std::string{tag} != "PROGRESS") && gamestate.episode > 0)
			{
				add_missions_done((1 << gamestate.episode) - 1);
			}
		}
		else
		{
			// saves of the version with a single counter: every weapon owned
			// starts again with a full magazine and a reserve
			for (auto k = 0; k < ak_count; ++k)
			{
				ammo_mag[k] = 0;
				ammo_reserve[k] = 0;
			}

			for (auto k = 0; k < ak_count; ++k)
			{
				if (kind_owned(k))
				{
					ammo_mag[k] = ammo_defs[k].capacity;
					ammo_reserve[k] = ammo_defs[k].capacity * 2;
				}
			}

			ammo_mag[ak_shells] = has_shotgun ? std::min(ammo_defs[ak_shells].capacity, v[3]) : 0;
			ammo_reserve[ak_shells] = has_shotgun ? std::min(ammo_defs[ak_shells].reserve_max, std::max(0, v[3] - ammo_mag[ak_shells])) : 0;
			ammo_mag[ak_rail] = has_railgun ? std::min(ammo_defs[ak_rail].capacity, v[4]) : 0;
			ammo_reserve[ak_rail] = has_railgun ? std::min(ammo_defs[ak_rail].reserve_max, std::max(0, v[4] - ammo_mag[ak_rail])) : 0;
		}

		synced_weapon = -2; // the magazine of the weapon in hand goes back into the engine counter
	}

	std::fclose(file);
}

ShopState get_shop_state()
{
	auto st = ShopState{};
	st.credits = credits;
	st.crossbow_bolts = crossbow_bolts;
	st.grenades = grenades;
	st.shells = ammo_reserve[ak_shells];
	st.rail_cells = ammo_reserve[ak_rail];
	st.has_shotgun = has_shotgun;
	st.has_railgun = has_railgun;
	st.has_big_mag = has_big_mag;
	st.has_armor = has_armor;
	return st;
}

void set_shop_state(const ShopState& st)
{
	credits = st.credits;
	crossbow_bolts = std::min(40, st.crossbow_bolts);
	grenades = std::min(9, st.grenades);
	ammo_reserve[ak_shells] = std::min(ammo_defs[ak_shells].reserve_max, st.shells);
	ammo_reserve[ak_rail] = std::min(ammo_defs[ak_rail].reserve_max, st.rail_cells);
	has_shotgun = st.has_shotgun;
	has_railgun = st.has_railgun;

	// weapon just bought: full magazine from the reserve
	if (has_shotgun && ammo_mag[ak_shells] == 0)
	{
		refill_from_reserve(ak_shells, 1000);
	}

	if (has_railgun && ammo_mag[ak_rail] == 0)
	{
		refill_from_reserve(ak_rail, 1000);
	}

	if (st.has_big_mag && !has_big_mag)
	{
		pistol_rounds = 25;
	}

	has_big_mag = st.has_big_mag;
	has_armor = st.has_armor;
}

bool weapon_slot_available(int slot)
{
	return slot <= 2 || (slot == 3 && has_shotgun) || (slot == 4 && has_railgun) || (slot == 5 && has_rotary);
}

// ==========================================================================
// Dark areas with red sirens and flashlight
// ==========================================================================

namespace {

bool dark_areas[NUMAREAS]{};
bool is_dark_now = false;
bool flashlight_on = false;

bool player_hidden_in_dark()
{
	return is_dark_now && !flashlight_on;
}
double siren_phase = 0.0;
double light_level = 1.0;      // 1 = normal light, 0 = dark
double siren_sound_timer = 0.0;

void compute_dark_areas()
{
	std::fill(std::begin(dark_areas), std::end(dark_areas), false);

	// mod levels: dark areas are listed in maps/map_<index>_dark.txt (numbers separated by spaces)
	if (bstone_mod_is_aog() && current_is_mod_level)
	{
		ensure_mod_dir();
		const auto global_index = (gamestate.episode * 15) + gamestate.mapon;
		const auto path = mod_dir + "maps/map_" + std::to_string(global_index) + "_dark.txt";
		auto count = 0;

		if (auto* file = open_file(path, "rb"))
		{
			int a;

			while (std::fscanf(file, "%d", &a) == 1)
			{
				if (a >= 0 && a < NUMAREAS && !dark_areas[a])
				{
					dark_areas[a] = true;
					++count;
				}
			}

			std::fclose(file);
		}

		log_line("dark areas on this floor: " + std::to_string(count));
		return;
	}

	if (!bstone_mod_is_aog() || mapsegs[0].empty())
	{
		return;
	}

	int stone[NUMAREAS]{};
	int walls[NUMAREAS]{};
	int tiles[NUMAREAS]{};
	const auto* plane = mapsegs[0].data();

	const auto is_stone = [](int t) { return t == 7 || t == 8 || t == 23; };

	for (auto y = 1; y < 63; ++y)
	{
		for (auto x = 1; x < 63; ++x)
		{
			const auto v = static_cast<int>(plane[(y * 64) + x]);

			if (v < AREATILE || v >= AREATILE + NUMAREAS)
			{
				continue;
			}

			const auto a = v - AREATILE;
			++tiles[a];

			for (const auto& d : {std::pair<int, int>{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
			{
				const auto n = static_cast<int>(plane[((y + d.second) * 64) + x + d.first]);

				if (n >= 1 && n <= 63)
				{
					++walls[a];
					stone[a] += is_stone(n) ? 1 : 0;
				}
			}
		}
	}

	auto count = 0;

	for (auto a = 0; a < NUMAREAS; ++a)
	{
		if ((tiles[a] >= 6 && walls[a] > 0 && (stone[a] * 100) / walls[a] >= 60) ||
			(tiles[a] > 0 && SDL_getenv("BSTONE_MOD_DARK_TEST") != nullptr))
		{
			dark_areas[a] = true;
			++count;
		}
	}

	log_line("dark areas on this floor: " + std::to_string(count));
}

bool is_quiet_dark_level()
{
	const auto global_index = (gamestate.episode * 15) + gamestate.mapon;
	return current_is_mod_level && global_index >= 71;
}

// beacon pulse (0..1): two close flashes every 1.1 seconds
double siren_pulse()
{
	// cargo ship, hull and villa: just dark, no emergency beacons
	if (is_quiet_dark_level())
	{
		return 0.0;
	}

	const auto t = std::fmod(siren_phase, 1.1);
	const auto blink = [](double x) { return x >= 0.0 && x < 0.16 ? std::sin((x / 0.16) * 3.14159) : 0.0; };
	return std::max(blink(t), 0.8 * blink(t - 0.24));
}

bool siren_is_lit()
{
	return siren_pulse() > 0.35;
}

// real sirens on the ceiling of dark areas (sprite 916 off / 917 on)
void place_sirens()
{
	auto count = 0;

	if (mapsegs[0].empty() || mapsegs[1].empty() || is_quiet_dark_level())
	{
		return;
	}

	auto* p0 = mapsegs[0].data();
	auto* p1 = mapsegs[1].data();
	std::vector<std::pair<int, int>> placed;

	const auto is_floor_of = [&](int x, int y, int a) {
		return static_cast<int>(p0[(y * 64) + x]) == AREATILE + a && p1[(y * 64) + x] == 0;
	};

	for (auto y = 2; y < 62; ++y)
	{
		for (auto x = 2; x < 62; ++x)
		{
			const auto a = static_cast<int>(p0[(y * 64) + x]) - AREATILE;

			if (a < 0 || a >= NUMAREAS || !dark_areas[a] || p1[(y * 64) + x] != 0)
			{
				continue;
			}

			if (!is_floor_of(x + 1, y, a) || !is_floor_of(x - 1, y, a) ||
				!is_floor_of(x, y + 1, a) || !is_floor_of(x, y - 1, a))
			{
				continue;
			}

			auto too_close = false;

			for (const auto& q : placed)
			{
				if (std::abs(q.first - x) < 5 && std::abs(q.second - y) < 5)
				{
					too_close = true;
					break;
				}
			}

			if (too_close)
			{
				continue;
			}

			p1[(y * 64) + x] = static_cast<std::uint16_t>(616);
			placed.emplace_back(x, y);
			++count;
		}
	}

	log_line("ceiling sirens: " + std::to_string(count));
}

void animate_sirens()
{
	constexpr auto off_id = 916;
	constexpr auto on_id = 917;
	const auto lit = siren_is_lit();

	for (auto s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->shapenum == off_id || s->shapenum == on_id)
		{
			s->shapenum = static_cast<std::int16_t>(lit ? on_id : off_id);
			s->lighting = static_cast<std::int8_t>(lit ? LAMP_ON_SHADING : 0);
		}
	}
}

void update_lighting(double dt)
{
	// F key: weapon flashlight
	static auto was_f_down = false;
	const auto is_f_down = Keyboard[ScanCode::sc_f] && !Keyboard[ScanCode::sc_backspace];

	if (is_f_down && !was_f_down)
	{
		flashlight_on = !flashlight_on;
		play_named(flashlight_on ? "flashlight_on" : "flashlight_off", 0.6F);
	}

	was_f_down = is_f_down;

	const auto area = player != nullptr ? static_cast<int>(player->areanumber) : -1;
	is_dark_now = area >= 0 && area < NUMAREAS && (dark_areas[area] || SDL_getenv("BSTONE_MOD_DARK_TEST") != nullptr);

	// smooth light transition
	const auto target = is_dark_now ? 0.0 : 1.0;
	light_level += (target - light_level) * std::min(1.0, dt * 3.0);

	// original Aliens of Gold values: shade_max 51, normalshade_div 6
	// high shade_max = darker in the distance; high normalshade_div = more'
	// light near the player (flashlight effect)
	// siren flash: for an instant the room lights up red
	const auto flash = is_dark_now ? siren_pulse() : 0.0;
	const auto dark_max = (flashlight_on ? 60.0 : 70.0) - (flash * 12.0);
	const auto dark_div = (flashlight_on ? 8.0 : 3.0) + (flash * 2.0);

	// Floor 0 at night in the rain: some haze in the distance
	const auto outdoor_night = is_mod_level() && gamestate.episode == 0 && gamestate.mapon == 11 && area > 1;
	const auto base_max = outdoor_night ? 58.0 : 51.0;
	const auto base_div = outdoor_night ? 5.0 : 6.0;
	auto new_max = static_cast<int>(dark_max + ((base_max - dark_max) * light_level));
	auto new_div = static_cast<int>(dark_div + ((base_div - dark_div) * light_level) + 0.5);

	// muzzle light: for an instant you see further
	gun_flash = std::max(0.0, gun_flash - (dt / 0.09));

	if (gun_flash > 0.0 && (shading_option || is_dark_now))
	{
		new_max -= static_cast<int>(gun_flash * 24.0);
		new_div += static_cast<int>(gun_flash * 4.0);
	}

	if (new_max != shade_max || new_div != normalshade_div)
	{
		shade_max = new_max;
		normalshade_div = std::max(1, new_div);
		update_normalshade();
	}

	animate_sirens();

	if (is_dark_now)
	{
		siren_phase += dt;
		siren_sound_timer -= dt;

		if (siren_sound_timer <= 0.0 && !is_quiet_dark_level())
		{
			siren_sound_timer = 7.0;
			play_named("siren", 0.18F);
		}
	}
	else
	{
		siren_sound_timer = 1.0;
	}
}

} // namespace

bool force_shading() noexcept
{
	return light_level < 0.98;
}

void set_shading_option(bool is_enabled)
{
	shading_option = is_enabled;
}


// ==========================================================================
// Particles: blood on hits, smoke after explosions
// ==========================================================================

void on_actor_hit(objtype* ob, int damage)
{
	if (!bstone_mod_is_aog() || ob == nullptr || player == nullptr || damage <= 0)
	{
		return;
	}

	// the cloud moves slightly towards the player, so it shows in front of the enemy
	const auto x = ob->x + ((player->x - ob->x) * 0.12);
	const auto y = ob->y + ((player->y - ob->y) * 0.12);

	switch (ob->obclass)
	{
		case hang_terrotobj:
		case electroobj:
		case mech_guardianobj:
		case floatingbombobj:
		case volatiletransportobj:
		case podobj:
			bstone_mod_spawn_fx(x, y, 943, 4, 3); // robots: sparks
			add_dyn_light(x, y, 2.0, 0.8, 1.0F, 0.7F, 0.3F, 0.08);
			break;

		case rentacopobj:
		case swatobj:
		case proguardobj:
		case gen_scientistobj:
		case goldsternobj:
			bstone_mod_spawn_fx(x, y, 935, 4, 4); // humans: red blood
			break;

		case blakeobj: // creatures of the mod
			if (mod_actor_is_machine(ob))
			{
				bstone_mod_spawn_fx(x, y, 943, 4, 3);
				add_dyn_light(x, y, 2.0, 0.8, 1.0F, 0.7F, 0.3F, 0.08);
			}
			else
			{
				bstone_mod_spawn_fx(x, y, mod_actor_is_human(ob) ? 935 : 939, 4, 4);
			}
			break;

		default:
			bstone_mod_spawn_fx(x, y, 939, 4, 4); // aliens and mutants: green blood
			break;
	}
}

void on_explosion(double x, double y)
{
	if (!bstone_mod_is_aog())
	{
		return;
	}

	bstone_mod_spawn_fx(x, y, 947, 6, 9);
	add_dyn_light(x, y, 7.0, 2.2, 1.0F, 0.55F, 0.18F, 0.5);
}

void on_enemy_shot(double x, double y)
{
	if (player == nullptr)
	{
		return;
	}

	const auto d = std::abs(x - player->x) + std::abs(y - player->y);

	if (d < 10.0)
	{
		gun_flash = std::max(gun_flash, 0.55 * (1.0 - (d / 10.0)));
	}

	add_dyn_light(x, y, 4.5, 1.3, 1.0F, 0.65F, 0.3F, 0.07); // flash of the enemy weapon
}

// ==========================================================================
// Modern effects of the hardware renderer: coloured dynamic lights, haze,
// colour correction, vignette and grain (shading mode 2/3 in the shaders)
// ==========================================================================

bool render_fx_enabled()
{
	static const auto disabled = SDL_getenv("BSTONE_MOD_NO_FX") != nullptr;
	return !disabled && bstone_mod_is_aog() && player != nullptr;
}

namespace {

struct FxLight
{
	double x;
	double y;
	double radius;
	double intensity;
	float r;
	float g;
	float b;
	double priority; // lower = more important
};

void collect_fx_lights(std::vector<FxLight>& out)
{
	const auto px = player->x;
	const auto py = player->y;
	const auto t = static_cast<double>(SDL_GetTicks()) / 1000.0;

	auto add = [&](double x, double y, double radius, double intensity, float r, float g, float b, double bias)
	{
		const auto d = std::hypot(x - px, y - py);

		if (d - radius > 18.0 || intensity <= 0.01)
		{
			return;
		}

		out.push_back(FxLight{x, y, radius, intensity, r, g, b, d + bias});
	};

	for (const auto& l : dyn_lights)
	{
		const auto k = l.life / std::max(0.001, l.max_life);
		add(l.x, l.y, l.radius, l.intensity * k, l.r, l.g, l.b, -100.0);
	}

	for (auto* ob = player->next; ob != nullptr; ob = ob->next)
	{
		const auto x = ob->x;
		const auto y = ob->y;

		switch (ob->obclass)
		{
			case explosionobj:
			case gr_explosionobj:
			case bfg_explosionobj:
				add(x, y, 6.0, 1.7 + (0.3 * std::sin(t * 40.0)), 1.0F, 0.55F, 0.2F, -50.0);
				break;

			case grenadeobj:
			case bfg_shotobj:
			case electroshotobj:
				add(x, y, 4.0, 1.2, 0.35F, 1.0F, 0.6F, -40.0);
				break;

			case spider_mutantshotobj:
			case breather_beastshotobj:
			case cyborg_warriorshotobj:
			case reptilian_warriorshotobj:
			case acid_dragonshotobj:
			case mech_guardianshotobj:
			case goldmorphshotobj:
			case liquidshotobj:
			case podshotobj:
			case scanshotobj:
			case dogshotobj:
			case lcanshotobj:
				add(x, y, 3.5, 1.1, 0.4F, 1.0F, 0.35F, -40.0);
				break;

			default:
				break;
		}
	}

	for (auto sp = statobjlist.data(); sp != laststatobj; ++sp)
	{
		if (sp->shapenum == -1)
		{
			continue;
		}

		const auto x = sp->tilex + 0.5;
		const auto y = sp->tiley + 0.5;
		const auto shape = sp->shapenum;

		if (shape == 917)
		{
			// siren on: flashing red
			const auto pulse = 0.5 + (0.5 * std::sin(t * 7.0));
			add(x, y, 5.0, 1.4 * pulse, 1.0F, 0.12F, 0.08F, -10.0);
		}
		else if (shape == 972 || shape == 975 || shape == 961)
		{
			add(x, y, 3.4, 0.55 + (0.08 * std::sin(t * 3.0)), 0.25F, 0.8F, 1.0F, 3.0); // reactor, console, ticket office
		}
		else if (shape == 978)
		{
			add(x, y, 4.0, 0.7 + (0.5 * std::sin(t * 6.0)), 1.0F, 0.12F, 0.1F, -5.0); // relay on
		}
		else if (shape == 966 || shape == 967)
		{
			add(x, y, 2.6, 0.6, shape == 966 ? 1.0F : 0.1F, shape == 966 ? 0.1F : 1.0F, 0.1F, 3.0); // traffic lights
		}
		else if (shape == 990 || shape == 992 || shape == 998)
		{
			add(x, y, 4.2, 0.6, 1.0F, 0.75F, 0.42F, 4.0); // chandeliers, lamps, garden lamp posts
		}
		else if (shape == 926)
		{
			add(x, y, 4.0, 0.9 + (0.5 * std::sin(t * 12.0)), 1.0F, 0.1F, 0.1F, -10.0);
		}
		else if (shape == SPR_STAT_14 || shape == SPR_STAT_55 || shape == SPR_STAT_56)
		{
			add(x, y, 3.2, 0.35, 1.0F, 0.92F, 0.75F, 5.0); // ceiling lamps
		}
		else if (shape == SPR_STAT_3 || shape == SPR_STAT_58)
		{
			add(x, y, 2.8, 0.4, 1.0F, 0.85F, 0.6F, 5.0); // floor lamps
		}
		else if (shape >= pickup_sprite_first && shape < pickup_sprite_first + pickup_kind_count)
		{
			const auto k = shape - pickup_sprite_first;

			if (k == ak_ion || k == ak_rail || k == pickup_grenades)
			{
				add(x, y, 1.2, 0.5, 0.3F, 0.9F, 1.0F, 8.0); // the cells glow a little'
			}
			else if (k == ak_pdu)
			{
				add(x, y, 1.2, 0.5, 1.0F, 0.5F, 0.15F, 8.0);
			}
		}
	}
}

} // namespace

void get_render_fx(float fx[19][4], float screen_w, float screen_h)
{
	for (auto i = 0; i < 19; ++i)
	{
		fx[i][0] = fx[i][1] = fx[i][2] = fx[i][3] = 0.0F;
	}

	if (player == nullptr)
	{
		return;
	}

	static std::vector<FxLight> lights;
	lights.clear();
	collect_fx_lights(lights);
	std::sort(lights.begin(), lights.end(), [](const FxLight& a, const FxLight& b) { return a.priority < b.priority; });

	for (auto i = 0; i < 8 && i < static_cast<int>(lights.size()); ++i)
	{
		const auto& l = lights[static_cast<std::size_t>(i)];
		fx[i][0] = static_cast<float>(l.x);
		fx[i][1] = static_cast<float>(l.y);
		fx[i][2] = static_cast<float>(l.radius);
		fx[i][3] = static_cast<float>(l.intensity);
		fx[8 + i][0] = l.r;
		fx[8 + i][1] = l.g;
		fx[8 + i][2] = l.b;
		fx[8 + i][3] = 1.0F;
	}

	const auto outdoor = mod_level_has_elevator_shortcut() && gamestate.episode == 0; // Floor 0 in the street
	const auto t = static_cast<float>(SDL_GetTicks() % 100000U) / 1000.0F;

	fx[16][0] = t;          // time (animated grain)
	fx[16][1] = 0.035F;     // grain
	fx[16][2] = 0.55F;      // vignette
	fx[16][3] = 1.18F;      // saturation/contrast

	fx[17][0] = screen_w;
	fx[17][1] = screen_h;
	fx[17][2] = outdoor ? 0.07F : 0.035F; // haze density per tile

	if (outdoor)
	{
		fx[18][0] = 0.10F; fx[18][1] = 0.11F; fx[18][2] = 0.16F; fx[18][3] = 0.75F;
	}
	else
	{
		fx[18][0] = 0.03F; fx[18][1] = 0.035F; fx[18][2] = 0.05F; fx[18][3] = 0.55F;
	}
}

int siren_red_level(int max_level)
{
	if (!is_dark_now || light_level > 0.9 || is_quiet_dark_level())
	{
		return 0;
	}

	// constant red tint + strong siren flashes
	return static_cast<int>(1.0 + (siren_pulse() * (max_level - 2.2)) + 0.5);
}

// ==========================================================================
// Enemies in different positions
// ==========================================================================

void randomize_enemies(std::uint16_t* plane0, std::uint16_t* plane1)
{
	if (!bstone_mod_is_aog())
	{
		return;
	}

	// groups of 4 codes (one direction each) of the "idle enemies"
	static const int groups[] = {
		108, 144, 180,          // sector guards
		116, 152, 188,          // scientists
		126, 162, 198,          // elite guards
		216, 234, 252,          // SWAT
		260, 278, 296, 328, 346, 364, // spheres/floating mines
	};

	const auto group_base = [](int code) -> int
	{
		for (const auto g : groups)
		{
			if (code >= g && code < g + 4)
			{
				return g;
			}
		}

		return -1;
	};

	auto start_x = -1;
	auto start_y = -1;

	for (auto i = 0; i < 64 * 64; ++i)
	{
		if (plane1[i] >= 19 && plane1[i] <= 22)
		{
			start_x = i % 64;
			start_y = i / 64;
		}
	}

	// patrol lanes: from the arrows (90..97) follow the direction up to the next
	// arrow or a wall; no idle enemy may end up there
	std::vector<bool> lane(64 * 64, false);

	for (auto i = 0; i < 64 * 64; ++i)
	{
		const auto v = static_cast<int>(plane1[i]);

		if (v < 90 || v > 97)
		{
			continue;
		}

		static const int dxs[8] = {1, 1, 0, -1, -1, -1, 0, 1};
		static const int dys[8] = {0, -1, -1, -1, 0, 1, 1, 1};
		auto lx = i % 64;
		auto ly = i / 64;
		lane[i] = true;

		for (auto step = 0; step < 64; ++step)
		{
			lx += dxs[v - 90];
			ly += dys[v - 90];

			if (lx < 1 || ly < 1 || lx > 62 || ly > 62)
			{
				break;
			}

			const auto j = (ly * 64) + lx;
			const auto t = static_cast<int>(plane0[j]);

			if (!(t >= AREATILE || (t >= 88 && t <= 105)) || (plane1[j] >= 90 && plane1[j] <= 97))
			{
				break;
			}

			lane[j] = true;
		}
	}

	static std::mt19937 rng{std::random_device{}()};
	auto moved = 0;

	for (auto y = 1; y < 63; ++y)
	{
		for (auto x = 1; x < 63; ++x)
		{
			const auto code = static_cast<int>(plane1[(y * 64) + x]);
			const auto base = group_base(code);
			const auto here = static_cast<int>(plane0[(y * 64) + x]);

			if (base < 0 || here < AREATILE || here >= AREATILE + NUMAREAS)
			{
				continue; // not an idle enemy, or lying in ambush
			}

			if ((rng() % 100) < 25)
			{
				continue; // some stay at their post
			}

			// free points of the same area within 6 tiles
			int candidates[169];
			auto count = 0;

			for (auto ny = std::max(1, y - 6); ny <= std::min(62, y + 6); ++ny)
			{
				for (auto nx = std::max(1, x - 6); nx <= std::min(62, x + 6); ++nx)
				{
					const auto i = (ny * 64) + nx;

					if (plane0[i] != here || plane1[i] != 0 || lane[i] || mesh_tile_taken(nx, ny))
					{
						continue;
					}

					if (start_x >= 0 && std::abs(nx - start_x) + std::abs(ny - start_y) < 8)
					{
						continue; // never on top of the player at the start
					}

					// not in front of a door
					auto near_door = false;

					for (const auto& d : {std::pair<int, int>{1, 0}, {-1, 0}, {0, 1}, {0, -1}})
					{
						const auto n = plane0[((ny + d.second) * 64) + nx + d.first];
						near_door = near_door || (n >= 88 && n <= 105);
					}

					if (!near_door && count < 169)
					{
						candidates[count++] = i;
					}
				}
			}

			if (count == 0)
			{
				continue;
			}

			const auto target = candidates[rng() % static_cast<unsigned>(count)];
			plane1[(y * 64) + x] = 0;
			plane1[target] = static_cast<std::uint16_t>(base + static_cast<int>(rng() % 4));
			++moved;
		}
	}

	log_line("enemies moved: " + std::to_string(moved));
}

bool is_mod_weapon_active()
{
	return mod_weapon != ModWeapon::none;
}

bool hides_engine_weapon()
{
	if (mod_weapon != ModWeapon::none)
	{
		return true;
	}

	// redrawn weapons (only if the artwork is installed)
	const auto* prefix = engine_weapon_prefix(gamestate.weapon);
	return prefix != nullptr && bstone_mod_is_aog() && get_sprite(std::string{prefix} + "_0") != nullptr;
}

void on_ammo_given(int amount)
{
	static_cast<void>(amount); // ammo is now per weapon: see redirect_give_ammo
}

bool redirect_give_ammo(int amount)
{
	if (!bstone_mod_is_aog() || amount <= 0)
	{
		return false;
	}

	auto kind = current_ammo_kind();

	if (kind < 0)
	{
		for (const auto k : {ak_rifle, ak_sfp, ak_ion, ak_pdu})
		{
			if (kind_owned(k))
			{
				kind = k;
				break;
			}
		}
	}

	if (kind < 0)
	{
		crossbow_bolts = std::min(crossbow_max_bolts, crossbow_bolts + std::max(1, amount / 2));
		weapon_icon_drawn = false;
		return true;
	}

	const auto& def = ammo_defs[kind];
	const auto rounds = std::max(1, (amount * def.capacity) / 12);
	ammo_reserve[kind] = std::min(def.reserve_max, ammo_reserve[kind] + rounds);
	ComputeAvailWeapons();

	if (current_ammo_kind() == kind && ammo_mag[kind] == 0)
	{
		start_reload(kind);
	}

	return true;
}

bool on_weapon_given(int weapon)
{
	const auto kind = engine_weapon_kind(weapon);

	if (!bstone_mod_is_aog() || kind < 0)
	{
		return false;
	}

	const auto& def = ammo_defs[kind];

	if (ammo_mag[kind] < def.capacity)
	{
		ammo_mag[kind] = def.capacity;
	}

	ammo_reserve[kind] = std::min(def.reserve_max, ammo_reserve[kind] + def.capacity);
	synced_weapon = -2;
	return true;
}

int on_ammo_pickup(int shapenum, bool small)
{
	if (!bstone_mod_is_aog())
	{
		return -1;
	}

	auto kind = shapenum - pickup_sprite_first;

	if (kind < 0 || kind >= pickup_kind_count)
	{
		kind = choose_pickup_kind();
	}

	return give_pickup(kind, small);
}

void adjust_avail_weapons()
{
	if (!bstone_mod_is_aog())
	{
		return;
	}

	auto usable = 1 << wp_autocharge;

	for (auto k = 0; k < ak_pdu + 1; ++k)
	{
		if (ammo_mag[k] + ammo_reserve[k] > 0)
		{
			usable |= 1 << kind_engine_weapon(k);
		}
	}

	gamestate.useable_weapons = static_cast<std::int8_t>(usable & gamestate.weapons);
}

bool on_mag_empty()
{
	if (!bstone_mod_is_aog())
	{
		return false;
	}

	const auto kind = engine_weapon_kind(gamestate.weapon);

	if (kind < 0)
	{
		return false;
	}

	if (switch_to_pistol())
	{
		return true;
	}

	if (ammo_reserve[kind] <= 0)
	{
		return false;
	}

	start_reload(kind);
	return true;
}

bool block_engine_fire()
{
	return bstone_mod_is_aog() && reload_t >= 0.0 && mod_weapon == ModWeapon::none && engine_weapon_kind(gamestate.weapon) >= 0;
}

bool ammo_crate_useful()
{
	for (auto k = 0; k < ak_count; ++k)
	{
		if (kind_owned(k) && ammo_reserve[k] < ammo_defs[k].reserve_max)
		{
			return true;
		}
	}

	return false;
}

void give_ammo_crate()
{
	for (auto k = 0; k < ak_count; ++k)
	{
		if (kind_owned(k))
		{
			ammo_reserve[k] = std::min(ammo_defs[k].reserve_max, ammo_reserve[k] + ammo_defs[k].capacity);
		}
	}

	ComputeAvailWeapons();
}

// ==========================================================================
// Floor 0
// ==========================================================================

namespace {

constexpr int mod_level_episode = 0;
constexpr int mod_level_map = 11;          // free slot of Mission 1
constexpr int mod_sprite_first_id = 900;   // new sprites beyond those of the game
constexpr int mod_sprite_count = 170;      // 916/917 siren, 918-921 impact, 922-926 camera, 927-934 ammo, 935-952 particles,
											// 955 rat, 956 control room monitor,
											// 957-999 furniture (tools/blender/props.py), 1000-1034 creatures and vehicles, 1035-1036 rotary cannon and belt, 1040-1059 street furniture, 1060-1065 hangar controls
constexpr int mod_static_count = 100;      // only ids 900-999 have a map code (600-699)
constexpr int mod_map_code_first = 600;    // new object codes in the map

int mod_static_base = -1;
bool pages_patched = false;
std::vector<std::vector<std::uint8_t>> mod_sprites(mod_sprite_count);
bool mod_sprites_loaded = false;

std::vector<std::uint8_t> read_file(const std::string& path)
{
	auto result = std::vector<std::uint8_t>{};
	auto file = open_file(path, "rb");

	if (file == nullptr)
	{
		return result;
	}

	std::fseek(file, 0, SEEK_END);
	const auto size = std::ftell(file);
	std::fseek(file, 0, SEEK_SET);

	if (size > 0 && size < (1 << 20))
	{
		result.resize(static_cast<std::size_t>(size));

		if (std::fread(result.data(), 1, result.size(), file) != result.size())
		{
			result.clear();
		}
	}

	std::fclose(file);
	return result;
}

// Mod levels (global index = episode * 15 + slot)
struct ModLevelInfo
{
	int global_index;
	const char* location;
	const char* floor_label;
};

constexpr ModLevelInfo mod_levels[] = {
	{11, "STAR INSTITUTE - EXTERIOR", "FLOOR: 0"},
	{13, "STAR INSTITUTE - HANGAR", "HANGAR"},
	{15 + 11, "FLOATING FORTRESS - DOCKING BAY", "DOCK"},
	{2 * 15 + 11, "UNDERGROUND - ABANDONED STATION", "FLOOR: 0"},
	{3 * 15 + 11, "UNDERGROUND - FREIGHT YARD", "FLOOR: 0"},
	{4 * 15 + 11, "HABITAT II - CARGO SHIP AURIGA", "FLOOR: 0"},
	{5 * 15 + 11, "SATELLITE DEFENSE - OUTER HULL", "FLOOR: 0"},
	{5 * 15 + 12, "VILLA GOLDFIRE - GROUNDS", "GROUNDS"},
	{5 * 15 + 13, "VILLA GOLDFIRE - THE HOUSE", "VILLA"},
	{5 * 15 + 14, "VILLA GOLDFIRE - ROOFTOP", "ROOF"},
};

constexpr int hangar_global_index = 13;
constexpr int cargo_global_index = (4 * 15) + 11;
constexpr int villa_first_index = (5 * 15) + 12;
constexpr int villa_last_index = (5 * 15) + 14;
constexpr int levels_per_episode_aog = 15;

std::string mod_map_path(int global_index)
{
	ensure_mod_dir();
	return mod_dir + "maps/map_" + std::to_string(global_index) + ".flr";
}

const ModLevelInfo* find_mod_level(int global_index)
{
	for (const auto& l : mod_levels)
	{
		if (l.global_index == global_index)
		{
			return file_exists(mod_map_path(global_index)) ? &l : nullptr;
		}
	}

	return nullptr;
}

// floor name to show (mod levels have their own)
std::string floor_display_name()
{
	const auto global = gamestate.episode * levels_per_episode_aog + gamestate.mapon;

	for (const auto& l : mod_levels)
	{
		if (l.global_index == global)
		{
			auto label = std::string{l.floor_label};
			const auto colon = label.find(':');

			if (colon != std::string::npos)
			{
				label.erase(colon, 1);
			}

			return label;
		}
	}

	return "FLOOR " + std::to_string(gamestate.mapon);
}

} // namespace

std::string mod_level_place()
{
	const auto global = gamestate.episode * levels_per_episode_aog + gamestate.mapon;

	for (const auto& l : mod_levels)
	{
		if (l.global_index == global)
		{
			const auto name = std::string{l.location};
			const auto dash = name.find(" - ");
			return dash == std::string::npos ? name : name.substr(dash + 3);
		}
	}

	static const char* names[6] = {"STAR INSTITUTE", "FLOATING FORTRESS", "UNDERGROUND NETWORK", "STAR PORT", "HABITAT II", "SATELLITE DEFENSE"};
	return std::string{names[std::max(0, std::min(5, static_cast<int>(gamestate.episode)))]} + " / FLOOR " + std::to_string(gamestate.mapon);
}

namespace {

bool mod_level_available()
{
	return find_mod_level(mod_level_map) != nullptr;
}

int current_mod_global = -1;

// Wall textures of a single level: maps/map_<n>_walls/page_<p>.raw.
// The original pages are restored when the level changes.
std::map<int, std::vector<std::uint8_t>> level_page_backup;
std::vector<bool> dirty_wall_pages(256, false);

void apply_level_pages(int global_index)
{
	if (globals_page_mgr_get == nullptr)
	{
		return;
	}

	for (const auto& b : level_page_backup)
	{
		auto* dst = const_cast<std::uint8_t*>(globals_page_mgr_get(b.first));

		if (dst != nullptr)
		{
			std::copy(b.second.cbegin(), b.second.cend(), dst);
			dirty_wall_pages[static_cast<std::size_t>(b.first)] = true;
		}
	}

	level_page_backup.clear();

	if (find_mod_level(global_index) == nullptr)
	{
		return;
	}

	auto count = 0;

	for (auto page = 0; page < 202; ++page)
	{
		const auto data = read_file(mod_dir + "maps/map_" + std::to_string(global_index) + "_walls/page_" + std::to_string(page) + ".raw");

		if (data.size() != 4096)
		{
			continue;
		}

		auto* dst = const_cast<std::uint8_t*>(globals_page_mgr_get(page));

		if (dst == nullptr)
		{
			continue;
		}

		level_page_backup[page] = std::vector<std::uint8_t>(dst, dst + 4096);
		std::copy(data.cbegin(), data.cend(), dst);
		dirty_wall_pages[static_cast<std::size_t>(page)] = true;
		++count;
	}

	if (count > 0)
	{
		log_line("level textures: " + std::to_string(count));
	}
}

// Replaces in memory some wall/floor pages that no original level
// uses (walls 27 and 47, textures 19 and 20) with those of the mod.
void patch_wall_pages()
{
	if (pages_patched || globals_page_mgr_get == nullptr)
	{
		return;
	}

	pages_patched = true;
	ensure_mod_dir();
	auto patched = 0;

	for (auto page = 0; page < 256; ++page)
	{
		const auto data = read_file(mod_dir + "walls/page_" + std::to_string(page) + ".raw");

		if (data.size() != 4096)
		{
			continue;
		}

		auto* dst = const_cast<std::uint8_t*>(globals_page_mgr_get(page));

		if (dst != nullptr)
		{
			std::copy(data.cbegin(), data.cend(), dst);
			++patched;
		}
	}

	log_line("wall pages replaced: " + std::to_string(patched));
}

} // namespace

// --- floor chosen from the menu
int start_floor = -1;

void set_start_floor(int map)
{
	start_floor = map;
}

int get_start_level(int episode, int default_level)
{
	if (start_floor >= 0)
	{
		start_transition_theme = -1; // no trip: start from there'
		return start_floor;
	}

	if (const auto* test_level = SDL_getenv("BSTONE_MOD_START_LEVEL"))
	{
		const auto g = std::atoi(test_level);

		if (g / levels_per_episode_aog == episode && (find_mod_level(g) != nullptr || (g % levels_per_episode_aog >= 1 && g % levels_per_episode_aog <= 10)))
		{
			return g % levels_per_episode_aog;
		}
	}

	// missions 2-6 chosen from the menu start with the trip from the previous mission
	start_transition_theme = (bstone_mod_is_aog() && episode >= 1 && episode <= 5) ? episode - 1 : -1;

	// Mission 5: the trip is flown from the cargo ship bridge, at the end of floor 0
	if (episode == 4 && find_mod_level(cargo_global_index) != nullptr)
	{
		start_transition_theme = -1;
	}

	// every mission with a mod "floor 0" starts there'
	if (bstone_mod_is_aog() && find_mod_level((episode * levels_per_episode_aog) + 11) != nullptr)
	{
		return 11;
	}

	return default_level;
}

void override_map(int global_map_index, std::uint16_t* plane0, std::uint16_t* plane1)
{
	patch_wall_pages();

	if (!bstone_mod_is_aog())
	{
		return;
	}

	apply_level_pages(global_map_index);
	load_level_mesh(find_mod_level(global_map_index) != nullptr ? global_map_index : -1);

	if (find_mod_level(global_map_index) == nullptr)
	{
		randomize_enemies(plane0, plane1);
		return;
	}

	const auto data = read_file(mod_map_path(global_map_index));

	if (data.size() != 2 * 64 * 64 * 2)
	{
		return;
	}

	// BStone .flr format: two 64x64 uint16 planes, rotated (x outer)
	const auto words = reinterpret_cast<const std::uint16_t*>(data.data());

	for (auto x = 0; x < 64; ++x)
	{
		for (auto y = 0; y < 64; ++y)
		{
			plane0[(y * 64) + x] = words[(x * 64) + y];
			plane1[(y * 64) + x] = words[4096 + (x * 64) + y];
		}
	}

	log_line("loaded the mod level " + std::to_string(global_map_index));
	randomize_enemies(plane0, plane1);
}

// ==========================================================================
// Security cameras and alarms
// ==========================================================================

namespace {

constexpr int camera_code = 622;           // object code in the map
constexpr int cam_sprite_front = 922;      // lens towards the player
constexpr int cam_sprite_left = 923;
constexpr int cam_sprite_right = 924;
constexpr int cam_sprite_broken = 925;
constexpr int cam_sprite_alert = 926;      // red light on

struct SecurityCamera
{
	int tx = 0;
	int ty = 0;
	double facing = 0.0;    // radians, game coordinates (x east, y south)
	double phase = 0.0;
	double detect = 0.0;    // 0..1
	double alarm_time = 0.0;
	double beep_cd = 0.0;
	bool broken = false;
};

std::vector<SecurityCamera> cameras;
bool cameras_need_rebuild = false;
double reinforcement_timer = -1.0;
std::ptrdiff_t reinforcement_cam = -1;
double camera_meter = 0.0;     // maximum detection for the indicator
double alarm_flash = 0.0;

bool is_wall_code(int v)
{
	return v >= 1 && v <= 63;
}

// cameras near a wall, facing the room
void place_cameras()
{
	cameras.clear();
	cameras_need_rebuild = true;

	if (!bstone_mod_is_aog() || mapsegs[0].empty() || mapsegs[1].empty() || current_mod_global == mod_level_map ||
		current_mod_global == (5 * 15) + 11)
	{
		return;
	}

	auto* p0 = mapsegs[0].data();
	auto* p1 = mapsegs[1].data();
	const auto at = [&](int x, int y) { return static_cast<int>(p0[(y * 64) + x]); };
	const auto is_floor = [&](int x, int y) { const auto v = at(x, y); return v >= AREATILE && v < AREATILE + NUMAREAS; };

	auto start_x = -100;
	auto start_y = -100;

	for (auto i = 0; i < 64 * 64; ++i)
	{
		if (p1[i] >= 19 && p1[i] <= 22)
		{
			start_x = i % 64;
			start_y = i / 64;
		}
	}

	struct Cand { int x; int y; int score; };
	std::vector<Cand> cands;
	static const int dirs[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

	for (auto y = 2; y < 62; ++y)
	{
		for (auto x = 2; x < 62; ++x)
		{
			if (!is_floor(x, y) || p1[(y * 64) + x] != 0)
			{
				continue;
			}

			const auto a = at(x, y) - AREATILE;

			if (dark_areas[a] || std::abs(x - start_x) + std::abs(y - start_y) < 8)
			{
				continue;
			}

			auto walls = 0;
			auto wall_dir = -1;
			auto near_door = false;

			for (auto dy = -1; dy <= 1; ++dy)
			{
				for (auto dx = -1; dx <= 1; ++dx)
				{
					const auto v = at(x + dx, y + dy);
					near_door = near_door || (v >= 88 && v <= 105);
				}
			}

			for (auto d = 0; d < 4; ++d)
			{
				if (is_wall_code(at(x + dirs[d][0], y + dirs[d][1])))
				{
					++walls;
					wall_dir = d;
				}
			}

			if (near_door || walls != 1)
			{
				continue;
			}

			// how much free space is ahead (towards the room)
			const auto fx = -dirs[wall_dir][0];
			const auto fy = -dirs[wall_dir][1];
			auto open = 0;

			for (auto k = 1; k <= 7 && is_floor(x + (fx * k), y + (fy * k)); ++k)
			{
				++open;
			}

			if (open >= 4)
			{
				cands.push_back(Cand{x, y, open * 10 + (US_RndT() & 15)});
			}
		}
	}

	std::sort(cands.begin(), cands.end(), [](const Cand& a, const Cand& b) { return a.score > b.score; });

	const auto max_cameras = 3 + gamestate.difficulty;
	std::vector<std::pair<int, int>> placed;

	for (const auto& c : cands)
	{
		if (static_cast<int>(placed.size()) >= max_cameras)
		{
			break;
		}

		auto too_close = false;

		for (const auto& p : placed)
		{
			too_close = too_close || (std::abs(p.first - c.x) + std::abs(p.second - c.y) < 10);
		}

		if (too_close)
		{
			continue;
		}

		p1[(c.y * 64) + c.x] = static_cast<std::uint16_t>(camera_code);
		placed.emplace_back(c.x, c.y);
		log_line("camera at " + std::to_string(c.x) + "," + std::to_string(c.y));
	}

	log_line("cameras: " + std::to_string(placed.size()));
}

// rebuilds the list from the statics present (works for saves too)
void rebuild_cameras()
{
	cameras_need_rebuild = false;
	cameras.clear();
	reinforcement_timer = -1.0;

	for (auto s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->shapenum < cam_sprite_front || s->shapenum > cam_sprite_alert)
		{
			continue;
		}

		auto cam = SecurityCamera{};
		cam.tx = s->tilex;
		cam.ty = s->tiley;
		cam.broken = s->shapenum == cam_sprite_broken;
		cam.phase = US_RndT() / 40.0;

		// faces away from the wall
		static const int dirs[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

		for (const auto& d : dirs)
		{
			const auto t = tilemap[cam.tx + d[0]][cam.ty + d[1]];

			if (t != 0 && (t & 0x80) == 0)
			{
				cam.facing = std::atan2(-d[1], -d[0]);
			}
		}

		cameras.emplace_back(cam);
	}
}

statobj_t* camera_static(const SecurityCamera& cam)
{
	for (auto s = statobjlist.data(); laststatobj != nullptr && s != laststatobj; ++s)
	{
		if (s->tilex == cam.tx && s->tiley == cam.ty && s->shapenum >= cam_sprite_front && s->shapenum <= cam_sprite_alert)
		{
			return s;
		}
	}

	return nullptr;
}

bool clear_line(double x0, double y0, double x1, double y1)
{
	if (line_hits_glass(x0, y0, x1, y1))
	{
		return false;
	}

	const auto dx = x1 - x0;
	const auto dy = y1 - y0;
	const auto len = std::sqrt((dx * dx) + (dy * dy));
	const auto steps = static_cast<int>(len / 0.1);

	for (auto i = 1; i < steps; ++i)
	{
		const auto x = x0 + (dx * i / steps);
		const auto y = y0 + (dy * i / steps);
		const auto tx = static_cast<int>(x);
		const auto ty = static_cast<int>(y);

		if (tx < 0 || ty < 0 || tx >= MAPSIZE || ty >= MAPSIZE)
		{
			return false;
		}

		const auto t = tilemap[tx][ty];

		if (t == 0)
		{
			continue;
		}

		if ((t & 0x80) != 0)
		{
			if (doorposition[t & 0x3F] < 0.5)
			{
				return false;
			}

			continue;
		}

		return false;
	}

	return true;
}

void play_blake_line(const char* name, double cooldown);

bool is_human_guard(const objtype* ob);
bool is_alive_enemy(const objtype* ob);

void sound_alarm(SecurityCamera& cam)
{
	++floor_report.alarms;
	cam.alarm_time = 30.0;
	alarm_flash = 1.6;
	play_named("alarm_klaxon", 0.7F);
	play_named("alarm_klaxon", 0.6F, 2600);
	DisplayInfoMsg("ALARM!\rSECURITY ALERTED\rREINFORCEMENTS INCOMING", MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 2, MT_GENERAL);
	play_blake_line("blake_spotted", 0.0);

	// nearby guards run towards the player
	auto alerted = 0;

	for (auto ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (!is_human_guard(ob) || !is_alive_enemy(ob) || (ob->flags & FL_ATTACKMODE) != 0)
		{
			continue;
		}

		if (std::abs(ob->x - player->x) + std::abs(ob->y - player->y) < 12.0)
		{
			ob->active = ac_yes;
			FirstSighting(ob);
			++alerted;
		}
	}

	reinforcement_timer = 5.0;
	reinforcement_cam = &cam - cameras.data();
	log_line("alarm: guards alerted " + std::to_string(alerted));
}


// ==========================================================================
// [mod] Scientists: allies who walk to you and traitors who raise the alarm
// ==========================================================================

struct ScientistInfo
{
	bool is_init = false;
	bool is_traitor = false;
	bool talked = false;
	bool fleeing = false;
	bool alarmed = false;
	int flee_tx = 0;
	int flee_ty = 0;
	double alarm_at = 0.0;
	double last_call = -100.0;
	bool has_saved_dir = false;  // walking direction suspended while watching you
	int saved_dir = 0;
};

std::unordered_map<const objtype*, ScientistInfo> scientists;

// [mod] global index of the abandoned metro station (episode 2 * 15 + floor 11)
constexpr int metro_level_index = 41;
bool control_room_informants_done = false;

void clear_scientists()
{
	scientists.clear();
	control_room_informants_done = false;
}
int stat_allies_helped = 0;
int stat_traitors_stopped = 0;
int stat_scientists_killed = 0;

bool is_live_informant(const objtype* ob)
{
	return ob != nullptr && ob->obclass == gen_scientistobj && (ob->flags & FL_INFORMANT) != 0 &&
		(ob->flags & FL_FRIENDLY) != 0 && (ob->flags & FL_SHOOTABLE) != 0;
}

// [mod] is the scientist in the control room of the metro station?
// The room is area 4 of the map: tiles x 8..15, y 12..17 (tools/artgen/levels/gen_41_metro.py).
bool in_control_room(const objtype* ob)
{
	return current_mod_global == metro_level_index && ob->tilex >= 8 && ob->tilex <= 15 &&
		ob->tiley >= 12 && ob->tiley <= 17;
}

// [mod] the engine makes informant scientists at random (one time out of two), so
// those placed by the generator could remain plain clerks. In the control room of
// floor 41 they must all be informants: they talk to you and, if traitors, raise the alarm.
// One pass per floor (the mark is reset in clear_scientists).
void ensure_control_room_informants()
{
	if (control_room_informants_done || current_mod_global != metro_level_index || player == nullptr)
	{
		return;
	}

	control_room_informants_done = true;

	for (auto* ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (ob->obclass == gen_scientistobj && in_control_room(ob))
		{
			ob->flags |= FL_INFORMANT | FL_FRIENDLY;
		}
	}
}

ScientistInfo& scientist_info(const objtype* ob)
{
	auto& info = scientists[ob];

	if (!info.is_init)
	{
		info.is_init = true;
		// about one in three is a traitor (fixed by position and floor)
		const auto h = (gamestate.mapon * 131 + ob->tilex * 7 + ob->tiley * 13 + gamestate.episode * 29) % 100;
		info.is_traitor = h < 32;

		// [mod] in the control room of floor 41 the scientists are ALWAYS traitors:
		// they look like allies and then betray you. Outside that room and on other floors
		// the rule of about one in three above still applies.
		if (in_control_room(ob))
		{
			info.is_traitor = true;
		}

		// the test with BSTONE_MOD_TRAITOR_TEST has the last word
		if (SDL_getenv("BSTONE_MOD_TRAITOR_TEST") != nullptr)
		{
			info.is_traitor = std::string{SDL_getenv("BSTONE_MOD_TRAITOR_TEST")} == "1";
		}

		// [mod] one log line for each scientist with its condition
		if (debug_enabled())
		{
			log_line("scientist at " + std::to_string(ob->tilex) + "," + std::to_string(ob->tiley) +
				(in_control_room(ob) ? " control room floor 41: " : " (outside the control room): ") +
				(info.is_traitor ? "traitor" : "ally"));
		}
	}

	return info;
}

// is a calm guard watching the scientist?
bool guard_watching(objtype* sci)
{
	for (auto* ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (stealth_guard(ob) && (ob->flags & FL_SHOOTABLE) != 0 &&
			std::hypot(ob->x - sci->x, ob->y - sci->y) < 7.0 && CheckLine(ob, sci))
		{
			return true;
		}
	}

	return false;
}

void scientist_message(const char* text)
{
	DisplayInfoMsg(text, MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 2, MT_GENERAL);
}

// --------------------------------------------------------------------------
// Squad of soldiers: arrives after the alarm, spawns out of sight and takes the shortest way to the player
// (the guards of the original game walk straight and stop against walls).
// --------------------------------------------------------------------------

std::vector<const objtype*> squad;
double squad_timer = -1.0;
double squad_cooldown = 0.0;
int squad_tries = 0;
int squad_min_steps = 8;        // minimum distance they come from, in steps
double squad_map_age = 100.0;
std::int16_t squad_map[MAPSIZE][MAPSIZE];

void clear_squad()
{
	squad.clear();
	squad_timer = -1.0;
	squad_cooldown = 0.0;
	squad_map_age = 100.0;
}

// distance in steps from every tile to the player; locked doors cannot be crossed
void build_squad_map()
{
	for (auto& column : squad_map)
	{
		std::fill(std::begin(column), std::end(column), static_cast<std::int16_t>(-1));
	}

	std::vector<std::pair<int, int>> todo;
	todo.reserve(MAPSIZE * MAPSIZE);
	todo.emplace_back(player->tilex, player->tiley);
	squad_map[player->tilex][player->tiley] = 0;

	for (auto i = std::size_t{0}; i < todo.size(); ++i)
	{
		const auto x = todo[i].first;
		const auto y = todo[i].second;
		static const int dirs[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

		for (const auto& d : dirs)
		{
			const auto nx = x + d[0];
			const auto ny = y + d[1];

			if (nx < 1 || ny < 1 || nx > MAPSIZE - 2 || ny > MAPSIZE - 2 || squad_map[nx][ny] >= 0)
			{
				continue;
			}

			const auto tile = static_cast<int>(tilemap[nx][ny]);

			if ((tile & 0xC0) == 0x80)
			{
				const auto& door = doorobjlist[tile & 0x3F];

				if (door.lock != kt_none && door.action != dr_open)
				{
					continue;
				}
			}
			else if (tile != 0 || actorat[nx][ny] == reinterpret_cast<objtype*>(static_cast<std::uintptr_t>(1)))
			{
				continue; // wall or furniture
			}

			if (ElevatorFloor(static_cast<std::int8_t>(nx), static_cast<std::int8_t>(ny)))
			{
				continue; // the engine does not let enemies into elevators
			}

			squad_map[nx][ny] = static_cast<std::int16_t>(squad_map[x][y] + 1);
			todo.emplace_back(nx, ny);
		}
	}

	squad_map_age = 0.0;
}

int spawn_squad(int count)
{
	build_squad_map();

	struct Spot { int x; int y; int score; };
	std::vector<Spot> spots;

	for (auto x = 2; x < MAPSIZE - 2; ++x)
	{
		for (auto y = 2; y < MAPSIZE - 2; ++y)
		{
			const auto d = static_cast<int>(squad_map[x][y]);

			if (d < squad_min_steps || d > squad_min_steps + 37 || tilemap[x][y] != 0 || actorat[x][y] != nullptr)
			{
				continue;
			}

			const auto seen = clear_line(player->x, player->y, x + 0.5, y + 0.5);
			spots.push_back(Spot{x, y, std::abs(d - squad_min_steps - 5) + (seen ? 100 : 0)});
		}
	}

	std::stable_sort(spots.begin(), spots.end(), [](const Spot& a, const Spot& b) { return a.score < b.score; });
	auto done = 0;
	auto first = Spot{-1, -1, 0};

	for (const auto& s : spots)
	{
		if (done >= count)
		{
			break;
		}

		// they arrive together: all close to the first one
		if (done > 0 && std::abs(s.x - first.x) + std::abs(s.y - first.y) > 6)
		{
			continue;
		}

		if (actorat[s.x][s.y] != nullptr)
		{
			continue;
		}

		const auto kind = done % 3 == 1 ? en_proguard : en_swat;
		new_actor = nullptr;
		SpawnStand(kind, static_cast<std::int16_t>(s.x), static_cast<std::int16_t>(s.y), 0);

		if (new_actor == nullptr)
		{
			continue;
		}

		new_actor->active = ac_yes; // otherwise the engine keeps it still until the door opens
		FirstSighting(new_actor);
		squad.push_back(new_actor);
		first = done == 0 ? s : first;
		++done;
	}

	if (done == 0)
	{
		auto reached = 0;

		for (const auto& column : squad_map)
		{
			for (const auto v : column)
			{
				reached += v >= 0 ? 1 : 0;
			}
		}

		log_line("squad: no spot, tiles connected to Blake " + std::to_string(reached) + ", position " +
			std::to_string(player->tilex) + "," + std::to_string(player->tiley));
	}

	log_line("squad: " + std::to_string(done) + " soldiers, at " + std::to_string(done > 0 ? squad_map[first.x][first.y] : 0) + " steps");
	return done;
}

void call_squad(double delay)
{
	if (squad_timer < 0.0 && squad_cooldown <= 0.0)
	{
		squad_timer = delay;
		squad_tries = 0;
		squad_min_steps = 8;
		squad_cooldown = 25.0;
	}
}

void update_squad(double dt)
{
	squad_cooldown = std::max(0.0, squad_cooldown - dt);
	squad_map_age += dt;

	if (squad_timer < 0.0 || player == nullptr)
	{
		return;
	}

	squad_timer -= dt;

	if (squad_timer < 0.0)
	{
		static const int sizes[4] = {2, 3, 4, 5};
		const auto n = spawn_squad(sizes[std::max(0, std::min(3, static_cast<int>(gamestate.difficulty)))]);

		if (n > 0)
		{
			play_named("en_radio_1", 0.8F);
			DisplayInfoMsg("SOLDIERS INCOMING!\rFIGHT OR DISAPPEAR", MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 2, MT_GENERAL);
		}
		else if (squad_tries < 40)
		{
			// Blake is shut where soldiers cannot get (an elevator, a locked room): they retry until he comes out
			++squad_tries;
			squad_timer = 1.5;
		}
	}
}

bool squad_direction_impl(objtype* ob, int& dir)
{
	if (squad.empty() || player == nullptr || std::find(squad.begin(), squad.end(), ob) == squad.end() || clear_line(ob->x, ob->y, player->x, player->y))
	{
		return false; // with the target in sight they fight like the other guards
	}

	if (squad_map_age > 0.4)
	{
		build_squad_map();
	}

	const auto here = static_cast<int>(squad_map[ob->tilex][ob->tiley]);
	static const int dirs[4][3] = {{1, 0, east}, {0, -1, north}, {-1, 0, west}, {0, 1, south}};
	auto best = here > 0 ? here : 9999;
	auto found = false;

	for (const auto& d : dirs)
	{
		const auto v = static_cast<int>(squad_map[ob->tilex + d[0]][ob->tiley + d[1]]);

		if (v >= 0 && v < best)
		{
			best = v;
			dir = d[2];
			found = true;
		}
	}

	return found;
}

void traitor_alarm(objtype* sci)
{
	++floor_report.alarms;
	++floor_report.traitor_alarms;
	alarm_flash = 1.6;
	play_named("alarm_klaxon", 0.7F);
	play_named("alarm_klaxon", 0.6F, 2600);
	DisplayInfoMsg("ALARM!\rA SCIENTIST BETRAYED YOU\rSOLDIERS ON THE WAY", MP_INTERROGATE, DISPLAY_MSG_STD_TIME * 2, MT_GENERAL);
	play_blake_line("blake_spotted", 0.0);
	stealth_alert_until = stealth_clock + 8.0;

	for (auto* ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (is_human_guard(ob) && is_alive_enemy(ob) && (ob->flags & FL_ATTACKMODE) == 0 &&
			std::hypot(ob->x - sci->x, ob->y - sci->y) < 14.0)
		{
			ob->active = ac_yes; // without this, anyone beyond a closed door would stand still
			FirstSighting(ob);
		}
	}

	call_squad(3.5);
	log_line("traitor: alarm");
}

void squad_test()
{
	// test: Blake on a precise tile of any floor (BSTONE_MOD_POS="x,y,angle"), for comparison screenshots
	if (const auto* pos = SDL_getenv("BSTONE_MOD_POS"))
	{
		static auto placed = -1;
		auto x = 0;
		auto y = 0;
		auto angle = 0;

		if (placed != gamestate.mapon && gamestate.mapon < 11 && std::sscanf(pos, "%d,%d,%d", &x, &y, &angle) == 3)
		{
			placed = gamestate.mapon;
			player->x = x + 0.5;
			player->y = y + 0.5;
			player->tilex = static_cast<std::uint8_t>(x);
			player->tiley = static_cast<std::uint8_t>(y);
			player->angle = static_cast<std::int16_t>(angle);
			player->areanumber = static_cast<std::uint8_t>(GetAreaNumber(player->tilex, player->tiley));
			ConnectAreas();
		}
	}

	// test: impostor alarm after 3 seconds (BSTONE_MOD_SQUAD_TEST), with the soldiers' distance in the log
	if (SDL_getenv("BSTONE_MOD_SQUAD_TEST") != nullptr)
	{
		static auto fired = false;
		static auto next_log = 0.0;
		gamestate.health = 100;

		if (!fired && stealth_clock > 3.0)
		{
			fired = true;
			build_squad_map();

			// the test jump (BSTONE_MOD_GOTO) can leave Blake in a wall: move him to where a guard is
			for (auto* ob = player->next; ob != nullptr && std::count_if(&squad_map[0][0], &squad_map[0][0] + MAPSIZE * MAPSIZE, [](std::int16_t v) { return v >= 0; }) < 60; ob = ob->next)
			{
				if (is_alive_enemy(ob) && tilemap[ob->tilex][ob->tiley] == 0)
				{
					player->x = ob->x;
					player->y = ob->y;
					player->tilex = ob->tilex;
					player->tiley = ob->tiley;
					player->areanumber = ob->areanumber;
					build_squad_map();
				}
			}

			traitor_alarm(player);
		}

		if (!squad.empty() && stealth_clock > next_log)
		{
			next_log = stealth_clock + 1.0;
			auto text = std::string{"test: steps from the player"};
			auto near = false;

			for (const auto* ob : squad)
			{
				text += " " + std::to_string(squad_map[ob->tilex][ob->tiley]);
				auto dir = 0;

				if (squad_direction_impl(const_cast<objtype*>(ob), dir))
				{
					const auto nx = ob->tilex + (dir == east ? 1 : dir == west ? -1 : 0);
					const auto ny = ob->tiley + (dir == south ? 1 : dir == north ? -1 : 0);
					const auto* other = actorat[nx][ny];
					const auto raw = reinterpret_cast<std::uintptr_t>(other);
					text += "(" + std::to_string(nx) + "," + std::to_string(ny) + (raw == 0 ? "" : raw < 256 ? " cod " + std::to_string(raw) : " class " + std::to_string(static_cast<int>(other->obclass))) + ")";
				}
				near = near || clear_line(ob->x, ob->y, player->x, player->y);
			}

			log_line(text + (near ? " - IN VISTA" : ""));
			build_squad_map();
		}
	}
}

void update_scientists()
{
	ensure_control_room_informants();

	for (auto& item : scientists)
	{
		auto* ob = const_cast<objtype*>(item.first);
		auto& info = item.second;

		if (!info.fleeing || info.alarmed)
		{
			continue;
		}

		if ((ob->flags & FL_SHOOTABLE) == 0)
		{
			info.fleeing = false;
			continue;
		}

		if (stealth_clock >= info.alarm_at)
		{
			info.alarmed = true;
			info.fleeing = false;
			traitor_alarm(ob);
		}
	}
}

int scientist_behavior_impl(objtype* ob, int& tx, int& ty, bool is_standing)
{
	if (!stealth_enabled() || player == nullptr || !is_live_informant(ob))
	{
		return 0;
	}

	auto& info = scientist_info(ob);
	const auto now = stealth_clock;
	const auto d = std::hypot(player->x - ob->x, player->y - ob->y);

	// turning towards something without losing the walk: walkers keep their direction
	// (changing it halfway through a tile would send them through walls)
	auto face = [&](double px, double py) {
		if (!is_standing && !info.has_saved_dir)
		{
			info.has_saved_dir = true;
			info.saved_dir = ob->dir;
		}

		const auto a = std::atan2(-(py - ob->y), px - ob->x);
		auto i = static_cast<int>(std::lround(a / (3.14159265358979 / 4.0)));
		ob->dir = static_cast<dirtype>(((i % 8) + 8) % 8);
	};

	auto restore_dir = [&]() {
		if (info.has_saved_dir)
		{
			ob->dir = static_cast<dirtype>(info.saved_dir);
			info.has_saved_dir = false;
		}
	};

	// after talking to you, the traitor walks to the guards
	if (info.fleeing)
	{
		if (is_standing)
		{
			return 1;
		}

		restore_dir();
		tx = info.flee_tx;
		ty = info.flee_ty;
		return 2;
	}

	if (info.talked)
	{
		restore_dir();
		return 0;
	}

	// near: talks to you
	if (d < 1.8)
	{
		face(player->x, player->y);
		Interrogate(ob);
		info.talked = true;

		if (info.is_traitor)
		{
			// towards the nearest guard, or away from you
			info.fleeing = true;
			info.alarm_at = now + 6.0;
			auto best = 1e9;
			info.flee_tx = ob->tilex + (ob->tilex >= player->tilex ? 6 : -6);
			info.flee_ty = ob->tiley;

			for (auto* g = player->next; g != nullptr; g = g->next)
			{
				if (stealth_guard(g) && (g->flags & FL_SHOOTABLE) != 0)
				{
					const auto gd = std::hypot(g->x - ob->x, g->y - ob->y);

					if (gd < best && gd < 20.0)
					{
						best = gd;
						info.flee_tx = g->tilex;
						info.flee_ty = g->tiley;
					}
				}
			}

			info.flee_tx = std::max(1, std::min(MAPSIZE - 2, info.flee_tx));
			info.flee_ty = std::max(1, std::min(MAPSIZE - 2, info.flee_ty));
		}
		else
		{
			++stat_allies_helped;
			++floor_report.allies;
			give_dossier_piece();
		}

		return 1;
	}

	if (d > 10.0 || !CheckLine(ob, player))
	{
		restore_dir();
		return 0;
	}

	const auto watched = guard_watching(ob);

	if (!info.is_traitor && watched)
	{
		// the ally does not expose himself in front of guards
		if (d < 4.0 && now - info.last_call > 7.0)
		{
			info.last_call = now;
			scientist_message("SCIENTIST:\r NOT HERE, BLAKE...\r THEY'RE WATCHING!");
		}

		restore_dir();
		return 0;
	}

	if (d < 5.0 && now - info.last_call > 8.0)
	{
		info.last_call = now;
		// the traitor hurries even when guards are watching: that is the clue
		scientist_message(info.is_traitor ? "SCIENTIST:\r BLAKE! QUICK, COME HERE!" : "SCIENTIST:\r PSST... BLAKE!\r OVER HERE!");
	}

	if (is_standing)
	{
		face(player->x, player->y);
		return 1;
	}

	// walks towards you with his walking direction (turns only at tile centres)
	restore_dir();
	tx = player->tilex;
	ty = player->tiley;
	return 2;
}

// reinforcements: they arrive a few seconds after the alarm, far from the player
int spawn_reinforcements(const SecurityCamera& cam)
{
	const auto count = gamestate.difficulty >= gd_hard ? 2 : 1;
	auto spawned = 0;

	for (auto r = 4; r <= 12 && spawned < count; ++r)
	{
		for (auto i = 0; i < 24 && spawned < count; ++i)
		{
			const auto a = (i * 6.2832 / 24.0) + (US_RndT() / 255.0);
			const auto x = cam.tx + static_cast<int>(std::lround(std::cos(a) * r));
			const auto y = cam.ty + static_cast<int>(std::lround(std::sin(a) * r));

			if (x < 2 || y < 2 || x > 61 || y > 61 || tilemap[x][y] != 0 || actorat[x][y] != nullptr)
			{
				continue;
			}

			const auto v = static_cast<int>(mapsegs[0][(y * 64) + x]);

			if (v < AREATILE || v >= AREATILE + NUMAREAS)
			{
				continue;
			}

			if (std::abs(x - player->tilex) + std::abs(y - player->tiley) < 8)
			{
				continue;
			}

			if (!clear_line(cam.tx + 0.5, cam.ty + 0.5, x + 0.5, y + 0.5))
			{
				continue;
			}

			const auto kind = gamestate.difficulty >= gd_hard ? en_swat : en_proguard;
			SpawnStand(kind, static_cast<std::int16_t>(x), static_cast<std::int16_t>(y), 0);

			if (new_actor != nullptr)
			{
				new_actor->active = ac_yes;
				FirstSighting(new_actor);
				++spawned;
			}
		}
	}

	log_line("reinforcements arrived: " + std::to_string(spawned));
	return spawned;
}

void update_cameras(double dt)
{
	if (cameras_need_rebuild)
	{
		rebuild_cameras();
	}

	alarm_flash = std::max(0.0, alarm_flash - dt);
	camera_meter = 0.0;

	if (reinforcement_timer > 0.0)
	{
		reinforcement_timer -= dt;

		if (reinforcement_timer <= 0.0 && reinforcement_cam >= 0 && reinforcement_cam < static_cast<std::ptrdiff_t>(cameras.size()))
		{
			if (spawn_reinforcements(cameras[static_cast<std::size_t>(reinforcement_cam)]) == 0)
			{
				call_squad(0.5); // no spot in view of the camera: they come from the other rooms
			}
		}
	}

	if (cameras.empty() || player == nullptr)
	{
		return;
	}

	constexpr auto sweep = 0.9;          // +/- 51 degrees
	constexpr auto half_cone = 0.5;      // +/- 29 degrees
	constexpr auto range = 7.5;

	for (auto& cam : cameras)
	{
		auto* st = camera_static(cam);

		if (st == nullptr)
		{
			continue;
		}

		if (cam.broken)
		{
			st->shapenum = cam_sprite_broken;
			st->lighting = 0;
			continue;
		}

		cam.phase += dt * 0.8;
		cam.alarm_time = std::max(0.0, cam.alarm_time - dt);
		cam.beep_cd -= dt;

		const auto look = cam.facing + (std::sin(cam.phase) * sweep);
		const auto cx = cam.tx + 0.5;
		const auto cy = cam.ty + 0.5;
		const auto px = player->x - cx;
		const auto py = player->y - cy;
		const auto dist = std::sqrt((px * px) + (py * py));
		const auto to_player = std::atan2(py, px);
		auto diff = std::remainder(to_player - look, 6.283185307);
		const auto force_test = SDL_getenv("BSTONE_MOD_CAMERA_TEST") != nullptr && &cam == &cameras.front() && cam.alarm_time <= 0.0;
		const auto sees = force_test || (cam.alarm_time <= 0.0 && dist < range && std::abs(diff) < half_cone && gamestate.health > 0 &&
			clear_line(cx, cy, player->x, player->y));

		if (sees)
		{
			cam.detect += dt / (dist < 3.0 ? 0.45 : 1.1);

			if (cam.beep_cd <= 0.0)
			{
				cam.beep_cd = 0.35;
				play_named("camera_beep", 0.45F);
			}

			if (cam.detect >= 1.0)
			{
				cam.detect = 0.0;
				sound_alarm(cam);
			}
		}
		else
		{
			cam.detect = std::max(0.0, cam.detect - (dt * 0.6));
		}

		camera_meter = std::max(camera_meter, cam.detect);

		// sprite: the camera "looks" left, right or towards us
		auto sprite = cam_sprite_front;

		if (cam.alarm_time > 0.0 || cam.detect > 0.05)
		{
			sprite = cam_sprite_alert;
		}
		else if (std::abs(diff) > 0.35)
		{
			// diff > 0: the player is left of the lens direction
			sprite = diff > 0.0 ? cam_sprite_right : cam_sprite_left;
		}

		st->shapenum = static_cast<std::int16_t>(sprite);
		st->lighting = static_cast<std::int8_t>(sprite == cam_sprite_alert ? LAMP_ON_SHADING : 0);
	}
}

// shot passing near a camera: true if it destroyed it
bool camera_hit_at(double x, double y)
{
	for (auto& cam : cameras)
	{
		if (cam.broken)
		{
			continue;
		}

		if (std::abs(x - (cam.tx + 0.5)) < 0.32 && std::abs(y - (cam.ty + 0.5)) < 0.32)
		{
			cam.broken = true;
			cam.detect = 0.0;

			if (auto* st = camera_static(cam))
			{
				st->shapenum = cam_sprite_broken;
				st->lighting = 0;
			}

			bstone_mod_spawn_impact(cam.tx + 0.5, cam.ty + 0.5);
			const auto d = std::hypot(cam.tx + 0.5 - player->x, cam.ty + 0.5 - player->y);
			play_named("camera_break", static_cast<float>(std::max(0.15, 0.7 - (d * 0.04))));
			play_blake_line("blake_camera", 60.0);
			return true;
		}
	}

	return false;
}

void draw_camera_meter()
{
	if (fullview_active())
	{
		return; // in full view the eye of the HD interface shows it
	}

	if (camera_meter <= 0.01 && alarm_flash <= 0.0)
	{
		return;
	}

	const auto red = nearest_color(255, 40, 30);
	const auto dark = nearest_color(40, 10, 10);
	const auto white = nearest_color(255, 255, 255);
	const auto w = 50;
	const auto x0 = ref_center_x - (w / 2);
	const auto y0 = ref_3d_view_top_y + 6;

	if (alarm_flash > 0.0)
	{
		// alarm: flashing red bar
		if (std::fmod(alarm_flash, 0.3) < 0.18)
		{
			for (auto y = 0; y < 5; ++y)
			{
				for (auto x = 0; x < w; ++x)
				{
					plot(x0 + x, y0 + y, red);
				}
			}
		}

		return;
	}

	// stylised eye + detection bar
	for (auto x = -4; x <= 4; ++x)
	{
		const auto h = 2 - (std::abs(x) / 2);
		plot(x0 - 9 + x, y0 + 2 - h, white);
		plot(x0 - 9 + x, y0 + 2 + h, white);
	}

	plot(x0 - 9, y0 + 2, red);

	for (auto y = 0; y < 5; ++y)
	{
		for (auto x = 0; x < w; ++x)
		{
			plot(x0 + x, y0 + y, x < static_cast<int>(camera_meter * w) ? red : dark);
		}
	}
}

} // namespace

namespace {

// Dynamic music: the combat track rises when enemies attack us
void update_combat_music(double dt)
{
	auto fighting = alarm_flash > 0.0;

	for (auto ob = player->next; ob != nullptr && !fighting; ob = ob->next)
	{
		if ((ob->flags & FL_SHOOTABLE) == 0 || (ob->flags & FL_FRIENDLY) != 0 || (ob->flags & FL_ATTACKMODE) == 0 || ob->hitpoints <= 0)
		{
			continue;
		}

		if (std::abs(ob->x - player->x) + std::abs(ob->y - player->y) < 16.0)
		{
			fighting = true;
		}
	}

	if (fighting)
	{
		combat_hold = std::max(combat_hold, 7.0);
	}

	combat_hold = std::max(0.0, combat_hold - dt);
	const auto target = combat_hold > 0.0 ? 1.0 : 0.0;
	const auto old_mix = combat_mix;

	// fades in over 1.5 s, slowly out over 5 s
	combat_mix += target > combat_mix ? std::min(target - combat_mix, dt / 1.5) : -std::min(combat_mix - target, dt / 5.0);

	if (std::abs(combat_mix - old_mix) > 0.0005)
	{
		set_key_gain(key_music_explore, static_cast<float>(1.0 - (0.8 * combat_mix)));
		set_key_gain(key_music_combat, static_cast<float>(combat_mix * 0.95));
	}
}

// Blake's lines (sfx/blake_*.ogg): one at a time, each with a minimum repeat time
void play_blake_line(const char* name, double cooldown)
{
	const auto it = blake_last.find(name);

	if (blake_clock < blake_busy_until || (it != blake_last.cend() && blake_clock - it->second < cooldown))
	{
		return;
	}

	const auto snd = named_sounds.find(name);

	if (snd == named_sounds.cend() || snd->second == nullptr)
	{
		return;
	}

	blake_last[name] = blake_clock;
	blake_busy_until = blake_clock + 3.0;
	play_named(name, 0.9F);
}

} // namespace

namespace {

// Storm on Floor 0: rain, lightning and thunder
struct RainDrop
{
	double x;
	double y;
	double speed;
	int len;
};

std::vector<RainDrop> rain;
double lightning = 0.0;
double lightning_timer = 8.0;
double lightning_second = -1.0;
double thunder_delay = -1.0;
bool rain_sound_on = false;
double last_player_angle = 0.0;
constexpr int key_rain = 7100;

bool weather_active()
{
	return player != nullptr && bstone_mod_is_aog() && is_mod_level() && gamestate.episode == 0 && gamestate.mapon == 11;
}

bool weather_outdoors()
{
	return weather_active() && player->areanumber > 1;   // 0 elevator, 1 STAR lobby
}

void update_weather(double dt)
{
	if (!weather_active())
	{
		if (rain_sound_on)
		{
			rain_sound_on = false;
			auto it = named_sounds.find("rain_loop");
			(void)it;
			SDL_LockAudioDevice(audio_device);
			for (auto& v : voices) { if (v.key == key_rain) { v.sound = nullptr; } }
			SDL_UnlockAudioDevice(audio_device);
		}

		lightning = 0.0;
		return;
	}

	const auto outdoors = weather_outdoors();

	if (!rain_sound_on)
	{
		const auto it = named_sounds.find("rain_loop");

		if (it != named_sounds.cend())
		{
			auto voice = Voice{};
			voice.sound = it->second;
			voice.group = VoiceGroup::scene;
			voice.is_looping = true;
			voice.key = key_rain;
			voice.left_gain = voice.right_gain = 0.35F;
			add_voice(std::move(voice));
			rain_sound_on = true;
		}
	}

	set_key_gain(key_rain, outdoors ? 0.38F : 0.12F);

	// drops: setup and movement (they shift when you turn)
	if (rain.empty())
	{
		for (auto i = 0; i < 150; ++i)
		{
			rain.push_back(RainDrop{random_unit() * vga_ref_width, ref_3d_view_top_y + (random_unit() * ref_3d_view_height),
				230.0 + (random_unit() * 120.0), 4 + (US_RndT() % 5)});
		}

		last_player_angle = player->angle;
	}

	auto turn = player->angle - last_player_angle;
	last_player_angle = player->angle;

	if (turn > 180.0) { turn -= 360.0; }
	if (turn < -180.0) { turn += 360.0; }

	for (auto& d : rain)
	{
		d.y += d.speed * dt;
		d.x += (d.speed * 0.18 * dt) + (turn * 3.2);

		if (d.y > ref_3d_view_bottom_y)
		{
			d.y = ref_3d_view_top_y - (random_unit() * 20.0);
			d.x = random_unit() * vga_ref_width;
		}

		if (d.x < 0.0) { d.x += vga_ref_width; }
		if (d.x >= vga_ref_width) { d.x -= vga_ref_width; }
	}

	// lightning
	lightning = std::max(0.0, lightning - (dt / 0.18));

	if (lightning_second > 0.0)
	{
		lightning_second -= dt;

		if (lightning_second <= 0.0)
		{
			lightning = outdoors ? 0.8 : 0.35;
		}
	}

	if (thunder_delay > 0.0)
	{
		thunder_delay -= dt;

		if (thunder_delay <= 0.0)
		{
			play_named((US_RndT() & 1) ? "thunder_1" : "thunder_2", outdoors ? 0.75F : 0.45F);
		}
	}

	lightning_timer -= dt;

	if (lightning_timer <= 0.0)
	{
		lightning_timer = 10.0 + (random_unit() * 18.0);
		lightning = outdoors ? 1.0 : 0.4;
		lightning_second = 0.12 + (random_unit() * 0.1);
		thunder_delay = 0.4 + (random_unit() * 1.6);
	}
}

void draw_rain()
{
	if (!weather_outdoors() || rain.empty())
	{
		return;
	}

	const auto light = nearest_color(170, 180, 200);
	const auto dim = nearest_color(110, 118, 136);

	for (const auto& d : rain)
	{
		const auto c = d.len > 6 ? light : dim;

		for (auto i = 0; i < d.len; ++i)
		{
			const auto y = static_cast<int>(d.y) + i;
			const auto x = static_cast<int>(d.x + (i * 0.25));

			if (y > ref_3d_view_top_y)
			{
				plot(x, y, c);
			}
		}
	}
}

} // namespace

double lightning_level()
{
	return lightning;
}

namespace {

// ==========================================================================
// Smarter guards: radio call when wounded, fallen comrades, chatter
// ==========================================================================

struct EnemyMemory
{
	int start_hp = 0;
	bool radio_done = false;
	bool alive = true;
};

struct Body
{
	double x;
	double y;
	double seen_time;
	bool discovered;
};

std::map<const objtype*, EnemyMemory> enemy_memory;
std::vector<Body> bodies;
bool enemy_ai_reset = true;
double chat_timer = 25.0;

bool is_human_guard(const objtype* ob)
{
	return ob->obclass == rentacopobj || ob->obclass == proguardobj || ob->obclass == swatobj;
}

bool is_alive_enemy(const objtype* ob)
{
	return (ob->flags & FL_SHOOTABLE) != 0 && (ob->flags & FL_FRIENDLY) == 0 && ob->hitpoints > 0;
}

float voice_gain(double x, double y, double range)
{
	const auto d = std::hypot(x - player->x, y - player->y);
	return static_cast<float>(std::max(0.0, 0.9 * (1.0 - (d / range))));
}

void alert_around(double x, double y, double radius)
{
	for (auto ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (is_human_guard(ob) && is_alive_enemy(ob) && (ob->flags & FL_ATTACKMODE) == 0 && std::hypot(ob->x - x, ob->y - y) < radius)
		{
			FirstSighting(ob);
		}
	}
}

void update_enemy_ai(double dt)
{
	if (enemy_ai_reset)
	{
		enemy_ai_reset = false;
		enemy_memory.clear();
		bodies.clear();
	}

	// state of human guards
	for (auto ob = player->next; ob != nullptr; ob = ob->next)
	{
		if (!is_human_guard(ob))
		{
			continue;
		}

		auto it = enemy_memory.find(ob);

		if (it == enemy_memory.end())
		{
			if (!is_alive_enemy(ob))
			{
				continue;
			}

			auto mem = EnemyMemory{};
			mem.start_hp = ob->hitpoints;
			it = enemy_memory.emplace(ob, mem).first;
		}

		auto& mem = it->second;

		if (!mem.alive && is_alive_enemy(ob))
		{
			// slot reused by a new enemy (reinforcements): fresh memory
			mem = EnemyMemory{};
			mem.start_hp = ob->hitpoints;
		}

		if (mem.alive && !is_alive_enemy(ob))
		{
			// down: the body can be found by comrades
			mem.alive = false;
			bodies.push_back(Body{ob->x, ob->y, 0.0, false});
			continue;
		}

		if (!mem.alive)
		{
			continue;
		}

		// serious wound: radio call for reinforcements (not always)
		if (!mem.radio_done && (ob->flags & FL_ATTACKMODE) != 0 && ob->hitpoints * 2 < mem.start_hp)
		{
			mem.radio_done = true;

			if ((US_RndT() % 100) < 65)
			{
				static const char* const lines[] = {"en_radio_1", "en_radio_2", "en_radio_3"};
				play_named(lines[US_RndT() % 3], std::max(0.25F, voice_gain(ob->x, ob->y, 20.0)));
				alert_around(ob->x, ob->y, 14.0);
			}
		}
	}

	// fallen comrades found by those passing by
	for (auto& body : bodies)
	{
		if (body.discovered)
		{
			continue;
		}

		objtype* witness = nullptr;

		for (auto ob = player->next; ob != nullptr && witness == nullptr; ob = ob->next)
		{
			if (!is_human_guard(ob) || !is_alive_enemy(ob) || (ob->flags & FL_ATTACKMODE) != 0)
			{
				continue;
			}

			if (std::hypot(ob->x - body.x, ob->y - body.y) < 6.0 && clear_line(ob->x, ob->y, body.x, body.y))
			{
				witness = ob;
			}
		}

		if (witness == nullptr)
		{
			body.seen_time = 0.0;
			continue;
		}

		body.seen_time += dt;

		if (body.seen_time > 0.8)
		{
			body.discovered = true;
			static const char* const lines[] = {"en_down_1", "en_down_2", "en_down_3"};
			play_named(lines[US_RndT() % 3], std::max(0.2F, voice_gain(witness->x, witness->y, 18.0)));
			FirstSighting(witness);
			alert_around(witness->x, witness->y, 7.0);
		}
	}

	// chatter between calm guards
	chat_timer -= dt;

	if (chat_timer > 0.0)
	{
		return;
	}

	chat_timer = 22.0 + (US_RndT() % 20);

	for (auto a = player->next; a != nullptr; a = a->next)
	{
		if (!is_human_guard(a) || !is_alive_enemy(a) || (a->flags & FL_ATTACKMODE) != 0)
		{
			continue;
		}

		const auto gain = voice_gain(a->x, a->y, 12.0);

		if (gain < 0.08F)
		{
			continue;
		}

		for (auto b = a->next; b != nullptr; b = b->next)
		{
			if (!is_human_guard(b) || !is_alive_enemy(b) || (b->flags & FL_ATTACKMODE) != 0 ||
				std::hypot(a->x - b->x, a->y - b->y) > 3.5)
			{
				continue;
			}

			const auto n = 1 + static_cast<int>(US_RndT() % 4);
			play_named(("en_chat_" + std::to_string(n) + "a").c_str(), gain);
			play_named(("en_chat_" + std::to_string(n) + "b").c_str(), gain, 2100);
			return;
		}

		if ((US_RndT() % 100) < 35)
		{
			play_named((US_RndT() & 1) ? "en_mutter_1" : "en_mutter_2", gain * 0.8F);
			return;
		}
	}
}

} // namespace

// ==========================================================================
// Living patrols: pauses at path corners and chats in pairs
//
// The engine (T_Path in 3d_act2.cpp) walks "patrol" guards in a straight
// line and turns them on the arrows of the object plane (ICONARROWS = 90 +
// 8-way direction): arrows are only at the patrol corners, so a guard
// standing at the centre of a tile with an arrow is at a corner.
// Here the guard stops for 5-10 seconds and looks around; now and then two
// nearby guards stop together and one of them says a line.
// Stealth is untouched: no noise, no alarm, no state changed.
// ==========================================================================

namespace {

struct PatrolPause
{
	bool active = false;
	double until = 0.0;      // when the guard leaves again (seconds of play)
	dirtype walk_dir = east;  // direction of the stretch, resumed after the pause
	bool at_center = false;   // standing at the tile centre: may turn
	int tx = -1;
	int ty = -1;
	bool chatting = false;    // standing for a chat with the nearby guard
	double last_at = -100.0;  // start of the last pause (spaces the pauses)
};

// Careful: the keys are pointers to actors. Use them only with live pointers
// taken from the engine list, never later (the engine reuses the slots).
std::map<const objtype*, PatrolPause> patrol_pauses;

// Chat windows: one every 15-25 seconds, with a 30% chance'
// that guards talk in that window (decided when the window opens).
double patrol_chat_window_end = 10.0;
bool patrol_chat_wants = false;
double patrol_chat_check_at = 0.0;  // the search for a pair runs 4 times per second
bool patrol_chat_playing = false;
double patrol_chat_until = 0.0;  // end of the current line

// Chat lines: files already in bstone_mod/sfx (guard voices
// are there, voices/ holds informants and civilians).
const char* const patrol_chat_lines[] = {"en_chat_1a", "en_chat_2a", "en_chat_3a", "en_chat_4a", "en_mutter_2"};
constexpr int patrol_chat_line_count = 5;
constexpr double patrol_chat_seconds = 4.5;  // how long they stand talking

// Random generator of the patrols: fixed seed, so tests can be repeated.
// BSTONE_MOD_SEED changes it (0 = new sequence at every start).
std::mt19937& patrol_rng()
{
	static std::mt19937 rng{[]() -> std::uint32_t {
		if (const auto* seed = SDL_getenv("BSTONE_MOD_SEED"))
		{
			return static_cast<std::uint32_t>(std::strtoul(seed, nullptr, 10));
		}

		return 1919U;
	}()};

	return rng;
}

std::string patrol_number(double value, int decimals)
{
	char text[32];
	std::snprintf(text, sizeof(text), "%.*f", decimals, value);
	return text;
}

double patrol_random(double lo, double hi)
{
	return std::uniform_real_distribution<double>{lo, hi}(patrol_rng());
}

int patrol_random_int(int count)
{
	if (count <= 1)
	{
		return 0;
	}

	return std::uniform_int_distribution<int>{0, count - 1}(patrol_rng());
}

// Index of the guard in the actor list: used by the test logs.
int patrol_actor_index(const objtype* ob)
{
	if (player == nullptr)
	{
		return -1;
	}

	auto index = 0;

	for (auto* g = player->next; g != nullptr; g = g->next)
	{
		if (g == ob)
		{
			return index;
		}

		++index;
	}

	return -1;
}

// Human guard alive, calm and on patrol (its state thinks with T_Path).
// Engine patrols alternate frames with T_Path and frames without a think function
// (s_rent_path1s and similar): a guard already paused still counts as
// on patrol, otherwise the chat would interrupt itself.
bool patrol_actor_ok(const objtype* ob)
{
	if (ob == nullptr || player == nullptr || !bstone_mod_is_aog())
	{
		return false;
	}

	switch (ob->obclass)
	{
		case rentacopobj:
		case proguardobj:
		case swatobj:
			break;
		default:
			return false;
	}

	if ((ob->flags & FL_SHOOTABLE) == 0 || (ob->flags & FL_FRIENDLY) != 0 || (ob->flags & FL_ATTACKMODE) != 0 ||
		(ob->flags & FL_STATIONARY) != 0 || ob->hitpoints <= 0)
	{
		return false;
	}

	if (ob->state == nullptr)
	{
		return false;
	}

	if (ob->state->think == T_Path)
	{
		return true;
	}

	const auto it = patrol_pauses.find(ob);
	return it != patrol_pauses.cend() && it->second.active;
}

// Is the guard at the tile centre? (it turns only there, otherwise it crosses walls)
bool patrol_at_center(const objtype* ob, int tx, int ty)
{
	return std::abs(ob->x - (tx + 0.5)) < 0.02 && std::abs(ob->y - (ty + 0.5)) < 0.02;
}

// Does tile (tx, ty) have a path arrow? (the patrol corners)
bool patrol_on_corner(int tx, int ty)
{
	if (tx < 0 || ty < 0 || tx >= MAPSIZE || ty >= MAPSIZE)
	{
		return false;
	}

	const auto index = static_cast<std::size_t>((ty * MAPSIZE) + tx);

	if (mapsegs[1].size() <= index)
	{
		return false;
	}

	const auto spot = static_cast<int>(mapsegs[1][index]);
	return spot >= ICONARROWS && spot < ICONARROWS + 8;
}

void start_patrol_pause(objtype* ob, double seconds, int tx, int ty, bool chatting)
{
	auto& st = patrol_pauses[ob];
	st.active = true;
	st.until = std::max(st.until, stealth_clock + seconds);
	st.walk_dir = ob->dir;
	st.at_center = patrol_at_center(ob, tx, ty);
	st.tx = tx;
	st.ty = ty;
	st.chatting = chatting;
	st.last_at = stealth_clock;
}

// Removes the chat mark from the idle guards of the live list.
void clear_patrol_chatting()
{
	if (player == nullptr)
	{
		return;
	}

	for (auto* g = player->next; g != nullptr; g = g->next)
	{
		const auto entry = patrol_pauses.find(g);

		if (entry != patrol_pauses.cend())
		{
			entry->second.chatting = false;
		}
	}
}

// why == nullptr: the line ended by itself, no log.
void stop_patrol_chat(const char* why)
{
	if (!patrol_chat_playing)
	{
		return;
	}

	patrol_chat_playing = false;
	patrol_chat_until = 0.0;
	stop_named_key(key_patrol_chat);
	clear_patrol_chatting();

	if (why != nullptr && debug_enabled())
	{
		log_line(std::string{"chat interrupted: "} + why);
	}
}

void clear_patrol_behavior()
{
	patrol_pauses.clear();
	patrol_chat_window_end = 10.0;
	patrol_chat_wants = false;
	patrol_chat_check_at = 0.0;
	patrol_chat_playing = false;
	patrol_chat_until = 0.0;
	stop_named_key(key_patrol_chat);
}

} // namespace

// Called by the engine (3d_act2.cpp, T_Path): the guard has just reached the
// tile centre (arrived_tx, arrived_ty) and SelectPathDir has already given it'
// the direction of the new stretch. True = pause started, stays still.
bool patrol_corner_arrived(objtype* ob, int arrived_tx, int arrived_ty)
{
	if (!patrol_actor_ok(ob) || !patrol_at_center(ob, arrived_tx, arrived_ty) || !patrol_on_corner(arrived_tx, arrived_ty))
	{
		return false;
	}

	auto& st = patrol_pauses[ob];

	if (st.active)
	{
		return true;
	}

	// two pauses too close together: the patrol must not become a procession
	if (stealth_clock - st.last_at < 12.0)
	{
		return false;
	}

	// a corner now and then (half of the times), always with 5-10 second pauses
	if (patrol_random(0.0, 1.0) > 0.5)
	{
		return false;
	}

	const auto seconds = patrol_random(5.0, 10.0);
	start_patrol_pause(ob, seconds, arrived_tx, arrived_ty, false);

	if (debug_enabled())
	{
		log_line("pause t=" + patrol_number(stealth_clock, 1) + ": guard " + std::to_string(patrol_actor_index(ob)) + " in " +
			std::to_string(arrived_tx) + "," + std::to_string(arrived_ty) + " for " + patrol_number(seconds, 1) + " s");
	}

	return true;
}

// Called by the engine at the top of T_Path: true = the guard stays still.
bool patrol_hold(objtype* ob)
{
	if (ob == nullptr || player == nullptr)
	{
		return false;
	}

	switch (ob->obclass)
	{
		case rentacopobj:
		case proguardobj:
		case swatobj:
			break;
		default:
			return false;
	}

	const auto it = patrol_pauses.find(ob);

	if (it == patrol_pauses.cend() || !it->second.active)
	{
		return false;
	}

	auto& st = it->second;
	const auto alerted = (ob->flags & FL_ATTACKMODE) != 0 || (ob->flags & FL_SHOOTABLE) == 0 ||
		(ob->flags & FL_FRIENDLY) != 0 || ob->hitpoints <= 0;

	if (alerted || stealth_clock >= st.until)
	{
		if (st.at_center)
		{
			ob->dir = st.walk_dir; // resumes the stretch in the right direction
		}

		st.active = false;
		st.chatting = false;
		return false;
	}

	// standing at the centre: looks around, returning to the stretch direction
	if (st.at_center)
	{
		static const int sweep[] = {0, 1, 2, 1, 0, -1, -2, -1};
		const auto step = static_cast<int>((st.until - stealth_clock) / 1.1);
		const auto delta = sweep[step % 8];
		ob->dir = static_cast<dirtype>(((st.walk_dir + delta) % 8 + 8) % 8);
	}

	return true;
}

// Every 15-25 seconds, with a 30% chance, two nearby guards on patrol
// stop together and one of them says a line.
void update_patrol_chat()
{
	if (!bstone_mod_is_aog() || player == nullptr)
	{
		return;
	}

	if (patrol_chat_playing)
	{
		// line finished
		if (stealth_clock >= patrol_chat_until)
		{
			stop_patrol_chat(nullptr);
			return;
		}

		// if either guard is alerted, the line stops at once
		for (auto* g = player->next; g != nullptr; g = g->next)
		{
			const auto entry = patrol_pauses.find(g);

			if (entry == patrol_pauses.cend() || !entry->second.chatting)
			{
				continue;
			}

			if ((g->flags & FL_ATTACKMODE) != 0 || (g->flags & FL_SHOOTABLE) == 0 || g->hitpoints <= 0)
			{
				stop_patrol_chat("guard alerted");
				break;
			}
		}

		return; // one chat at a time
	}

	// the pair is searched 4 times per second, not at every frame
	if (stealth_clock < patrol_chat_check_at)
	{
		return;
	}

	patrol_chat_check_at = stealth_clock + 0.25;

	// new window: 15-25 seconds, with a 30% chance of talking
	if (stealth_clock >= patrol_chat_window_end)
	{
		patrol_chat_window_end = stealth_clock + patrol_random(15.0, 25.0);
		patrol_chat_wants = patrol_random(0.0, 1.0) < 0.3;
	}

	if (!patrol_chat_wants)
	{
		return;
	}

	objtype* a = nullptr;
	objtype* b = nullptr;

	for (auto* g = player->next; g != nullptr && b == nullptr; g = g->next)
	{
		if (!patrol_actor_ok(g))
		{
			continue;
		}

		for (auto* h = g->next; h != nullptr; h = h->next)
		{
			if (!patrol_actor_ok(h) || std::hypot(g->x - h->x, g->y - h->y) >= 5.0)
			{
				continue;
			}

			a = g;
			b = h;
			break;
		}
	}

	// no close pair right now: retry until the window ends
	if (a == nullptr || b == nullptr)
	{
		return;
	}

	start_patrol_pause(a, patrol_chat_seconds, a->tilex, a->tiley, true);
	start_patrol_pause(b, patrol_chat_seconds, b->tilex, b->tiley, true);

	const auto line = patrol_random_int(patrol_chat_line_count);
	const auto dist = std::hypot(a->x - player->x, a->y - player->y);
	const auto gain = static_cast<float>(std::max(0.05, 0.3 * (1.0 - (dist / 16.0))));
	play_named_keyed(patrol_chat_lines[line], gain, key_patrol_chat);

	patrol_chat_playing = true;
	patrol_chat_until = stealth_clock + patrol_chat_seconds;
	patrol_chat_wants = false;
	patrol_chat_window_end = stealth_clock + patrol_random(15.0, 25.0); // no lines back to back

	if (debug_enabled())
	{
		log_line("chat t=" + patrol_number(stealth_clock, 1) + ": guard " + std::to_string(patrol_actor_index(a)) + " and guard " +
			std::to_string(patrol_actor_index(b)) + " a " + patrol_number(std::hypot(a->x - b->x, a->y - b->y), 1) +
			" tiles, line " + std::to_string(line) + " (" + patrol_chat_lines[line] + ")");
	}
}

// ==========================================================================
// Impact of bullets that miss
// ==========================================================================

void on_shot_missed()
{
	if (!bstone_mod_is_aog() || player == nullptr)
	{
		return;
	}

	const auto theta = bstone::math::deg_to_rad(player->angle);
	const auto dx = std::cos(theta);
	const auto dy = -std::sin(theta);
	const auto step = 0.02;

	auto x = player->x;
	auto y = player->y;
	auto hit = false;

	for (auto i = 0; i < 64 * 50; ++i)
	{
		const auto nx = x + (dx * step);
		const auto ny = y + (dy * step);
		const auto tx = static_cast<int>(nx);
		const auto ty = static_cast<int>(ny);

		if (tx < 0 || ty < 0 || tx >= MAPSIZE || ty >= MAPSIZE)
		{
			break;
		}

		// camera hit along the path
		if (camera_hit_at(nx, ny))
		{
			return;
		}

		const auto tile = tilemap[tx][ty];

		if (tile != 0)
		{
			if ((tile & 0x80) != 0)
			{
				// door: the panel at the tile centre is hit, if it is not open
				const auto door = tile & 0x3F;
				const auto& d = doorobjlist[door];
				const auto open = doorposition[door] > 0.7;
				const auto on_plane = d.vertical ? std::abs(nx - (tx + 0.5)) < 0.04 : std::abs(ny - (ty + 0.5)) < 0.04;

				if (!open && on_plane)
				{
					hit = true;
					break;
				}
			}
			else
			{
				hit = true;
				break;
			}
		}
		else if (actorat[tx][ty] == reinterpret_cast<objtype*>(1))
		{
			// blocking object (barrel, column, car...): its outline is hit
			if (std::abs(nx - (tx + 0.5)) < 0.3 && std::abs(ny - (ty + 0.5)) < 0.3)
			{
				hit = true;
				break;
			}
		}

		x = nx;
		y = ny;
	}

	if (!hit)
	{
		return;
	}

	// slightly in front of the surface, towards the player
	x -= dx * 0.06;
	y -= dy * 0.06;

	bstone_mod_spawn_impact(x, y);

	const auto dist = std::hypot(x - player->x, y - player->y);
	// [effects] sparks and a small orange glow on the point hit
	bstone_mod_spawn_fx(x, y, 943, 4, 3);
	add_dyn_light(x, y, 1.8, 0.9, 1.0F, 0.6F, 0.2F, 0.08);

	const auto volume = static_cast<float>(std::max(0.0, 0.45 * (1.0 - (dist / 18.0))));

	if (volume > 0.02F)
	{
		static int n = 0;
		n = (n % 4) + 1;
		play_named(("impact_" + std::to_string(n)).c_str(), volume);
	}
}

std::vector<FloorDecal> level_decals;
bool secret_marks_pending = false;

struct LevelPrompt
{
	int x;
	int y;
	std::string text;
};

std::vector<LevelPrompt> level_prompts;

// context hints: "x y TEXT" in maps/map_<g>_prompts.txt, shown when
// the player is near and faces the tile (as long as the tile is a wall)
void load_level_prompts(int global_index)
{
	level_prompts.clear();

	if (global_index < 0)
	{
		return;
	}

	ensure_mod_dir();
	auto* file = open_file((mod_dir + "maps/map_" + std::to_string(global_index) + "_prompts.txt"), "rb");

	if (file == nullptr)
	{
		return;
	}

	char buf[256];

	while (std::fgets(buf, sizeof(buf), file) != nullptr)
	{
		int x, y, n = 0;

		if (std::sscanf(buf, "%d %d %n", &x, &y, &n) == 2 && n > 0)
		{
			std::string text = buf + n;

			while (!text.empty() && (text.back() == '\n' || text.back() == '\r'))
			{
				text.pop_back();
			}

			level_prompts.push_back(LevelPrompt{x, y, text});
		}
	}

	std::fclose(file);
}

const std::string* active_level_prompt()
{
	if (player == nullptr)
	{
		return nullptr;
	}

	for (const auto& p : level_prompts)
	{
		if (p.x < 0 || p.y < 0 || p.x >= MAPSIZE || p.y >= MAPSIZE || tilemap[p.x][p.y] == 0)
		{
			continue;
		}

		const auto dx = (p.x + 0.5) - player->x;
		const auto dy = (p.y + 0.5) - player->y;

		if (std::hypot(dx, dy) > 1.7)
		{
			continue;
		}

		auto target = std::atan2(-dy, dx) * 180.0 / 3.14159265358979;
		auto diff = std::fmod(std::abs(target - player->angle), 360.0);
		diff = diff > 180.0 ? 360.0 - diff : diff;

		if (diff < 40.0)
		{
			return &p.text;
		}
	}

	return nullptr;
}

void load_level_decals(int global_index)
{
	level_decals.clear();

	if (global_index < 0)
	{
		return;
	}

	ensure_mod_dir();
	auto* file = open_file((mod_dir + "maps/map_" + std::to_string(global_index) + "_decals.txt"), "rb");

	if (file == nullptr)
	{
		return;
	}

	int x, y;
	char name[64];

	while (std::fscanf(file, "%d %d %63s", &x, &y, name) == 3)
	{
		// "ceil:name" = the texture goes on the ceiling of the tile
		const auto str = std::string{name};
		const auto is_ceiling = str.compare(0, 5, "ceil:") == 0;
		level_decals.push_back(FloorDecal{x, y, hd_texture_id(is_ceiling ? str.c_str() + 5 : str.c_str()), is_ceiling, str.find("fl_") == std::string::npos});
	}

	std::fclose(file);
	// backgrounds first, then the other drawings in file order; grouped by texture (fewer commands)
	std::stable_sort(level_decals.begin(), level_decals.end(), [](const FloorDecal& a, const FloorDecal& b) { return a.is_overlay != b.is_overlay ? b.is_overlay : a.tex < b.tex; });
}

// Pushable walls: drag marks on the floor, in front of the side that opens the passage.
// Works on every floor, original ones too: the loaded map is read, not changed.
void add_secret_marks()
{
	if (!bstone_mod_is_aog() || mapsegs[0].empty() || mapsegs[1].empty())
	{
		return;
	}

	struct Side { int dx; int dy; const char* tex; };
	// the player stands at (x - dx, y - dy) and pushes towards (dx, dy)
	static const Side sides[4] = {{1, 0, "secret_e"}, {-1, 0, "secret_w"}, {0, 1, "secret_s"}, {0, -1, "secret_n"}};
	auto count = 0;

	for (auto y = 1; y < MAPSIZE - 1; ++y)
	{
		for (auto x = 1; x < MAPSIZE - 1; ++x)
		{
			if (mapsegs[1][(y * MAPSIZE) + x] != 98)
			{
				continue;
			}

			++count;
			auto text = std::string{};

			for (const auto& s : sides)
			{
				const auto free_tile = [](int tx, int ty) { return tx > 0 && ty > 0 && tx < MAPSIZE - 1 && ty < MAPSIZE - 1 && tilemap[tx][ty] == 0; };

				if (free_tile(x - s.dx, y - s.dy) && free_tile(x + s.dx, y + s.dy))
				{
					level_decals.push_back(FloorDecal{x - s.dx, y - s.dy, hd_texture_id(s.tex), false, true, true});
					text += " " + std::to_string(x - s.dx) + "," + std::to_string(y - s.dy);
				}
			}

			log_line("secret passage at " + std::to_string(x) + "," + std::to_string(y) + (text.empty() ? ": does not open" : ": marks at" + text));
		}
	}

	log_line("secret passages on the floor: " + std::to_string(count));
}

void mark_floor_played(int episode, int map);

void on_level_loading(int episode, int map_on)
{
	mark_floor_played(episode, map_on);
	secret_marks_pending = true;
	clear_squad();
	const auto global_index = (episode * levels_per_episode_aog) + map_on;
	current_is_mod_level = bstone_mod_is_aog() && find_mod_level(global_index) != nullptr;
	current_mod_global = current_is_mod_level ? global_index : -1;
	load_level_decals(current_mod_global);
	load_level_prompts(current_mod_global);
	load_level_mesh(current_mod_global);
	level_intro_pending = true;
	enemy_ai_reset = true;
	autosave_pending = true;
	autosave_delay = 0.0;
	world_on_level(current_mod_global);
	compute_dark_areas();
	place_sirens();
	place_cameras();
}

bool take_dirty_wall_page(int page)
{
	if (page < 0 || page >= static_cast<int>(dirty_wall_pages.size()) || !dirty_wall_pages[static_cast<std::size_t>(page)])
	{
		return false;
	}

	dirty_wall_pages[static_cast<std::size_t>(page)] = false;
	return true;
}

// a squad at once, even if another has just arrived (take-off, inspection)
void call_squad_now(double delay, int min_steps)
{
	squad_cooldown = 0.0;
	squad_timer = -1.0;
	call_squad(delay);
	squad_min_steps = min_steps;
}

bool is_mod_level()
{
	return current_is_mod_level;
}

const char* mod_level_location()
{
	const auto* l = find_mod_level(current_mod_global);
	return l != nullptr ? l->location : nullptr;
}

const char* mod_level_floor_label()
{
	const auto* l = find_mod_level(current_mod_global);
	return l != nullptr ? l->floor_label : nullptr;
}

void show_level_intro()
{
	if (secret_marks_pending)
	{
		secret_marks_pending = false;
		apply_mesh_blocks();
		add_secret_marks();
	}

	if (level_intro_pending && SDL_getenv("BSTONE_MOD_LEVEL_SOAK") != nullptr)
	{
		level_intro_pending = false;
		start_transition_theme = -1;
		return;
	}

	if (level_intro_pending)
	{
		level_intro_pending = false;

		if (dev_state.skip_intros || SDL_getenv("BSTONE_MOD_SKIP_INTRO") != nullptr)
		{
			briefed_episode = gamestate.episode;
			start_transition_theme = -1;
		}

		if (briefed_episode != gamestate.episode && bstone_mod_is_aog())
		{
			briefed_episode = gamestate.episode;
			run_briefing(gamestate.episode, dossier_count());
			DrawPlayScreen(false);
		}

		if (start_transition_theme >= 0)
		{
			const auto theme = start_transition_theme;
			start_transition_theme = -1;
			run_transition(theme);
			StartMusic(false);
			DrawPlayScreen(false);
		}
	}
}

// Automatic save: at the start of every floor and before the flight
void autosave_now()
{
	if (!bstone_mod_is_aog() || player == nullptr || gamestate.health <= 0)
	{
		return;
	}

	auto desc = std::string{"AUTOSAVE: "};

	if (const auto* label = mod_level_floor_label())
	{
		// "FLOOR: 0" alone does not say which mission
		auto name = std::string{label};
		const auto colon = name.find(':');

		if (colon != std::string::npos)
		{
			name.erase(colon, 1);
		}

		desc += "M" + std::to_string(gamestate.episode + 1) + " " + name;
	}
	else
	{
		desc += "M" + std::to_string(gamestate.episode + 1) + " FLOOR " + std::to_string(gamestate.mapon);
	}

	mod_autosave(desc.c_str());
	log_line("automatic save: " + desc);
}

void do_autosave_if_pending(double dt)
{
	if (!autosave_pending)
	{
		return;
	}

	autosave_delay += dt;

	if (autosave_delay < 0.6)
	{
		return;
	}

	autosave_pending = false;

	{
		auto alive = 0;
		auto total = 0;

		for (auto* ob = player != nullptr ? player->next : nullptr; ob != nullptr; ob = ob->next)
		{
			++total;
			alive += is_alive_enemy(ob) ? 1 : 0;
		}

		log_line("enemies alive on the floor: " + std::to_string(alive) + " (actors " + std::to_string(total) + ")");

		// [mod] state of the floor just loaded (only with BSTONE_MOD_DEBUG): shows
		// which level was loaded and whether the player ended up inside a wall
		if (debug_enabled() && player != nullptr)
		{
			const auto giocatore_x = static_cast<int>(player->tilex);
			const auto giocatore_y = static_cast<int>(player->tiley);
			const auto indice = (gamestate.episode * levels_per_episode_aog) + gamestate.mapon;

			// `tilemap` holds only walls: a free tile is 0, a wall a low
			// non-zero code (same rule as GetAreaNumber), so "tile 0"
			// means floor, not void. The area comes from the area plane instead.
			const auto casella = static_cast<int>(tilemap[giocatore_x][giocatore_y]);
			const auto su_muro = casella != 0 && (casella & 0xC0) == 0;
			log_line("floor state: episode " + std::to_string(gamestate.episode) + " floor " + std::to_string(gamestate.mapon) +
				" (index " + std::to_string(indice) + ") player at " + std::to_string(giocatore_x) + "," +
				std::to_string(giocatore_y) + " tile " + std::to_string(casella) + (su_muro ? " (wall)" : " (free)") +
				" area " + std::to_string(GetAreaNumber(giocatore_x, giocatore_y)));

			// actor details: dead, shootable, allies
			auto morti = 0;
			auto sparabili = 0;
			auto alleati = 0;
			auto senza_vita = 0;

			for (auto* ob = player->next; ob != nullptr; ob = ob->next)
			{
				morti += (ob->flags & FL_DEADGUY) != 0 ? 1 : 0;
				sparabili += (ob->flags & FL_SHOOTABLE) != 0 ? 1 : 0;
				alleati += (ob->flags & FL_FRIENDLY) != 0 ? 1 : 0;
				senza_vita += ob->hitpoints <= 0 ? 1 : 0;
			}

			log_line("actors: dead " + std::to_string(morti) + ", shootable " + std::to_string(sparabili) + ", allies " +
				std::to_string(alleati) + ", lifeless " + std::to_string(senza_vita));
		}
	}

	autosave_now();

	if (mod_level_location() == nullptr)
	{
		DisplayInfoMsg("GAME AUTOSAVED", MP_min_val, DISPLAY_MSG_STD_TIME, MT_GENERAL);
	}
}

// Hangar: boarding the shuttle starts the flight to the next mission
void check_boarding()
{
	// the hangar mission decides the take-off (bstone_mod_world.cpp)
	if (current_mod_global != hangar_global_index || player == nullptr || !world_take_off())
	{
		return;
	}

	autosave_now(); // loading a save resumes from the flight

	// quick state save in case the shuttle is destroyed
	const auto saved_health = gamestate.health;

	while (true)
	{
		if (run_flight_minigame(0))
		{
			break;
		}

		// shuttle destroyed: lose a life and retry the flight
		if (gamestate.lives > 0)
		{
			--gamestate.lives;
		}

		gamestate.health = std::max(static_cast<std::int16_t>(50), saved_health);
	}

	pending_mission_switch = true;
	playstate = ex_victorious;
	log_line("shuttle arrived: on to the next mission");
}

// trip between missions (retried if the vehicle is destroyed)
bool run_transition(int theme)
{
	const auto saved_health = gamestate.health;

	while (!run_flight_minigame(theme))
	{
		if (gamestate.lives > 0)
		{
			--gamestate.lives;
		}

		gamestate.health = std::max(static_cast<std::int16_t>(50), saved_health);
	}

	return true;
}


// ==========================================================================
// [mod] Developer area
// ==========================================================================

bool dev_enabled()
{
	static const auto on = SDL_getenv("BSTONE_MOD_DEV") != nullptr;
	return on && bstone_mod_is_aog();
}

std::vector<DevFloor> dev_floors_of(int episode)
{
	auto floors = std::vector<DevFloor>{};

	// same order as the menu: floor 0, classic floors, then hangar or villa
	for (const auto& f : menu_floors(episode))
	{
		floors.push_back(DevFloor{f.map, f.map > 10 ? f.name : f.label});
	}

	return floors;
}

void open_dev_menu()
{
	dev_state.status.clear();

	if (dev_state.episode != gamestate.episode && dev_state.status.empty())
	{
		dev_state.episode = gamestate.episode;
	}

	for (;;)
	{
		const auto r = run_dev_menu(dev_state, &dev_floors_of);
		dev_state.status.clear();

		switch (r.action)
		{
			case DevAction::warp:
				dev_warp_pending = true;
				dev_warp_episode = r.episode;
				dev_warp_map = r.map;
				playstate = ex_victorious;
				DrawPlayScreen(false);
				return;

			case DevAction::toggle_god:
				dev_state.god = !dev_state.god;
				break;

			case DevAction::full_health:
				gamestate.health = 100;
				dev_state.status = "HEALTH 100";
				break;

			case DevAction::give_all:
				for (auto w = 0; w < wp_bfg_cannon; ++w)
				{
					GiveWeapon(w);
				}

				for (auto k = 0; k < ak_count; ++k)
				{
					ammo_mag[k] = ammo_defs[k].capacity;
					ammo_reserve[k] = ammo_defs[k].reserve_max;
				}

				has_shotgun = true;
				has_railgun = true;
				has_rotary = true;
				crossbow_bolts = std::max(crossbow_bolts, 40);
				grenades = std::max(grenades, 9);
				gamestate.plasma_detonators = 5;
				ComputeAvailWeapons();
				synced_weapon = -2;
				dev_state.status = "ALL WEAPONS AND AMMO";
				break;

			case DevAction::give_keys:
				for (auto& k : gamestate.numkeys)
				{
					k = 1;
				}

				dev_state.status = "ALL ACCESS CARDS";
				break;

			case DevAction::give_credits:
				credits += 1000;
				dev_state.status = "CREDITS: " + std::to_string(credits);
				break;

			case DevAction::full_dossier:
				dossier_mask = 0x3F;
				add_missions_done(0x3F);
				dev_state.status = "DOSSIER 6/6";
				break;

			case DevAction::toggle_skip:
				dev_state.skip_intros = !dev_state.skip_intros;
				break;

			case DevAction::back:
			default:
				DrawPlayScreen(false);
				return;
		}
	}
}

namespace {

// Missions finished, in any game: the villa opens only when all six are done.
std::string progress_path()
{
	return get_profile_dir() + "bstone_mod_progress.txt";
}

int load_missions_done()
{
	auto mask = 0;

	if (auto* file = open_file(progress_path(), "rb"))
	{
		if (std::fscanf(file, "MISSIONS %d", &mask) != 1)
		{
			mask = 0;
		}

		std::fclose(file);
	}

	return mask & 0x3F;
}

} // namespace

std::string floors_path()
{
	return get_profile_dir() + "bstone_mod_floors.txt";
}

struct FloorsPlayed { int mask[6]{}; };

FloorsPlayed load_floors_played()
{
	auto f = FloorsPlayed{};

	if (auto* file = open_file(floors_path(), "rb"))
	{
		if (std::fscanf(file, "FLOORS %d %d %d %d %d %d", &f.mask[0], &f.mask[1], &f.mask[2], &f.mask[3], &f.mask[4], &f.mask[5]) != 6)
		{
			f = FloorsPlayed{};
		}

		std::fclose(file);
	}

	return f;
}

// floor reached, in any game: from now on it can be chosen from the menu
void mark_floor_played(int episode, int map)
{
	if (!bstone_mod_is_aog() || episode < 0 || episode > 5 || map < 0 || map > 14 ||
		SDL_getenv("BSTONE_MOD_LEVEL_SOAK") != nullptr || SDL_getenv("BSTONE_MOD_WORLD_TEST") != nullptr)
	{
		return;
	}

	auto f = load_floors_played();

	if ((f.mask[episode] & (1 << map)) != 0)
	{
		return;
	}

	f.mask[episode] |= 1 << map;

	if (auto* file = open_file(floors_path(), "wb"))
	{
		std::fprintf(file, "FLOORS %d %d %d %d %d %d\n", f.mask[0], f.mask[1], f.mask[2], f.mask[3], f.mask[4], f.mask[5]);
		std::fclose(file);
	}
}

std::vector<std::string> floor_names(int episode)
{
	auto names = std::vector<std::string>(15);

	for (const auto& f : menu_floors(episode))
	{
		if (f.map >= 0 && f.map < 15)
		{
			auto name = f.name;

			if (name.empty()) // classic floors: the name is in the game texts
			{
				const auto old = std::string{LocationText};
				LoadLocationText(static_cast<std::int16_t>((episode * levels_per_episode_aog) + f.map));

				for (const auto* c = LocationText; *c != 0; ++c)
				{
					name += *c == '\r' || *c == '\n' ? "" : std::string(1, static_cast<char>(std::toupper(static_cast<unsigned char>(*c))));
				}

				std::snprintf(LocationText, MAX_LOCATION_DESC_LEN, "%s", old.c_str());
			}

			names[static_cast<std::size_t>(f.map)] = name;
		}
	}

	return names;
}

std::vector<MenuFloor> menu_floors(int episode)
{
	auto out = std::vector<MenuFloor>{};
	const auto played = load_floors_played();
	const auto done = load_missions_done();
	const auto first = find_mod_level((episode * levels_per_episode_aog) + 11) != nullptr ? 11 : 1;

	// the order is the one in which they are played
	for (const auto map : {11, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14})
	{
		const auto global = (episode * levels_per_episode_aog) + map;
		const auto* mod = find_mod_level(global);

		if (map > 10 && mod == nullptr)
		{
			continue;
		}

		auto floor = MenuFloor{map, "FLOOR " + std::to_string(map), {}, false};

		if (mod != nullptr)
		{
			floor.label = mod->floor_label;
			const auto colon = floor.label.find(':');

			if (colon != std::string::npos)
			{
				floor.label.erase(colon, 1);
			}

			const auto name = std::string{mod->location};
			const auto dash = name.find(" - ");
			floor.name = dash == std::string::npos ? name : name.substr(dash + 3);
		}

		const auto is_villa = global >= villa_first_index && global <= villa_last_index;
		// the villa stays the last chapter: it opens only with all six missions finished
		floor.is_open = map == first || (played.mask[episode] & (1 << map)) != 0 ||
			(is_villa ? done == 0x3F && (gp_all_floors() || map == 12) : ((done & (1 << episode)) != 0 || gp_all_floors()));
		out.push_back(floor);
	}

	return out;
}

// Starting from an advanced floor gives the weapons you would have collected by then'
void equip_for_start_floor()
{
	if (start_floor < 0)
	{
		return;
	}

	const auto map = start_floor;
	const auto last = map >= 12 ? wp_grenade : (map == 11 ? wp_autocharge : (map >= 7 ? wp_grenade : (map >= 5 ? wp_ion_cannon : (map >= 3 ? wp_burst_rifle : (map >= 2 ? wp_pistol : wp_autocharge)))));

	for (auto w = static_cast<int>(wp_pistol); w <= static_cast<int>(last); ++w)
	{
		const auto kind = w - wp_pistol;
		gamestate.weapons |= 1 << w;
		ammo_mag[kind] = ammo_defs[kind].capacity;
		ammo_reserve[kind] = ammo_defs[kind].reserve_max / 2;
	}

	briefed_episode = gamestate.episode; // the briefing belongs to the mission start
	log_line("floor chosen from the menu: mission " + std::to_string(gamestate.episode + 1) + " floor " + std::to_string(map) + ", weapons up to " + std::to_string(static_cast<int>(last)));
}

void unlock_start_floors()
{
	if (start_floor < 0)
	{
		return;
	}

	// the elevator also goes to the floors already passed
	for (auto i = 1; i <= (start_floor > 10 && start_floor != 11 ? 9 : (start_floor == 11 ? 1 : start_floor)); ++i)
	{
		gamestuff.level[i].locked = false;
	}

	gamestuff.level[start_floor].locked = false;
	start_floor = -1;
}

void add_missions_done(int mask)
{
	const auto all = load_missions_done() | (mask & 0x3F);

	if (auto* file = open_file(progress_path(), "wb"))
	{
		std::fprintf(file, "MISSIONS %d\n", all);
		std::fclose(file);
	}

	log_line("missions finished: " + std::to_string(all));
}

namespace {

int go_to_villa()
{
	if (SDL_getenv("BSTONE_MOD_LEVEL_SOAK") == nullptr)
	{
		run_briefing(6, dossier_count());
	}

	for (auto& k : gamestate.numkeys)
	{
		k = 0;
	}

	const auto same_mission = gamestate.episode == 5;
	briefed_episode = 5;
	start_transition_theme = -1;
	gamestate.lastmapon = gamestate.mapon;
	gamestate.episode = 5;
	gamestate.mapon = static_cast<std::int16_t>(villa_first_index % levels_per_episode_aog);
	return same_mission ? 1 : 2;
}

} // namespace

bool villa_finished()
{
	return current_mod_global >= villa_first_index;
}

int mission_victory_action()
{
	if (!bstone_mod_is_aog())
	{
		return 0;
	}

	if (dev_warp_pending)
	{
		dev_warp_pending = false;
		pending_mission_switch = false;
		log_line("development: jump to mission " + std::to_string(dev_warp_episode + 1) + " floor " + std::to_string(dev_warp_map));

		if (dev_warp_episode == gamestate.episode)
		{
			gamestate.lastmapon = gamestate.mapon;
			gamestate.mapon = static_cast<std::int16_t>(dev_warp_map);
			gamestuff.level[dev_warp_map].locked = false;
			return 1;
		}

		gamestate.episode = static_cast<std::int16_t>(dev_warp_episode);
		gamestate.mapon = static_cast<std::int16_t>(dev_warp_map);
		start_transition_theme = -1;
		return 2;
	}

	log_line("end of mission: episode " + std::to_string(gamestate.episode) + " floor " + std::to_string(gamestate.mapon) +
		(pending_mission_switch ? " (shuttle)" : ""));

	const auto testing = SDL_getenv("BSTONE_MOD_LEVEL_SOAK") != nullptr || SDL_getenv("BSTONE_MOD_WORLD_TEST") != nullptr;
	const auto has_villa = find_mod_level(villa_first_index) != nullptr;
	const auto mission_over = pending_mission_switch || (gamestate.episode >= 1 && current_mod_global < villa_first_index);

	if (mission_over && !testing)
	{
		const auto before = load_missions_done();
		add_missions_done(1 << gamestate.episode);
		run_mission_debrief(gamestate.episode, load_missions_done());

		// it was the last one missing: all classic chapters are finished, on to the villa
		if (gamestate.episode < 5 && before != 0x3F && load_missions_done() == 0x3F && has_villa)
		{
			pending_mission_switch = false;
			return go_to_villa();
		}
	}

	if (pending_mission_switch)
	{
		pending_mission_switch = false;
		gamestate.episode = static_cast<std::int16_t>(gamestate.episode + 1);
		gamestate.mapon = static_cast<std::int16_t>(get_start_level(gamestate.episode, 1));
		start_transition_theme = -1; // the trip has just been made
		return 2;
	}

	// missions 2-5 completed: trip to the next mission
	if (gamestate.episode >= 1 && gamestate.episode <= 4)
	{
		if (gamestate.episode != 3 || find_mod_level(cargo_global_index) == nullptr)
		{
			run_transition(gamestate.episode);
		}

		gamestate.episode = static_cast<std::int16_t>(gamestate.episode + 1);
		gamestate.mapon = static_cast<std::int16_t>(get_start_level(gamestate.episode, 1));
		start_transition_theme = -1;
		return 2;
	}

	// Satellite Defense completed: one last invitation remains, Villa Goldfire
	if (gamestate.episode == 5 && current_mod_global < villa_first_index && find_mod_level(villa_first_index) != nullptr)
	{
		const auto done = load_missions_done();

		if (testing || done == 0x3F)
		{
			return go_to_villa();
		}

		// some chapters are missing: classic ending, the villa stays closed
		auto missing = std::string{};

		for (auto i = 0; i < 6; ++i)
		{
			if ((done & (1 << i)) == 0)
			{
				missing += (missing.empty() ? "MISSION " : ", ") + std::to_string(i + 1);
			}
		}

		run_locked_villa_briefing(missing, dossier_count());
		return 0;
	}

	if (gamestate.episode == 0 && current_mod_global != hangar_global_index && find_mod_level(hangar_global_index) != nullptr)
	{
		gamestate.lastmapon = gamestate.mapon;
		gamestate.mapon = static_cast<std::int16_t>(hangar_global_index);
		return 1;
	}

	return 0;
}

bool mod_level_has_elevator_shortcut()
{
	// the "floors 0" lead by elevator to floor 1 of the same mission
	return current_is_mod_level && (current_mod_global % levels_per_episode_aog) == 11;
}

namespace {

constexpr auto doorman_sprite_id = 953;

// Doorman of the entrance: the guard from the player's original data, with the blue uniform repainted burgundy.
// Computed at startup: the mod contains no copy of original artwork.
std::vector<std::uint8_t> make_doorman_sprite()
{
	constexpr auto guard_sprite_id = 106;
	constexpr auto dim = 64;

	const auto* const src = bstone::globals::page_mgr->get_sprite(guard_sprite_id);

	if (src == nullptr)
	{
		return {};
	}

	const auto u16 = [src](int o) { return static_cast<int>(src[o] | (src[o + 1] << 8)); };
	const auto s16 = [&u16](int o) { return static_cast<int>(static_cast<std::int16_t>(u16(o))); };

	auto image = std::vector<int>(static_cast<std::size_t>(dim * dim), -1);
	const auto left = u16(0);
	const auto right = u16(2);

	for (auto x = left; x <= right && x < dim; ++x)
	{
		for (auto post = u16(4 + (2 * (x - left))); u16(post) != 0; post += 6)
		{
			for (auto y = u16(post + 4) / 2; y < u16(post) / 2 && y < dim; ++y)
			{
				image[static_cast<std::size_t>((y * dim) + x)] = src[s16(post + 2) + y];
			}
		}
	}

	const auto nearest = [](double r, double g, double b)
	{
		auto best = 0;
		auto best_distance = 1.0E9;

		for (auto i = 0; i < 255; ++i)
		{
			const auto dr = (vgapal[i * 3] / 63.0) - r;
			const auto dg = (vgapal[(i * 3) + 1] / 63.0) - g;
			const auto db = (vgapal[(i * 3) + 2] / 63.0) - b;
			const auto distance = (dr * dr) + (dg * dg) + (db * db);

			if (distance < best_distance)
			{
				best_distance = distance;
				best = i;
			}
		}

		return best;
	};

	auto top = dim;

	for (auto y = 0; y < dim; ++y)
	{
		for (auto x = 0; x < dim; ++x)
		{
			auto& pixel = image[static_cast<std::size_t>((y * dim) + x)];

			if (pixel < 0)
			{
				continue;
			}

			if (top == dim && x >= 28 && x < 36)
			{
				top = y;
			}

			const auto r = vgapal[pixel * 3] / 63.0;
			const auto g = vgapal[(pixel * 3) + 1] / 63.0;
			const auto b = vgapal[(pixel * 3) + 2] / 63.0;
			const auto high = std::max({r, g, b});
			const auto low = std::min({r, g, b});
			const auto light = (high + low) / 2.0;

			if (b == high && b - low > 0.12 && b > r * 1.25)
			{
				pixel = nearest(std::min(1.0, light * 1.65), light * 0.2, light * 0.32); // uniform
			}
			else if (high - low < 0.06 && light < 0.45 && y > 30 && y < 44)
			{
				pixel = nearest(0.92, 0.92, 0.9); // gloves
			}
		}
	}

	// cap
	for (auto x = 24; x < 40 && top >= 3 && top < dim - 4; ++x)
	{
		for (auto y = top - 3; y < top + 3; ++y)
		{
			image[static_cast<std::size_t>((y * dim) + x)] = nearest(0.43, 0.06, 0.11);
		}

		image[static_cast<std::size_t>(((top + 1) * dim) + x)] = nearest(0.9, 0.75, 0.31);
		image[static_cast<std::size_t>(((top + 3) * dim) + x)] = nearest(0.08, 0.08, 0.09);
	}

	// back to the sprite format: columns 0 to 63
	auto out = std::vector<std::uint8_t>(static_cast<std::size_t>(4 + (dim * 2)), std::uint8_t{});
	const auto put = [&out](std::size_t o, int v)
	{
		out[o] = static_cast<std::uint8_t>(v & 0xFF);
		out[o + 1] = static_cast<std::uint8_t>((v >> 8) & 0xFF);
	};

	auto first = dim;
	auto last = 0;

	for (auto i = 0; i < dim * dim; ++i)
	{
		if (image[static_cast<std::size_t>(i)] >= 0)
		{
			first = std::min(first, i % dim);
			last = std::max(last, i % dim);
		}
	}

	if (first > last)
	{
		return {};
	}

	put(0, first);
	put(2, last);

	for (auto x = first; x <= last; ++x)
	{
		auto posts = std::vector<std::uint8_t>{};

		for (auto y = 0; y < dim;)
		{
			if (image[static_cast<std::size_t>((y * dim) + x)] < 0)
			{
				++y;
				continue;
			}

			const auto start = y;
			const auto data = static_cast<int>(out.size());

			while (y < dim && image[static_cast<std::size_t>((y * dim) + x)] >= 0)
			{
				out.push_back(static_cast<std::uint8_t>(image[static_cast<std::size_t>((y * dim) + x)]));
				++y;
			}

			const auto offset = data - start;

			for (const auto v : {y * 2, offset, start * 2})
			{
				posts.push_back(static_cast<std::uint8_t>(v & 0xFF));
				posts.push_back(static_cast<std::uint8_t>((v >> 8) & 0xFF));
			}
		}

		posts.insert(posts.end(), 2, std::uint8_t{});
		put(static_cast<std::size_t>(4 + (2 * (x - first))), static_cast<int>(out.size()));
		out.insert(out.end(), posts.begin(), posts.end());
	}

	return out;
}

} // namespace

const void* get_mod_sprite_data(int sprite_id)
{
	const auto index = sprite_id - mod_sprite_first_id;

	// redrawn furniture of the classic floors: same id, same footprint, only the drawing changes (tools/blender/classic_props.py)
	if (index < 0 && bstone_mod_is_aog())
	{
		constexpr auto classic_count = 100;
		static std::vector<std::vector<std::uint8_t>> classic;

		if (classic.empty())
		{
			classic.resize(classic_count);
			ensure_mod_dir();

			for (auto i = 1; i < classic_count && SDL_getenv("BSTONE_MOD_CLASSIC_PROPS") == nullptr; ++i)
			{
				classic[static_cast<std::size_t>(i)] = read_file(mod_dir + "sprites/classic/sprite_" + std::to_string(i) + ".vsp");
			}
		}

		if (sprite_id > 0 && sprite_id < classic_count && !classic[static_cast<std::size_t>(sprite_id)].empty())
		{
			return classic[static_cast<std::size_t>(sprite_id)].data();
		}
	}

	if (index < 0 || index >= mod_sprite_count)
	{
		return nullptr;
	}

	if (!mod_sprites_loaded)
	{
		mod_sprites_loaded = true;
		ensure_mod_dir();

		for (auto i = 0; i < mod_sprite_count; ++i)
		{
			mod_sprites[static_cast<std::size_t>(i)] =
				read_file(mod_dir + "sprites/sprite_" + std::to_string(mod_sprite_first_id + i) + ".vsp");
		}
	}

	if (sprite_id == doorman_sprite_id && mod_sprites[static_cast<std::size_t>(index)].empty())
	{
		mod_sprites[static_cast<std::size_t>(index)] = make_doorman_sprite();
	}

	const auto& data = mod_sprites[static_cast<std::size_t>(index)];
	return data.empty() ? nullptr : data.data();
}

bool is_lit_sprite(int sprite_id)
{
	return sprite_id == mod_sprite_first_id + 4 || // street lamp
		sprite_id == mod_sprite_first_id + 17 || // siren on
		sprite_id == mod_sprite_first_id + 26 || // camera in alarm
		(sprite_id >= 965 && sprite_id <= 967) || sprite_id == 972 || sprite_id == 975 || // clock, signals, reactor, console
		(sprite_id >= 1060 && sprite_id <= 1065) || sprite_id == 978 || sprite_id == 990 || sprite_id == 992 || sprite_id == 998;      // relay on, chandelier, lamps
}

void append_static_infos(std::vector<stattype>& infos)
{
	// order = map codes 600, 601, ...
	const stat_t types[mod_sprite_count] = {
		block,    // 600 red car
		block,    // 601 blue car
		block,    // 602 police car
		block,    // 603 van
		block,    // 604 lamp post
		block,    // 605 barrier
		block,    // 606 bench
		block,    // 607 litter bin
		block,    // 608 tree
		block,    // 609 hydrant
		dressing, // 610 traffic cone
		block,    // 611 dumpster
		block,    // 612 grey car
		dressing, // 613 manhole
		block,    // 614 traffic light
		block,    // 615 guard booth
		dressing, // 616 ceiling siren (off)
		dressing, // 617 ceiling siren (on)
		dressing, // 618-621 bullet impact (animation only)
		dressing,
		dressing,
		dressing,
		dressing, // 622-626 security camera (front, left, right, broken, alarm)
		dressing,
		dressing,
		dressing,
		dressing,
		dressing, // 627-634 magazines per weapon (sprites given to the old charge packs)
		dressing,
		dressing,
		dressing,
		dressing,
		dressing,
		dressing,
		dressing,
		dressing, // 635-652 particles: red blood, green blood, sparks, smoke (animations only)
		dressing, dressing, dressing, dressing, dressing, dressing, dressing, dressing,
		dressing, dressing, dressing, dressing, dressing, dressing, dressing, dressing, dressing,
		block,    // 653 STAR Institute doorman
		dressing, // 654 brass posts with rope
		dressing, // 655 rat crossing the tracks (gen_metro_ambient.py)
		block,    // 656 control room monitor (gen_control_room.py)
	};

	// 657-699: furniture from tools/blender/props.py. They block the way, except those listed here
	const auto is_dressing = [](int code)
	{
		switch (code)
		{
			case 658: // office chair
			case 663: // rubble
			case 665: // hanging clock
			case 670: // crane hook
			case 677: // oxygen bottle (collected by bstone_mod_world.cpp)
			case 690: // chandelier
				return true;
			default:
				return false;
		}
	};

	mod_static_base = static_cast<int>(infos.size());

	for (auto i = 0; i < mod_static_count; ++i)
	{
		const auto type = i <= 56 ? types[i] : (is_dressing(mod_map_code_first + i) ? dressing : block);
		infos.push_back(stattype{static_cast<std::int16_t>(mod_sprite_first_id + i), type});
	}
}

int map_code_to_static_type(int map_code)
{
	if (mod_static_base < 0 || map_code < mod_map_code_first || map_code >= mod_map_code_first + mod_static_count)
	{
		return -1;
	}

	return mod_static_base + (map_code - mod_map_code_first);
}

// ==========================================================================
// Overlay
// ==========================================================================

void draw_overlay()
{
	erase_previous_overlay();

	if (fullview_active()) // even in the last instant of the floor: the bar flashed on death
	{
		// the old frame stays in the buffer but becomes transparent: the 3D scene shows underneath
#undef ref_3d_view_top_y
#undef ref_3d_view_bottom_y
		vid_set_ui_mask(0, 0, vga_ref_width, ref_3d_view_top_y, false);
		vid_set_ui_mask(0, ref_3d_view_bottom_y + 1, vga_ref_width, vga_ref_height - ref_3d_view_bottom_y - 1, false);
#define ref_3d_view_top_y (mod_view_top_y())
#define ref_3d_view_bottom_y (mod_view_bottom_y())
	}

	if (playstate == ex_stillplaying && player != nullptr && gamestate.weapon != -1)
	{
		draw_rain();
		draw_mod_weapon();
		draw_status_icon();
		draw_camera_meter();
	}

	if (casings.empty())
	{
		return;
	}

	ensure_colors();

	const auto dt = static_cast<double>(tics) / TickBase;
	constexpr auto gravity = 420.0;

	for (auto& casing : casings)
	{
		casing.age += dt;
		casing.vy += gravity * dt;
		casing.x += casing.vx * dt;
		casing.y += casing.vy * dt;

		const auto x = static_cast<int>(casing.x);
		const auto y = static_cast<int>(casing.y);

		// 4x2 pixel casing (light/medium/dark brass) spinning in flight.
		// 0 = light, 1 = medium, 2 = dark, -1 = empty.
		static const int shapes[4][4][4] = {
			{{-1, -1, -1, -1}, {0, 1, 1, 2}, {1, 1, 2, 2}, {-1, -1, -1, -1}}, // horizontal
			{{-1, -1, 0, 1}, {-1, 0, 1, 2}, {1, 1, 2, -1}, {1, 2, -1, -1}},     // diagonal
			{{-1, 0, 1, -1}, {-1, 1, 1, -1}, {-1, 1, 2, -1}, {-1, 2, 2, -1}},   // vertical
			{{1, 0, -1, -1}, {2, 1, 0, -1}, {-1, 2, 1, 1}, {-1, -1, 2, 1}},     // opposite diagonal
		};

		const std::uint8_t palette[3] = {color_brass_light, color_brass, color_brass_dark};
		const auto spin = (casing.spin + static_cast<int>(casing.age * 22.0)) & 3;
		const auto& shape = shapes[spin];

		for (auto sy = 0; sy < 4; ++sy)
		{
			for (auto sx = 0; sx < 4; ++sx)
			{
				const auto index = shape[sy][sx];

				if (index >= 0)
				{
					plot(x + sx - 2, y + sy - 2, palette[index]);
				}
			}
		}
	}

	casings.erase(
		std::remove_if(
			casings.begin(),
			casings.end(),
			[](const Casing& c) { return c.y > ref_3d_view_bottom_y + 4 || c.x > vga_ref_width + 4 || c.age > 2.0; }),
		casings.end());
}

} // namespace bstone_mod


// ==========================================================================
// [mod] HD interface (full view): drawn by the renderer at screen resolution.
// ==========================================================================

namespace bstone_mod {
namespace {

std::vector<std::string> hd_names;

int hd_tex(const char* name)
{
	for (auto i = 0; i < static_cast<int>(hd_names.size()); ++i)
	{
		if (hd_names[static_cast<std::size_t>(i)] == name)
		{
			return i;
		}
	}

	hd_names.emplace_back(name);
	return static_cast<int>(hd_names.size()) - 1;
}

struct HdGlyph
{
	float x, y, w, h, xoff, yoff, adv;
};

struct HdFont
{
	int tex = -1;
	float size = 1.0F;
	float ascent = 1.0F;
	float line_h = 1.0F;
	float tex_w = 1.0F;
	float tex_h = 1.0F;
	HdGlyph glyphs[96]{};
	bool ok = false;
};

HdFont load_hd_font(const char* name)
{
	auto font = HdFont{};
	ensure_mod_dir();
	auto* file = open_file((mod_dir + "hd/" + name + ".txt"), "rb");

	if (file == nullptr)
	{
		return font;
	}

	if (std::fscanf(file, "%f %f %f %f %f", &font.size, &font.ascent, &font.line_h, &font.tex_w, &font.tex_h) == 5)
	{
		int code;
		float x, y, w, h, xoff, yoff, adv;

		while (std::fscanf(file, "%d %f %f %f %f %f %f %f", &code, &x, &y, &w, &h, &xoff, &yoff, &adv) == 8)
		{
			if (code >= 32 && code < 128)
			{
				font.glyphs[code - 32] = HdGlyph{x, y, w, h, xoff, yoff, adv};
			}
		}

		font.tex = hd_tex(name);
		font.ok = true;
	}

	std::fclose(file);
	return font;
}

struct HdColor
{
	std::uint8_t r, g, b, a;
};

constexpr HdColor hd_white{236, 239, 243, 240};
constexpr HdColor hd_dim{236, 239, 243, 130};
constexpr HdColor hd_gold{226, 186, 92, 245};
constexpr HdColor hd_red{232, 72, 60, 245};
constexpr HdColor hd_green{120, 232, 140, 210};

HdColor hd_alpha(HdColor c, double k)
{
	c.a = static_cast<std::uint8_t>(std::max(0.0, std::min(255.0, c.a * k)));
	return c;
}

void hd_rect(std::vector<bstone_mod::HdQuad>& out, int tex, float x0, float y0, float x1, float y1, HdColor c,
	float u0 = 0.0F, float v0 = 0.0F, float u1 = 1.0F, float v1 = 1.0F)
{
	out.push_back(bstone_mod::HdQuad{tex, x0, y0, x1, y1, u0, v0, u1, v1, c.r, c.g, c.b, c.a});
}

// message codes of the original game (^FCxx colour, ^XX end...) -> plain text
std::string hd_clean_message(const std::string& msg)
{
	auto out = std::string{};

	for (auto i = std::size_t{0}; i < msg.size(); ++i)
	{
		const auto ch = msg[i];

		if (ch == '^')
		{
			// ^XX = end; otherwise ^ + two letters + optional digits/hex (colours, animations, pictures)
			if (i + 2 < msg.size() && msg[i + 1] == 'X' && msg[i + 2] == 'X')
			{
				break;
			}

			i += 2;

			while (i + 1 < msg.size() && std::isxdigit(static_cast<unsigned char>(msg[i + 1])) &&
				!(std::isalpha(static_cast<unsigned char>(msg[i + 1])) && std::isupper(static_cast<unsigned char>(msg[i + 1])) &&
					i + 2 < msg.size() && std::isalpha(static_cast<unsigned char>(msg[i + 2]))))
			{
				++i;
			}

			continue;
		}

		if (ch == '\r')
		{
			out += '\n';
			continue;
		}

		out += ch;
	}

	// double spaces and the space after a colon
	auto clean = std::string{};

	for (auto i = std::size_t{0}; i < out.size(); ++i)
	{
		clean += out[i];

		if (out[i] == ':' && i + 1 < out.size() && out[i + 1] != ' ' && out[i + 1] != '\n')
		{
			clean += ' ';
		}
	}

	while (!clean.empty() && (clean.front() == ' ' || clean.front() == '\n'))
	{
		clean.erase(clean.begin());
	}

	return clean;
}

float hd_text_width(const HdFont& font, const std::string& text, float px)
{
	const auto k = px / font.size;
	auto w = 0.0F;

	for (const auto ch : text)
	{
		auto code = static_cast<unsigned char>(ch);
		code = (code < 32 || code > 127) ? 32 : code;
		w += font.glyphs[code - 32].adv * k;
	}

	return w;
}

// align: 0 = left, 1 = centre, 2 = right. y = top of the line.
void hd_text(std::vector<bstone_mod::HdQuad>& out, const HdFont& font, const std::string& text, float x, float y, float px,
	HdColor color, int align = 0, bool shadow = true)
{
	if (!font.ok)
	{
		return;
	}

	const auto k = px / font.size;
	const auto w = hd_text_width(font, text, px);
	auto pen = x - (align == 1 ? w / 2.0F : (align == 2 ? w : 0.0F));

	for (auto pass = (shadow ? 0 : 1); pass < 2; ++pass)
	{
		auto pen_x = pen;
		const auto off = pass == 0 ? std::max(1.0F, px * 0.04F) : 0.0F;
		const auto c = pass == 0 ? HdColor{0, 0, 0, static_cast<std::uint8_t>(color.a * 0.65)} : color;

		for (const auto ch : text)
		{
			auto code = static_cast<unsigned char>(ch);
			code = (code < 32 || code > 127) ? 32 : code;
			const auto& g = font.glyphs[code - 32];

			if (code != 32)
			{
				const auto gx = pen_x + g.xoff * k + off;
				const auto gy = y + g.yoff * k + off;
				hd_rect(out, font.tex, gx, gy, gx + g.w * k, gy + g.h * k, c,
					g.x / font.tex_w, g.y / font.tex_h, (g.x + g.w) / font.tex_w, (g.y + g.h) / font.tex_h);
			}

			pen_x += g.adv * k;
		}
	}
}

const char* hd_weapon_name()
{
	switch (mod_weapon)
	{
		case ModWeapon::knife: return "COMBAT KNIFE";
		case ModWeapon::crossbow: return "CROSSBOW";
		case ModWeapon::grenade: return "GRENADES";
		case ModWeapon::shotgun: return "SHOTGUN";
		case ModWeapon::railgun: return "RAIL GUN";
		case ModWeapon::rotary: return "GOLDFIRE ROTARY CANNON";
		default: break;
	}

	switch (gamestate.weapon)
	{
		case wp_autocharge: return "SILENCED PISTOL";
		case wp_pistol: return "SLOW FIRE PROTECTOR";
		case wp_burst_rifle: return "RAPID ASSAULT WEAPON";
		case wp_ion_cannon: return "DUAL NEUTRON DISRUPTOR";
		case wp_grenade: return "PLASMA DISCHARGE UNIT";
		default: return "";
	}
}

struct HdMessage
{
	std::string text;
	double shown_at = -100.0;
};

struct HdGunFrame
{
	int tex = -1;
	float x = 0, y = 0, w = 0, h = 0;
};

std::unordered_map<std::string, HdGunFrame> hd_gun_frames;     // "weapon/frame"

// hd/<weapon>/frames.txt: name x y width height (1080p pixels)
void load_hd_gun_frames(const std::string& prefix)
{
	ensure_mod_dir();
	auto* file = open_file((mod_dir + "hd/" + prefix + "/frames.txt"), "rb");

	if (file == nullptr)
	{
		return;
	}

	char name[64];
	float x, y, w, h;

	while (std::fscanf(file, "%63s %f %f %f %f", name, &x, &y, &w, &h) == 5)
	{
		auto frame = HdGunFrame{};
		const auto key = prefix + "/" + name;
		frame.tex = hd_tex(key.c_str());
		frame.x = x;
		frame.y = y;
		frame.w = w;
		frame.h = h;
		hd_gun_frames[key] = frame;
	}

	std::fclose(file);
}

bool hd_weapon_ready(const std::string& prefix)
{
	static std::unordered_map<std::string, bool> tried;

	if (!tried[prefix])
	{
		tried[prefix] = true;
		load_hd_gun_frames(prefix);
	}

	return hd_gun_frames.count(prefix + "/idle") != 0;
}

struct HdStep
{
	double until;
	const char* name;
};

template<std::size_t N>
const char* hd_pick(const HdStep (&steps)[N], double t)
{
	for (const auto& s : steps)
	{
		if (t < s.until)
		{
			return s.name;
		}
	}

	return steps[N - 1].name;
}

// Frame to show for the weapon in hand, from the timing of the game logic.
std::string hd_weapon_frame(const std::string& prefix, bool& is_hidden)
{
	// when still, now and then the fingers settle on the weapon
	const auto clock = std::fmod(SDL_GetTicks() / 1000.0, 6.4);
	const std::string idle = clock > 5.6 && clock < 6.15 ? "idle2" : "idle";
	const auto t = weapon_time;

	if (mod_weapon == ModWeapon::knife)
	{
		static const HdStep steps[] = {{0.07, "wind"}, {0.13, "slash1"}, {0.19, "slash2"}, {0.28, "slash3"}};
		return t >= 0.0 && t < 0.28 ? std::string{hd_pick(steps, t)} : idle;
	}

	if (mod_weapon == ModWeapon::crossbow)
	{
		if (t < 0.0)
		{
			return idle;
		}

		if (t < 0.08)
		{
			return "fire1";
		}

		if (t < crossbow_fired_time || crossbow_bolts <= 0)
		{
			return "fire2";
		}

		static const HdStep steps[] = {{0.08, "rl_half"}, {0.24, "rl_pull1"}, {0.46, "rl_pull2"}, {0.68, "rl_bolt1"}, {0.88, "rl_bolt2"}, {1.0, "rl_back"}};
		return hd_pick(steps, (t - crossbow_fired_time) / (crossbow_reload_time - crossbow_fired_time));
	}

	if (mod_weapon == ModWeapon::grenade)
	{
		if (t < 0.0)
		{
			is_hidden = grenades <= 0;
			return idle;
		}

		static const HdStep steps[] = {{0.11, "pin1"}, {0.24, "pin2"}, {grenade_release_time, "throw1"}, {grenade_release_time + 0.10, "throw2"},
			{grenade_release_time + 0.24, "throw3"}};
		is_hidden = t > grenade_release_time + 0.24;
		return hd_pick(steps, t);
	}

	if (mod_weapon == ModWeapon::shotgun)
	{
		if (t >= 0.0)
		{
			static const HdStep steps[] = {{0.07, "fire1"}, {0.17, "fire2"}, {0.30, "idle"}, {0.38, "pump1"}, {0.52, "pump2"}, {0.61, "pump1"}, {9.0, "idle"}};
			return hd_pick(steps, t * shotgun_speed);
		}

		if (weapon_reloading() && reload_kind == ak_shells)
		{
			if (reload_t < 0.12)
			{
				return "rl_half";
			}

			const auto per_shell = ammo_defs[ak_shells].reload;
			const auto local = std::fmod(std::max(0.0, reload_t - 0.25), per_shell) / per_shell;
			static const HdStep steps[] = {{0.35, "rl_shell1"}, {0.65, "rl_shell2"}, {1.0, "rl_shell3"}};
			return hd_pick(steps, local);
		}

		return idle;
	}

	if (weapon_reloading() && reload_kind >= 0 && reload_kind == current_ammo_kind())
	{
		static const HdStep steps[] = {{0.06, "rl_half"}, {0.14, "rl_tilt"}, {0.21, "rl_out1"}, {0.30, "rl_out2"}, {0.44, "rl_empty"},
			{0.56, "rl_in1"}, {0.70, "rl_in2"}, {0.80, "rl_in3"}, {0.90, "rl_rack"}, {0.95, "rl_half"}, {1.0, "rl_back"}};
		const std::string name = hd_pick(steps, reload_t / ammo_defs[reload_kind].reload);
		const auto has_slide = reload_kind == ak_sfp || reload_kind == ak_rifle;
		return name == "rl_rack" && !has_slide ? "rl_in3" : name;
	}

	if (mod_weapon == ModWeapon::rotary)
	{
		// three barrel positions (60 degrees in all): in sequence they seem to spin
		const auto k = static_cast<int>(rotary_phase * 3.0) % 3;
		const char turn = static_cast<char>('a' + k);

		if (t >= 0.0 && t < 0.03)
		{
			return std::string{"fire_"} + turn;
		}

		return rotary_spin > 0.02 ? std::string{"spin_"} + turn : idle;
	}

	if (mod_weapon == ModWeapon::railgun)
	{
		if (t >= 0.0)
		{
			static const HdStep steps[] = {{0.05, "charge"}, {0.10, "idle"}, {0.30, "charge"}, {0.40, "fire1"}, {0.56, "fire2"}, {0.72, "fire3"}, {9.0, "idle"}};
			return hd_pick(steps, t * rail_speed);
		}

		return idle;
	}

	if (gamestate.weapon == wp_autocharge && pistol_reload_t >= 0.0)
	{
		static const HdStep steps[] = {{0.10, "rl_half"}, {0.20, "rl_tilt"}, {0.28, "rl_out1"}, {0.38, "rl_out2"}, {0.52, "rl_empty"},
			{0.66, "rl_in1"}, {0.80, "rl_in2"}, {0.96, "rl_in3"}, {1.14, "rl_rack"}, {1.28, "rl_half"}, {9.0, "rl_back"}};
		return hd_pick(steps, pistol_reload_t);
	}

	const auto f = static_cast<int>(gamestate.weaponframe);
	return f == 1 ? "fire1" : (f == 2 ? "fire2" : (f == 3 ? "fire3" : idle));
}

// Muzzle flash: the flame is behind the weapon drawing (that is, in front of the barrel), the glow above
void draw_muzzle_flash(std::vector<HdQuad>& out, float x0, float y0, float w, float h, float scale, bool is_glow)
{
	struct Muzzle { const char* weapon; float x, y, radius; const char* kind; };

	// muzzle as a fraction of the drawing, radius in 1080p pixels
	static const Muzzle muzzles[] = {
		{"pistol", 0.41F, 0.035F, 120.0F, "hot"},
		{"sfp", 0.475F, 0.02F, 300.0F, "hot"},
		{"rifle", 0.55F, 0.03F, 235.0F, "hot"},
		{"ion", 0.515F, 0.05F, 225.0F, "ion"},
		{"pdu", 0.43F, 0.10F, 330.0F, "plasma"},
		{"shotgun", 0.555F, 0.05F, 350.0F, "hot"},
		{"rail", 0.48F, 0.09F, 320.0F, "ion"},
		{"rotary", 0.345F, 0.03F, 270.0F, "hot"},
	};

	const auto age = SDL_GetTicks() - muzzle_flash_at;

	if (!muzzle_flash_on || (age > muzzle_flash_ms && muzzle_flash_shown))
	{
		muzzle_flash_on = false;
		return;
	}

	const auto weapon = hd_gun_frame.substr(0, hd_gun_frame.find('/'));

	for (const auto& m : muzzles)
	{
		if (weapon != m.weapon)
		{
			continue;
		}

		const auto k = std::min(1.0F, static_cast<float>(age) / static_cast<float>(muzzle_flash_ms));
		const auto r = m.radius * scale * (is_glow ? 0.42F : 0.92F + (0.16F * k));
		const auto cx = x0 + (w * m.x);
		const auto cy = y0 + (h * m.y);
		const auto alpha = static_cast<std::uint8_t>((is_glow ? 120.0F : 255.0F) * (1.0F - (0.45F * k)));
		const auto name = std::string{"flash_"} + m.kind + std::to_string(muzzle_flash_shape);
		auto q = HdQuad{hd_tex(name.c_str()), 0, 0, 0, 0, 0.0F, 0.0F, 1.0F, 1.0F, 255, 255, 255, alpha};
		q.has_corners = true;

		for (auto i = 0; i < 4; ++i)
		{
			const auto a = muzzle_flash_turn + (1.5707963 * i) + 0.7853982;
			q.cx[i] = cx + (static_cast<float>(std::cos(a)) * r * 1.4142F);
			q.cy[i] = cy + (static_cast<float>(std::sin(a)) * r * 1.4142F);
		}

		out.push_back(q);

		if (is_glow)
		{
			muzzle_flash_shown = true;
		}
	}
}

HdMessage hd_message;
std::string hd_last_raw_message;
int hd_level_seen = -1;
double hd_level_shown_at = -100.0;

} // namespace

void on_player_shot_hit(double x, double y)
{
	// shortens the last player tracer to the target hit
	for (auto it = tracers.rbegin(); it != tracers.rend(); ++it)
	{
		if (!it->is_enemy)
		{
			const auto d = std::hypot(x - it->sx, y - it->sy);

			if (d < it->dist)
			{
				const auto k = d / std::max(0.001, it->dist);
				it->ex = it->sx + (it->ex - it->sx) * k;
				it->ey = it->sy + (it->ey - it->sy) * k;
				it->dist = d;
			}

			break;
		}
	}
}

bool stealth_guard(objtype* ob)
{
	if (!stealth_enabled() || ob == nullptr)
	{
		return false;
	}

	switch (ob->obclass)
	{
		case rentacopobj:
		case proguardobj:
		case swatobj:
			return true;
		default:
			return false;
	}
}

bool stealth_update(objtype* ob)
{
	if (player == nullptr)
	{
		return false;
	}

	auto& s = suspicion[ob];
	const auto now = stealth_clock;
	const auto dt = std::min(0.25, std::max(0.0, tics / 70.0));
	auto dist = 0.0;
	const auto sees = stealth_sees(ob, dist);
	auto gain = 0.0;

	if (sees)
	{
		if (dist < 1.6)
		{
			gain = 10.0; // too close: sees you at once
		}
		else
		{
			const auto motion = thrustspeed >= RUNSPEED ? 1.8 : (thrustspeed > 0.0 ? 1.0 : 0.55);
			const auto guard_k = ob->obclass == swatobj ? 1.4 : (ob->obclass == proguardobj ? 1.2 : 1.0);
			const auto dark_k = player_hidden_in_dark() ? 0.45 : 1.0;
			gain = 3.2 / std::max(1.0, dist) * motion * guard_k * dark_k;
		}
	}
	else
	{
		// footsteps: running is heard from further away, walking only from very close
		const auto d = std::hypot(player->x - ob->x, player->y - ob->y);

		if (thrustspeed >= RUNSPEED && d < 4.5 && CheckLine(ob, player))
		{
			gain = 0.9;
		}
		else if (thrustspeed > 0.0 && d < 1.8)
		{
			gain = 0.45;
		}
	}

	if (gain > 0.0)
	{
		s.value += gain * dt;
	}
	else
	{
		s.value = std::max(0.0, s.value - (s.has_target ? 0.05 : 0.12) * dt);
	}

	if (sees && s.value >= 0.3)
	{
		if (!s.has_target)
		{
			play_named("en_mutter_1", 0.5F); // "huh? who goes there?"
		}

		s.has_target = true;
		s.target_tx = player->tilex;
		s.target_ty = player->tiley;
	}

	// bodies on the ground in the field of view
	if (!s.corpse_alarm)
	{
		static const double dir_x[] = {1, 0.7071, 0, -0.7071, -1, -0.7071, 0, 0.7071};
		static const double dir_y[] = {0, -0.7071, -1, -0.7071, 0, 0.7071, 1, 0.7071};

		for (auto& corpse : corpses)
		{
			if (corpse.found)
			{
				continue;
			}

			const auto cx = corpse.x - ob->x;
			const auto cy = corpse.y - ob->y;
			const auto cd = std::hypot(cx, cy);

			if (cd > 9.0 || cd < 0.2)
			{
				continue;
			}

			if (ob->dir >= 0 && ob->dir < 8 && (cx * dir_x[ob->dir] + cy * dir_y[ob->dir]) / cd < 0.5)
			{
				continue;
			}

			if (trace_distance(ob->x, ob->y, cx / cd, cy / cd, cd) < cd - 0.35)
			{
				continue;
			}

			corpse.found = true;
			s.corpse_alarm = true;
			s.has_target = true;
			s.target_tx = static_cast<int>(corpse.x);
			s.target_ty = static_cast<int>(corpse.y);
			s.value = std::max(s.value, 0.85);
			play_named("en_radio_1", 0.6F); // "found a body" by radio
			break;
		}
	}

	s.updated_at = now;
	s.sees = sees;

	if (SDL_getenv("BSTONE_MOD_STEALTH_LOG") != nullptr)
	{
		static double last_log = 0.0;

		if (now - last_log > 0.5 && dist < 12.0)
		{
			last_log = now;
			log_line("stealth: dir=" + std::to_string(static_cast<int>(ob->dir)) + " dist=" + std::to_string(dist) +
				" sees=" + std::to_string(sees) + " sight=" + std::to_string(CheckSight(ob, player)) + " val=" + std::to_string(s.value) +
				" dt=" + std::to_string(dt));
		}
	}

	if (s.value >= 1.0)
	{
		s.value = 0.0;
		stealth_alert_until = now + 6.0;
		++floor_report.spotted;

		if (s.has_saved_dir)
		{
			// resumes the chase with a direction consistent with its tile
			ob->dir = static_cast<dirtype>(s.saved_dir);
			s.has_saved_dir = false;
		}

		return true;
	}

	return false;
}

int stealth_behavior_impl(objtype* ob, int& tx, int& ty, bool is_standing);

int stealth_behavior(objtype* ob, int& tx, int& ty, bool is_standing)
{
	const auto mode = stealth_behavior_impl(ob, tx, ty, is_standing);

	if (SDL_getenv("BSTONE_MOD_STEALTH_LOG") != nullptr)
	{
		static std::unordered_map<const objtype*, int> last_mode;
		auto& lm = last_mode[ob];

		if (lm != mode)
		{
			lm = mode;
			log_line("stealth mode " + std::to_string(mode) + " guard@" + std::to_string(ob->tilex) + "," + std::to_string(ob->tiley) +
				" target " + std::to_string(tx) + "," + std::to_string(ty));
		}
	}

	return mode;
}

int stealth_behavior_impl(objtype* ob, int& tx, int& ty, bool is_standing)
{
	if (player == nullptr)
	{
		return 0;
	}

	auto& s = suspicion[ob];
	const auto now = stealth_clock;

	auto face = [&](double px, double py) {
		const auto a = std::atan2(-(py - ob->y), px - ob->x);
		auto i = static_cast<int>(std::lround(a / (3.14159265358979 / 4.0)));
		i = ((i % 8) + 8) % 8;
		ob->dir = static_cast<dirtype>(i);
	};

	auto remember_origin = [&]() {
		if (!s.has_origin)
		{
			s.has_origin = true;
			s.origin_tx = ob->tilex;
			s.origin_ty = ob->tiley;
			s.origin_dir = ob->dir;
		}
	};

	auto restore_dir = [&]() {
		if (s.has_saved_dir)
		{
			ob->dir = static_cast<dirtype>(s.saved_dir);
			s.has_saved_dir = false;
		}
	};

	// 1. it is watching you: stops and turns towards you
	if (s.sees && s.value >= 0.3)
	{
		remember_origin();

		if (!s.has_saved_dir && !is_standing)
		{
			s.has_saved_dir = true;
			s.saved_dir = ob->dir;
		}

		face(player->x, player->y);
		return 1;
	}

	// 2. it lost sight of you (or saw a body): goes to check
	if (s.has_target && (s.value >= 0.12 || s.corpse_alarm))
	{
		remember_origin();

		if (is_standing)
		{
			face(s.target_tx + 0.5, s.target_ty + 0.5);
			return 1;
		}

		restore_dir();
		tx = s.target_tx;
		ty = s.target_ty;
		return 2;
	}

	// 3. arrived: looks around
	if (now < s.search_until)
	{
		const auto step = static_cast<int>((s.search_until - now) / 0.7);
		ob->dir = static_cast<dirtype>((s.origin_dir + step * 2) % 8);
		return is_standing ? 0 : 1;
	}

	s.has_target = false;

	// 4. calm: returns to its post and resumes the patrol
	if (s.has_origin)
	{
		restore_dir();

		if (!is_standing && (ob->tilex != s.origin_tx || ob->tiley != s.origin_ty))
		{
			tx = s.origin_tx;
			ty = s.origin_ty;
			return 2;
		}

		ob->dir = static_cast<dirtype>(s.origin_dir);
		s.has_origin = false;
	}

	restore_dir();
	return 0;
}

int scientist_behavior(objtype* ob, int& tx, int& ty, bool is_standing)
{
	return scientist_behavior_impl(ob, tx, ty, is_standing);
}

void scientist_arrived(objtype* ob)
{
	auto& info = scientist_info(ob);

	if (info.fleeing)
	{
		// reached the guards: a moment later, the alarm
		info.alarm_at = std::min(info.alarm_at, stealth_clock + 1.0);
	}
}

void stealth_arrived(objtype* ob)
{
	auto& s = suspicion[ob];

	if (s.has_target)
	{
		s.has_target = false;

		if (s.corpse_alarm)
		{
			// at the body: real alarm, they search for you
			++floor_report.alarms;
			s.value = 1.5;
			s.corpse_alarm = false;
			return;
		}

		s.search_until = stealth_clock + 2.8;
	}
	else if (s.has_origin)
	{
		// back at its post
		ob->dir = static_cast<dirtype>(s.origin_dir);
		s.has_origin = false;
	}
}

void on_actor_killed(objtype* ob)
{
	if (ob == nullptr)
	{
		return;
	}

	if (ob->obclass == gen_scientistobj)
	{
		++floor_report.scientists_killed;

		if (scientists.count(ob) != 0 && scientists[ob].is_traitor && scientists[ob].talked && !scientists[ob].alarmed)
		{
			++floor_report.traitors_stopped;
		}
	}
	else if ((ob->flags & FL_FRIENDLY) == 0)
	{
		++floor_report.kills;

		if ((ob->flags & FL_ATTACKMODE) == 0)
		{
			++floor_report.silent_kills;
		}
	}

	if (!stealth_enabled())
	{
		return;
	}

	switch (ob->obclass)
	{
		case rentacopobj:
		case proguardobj:
		case swatobj:
		case gen_scientistobj:
			corpses.push_back(Corpse{ob->x, ob->y, false});
			++stat_scientists_killed;

			if (scientists.count(ob) != 0 && scientists[ob].is_traitor && scientists[ob].talked && !scientists[ob].alarmed)
			{
				++stat_traitors_stopped;
				scientists[ob].fleeing = false;
			}
			break;
		default:
			break;
	}

	suspicion.erase(ob);
}

void enemy_hitscan(objtype* attacker, int damage, bool is_hit)
{
	enemy_hitscan_impl(attacker, damage, is_hit);
}

const FloorReport& get_floor_report()
{
	return floor_report;
}

const std::vector<FloorDecal>& floor_decals()
{
	return level_decals;
}

int hd_texture_id(const char* name)
{
	return hd_tex(name);
}

int hd_texture_count()
{
	return static_cast<int>(hd_names.size());
}

std::string hd_texture_path(int id)
{
	ensure_mod_dir();

	if (id < 0 || id >= static_cast<int>(hd_names.size()))
	{
		return {};
	}

	return mod_dir + "hd/" + hd_names[static_cast<std::size_t>(id)] + ".png";
}

FlightHands& flight_hands()
{
	static auto hands = FlightHands{};
	return hands;
}

bool flight_hands_ready()
{
	return fullview_active() && hd_weapon_ready("yoke");
}

namespace {

// Yoke with Blake's hands in flight: follows the sight and tilts with the turn.
void draw_flight_hands(int screen_w, int screen_h, std::vector<HdQuad>& out)
{
	const auto& fh = flight_hands();
	const auto W = static_cast<float>(screen_w);
	const auto H = static_cast<float>(screen_h);
	const auto S = H / 1080.0F;
	const auto it = hd_gun_frames.find(fh.firing && hd_gun_frames.count("yoke/fire") != 0 ? "yoke/fire" : "yoke/idle");

	if (it == hd_gun_frames.end())
	{
		return;
	}

	const auto& f = it->second;
	const auto breath = std::sin(SDL_GetTicks() / 1000.0 * 1.6) * 2.5;
	// pivot at the bottom centre: the yoke turns around its column
	const auto px = W / 2.0F + fh.x * S;
	// reduced and slightly sunk below the edge: does not cover the instruments and never shows its cut bottom
	const auto k = 0.68F * S;
	const auto sink = 66.0F;
	const auto py = H + (120.0F + sink + fh.y + static_cast<float>(breath)) * S;
	const auto c = std::cos(fh.tilt);
	const auto s = std::sin(fh.tilt);
	const auto x0 = (f.x - 960.0F) * k;
	const auto y0 = (f.y - 1080.0F) * k - 120.0F * S;
	const float xs[4] = {x0, x0 + f.w * k, x0 + f.w * k, x0};
	const float ys[4] = {y0 + f.h * k, y0 + f.h * k, y0, y0};
	auto q = bstone_mod::HdQuad{f.tex, 0, 0, 0, 0, 0.0F, 0.0F, 1.0F, 1.0F, 255, 255, 255, 255};
	q.has_corners = true;

	for (auto i = 0; i < 4; ++i)
	{
		q.cx[i] = px + xs[i] * c - ys[i] * s;
		q.cy[i] = py + xs[i] * s + ys[i] * c;
	}

	out.push_back(q);
}

} // namespace

namespace {

// Weapon strip: appears when switching, with the held weapon in the centre and its neighbours at the sides.
void draw_weapon_strip(std::vector<HdQuad>& out, float W, float H, float S, double now, const HdFont& font_mid, const HdFont& font_small, int t_white, int t_shade)
{
	const auto age = now - weapon_strip_at;

	if (age > 2.0 || age < 0.0)
	{
		return;
	}

	struct Info { int id; const char* key; const char* icon; const char* name; };

	static const Info infos[] = {
		{wp_autocharge, "1", "icon_pistol", "SILENCED PISTOL"}, {wp_pistol, "2", "icon_sfp", "SLOW FIRE PROTECTOR"}, {wp_burst_rifle, "3", "icon_rifle", "ASSAULT RIFLE"},
		{wp_ion_cannon, "4", "icon_ion", "NEUTRON DISRUPTOR"}, {wp_grenade, "5", "icon_pdu", "PLASMA UNIT"}, {100, "6", "icon_knife", "COMBAT KNIFE"},
		{101, "7", "icon_crossbow", "CROSSBOW"}, {102, "8", "icon_grenade", "GRENADES"}, {103, "9", "icon_shotgun", "SHOTGUN"}, {104, "0", "icon_rail", "RAIL GUN"}, {105, "V", "icon_rotary", "ROTARY CANNON"}};

	auto owned = std::vector<Info>{};
	auto at = 0;
	const auto current = grenade_return_id >= 0 ? grenade_return_id : current_weapon_id();

	for (const auto& i : infos)
	{
		const auto has = i.id >= 100 ? weapon_slot_available(i.id - 100) : (gamestate.weapons & (1 << i.id)) != 0;

		if (has)
		{
			if (i.id == current)
			{
				at = static_cast<int>(owned.size());
			}

			owned.push_back(i);
		}
	}

	const auto count = static_cast<int>(owned.size());

	if (count == 0)
	{
		return;
	}

	// position sliding towards the chosen weapon, along the shorter way round
	static auto shown = 0.0;
	static auto last = 0.0;
	const auto dt = std::max(0.0, std::min(0.1, now - last));
	auto delta = std::fmod(at - shown, static_cast<double>(count));
	delta = delta > count / 2.0 ? delta - count : (delta < -count / 2.0 ? delta + count : delta);
	shown = now - last > 0.5 ? at : shown + (delta * (1.0 - std::exp(-dt * 20.0)));
	shown = std::fmod(shown + count, static_cast<double>(count));
	last = now;

	const auto k = std::min(1.0, age / 0.08) * (1.0 - std::max(0.0, (age - 1.5) / 0.5));
	const auto cy = 236.0F * S;                    // at the top, below the eye: the weapon in hand does not cover it
	static_cast<void>(H);
	const auto step = 270.0F * S;
	const auto side = std::min(2, (count - 1) / 2);
	const auto two = count == 2;
	static_cast<void>(t_shade);

	// dark band fading at the sides
	for (auto i = 0; i < 40; ++i)
	{
		const auto u = (i + 0.5) / 40.0;
		const auto f = std::min(1.0, std::min(u, 1.0 - u) / 0.22);
		const auto bx = (W / 2.0F) + (static_cast<float>(i - 20) * 39.0F * S);
		hd_rect(out, t_white, bx, cy - (92.0F * S), bx + (39.0F * S), cy + (146.0F * S), HdColor{6, 10, 18, static_cast<std::uint8_t>(205 * k * f * f)});
	}


	for (auto i = 0; i < count; ++i)
	{
		auto d = std::fmod(i - shown, static_cast<double>(count));
		d = d > count / 2.0 ? d - count : (d < -count / 2.0 ? d + count : d);

		if (std::abs(d) > (two ? 1.2 : side + 0.6))
		{
			continue;
		}

		const auto near_k = std::max(0.0, 1.0 - std::abs(d));                       // 1 = in hand
		const auto edge = std::max(0.0, 1.0 - (std::max(0.0, std::abs(d) - side + (two ? -1.0 : 0.0)) / 0.6));
		const auto a = k * (0.55 + (0.45 * near_k)) * edge;
		const auto w = static_cast<float>(190.0 + (100.0 * near_k)) * S;
		const auto cx = (W / 2.0F) + (static_cast<float>(d) * step);
		const auto& q = owned[static_cast<std::size_t>(i)];
		const auto usable = weapon_id_usable(q.id) && !(q.id == 101 && crossbow_bolts == 0);
		const auto tint = usable ? HdColor{255, 255, 255, 255} : HdColor{255, 110, 90, 255};
		hd_rect(out, hd_tex(q.icon), cx - (w / 2.0F), cy - (w / 4.0F), cx + (w / 2.0F), cy + (w / 4.0F), hd_alpha(tint, a));

		if (near_k > 0.5)
		{
			hd_rect(out, t_white, cx - (110.0F * S), cy + (80.0F * S), cx + (110.0F * S), cy + (83.0F * S), hd_alpha(hd_gold, k * near_k));
			hd_text(out, font_mid, q.name, cx, cy + (84.0F * S), 30.0F * S, hd_alpha(hd_gold, k * near_k), 1);
		}
		else
		{
			hd_text(out, font_small, q.key, cx, cy + (62.0F * S), 26.0F * S, hd_alpha(hd_white, a * 1.5), 1);
		}

		// ammo: red when empty
		auto ammo = std::string{};

		if (q.id == 101) { ammo = std::to_string(crossbow_bolts); }
		else if (q.id == 102) { ammo = std::to_string(grenades); }
		else if (q.id != 100 && q.id != wp_autocharge)
		{
			const auto kind = q.id == 103 ? static_cast<int>(ak_shells) : (q.id == 104 ? static_cast<int>(ak_rail) : (q.id == 105 ? static_cast<int>(ak_rotary) : engine_weapon_kind(q.id)));
			ammo = kind >= 0 ? std::to_string(ammo_mag[kind]) + " / " + std::to_string(ammo_reserve[kind]) : std::string{};
		}

		if (!ammo.empty())
		{
			hd_text(out, font_small, ammo, cx, cy + ((near_k > 0.5 ? 118.0F : 92.0F) * S), 24.0F * S, hd_alpha(usable ? hd_dim : hd_red, near_k > 0.5 ? k : a * 1.5), 1);
		}
	}
}

} // namespace

void build_hd_overlay(int screen_w, int screen_h, std::vector<HdQuad>& out)
{
	if (story_active())
	{
		build_story_overlay(screen_w, screen_h, out);
		return;
	}

	if (menu_view().active)
	{
		build_menu_overlay(screen_w, screen_h, out);
		return;
	}

	// level pictures without weapons and text (menu images)
	if (SDL_getenv("BSTONE_MOD_PHOTO") != nullptr)
	{
		return;
	}

	if (flight_hands().active)
	{
		draw_flight_hands(screen_w, screen_h, out);
		return;
	}

	if (!fullview_active() || playstate != ex_stillplaying || player == nullptr || gamestate.weapon == -1)
	{
		return;
	}

	static const auto font_big = load_hd_font("font_big");
	static const auto font_mid = load_hd_font("font_mid");
	static const auto font_small = load_hd_font("font_small");
	static const auto t_white = hd_tex("white");
	static const auto t_beat = hd_tex("heartbeat");
	static const auto t_cross = hd_tex("cross");
	static const auto t_card = hd_tex("card");
	static const auto t_dot = hd_tex("dot");
	static const auto t_shade = hd_tex("shade");

	const auto now = SDL_GetTicks() / 1000.0;
	const auto W = static_cast<float>(screen_w);
	const auto H = static_cast<float>(screen_h);
	const auto S = H / 1080.0F;
	const auto M = 56.0F * S; // margin

	// --- bullets (below the weapon)
	{
		static const auto t_tracer = hd_tex("tracer");
		const auto f = (H / 2.0F) / static_cast<float>(hd_tan_half_vfov());
		const auto th = bstone::math::deg_to_rad(player->angle);
		const auto cs = std::cos(th);
		const auto sn = std::sin(th);

		// world -> screen; false if behind the camera
		auto project = [&](double x, double y, double z, float& sx, float& sy, double& depth) {
			const auto dx = x - player->x;
			const auto dy = y - player->y;
			depth = dx * cs - dy * sn;
			const auto lat = dx * sn + dy * cs;

			if (depth < 0.05)
			{
				return false;
			}

			sx = W / 2.0F + static_cast<float>(lat / depth) * f;
			sy = (H / 2.0F) + (H * static_cast<float>(bstone_mod::view_kick())) - static_cast<float>((z - 0.5) / depth) * f;
			return true;
		};

		for (const auto& tr : tracers)
		{
			if (tr.dist <= 0.0)
			{
				continue;
			}

			const auto head_d = std::min(tr.head, tr.dist);
			const auto tail_d = std::max(0.0, tr.head - tr.length);

			if (tail_d >= head_d)
			{
				continue;
			}

			auto point = [&](double d, double& x, double& y, double& z) {
				const auto k = d / tr.dist;
				x = tr.sx + (tr.ex - tr.sx) * k;
				y = tr.sy + (tr.ey - tr.sy) * k;
				z = tr.sz + (tr.ez - tr.sz) * k;
			};

			double hx, hy, hz, tx, ty, tz;
			point(head_d, hx, hy, hz);
			point(tail_d, tx, ty, tz);

			// tail behind the camera: shortened to just in front
			for (auto i = 0; i < 12; ++i)
			{
				const auto dxt = tx - player->x;
				const auto dyt = ty - player->y;

				if (dxt * cs - dyt * sn >= 0.08)
				{
					break;
				}

				tx = (tx + hx) / 2.0;
				ty = (ty + hy) / 2.0;
				tz = (tz + hz) / 2.0;
			}

			float hsx, hsy, tsx, tsy;
			double hdep, tdep;

			if (!project(hx, hy, hz, hsx, hsy, hdep) || !project(tx, ty, tz, tsx, tsy, tdep))
			{
				continue;
			}

			const auto ddx = hsx - tsx;
			const auto ddy = hsy - tsy;
			const auto len = std::sqrt(ddx * ddx + ddy * ddy);

			if (len < 1.0F)
			{
				continue;
			}

			const auto nx = -ddy / len;
			const auto ny = ddx / len;
			const auto hw = std::max(1.2F, static_cast<float>(tr.width / hdep) * f);
			const auto tw = std::max(0.8F, static_cast<float>(tr.width / tdep) * f);
			auto q = bstone_mod::HdQuad{t_tracer, 0, 0, 0, 0, 0.0F, 0.0F, 1.0F, 1.0F, tr.r, tr.g, tr.b, tr.a};
			q.has_corners = true;
			q.cx[0] = tsx + nx * tw; q.cy[0] = tsy + ny * tw;
			q.cx[1] = hsx + nx * hw; q.cy[1] = hsy + ny * hw;
			q.cx[2] = hsx - nx * hw; q.cy[2] = hsy - ny * hw;
			q.cx[3] = tsx - nx * tw; q.cy[3] = tsy - ny * tw;
			out.push_back(q);
		}
	}

	// --- high definition weapon (below the interface)
	if (hd_gun_active)
	{
		const auto it = hd_gun_frames.find(hd_gun_frame);

		if (it != hd_gun_frames.end())
		{
			const auto& f = it->second;
			// the heavy pistol rears up: the drawing stretches upwards, the bottom stays off screen
			const auto kick = static_cast<float>(bstone_mod::view_kick() / 0.038);
			const auto gun_w = f.w * S * (1.0F + (0.10F * kick));
			const auto gun_h = f.h * S * (1.0F + (0.24F * kick));
			const auto x0 = W / 2.0F + (f.x - 960.0F + static_cast<float>(hd_gun_dx)) * S - (gun_w - (f.w * S)) * 0.45F;
			const auto y0 = H + (f.y - 1080.0F + static_cast<float>(hd_gun_dy)) * S - (gun_h - (f.h * S));
			draw_muzzle_flash(out, x0, y0, gun_w, gun_h, S, false);
			hd_rect(out, f.tex, x0, y0, x0 + gun_w, y0 + gun_h, HdColor{255, 255, 255, 255});
			draw_muzzle_flash(out, x0, y0, gun_w, gun_h, S, true);
		}
	}

	// --- game messages (pickups, events): fading notice on the left
	if (gamestate.msg != hd_last_raw_message)
	{
		hd_last_raw_message = gamestate.msg;
		const auto clean = hd_clean_message(gamestate.msg);

		if (!clean.empty() && clean.find("NO MESSAGES") == std::string::npos && clean.find("ATTACKING") == std::string::npos)
		{
			hd_message.text = clean;
			hd_message.shown_at = now;
		}
	}

	// --- top left: floor and place, at the start of the level
	if (gamestate.mapon != hd_level_seen)
	{
		hd_level_seen = gamestate.mapon;
		hd_level_shown_at = now;
	}

	{
		const auto age = now - hd_level_shown_at;
		const auto k = age < 7.0 ? 1.0 : std::max(0.0, 1.0 - (age - 7.0) / 1.5);

		if (k > 0.0)
		{
			const auto title = "FLOOR " + std::to_string(gamestate.mapon) + "  \xb7  ";
			auto place = hd_clean_message(LocationText);
			auto line = floor_display_name();
			hd_text(out, font_mid, line, M, M - 6.0F * S, 34.0F * S, hd_alpha(hd_white, k));
			hd_rect(out, t_white, M, M + 36.0F * S, M + 320.0F * S, M + 38.0F * S, hd_alpha(hd_gold, k));

			if (!place.empty())
			{
				hd_text(out, font_small, place, M, M + 46.0F * S, 28.0F * S, hd_alpha(hd_dim, k * 1.6));
			}

			static_cast<void>(title);
		}
	}

	// --- current objective, in mod levels: always visible under the floor name
	{
		const auto goal = world_objective();

		if (!goal.empty())
		{
			hd_text(out, font_small, "OBJECTIVE", M, M + 84.0F * S, 20.0F * S, hd_alpha(hd_gold, 0.9));
			hd_text(out, font_small, goal, M, M + 108.0F * S, 26.0F * S, hd_alpha(hd_white, 0.85));
		}
	}

	// --- top centre: stealth state (eye + suspicion bar)
	if (stealth_enabled())
	{
		static const auto t_eye = hd_tex("eye");
		auto level = 0.0;

		for (const auto& item : suspicion)
		{
			if (stealth_clock - item.second.updated_at < 0.4)
			{
				level = std::max(level, item.second.value);
			}
		}

		// security cameras fill the bar too
		level = std::max(level, camera_meter);

		// alerted guards who see you or search for you
		auto alert = stealth_clock < stealth_alert_until || alarm_flash > 0.0;

		for (auto* ob = player->next; ob != nullptr && !alert; ob = ob->next)
		{
			if ((ob->flags & FL_ATTACKMODE) != 0 && (ob->flags & FL_SHOOTABLE) != 0 && (stealth_guard(ob) || mod_actor_kind(ob) != 0) &&
				std::hypot(ob->x - player->x, ob->y - player->y) < 16.0 && CheckLine(ob, player))
			{
				alert = true;
			}
		}

		const auto cx = W / 2.0F;
		const auto top = M - 12.0F * S;
		const auto eye_c = alert ? hd_red : (level > 0.02 ? hd_gold : HdColor{236, 239, 243, 120});
		hd_rect(out, t_eye, cx - 30.0F * S, top, cx + 30.0F * S, top + 30.0F * S, eye_c);
		const auto segments = 10;
		const auto filled = alert ? segments : static_cast<int>(std::ceil(level * segments - 0.001));

		for (auto i = 0; i < segments; ++i)
		{
			const auto x0 = cx - 150.0F * S + i * 30.0F * S;
			const auto c = i < filled ? (alert ? hd_red : hd_gold) : HdColor{255, 255, 255, 45};
			hd_rect(out, t_white, x0, top + 40.0F * S, x0 + 24.0F * S, top + 46.0F * S, c);
		}

		if (alert)
		{
			hd_text(out, font_mid, "ALERT", cx, top + 52.0F * S, 22.0F * S, hd_red, 1);
		}
		else if (level > 0.02)
		{
			hd_text(out, font_mid, "SUSPICIOUS", cx, top + 52.0F * S, 22.0F * S, hd_gold, 1);
		}
		else
		{
			hd_text(out, font_mid, "HIDDEN", cx, top + 52.0F * S, 22.0F * S, hd_dim, 1);
		}
	}

	// --- top right: credits, tokens and cards
	{
		hd_text(out, font_mid, std::to_string(credits) + " CR", W - M, M - 6.0F * S, 34.0F * S, hd_white, 2);
		hd_text(out, font_small, std::to_string(gamestate.tokens) + " FOOD TOKENS   DOSSIER " + std::to_string(dossier_count()) + "/6",
			W - M, M + 34.0F * S, 24.0F * S, hd_dim, 2);
		static const HdColor key_colors[NUMKEYS] = {
			{210, 60, 50, 255}, {225, 200, 60, 255}, {70, 120, 230, 255}, {70, 180, 90, 255}, {225, 170, 60, 255}};
		auto kx = W - M - NUMKEYS * 40.0F * S;

		for (auto k = 0; k < NUMKEYS; ++k)
		{
			const auto owned = gamestate.numkeys[k] > 0;
			auto c = key_colors[k];
			c.a = owned ? 235 : 45;
			hd_rect(out, t_card, kx, M + 70.0F * S, kx + 32.0F * S, M + 92.0F * S, c);
			kx += 40.0F * S;
		}
	}

	// --- bottom left: health
	{
		const auto health = std::max(0, static_cast<int>(gamestate.health));
		const auto low = health <= 30;
		const auto base_y = H - M;
		hd_rect(out, t_shade, M - 60.0F * S, base_y - 190.0F * S, M + 470.0F * S, base_y + 40.0F * S, HdColor{255, 255, 255, 150});
		hd_rect(out, t_cross, M, base_y - 128.0F * S, M + 44.0F * S, base_y - 84.0F * S, hd_red);
		hd_text(out, font_big, std::to_string(health), M + 58.0F * S, base_y - 160.0F * S, 92.0F * S, low ? hd_red : hd_white);
		// heartbeat: faster when health is low
		const auto rate = low ? 3.2 : 1.3;
		const auto pulse = 0.55 + 0.45 * std::pow(0.5 + 0.5 * std::sin(now * rate * 6.283), 6.0);
		hd_rect(out, t_beat, M + 230.0F * S, base_y - 140.0F * S, M + 420.0F * S, base_y - 92.0F * S,
			hd_alpha(low ? hd_red : hd_green, pulse));
		const auto bar_w = 360.0F * S;
		hd_rect(out, t_white, M, base_y - 38.0F * S, M + bar_w, base_y - 30.0F * S, HdColor{255, 255, 255, 45});
		hd_rect(out, t_white, M, base_y - 38.0F * S, M + bar_w * std::min(100, health) / 100.0F, base_y - 30.0F * S,
			low ? hd_red : hd_white);
		hd_text(out, font_small, "LIVES " + std::to_string(gamestate.lives), M, base_y - 20.0F * S, 24.0F * S, hd_dim);
	}

	// --- bottom right: ammo
	{
		const auto base_y = H - M;
		const auto right = W - M;
		auto mag = -1;
		auto capacity = 0;
		auto reserve = std::string{};

		if (mod_weapon == ModWeapon::crossbow)
		{
			mag = crossbow_bolts;
		}
		else if (mod_weapon == ModWeapon::grenade)
		{
			mag = grenades;
		}
		else if (gamestate.weapon == wp_autocharge && mod_weapon == ModWeapon::none)
		{
			mag = pistol_rounds;
			capacity = pistol_mag_capacity();
			reserve = "/ \x7f";
		}
		else
		{
			const auto kind = current_ammo_kind();

			if (kind >= 0)
			{
				mag = ammo_mag[kind];
				capacity = ammo_defs[kind].capacity;
				reserve = "/ " + std::to_string(ammo_reserve[kind]);
			}
		}

		hd_rect(out, t_shade, right - 470.0F * S, base_y - 190.0F * S, right + 60.0F * S, base_y + 40.0F * S, HdColor{255, 255, 255, 150});

		if (mag >= 0)
		{
			const auto empty = mag == 0 && (SDL_GetTicks() / 300) % 2 == 0;
			const auto low = capacity > 0 && mag <= std::max(1, capacity / 4);
			const auto mag_text = std::to_string(mag);
			const auto mag_w = hd_text_width(font_big, mag_text, 92.0F * S);
			hd_text(out, font_big, mag_text, right, base_y - 160.0F * S, 92.0F * S, empty ? hd_red : (low ? hd_gold : hd_white), 2);

			if (!reserve.empty())
			{
				hd_text(out, font_mid, reserve, right - mag_w - 14.0F * S, base_y - 108.0F * S, 34.0F * S, hd_dim, 2);
			}

			if (capacity > 0)
			{
				const auto pip_w = std::min(10.0F * S, 300.0F * S / capacity - 4.0F * S);
				const auto step = pip_w + 4.0F * S;
				auto x = right - capacity * step + 4.0F * S;

				for (auto i = 0; i < capacity; ++i)
				{
					hd_rect(out, t_white, x, base_y - 62.0F * S, x + pip_w, base_y - 40.0F * S, i < mag ? hd_white : HdColor{255, 255, 255, 45});
					x += step;
				}
			}
		}

		hd_text(out, font_mid, hd_weapon_name(), right, base_y - 30.0F * S, 26.0F * S, hd_gold, 2);
	}

	draw_weapon_strip(out, W, H, S, now, font_mid, font_small, t_white, t_shade);

	// --- message notice
	{
		const auto age = now - hd_message.shown_at;

		if (age < 4.5)
		{
			const auto k = age < 3.5 ? 1.0 : 1.0 - (age - 3.5);
			auto y = H * 0.56F;
			auto start = std::size_t{0};

			while (start < hd_message.text.size())
			{
				auto end = hd_message.text.find('\n', start);
				end = end == std::string::npos ? hd_message.text.size() : end;
				const auto line = hd_message.text.substr(start, end - start);

				if (!line.empty())
				{
					hd_text(out, font_mid, line, M, y, 30.0F * S, hd_alpha(start == 0 ? hd_white : hd_gold, k));
					y += 38.0F * S;
				}

				start = end + 1;
			}
		}
	}

	// --- context hint (grates, crates...)
	const auto* prompt = active_level_prompt();

	if (prompt == nullptr)
	{
		prompt = world_prompt();
	}

	if (prompt != nullptr)
	{
		const auto pulse = static_cast<float>(0.75 + 0.25 * std::sin(now * 4.0));
		hd_text(out, font_mid, *prompt, W / 2.0F + 2.0F * S, H * 0.60F + 2.0F * S, 30.0F * S, HdColor{0, 0, 0, 200}, 1);
		hd_text(out, font_mid, *prompt, W / 2.0F, H * 0.60F, 30.0F * S, hd_alpha(hd_gold, pulse), 1);
	}

	// --- mechanics of the mod levels: oxygen, relays, boss
	{
		const auto h = world_hud();

		if (h.oxygen >= 0.0)
		{
			const auto low = h.oxygen < 25.0;
			const auto x0 = M;
			const auto y0 = H - M - 262.0F * S;
			const auto c = low ? hd_alpha(hd_red, 0.65 + 0.35 * std::sin(now * 9.0)) : HdColor{110, 205, 240, 240};
			hd_text(out, font_mid, "O2", x0, y0, 30.0F * S, c);
			hd_rect(out, t_white, x0 + 58.0F * S, y0 + 10.0F * S, x0 + 360.0F * S, y0 + 26.0F * S, HdColor{255, 255, 255, 45});
			hd_rect(out, t_white, x0 + 58.0F * S, y0 + 10.0F * S, x0 + (58.0F + 302.0F * static_cast<float>(h.oxygen / 100.0)) * S, y0 + 26.0F * S, c);
			hd_text(out, font_small, "REPEATERS " + std::to_string(h.repeaters_done) + "/" + std::to_string(h.repeaters_total) +
				(h.sheltered ? "   SHELTERED" : ""), x0, y0 + 36.0F * S, 24.0F * S, h.repeaters_done == h.repeaters_total ? hd_green : hd_dim);

			if (h.meteor > 0)
			{
				const auto k = 0.6 + 0.4 * std::sin(now * 10.0);
				hd_text(out, font_mid, h.sheltered ? "UNDER COVER" : "METEOROID SHOWER - TAKE COVER", W / 2.0F, H * 0.22F, 36.0F * S,
					hd_alpha(h.sheltered ? hd_green : hd_red, k), 1);
			}

			if (h.meteor == 2)
			{
				// bright streaks falling at an angle
				static const auto t_tr = hd_tex("tracer");

				for (auto i = 0; i < 26; ++i)
				{
					const auto seed = i * 127.1;
					const auto speed = 1.6 + std::fmod(seed * 0.37, 1.3);
					const auto p = std::fmod(now * speed + std::fmod(seed * 0.173, 1.0), 1.0);
					const auto sx = static_cast<float>(std::fmod(seed * 0.7131 + std::floor(now * speed) * 0.377, 1.0)) * W * 1.2F;
					const auto cx = sx - static_cast<float>(p) * W * 0.22F;
					const auto cy = static_cast<float>(p) * H * 1.1F - H * 0.05F;
					const auto len = (46.0F + (i % 5) * 16.0F) * S;
					auto q = bstone_mod::HdQuad{t_tr, 0, 0, 0, 0, 0.0F, 0.0F, 1.0F, 1.0F, 255, 214, 150, 190};
					q.has_corners = true;
					const auto w2 = (1.5F + (i % 3)) * S;
					q.cx[0] = cx + len * 0.35F - w2; q.cy[0] = cy - len;
					q.cx[1] = cx - w2; q.cy[1] = cy;
					q.cx[2] = cx + w2; q.cy[2] = cy;
					q.cx[3] = cx + len * 0.35F + w2; q.cy[3] = cy - len;
					out.push_back(q);
				}
			}
		}

		if (h.boss_life >= 0.0)
		{
			const auto bw = 760.0F * S;
			const auto x0 = (W - bw) / 2.0F;
			const auto y0 = M + 96.0F * S;
			hd_text(out, font_mid, h.boss_name, W / 2.0F, y0, 32.0F * S, hd_gold, 1);
			hd_rect(out, t_white, x0 - 3.0F * S, y0 + 41.0F * S, x0 + bw + 3.0F * S, y0 + 61.0F * S, HdColor{0, 0, 0, 150});
			hd_rect(out, t_white, x0, y0 + 44.0F * S, x0 + bw, y0 + 58.0F * S, HdColor{255, 255, 255, 40});
			hd_rect(out, t_white, x0, y0 + 44.0F * S, x0 + bw * static_cast<float>(h.boss_life), y0 + 58.0F * S, hd_red);
		}
	}

	// --- discreet sight
	{
		const auto cx = W / 2.0F;
		const auto cy = H / 2.0F;
		const auto r = 5.0F * S;
		hd_rect(out, t_dot, cx - r, cy - r, cx + r, cy + r, HdColor{255, 255, 255, 170});
	}
}

} // namespace bstone_mod

// ==========================================================================
// [mod] Services for bstone_mod_world.cpp
// ==========================================================================

namespace bstone_mod {

void log_text(const std::string& text)
{
	log_line(text);
}

void add_light(double x, double y, double radius, double intensity, float r, float g, float b, double life)
{
	add_dyn_light(x, y, radius, intensity, r, g, b, life);
}

bool player_hidden()
{
	return player_hidden_in_dark();
}

bool player_is_alarming()
{
	return gun_flash > 0.05 || stealth_clock < stealth_alert_until;
}

void alert_guards(double x, double y, double radius)
{
	alert_around(x, y, radius);
}

// Goldfire's acid globe: slow and wide, dodge it by moving or taking cover.
void spawn_acid(objtype* attacker, double angle_offset, double speed, int damage)
{
	if (player == nullptr || attacker == nullptr)
	{
		return;
	}

	if (!fullview_active())
	{
		if (angle_offset == 0.0)
		{
			TakeDamage(static_cast<std::int16_t>(damage), attacker);
		}

		return;
	}

	const auto a = std::atan2(player->y - attacker->y, player->x - attacker->x) + angle_offset;
	const auto nx = std::cos(a);
	const auto ny = std::sin(a);
	auto tr = Tracer{};
	tr.sx = attacker->x + nx * 0.45;
	tr.sy = attacker->y + ny * 0.45;
	tr.sz = 0.66;
	tr.dist = trace_distance(tr.sx, tr.sy, nx, ny, 40.0);
	tr.ex = tr.sx + nx * tr.dist;
	tr.ey = tr.sy + ny * tr.dist;
	tr.ez = 0.40;
	tr.speed = speed;
	tr.length = 0.55;
	tr.width = 0.075;
	tr.r = 150; tr.g = 255; tr.b = 60; tr.a = 245;
	tr.lr = 0.35F; tr.lg = 1.0F; tr.lb = 0.15F;
	tr.is_enemy = true;
	tr.can_hit = true;
	tr.damage = damage;
	tr.attacker = attacker;
	tracers.push_back(tr);
}

void request_warp(int map)
{
	dev_warp_pending = true;
	dev_warp_episode = gamestate.episode;
	dev_warp_map = map;
	playstate = ex_victorious;
}

std::uint8_t nearest_palette(int r, int g, int b)
{
	return nearest_color(r, g, b);
}

void mark_wall_page(int page)
{
	if (page >= 0 && page < static_cast<int>(dirty_wall_pages.size()))
	{
		dirty_wall_pages[static_cast<std::size_t>(page)] = true;
	}
}

bool play_door_sound(bool is_opening, int tile_x, int tile_y)
{
	const auto* name = level_door_sound(is_opening);

	if (name == nullptr || player == nullptr || !file_exists(get_mod_dir() + "sfx/" + name + ".ogg"))
	{
		return false;
	}

	const auto dx = tile_x + 0.5 - player->x;
	const auto dy = tile_y + 0.5 - player->y;
	const auto k = std::max(0.0, 1.0 - (std::hypot(dx, dy) / 16.0));

	if (k > 0.02)
	{
		play_effect_gain(name, static_cast<float>(0.75 * k), 0.0F);
	}

	return true;
}

int give_rotary(bool is_weapon)
{
	const auto& def = ammo_defs[ak_rotary];

	if (is_weapon && !has_rotary)
	{
		has_rotary = true;
		ammo_mag[ak_rotary] = def.capacity;
		ammo_reserve[ak_rotary] = std::max(ammo_reserve[ak_rotary], 240);
		select_mod_weapon(ModWeapon::rotary);
		return 2;
	}

	if (ammo_reserve[ak_rotary] >= def.reserve_max)
	{
		return 0;
	}

	ammo_reserve[ak_rotary] = std::min(def.reserve_max, ammo_reserve[ak_rotary] + def.capacity);
	weapon_icon_drawn = false;

	if (mod_weapon == ModWeapon::rotary && ammo_mag[ak_rotary] == 0)
	{
		start_reload(ak_rotary);
	}

	return 1;
}

void take_dossier_folder()
{
	take_dossier_folder_impl();
}

bool squad_direction(objtype* ob, int& dir)
{
	return squad_direction_impl(ob, dir);
}

bool uses_magazines()
{
	return bstone_mod_is_aog();
}

// used only by the automatic tests
void bstone_mod_autosave_for_test()
{
	autosave_now();
}

} // namespace bstone_mod

const std::uint8_t* bstone_mod_page(int page)
{
	return globals_page_mgr_get(page);
}
