/*
[mod] Apertura dei file con percorsi UTF-8, anche su Windows (nomi utente con lettere accentate).
SPDX-License-Identifier: GPL-2.0-or-later
*/

#ifndef BSTONE_MOD_FILE_INCLUDED
#define BSTONE_MOD_FILE_INCLUDED

#include <cstdio>
#include <string>

#ifdef _WIN32
#include <wchar.h>
#include "SDL_stdinc.h"
#endif

namespace bstone_mod {

inline std::FILE* open_file(const std::string& path, const char* mode)
{
#ifdef _WIN32
	auto* const wide_path = SDL_iconv_string("UTF-16LE", "UTF-8", path.c_str(), path.size() + 1);

	if (wide_path == nullptr)
	{
		return nullptr;
	}

	const wchar_t wide_mode[] = {static_cast<wchar_t>(mode[0]), static_cast<wchar_t>(mode[0] != '\0' ? mode[1] : 0), L'\0'};
	auto* const file = _wfopen(reinterpret_cast<const wchar_t*>(wide_path), wide_mode);
	SDL_free(wide_path);
	return file;
#else
	return std::fopen(path.c_str(), mode);
#endif
}

} // namespace bstone_mod

#endif // BSTONE_MOD_FILE_INCLUDED
