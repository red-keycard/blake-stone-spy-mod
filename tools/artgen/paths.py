"""Percorsi del repository usati dai generatori (nessun percorso assoluto nel codice)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
VGAPAL = os.path.join(REPO, "engine", "src", "bstone", "src", "vgapal.cpp")
MOD = os.path.join(REPO, "mod", "bstone_mod")
GFX = os.path.join(MOD, "gfx")
