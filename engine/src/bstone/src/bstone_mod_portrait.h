/*
[mod] From a small 256 colour portrait to a backlit high definition figure.
SPDX-License-Identifier: GPL-2.0-or-later
*/

#ifndef BSTONE_MOD_PORTRAIT_INCLUDED
#define BSTONE_MOD_PORTRAIT_INCLUDED

#include <cstdint>
#include <vector>

namespace bstone_mod {

// argb: portrait of w x h pixels, transparent (0) outside the figure. The last row is extended downwards.
// rgba: figure of out_w x out_h pixels, with a shadow around it; colour channels not multiplied by alpha.
void make_backlit_portrait(const std::vector<std::uint32_t>& argb, int w, int h, int& out_w, int& out_h, std::vector<std::uint8_t>& rgba);

} // namespace bstone_mod

#endif // BSTONE_MOD_PORTRAIT_INCLUDED
