"""Pezzi comuni ai tre livelli di Villa Goldfire (importato da gen_87, gen_88, gen_89)."""
from levelkit import *  # noqa: F401,F403

# codici muro (texture in gen_level_textures.py)
HEDGE, FACADE, VWINDOW, VDOOR, SEA, ROCKW, GRATE = 3, 4, 5, 6, 9, 54, 20
VAULT, TORCH, WOODP, PAINT1, PAINT2, BOOKS = 7, 8, 42, 43, 44, 52
RED_D, GREEN_D, FIREPL, MARBLEW, CURTAIN, PARAPET, NIGHTSEA, VENTW, KITCHEN = 1, 2, 34, 16, 10, 46, 48, 59, 62


def G(kind, d, level="base"):
    return patrols.stand_code(kind, d, level)


def guards(n_cop=0, n_pro=0, n_swat=0, medium=0, hard=0):
    """elenco di guardie ferme con direzioni a rotazione; medium/hard sono in piu', solo a difficolta' alta"""
    out, k = [], 0
    for kind, n in ((RENTACOP, n_cop), (PROGUARD, n_pro), (SWAT, n_swat)):
        for _ in range(n):
            out.append(G(kind, k % 4)); k += 1
    for i in range(medium):
        out.append(G((PROGUARD, SWAT)[i % 2], k % 4, "medium")); k += 1
    for i in range(hard):
        out.append(G((SWAT, PROGUARD)[i % 2], k % 4, "hard")); k += 1
    return out


# ascensori: cabina vera con porta scorrevole, insegna accesa ai lati e freccia verde
ELEV_SIGN, ELEV_SIDE, ELEV_CAB, ELEV_PANEL, ELEV_DOOR = 50, 22, 26, 56, 60


def elevator_up(lv, cx, y0, area, target, x0, x1):
    """cabina 3x2 con il fondo a y0, porta a sud in (cx, y0 + 2); la parete frontale va da x0 a x1"""
    lv.wall(x0, y0, x1, y0 + 2, ELEV_SIDE)
    lv.wall(cx - 2, y0, cx - 2, y0 + 1, ELEV_CAB); lv.wall(cx + 2, y0, cx + 2, y0 + 1, ELEV_CAB)
    lv.wall(cx - 1, y0 - 1, cx + 1, y0 - 1, ELEV_CAB); lv.wall(cx, y0 - 1, cx, y0 - 1, ELEV_PANEL)
    lv.area(cx - 1, y0, cx + 1, y0 + 1, area)
    lv.wall(cx - 1, y0 + 2, cx - 1, y0 + 2, ELEV_SIGN); lv.wall(cx + 1, y0 + 2, cx + 1, y0 + 2, ELEV_SIGN)
    lv.door(cx, y0 + 2, SPACE_H)
    lv.exit(cx - 1, y0, cx + 1, y0 + 1, target)
    lv.floor(cx - 1, y0, cx + 1, y0 + 1, "fl_deck")
    lv.decals += [(x, y, "ceil:fl_deckceil") for x in range(cx - 1, cx + 2) for y in (y0, y0 + 1)]


def elevator_arrival(lv, x, y):
    """da dove si e' saliti: porte chiuse sul muro, alle spalle di Blake"""
    lv.wall(x, y - 1, x, y + 1, ELEV_SIDE); lv.wall(x, y, x, y, ELEV_DOOR)
