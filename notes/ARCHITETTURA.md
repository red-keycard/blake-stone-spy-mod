# Architettura della mod

## Motore
`engine/` contiene BStone v1.3.4 (upstream https://github.com/bibendovsky/bstone, commit `e65a6b4`).
Tutta la logica della mod sta in pochi file nuovi:

| File | Contenuto |
|---|---|
| `engine/src/bstone/src/bstone_mod.cpp` | Quasi tutto: audio, armi, stealth, scienziati, proiettili, livelli della mod, telecamere, interfaccia HD, area di sviluppo (oltre 8000 righe, organizzate in sezioni `// ===`) |
| `engine/src/bstone/src/bstone_mod.h` | Le funzioni che il motore chiama (namespace `bstone_mod`) |
| `engine/src/bstone/src/bstone_mod_shop.cpp` | Schermate a terminale: negozio tra i piani, rapporto di fine piano, briefing, menu di sviluppo |
| `engine/src/bstone/src/bstone_mod_world.cpp` | Creature e meccaniche dei livelli nuovi: cani, droni, topi, muletto, Ufficiale di Rotta, Goldfire e boss, passaggi tra livelli, ossigeno, micrometeoriti, ripetitori, suoni d'ambiente |
| `engine/src/bstone/src/bstone_mod_menu.cpp` | Menu in alta definizione. `3d_menu.cpp` descrive la schermata in `MenuView`, qui la si disegna. Immagini: `tools/blender/menu_art.py`, `tools/artgen/gen_menu.py` |
| `engine/src/bstone/src/bstone_mod_mesh.cpp` | Modelli 3D nella mappa e sale alte (navetta, hangar) |
| `engine/src/bstone/src/bstone_mod_flight.cpp` | Minigioco di volo in navetta (Hangar → Baia d'attracco) |
| `engine/src/bstone/src/bstone_mod_config.h`, `bstone_mod_value.h` | Impostazioni e valori di bilanciamento |

Nei file originali del motore ci sono solo **ganci**, segnati dal commento `// [mod]`. Per trovarli tutti:
`grep -rn "\[mod\]" engine/src/bstone/src/*.cpp`

I ganci principali:
- `3d_game.cpp`: caricamento del livello (`on_level_loading`, `override_map`), nome del piano, rapporto e negozio a fine piano.
- `3d_act2.cpp`, `3d_state.cpp`: comportamento dei nemici (stealth, scienziati, ronde, `T_Path`, `T_Stand`, `SightPlayer`).
- `3d_agent.cpp`: colpi del giocatore, uso degli oggetti.
- `3d_draw.cpp`: `ThreeDRefresh` segnala il disegno della scena (`note_3d_refresh`).
- `bstone_hw_video.cpp`: visuale piena, strato HD (`draw_mod_hd`), decalcomanie sul pavimento.
- `3d_main.cpp`: nuova partita, salvataggi (`.mod` accanto al salvataggio), piano di partenza.

## Coordinate e direzioni (attenzione)
- Mappa 64×64: x da 0 a 63 va da ovest a est, y da 0 a 63 va da nord a sud.
- Direzioni dei nemici nel motore (`dirtype`): 0=E 1=NE 2=N 3=NO 4=O 5=SO 6=S 7=SE.
- **Un nemico deve cambiare direzione solo al centro di una casella**, altrimenti attraversa i muri.
- Angolo del giocatore: gradi, 0=est, 90=nord.

## Livelli della mod
- Indice globale di un livello = `episodio * 15 + piano`. Esempi: 11 = Missione 1 Piano 0, 26 = Missione 2 Piano 0.
- I livelli della mod si dichiarano nella tabella `mod_levels[]` in `bstone_mod.cpp` (indice, nome del luogo, etichetta del piano).
- Se esiste la mappa `episodio*15 + 11`, la missione **parte da lì** (`get_start_level`).
- File di un livello, in `mod/bstone_mod/maps/` (dettagli in `notes/MAPPE.md`):
  - `map_<g>.flr`: la mappa.
  - `map_<g>_walls/page_<n>.raw`: texture dei muri solo per quel livello.
  - `map_<g>_decals.txt`: disegni sul pavimento, una riga `x y nome_texture`.
  - `map_<g>_prompts.txt`: suggerimenti a schermo, una riga `x y TESTO`. Il testo compare quando il giocatore guarda quella casella-muro da vicino.
  - `map_<g>_dark.txt`: numeri delle aree buie (luce rossa lampeggiante, sirene, il giocatore si nasconde meglio)

| Indice | Livello | Generatore |
|---|---|---|
| 11 | STAR Institute, esterno (Piano 0) | `tools/artgen/gen_map.py` |
| 13 | STAR Institute, hangar | `tools/artgen/levels/gen_13_hangar.py` |
| 26 | Floating Fortress, baia d'attracco | `tools/artgen/levels/gen_26_baia.py` |
| 41 | Underground, stazione metro abbandonata (Piano 0) | `tools/artgen/levels/gen_41_metro.py` |
| 56 | Underground, scalo merci (Piano 0) | `tools/artgen/levels/gen_56_scalo.py` |
| 71 | Habitat II, cargo "Auriga" (Piano 0) | `tools/artgen/levels/gen_71_cargo.py` |
| 86 | Satellite Defense, scafo (Piano 0) | `tools/artgen/levels/gen_86_scafo.py` |
| 87, 88, 89 | Villa Goldfire: parco e cantine, casa, appartamenti e tetto | `tools/artgen/levels/gen_87_villa_parco.py`, `gen_88_villa_casa.py`, `gen_89_villa_tetto.py` |

## Variabili d'ambiente per le prove
Si mettono davanti al comando, per esempio `BSTONE_MOD_GOD=1 bash scripts/play.sh`.

| Variabile | Effetto |
|---|---|
| `BSTONE_MOD_DEV=1` | area di sviluppo: F12 apre il menu per saltare a qualsiasi piano |
| `BSTONE_MOD_GOD=1` | invulnerabile |
| `BSTONE_MOD_AUTOSTART=e` | parte subito con la missione `e` (0-5) |
| `BSTONE_MOD_START_LEVEL=g` | parte dal livello della mod con indice globale `g` |
| `BSTONE_MOD_GOTO=n`, `BSTONE_MOD_GOTO_DELAY=s` | dopo `s` secondi salta al piano `n` |
| `BSTONE_MOD_LEVEL_SOAK=1` | attraversa da solo tutti i piani (usata da `soak.sh`) |
| `BSTONE_MOD_NO_SHOP=1` | niente negozio tra i piani |
| `BSTONE_MOD_NO_WEAPON=1` | nasconde l'arma (screenshot puliti) |
| `BSTONE_MOD_NO_STEALTH=1` | nemici come nell'originale |
| `BSTONE_MOD_CLASSIC_VIEW=1` | vecchia barra di stato |
| `BSTONE_MOD_DEBUG=file` | registro di debug in un file |
| `BSTONE_MOD_STEALTH_LOG=1` | registra le decisioni dello stealth |
| `BSTONE_MOD_ACTOR_LOG=1` | ogni 2 secondi scrive posizione e direzione dei nemici |
| `BSTONE_MOD_WALL_CHECK=1` | scrive "MURO" se un nemico finisce dentro un muro |
| `BSTONE_MOD_SPAWN_TEST=swat/patrol/sci` | fa comparire un nemico davanti al giocatore |
| `BSTONE_MOD_TRAITOR_TEST=0/1` | forza scienziato alleato (0) o traditore (1) |
| `BSTONE_MOD_STEALTH_TEST=1`, `BSTONE_MOD_DARK_TEST=1` | forzano un'indagine o il buio |
| `BSTONE_MOD_SCI_TOUR=1` | teletrasporta accanto a ogni scienziato informatore |
| `BSTONE_MOD_REPORT_TEST=1`, `BSTONE_MOD_DOSSIER_TEST=1` | forzano il rapporto o un pezzo di dossier |
| `BSTONE_MOD_ELEV_TEST=1` | apre il pannello dell'ascensore dopo 3 secondi |
| `BSTONE_MOD_FLIGHT_TEST=n` | fa partire subito il minigioco di volo con il tema `n` (0-4) |
| `BSTONE_MOD_FLIGHT_AUTO=1` | pilota automatico del minigioco di volo (per le prove) |
| `BSTONE_MOD_SKIP_INTRO=1` | salta briefing, viaggi e volo |
| `BSTONE_MOD_WORLD_TEST=1/2` | raggiunge da sola gli obiettivi dei livelli nuovi / prova i salvataggi (usate da `objectives.sh` e `save-load.sh`) |
| `BSTONE_MOD_FLIGHT_DIFF=0..3` | forza la difficolta' del minigioco di volo (baby, easy, medium, hard) |

## Risorse (`mod/bstone_mod/`)
| Cartella | Contenuto |
|---|---|
| `hd/` | interfaccia HD: PNG con lato potenza di 2; una cartella per arma (`pistol/`, `knife/`, `rifle/`...) con i fotogrammi e `frames.txt`; `yoke/` è la cloche; `fl_*.png` pavimenti e soffitti |
| `gfx/` | armi e icone del vecchio stile, a 256 colori |
| `sprites/` | sprite nuovi: id 900 in su, codici mappa 600 + indice |
| `walls/` | texture dei muri che sostituiscono le originali |
| `sfx/`, `music/`, `voices/` | suoni e musiche in OGG |
| `maps/` | livelli della mod |

## Strumenti
| Cartella | Contenuto |
|---|---|
| `tools/artgen/` | generatori Python di mappe (`gen_map.py`, `levels/gen_*.py`, `levelkit.py`, `meshkit.py`, `patrols.py`), texture e sprite. `paths.py` dà i percorsi del repository. |
| `tools/blender/` | `fpw.py` (armi e cloche HD) + `pack_weapons.py`; `props.py` (arredi e creature); `kestrel.py` (navetta), `hangar.py` (sale alte) con `meshbake.py`. Richiedono `pip install bpy` |
| `tools/audio/`, `tools/voices/` | generazione di suoni e voci (le voci richiedono il modello Kokoro, che non è nel repository) |

## Creature della mod
Hanno `obclass = blakeobj` (mai usata dal gioco), il tipo in `ob->ammo` e un solo stato, `s_mod_actor`, registrato in `states_list`: così finiscono nei salvataggi. La fase (fermo, insegue, attacca, colpito, a terra) sta in `ob->temp2`.

## Prove
| Comando | Cosa prova |
|---|---|
| `bash scripts/test/soak.sh` | attraversa tutte le missioni, villa compresa: `SOAK OK` |
| `bash scripts/test/objectives.sh` | obiettivi di cargo, scafo e villa fino al finale: `OBIETTIVI OK` |
| `bash scripts/test/save-load.sh` | salvataggio e caricamento sullo scafo: `SALVATAGGI OK` |
| `bash scripts/test/view.sh NOME LIVELLO "x,y,dir"` | scatta foto di un livello da un punto |

## Arredi dei piani classici
`mod/bstone_mod/sprites/classic/sprite_<id>.vsp` prende il posto dello sprite originale con lo stesso id: 42 arredi, generati da `tools/blender/classic_props.py` con l'ingombro originale. Mappe, pareti, pavimenti, nemici, logiche e passaggi segreti dei piani classici non si toccano. `BSTONE_MOD_CLASSIC_PROPS=1` rimette i disegni del 1993; `BSTONE_MOD_POS="x,y,angolo"` mette Blake in una casella di un piano classico.

## Scelta del piano dal menu
`menu_floors()` elenca i piani di una missione. Un piano si apre quando lo si raggiunge (`bstone_mod_floors.txt` nel profilo), quando la missione è finita, o con l'interruttore ALL FLOORS UNLOCKED (`gp_all_floors`). La villa resta chiusa finché mancano missioni. `equip_for_start_floor()` dà le armi adatte al piano.
