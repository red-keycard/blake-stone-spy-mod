/*
[mod] From a small 256 colour portrait to a backlit high definition figure.
SPDX-License-Identifier: GPL-2.0-or-later

1. xBRZ x6 removes the pixel steps, then a soft doubling with a threshold redraws the outline;
2. the portrait brightness and the distance from the edge become a relief, which gives the normals;
3. the relief is lit by the two ship engines behind and by the lamps above;
4. a wide shadow around the figure separates it from the background.
*/

#include "bstone_mod_portrait.h"

#include <algorithm>
#include <cmath>

#include "xbrz.h"

namespace bstone_mod {
namespace {

using Plane = std::vector<float>;

float clamp01(float v)
{
	return std::max(0.0F, std::min(1.0F, v));
}

float smooth_step(float a, float b, float v)
{
	const auto t = clamp01((v - a) / (b - a));
	return t * t * (3.0F - (2.0F * t));
}

// three moving averages in a row: almost a Gaussian, at a fixed cost
void blur(Plane& p, int w, int h, int radius)
{
	auto line = std::vector<float>(static_cast<std::size_t>(std::max(w, h)));

	const auto pass = [&](int count, int n, int step, int next)
	{
		for (auto k = 0; k < count; ++k)
		{
			auto* first = &p[static_cast<std::size_t>(k * next)];
			const auto at = [&](int i) { return first[static_cast<std::ptrdiff_t>(std::max(0, std::min(n - 1, i))) * step]; };
			auto sum = 0.0F;

			for (auto i = -radius; i <= radius; ++i) { sum += at(i); }

			for (auto i = 0; i < n; ++i)
			{
				line[static_cast<std::size_t>(i)] = sum / static_cast<float>((radius * 2) + 1);
				sum += at(i + radius + 1) - at(i - radius);
			}

			for (auto i = 0; i < n; ++i) { first[static_cast<std::ptrdiff_t>(i) * step] = line[static_cast<std::size_t>(i)]; }
		}
	};

	for (auto i = 0; i < 3; ++i)
	{
		pass(h, w, 1, w);
		pass(w, h, w, 1);
	}
}

} // namespace

void make_backlit_portrait(const std::vector<std::uint32_t>& argb, int w, int h, int& out_w, int& out_h, std::vector<std::uint8_t>& rgba)
{
	constexpr auto pad = 10;     // margin for the shadow
	constexpr auto factor = 6;
	const auto sw = w + (pad * 2);
	const auto sh = h + (pad * 2);
	auto small = std::vector<std::uint32_t>(static_cast<std::size_t>(sw * sh));

	for (auto y = 0; y < sh; ++y)
	{
		for (auto x = 0; x < sw; ++x)
		{
			const auto sx = x - pad;
			const auto sy = std::min(y - pad, h - 1);
			small[static_cast<std::size_t>((y * sw) + x)] = sx >= 0 && sx < w && sy >= 0 ? argb[static_cast<std::size_t>((sy * w) + sx)] : 0U;
		}
	}

	const auto mw = sw * factor;
	const auto mh = sh * factor;
	auto medium = std::vector<std::uint32_t>(static_cast<std::size_t>(mw * mh));
	xbrz::scale(factor, small.data(), medium.data(), sw, sh, xbrz::ColorFormat::ARGB);

	out_w = mw * 2;
	out_h = mh * 2;
	const auto count = static_cast<std::size_t>(out_w * out_h);
	auto shape = Plane(count);
	auto light = Plane(count);
	Plane color[3] = {Plane(count), Plane(count), Plane(count)};

	for (auto y = 0; y < out_h; ++y)
	{
		for (auto x = 0; x < out_w; ++x)
		{
			const auto c = medium[static_cast<std::size_t>(((y / 2) * mw) + (x / 2))];
			const auto a = static_cast<float>(c >> 24) / 255.0F;
			const auto l = (0.30F * static_cast<float>((c >> 16) & 255)) + (0.59F * static_cast<float>((c >> 8) & 255)) + (0.11F * static_cast<float>(c & 255));
			const auto i = static_cast<std::size_t>((y * out_w) + x);
			shape[i] = a;
			light[i] = a * l / 255.0F;
			color[0][i] = a * static_cast<float>((c >> 16) & 255) / 255.0F;
			color[1][i] = a * static_cast<float>((c >> 8) & 255) / 255.0F;
			color[2][i] = a * static_cast<float>(c & 255) / 255.0F;
		}
	}

	// outline: blurred and then sharpened, so the last steps disappear
	auto soft = shape;
	blur(soft, out_w, out_h, 3);
	auto alpha = Plane(count);

	for (auto i = std::size_t{0}; i < count; ++i) { alpha[i] = smooth_step(0.44F, 0.66F, soft[i]); }

	// relief: inflated towards the centre, plus the details of the portrait
	auto near_edge = alpha;
	blur(near_edge, out_w, out_h, 8);
	auto body = alpha;
	blur(body, out_w, out_h, 34);
	auto fine = light;
	blur(fine, out_w, out_h, 4);
	for (auto& plane : color) { blur(plane, out_w, out_h, 4); }
	auto broad = light;
	blur(broad, out_w, out_h, 20);
	auto height = Plane(count);

	for (auto i = std::size_t{0}; i < count; ++i)
	{
		height[i] = (30.0F * std::sqrt(clamp01((near_edge[i] - 0.45F) / 0.55F))) + (46.0F * body[i]) + (9.0F * (fine[i] - (broad[i] * 0.55F)));
	}

	blur(height, out_w, out_h, 2);

	auto shade = alpha;
	blur(shade, out_w, out_h, 26);

	rgba.resize(count * 4);

	for (auto y = 0; y < out_h; ++y)
	{
		for (auto x = 0; x < out_w; ++x)
		{
			const auto at = [&](const Plane& p, int ax, int ay)
			{
				return p[static_cast<std::size_t>((std::max(0, std::min(out_h - 1, ay)) * out_w) + std::max(0, std::min(out_w - 1, ax)))];
			};

			const auto i = static_cast<std::size_t>((y * out_w) + x);
			const auto gx = (at(height, x + 2, y) - at(height, x - 2, y)) * 0.25F;
			const auto gy = (at(height, x, y + 2) - at(height, x, y - 2)) * 0.25F;
			const auto n = 1.0F / std::sqrt((gx * gx) + (gy * gy) + 1.0F);
			const auto nx = -gx * n;
			const auto ny = -gy * n;
			const auto nz = n;

			const auto v = static_cast<float>(y) / static_cast<float>(out_h);
			const auto fade = 1.0F - smooth_step(0.50F, 0.97F, v); // fades into the dark at the bottom

			// three lights: left engine (cold, strong), right engine (weaker), lamps above (warm)
			const auto lit = [&](float lx, float ly, float lz) { return std::max(0.0F, (nx * lx) + (ny * ly) + (nz * lz)); };
			const auto left = lit(-0.86F, -0.22F, 0.12F);
			const auto right = lit(0.93F, -0.12F, 0.02F);
			const auto above = lit(-0.10F, -0.93F, 0.22F);
			const auto sheen = std::pow(left, 5.0F);
			const float lamp[3] = {
				0.050F + (left * 0.30F) + (right * 0.10F) + (above * 0.44F),
				0.065F + (left * 0.74F) + (right * 0.27F) + (above * 0.40F),
				0.095F + (left * 0.86F) + (right * 0.33F) + (above * 0.33F)};
			const float shine[3] = {0.18F, 0.66F, 0.76F};
			float out_color[3];

			for (auto c = 0; c < 3; ++c)
			{
				const auto albedo = 0.07F + (0.24F * fine[i]) + (0.26F * color[c][i]);
				const auto e = ((albedo * lamp[c] * 1.2F) + (sheen * shine[c])) * (0.10F + (0.90F * fade));
				out_color[c] = clamp01(e / (1.0F + (0.45F * e)));
			}

			// soft shadow behind: darkens the nearby background
			const auto a = alpha[i];
			const auto back = 0.62F * smooth_step(0.02F, 0.75F, shade[i]);
			const auto total = a + ((1.0F - a) * back);
			const auto k = total > 0.0F ? a / total : 0.0F;
			auto* out = &rgba[i * 4];
			out[0] = static_cast<std::uint8_t>((out_color[0] * k * 255.0F) + 0.5F);
			out[1] = static_cast<std::uint8_t>((out_color[1] * k * 255.0F) + 0.5F);
			out[2] = static_cast<std::uint8_t>((out_color[2] * k * 255.0F) + 0.5F);
			out[3] = static_cast<std::uint8_t>((total * 255.0F) + 0.5F);
		}
	}
}

} // namespace bstone_mod
