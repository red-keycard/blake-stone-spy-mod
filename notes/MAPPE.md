# Come si fanno le mappe della mod

Le mappe **non si disegnano a mano**: le scrive un programma Python (il "generatore"). Per cambiare una mappa si modifica il generatore e si rilancia `bash scripts/gen-maps.sh`.

- Generatori nuovi: `tools/artgen/levels/gen_<indice>_<nome>.py`, per esempio `gen_41_metro.py`. Usano il kit `tools/artgen/levelkit.py`.
- Generatore vecchio, che va lasciato com'era: `tools/artgen/gen_map.py` (Piano 0).
- I due hangar (`gen_13_hangar.py`, `gen_26_baia.py`) usano anche i modelli 3D: vedi "Modelli 3D in mappa" in fondo.
- Ogni generatore scrive anche un'anteprima in `mod/bstone_mod/preview/map_<indice>.png`. Guardala sempre: è il modo più veloce per vedere errori grossolani.

## Formato
Una mappa ha 64×64 caselle e due piani di numeri:
- **muri** (`lv.w[y, x]`): muri, pavimenti (aree), porte;
- **oggetti** (`lv.o[y, x]`): giocatore, nemici, oggetti, frecce delle ronde.

Il bordo esterno (righe e colonne 0 e 63) deve essere tutto muro: ci pensa `save()`.

### Piano dei muri
| Valore | Significato |
|---|---|
| 1–63 | muro. Il numero sceglie la texture. **Non usare** 15, 18, 21, 24, 27, 32, 45, 47, 57: sono interruttori, distributori, teletrasporti |
| 88–105 | porte. Pari: porta in un muro verticale, si attraversa da est a ovest. Dispari: porta in un muro orizzontale, si attraversa da nord a sud |
| 106 (`AMBUSH`) | pavimento "agguato": il nemico che sta qui ignora i rumori e reagisce solo se ti vede |
| 108 + n (`AREA + n`) | pavimento dell'area n (0–35). Stanze diverse hanno aree diverse: un rumore allerta solo i nemici della stessa area |

Porte usate: `DOOR_V/DOOR_H` (90/91), `OFFICE_V/OFFICE_H` (102/103), `SECURE_V/SECURE_H` (96/97), `SPACE_V/SPACE_H` (104/105). Una porta chiusa a chiave si fa con `lv.door(x, y, codice, lock=LOCK_RED)` (oppure `LOCK_YELLOW`).

### Piano degli oggetti
| Valore | Significato |
|---|---|
| 19 + d | partenza del giocatore. Si usa `start_pos()`, con d = `N`, `E`, `S`, `W` |
| nemici | `lv.enemy(x, y, RENTACOP / PROGUARD / SWAT, direzione, "base" / "medium" / "hard")`. "medium" e "hard" compaiono solo da quella difficoltà in su |
| ronde | `lv.patrol(tipo, [(x1,y1), (x2,y2), ...])`: vedi sotto |
| 49, 54 | munizioni (`CLIP`, `BIG_CLIP`) |
| 52 | kit medico (`FIRST_AID`) |
| 55, 56 | chiave rossa e gialla (`RED_KEY`, `YELLOW_KEY`) |
| 63, 65, 67 | acqua, pollo, prosciutto |
| 85, 86, 87 | soldi e tesori (`MONEY`, `LOOT`, `GOLD`) |
| 392–394 | casse decorative (`CRATE1-3`) |
| 432–485 | **casse esplosive del gioco originale**: si rompono sparando e possono contenere oggetti (vedi `3d_game.cpp`, "BLASTABLE CRATES") |
| 98 (`PUSHWALL`) | messo su una casella-muro, la rende spingibile (passaggio segreto, grata) |
| 600 + n | sprite della mod (auto, lampioni, barriere...): nomi in `gen_map.py` |

## Ronde (`patrols.py`)
- Una ronda è un **giro chiuso** di punti allineati: ogni tratto deve essere solo orizzontale o solo verticale.
- Va dichiarata **alla fine**, dopo tutti gli altri oggetti, così il controllo trova eventuali ostacoli.
- Se il percorso attraversa un muro o un oggetto ingombrante, il generatore si ferma con un errore che indica la casella. Si sposta il percorso e si rilancia.
- Per un andirivieni bastano due punti: `[(4, 25), (4, 51)]`.
- Le guardie ferme della stessa stanza non vanno messe sul percorso.

## Ascensore e uscita
`lv.elevator(x0, y0, area_atrio)` copia l'ascensore identico al piano 1 originale: blocco 7×7, porta a est, soglia in (x0+6, y0+3). È l'uscita del livello 0 verso il piano 1 della missione.

## Suggerimenti e decorazioni
- `write_lines(indice, "prompts", ["30 48 [SPACE] PRY OFF THE LOOSE GRILLE"])`: scritta a schermo quando il giocatore guarda quella casella-muro da vicino.
- `write_lines(indice, "decals", ["41 50 decal_carpet"])`: disegno sul pavimento (texture HD in `mod/bstone_mod/hd/`).
- `write_lines(indice, "dark", ["1 2 6"])`: aree buie.

## Collegare un livello nuovo al gioco
1. Il generatore scrive `map_<indice>.flr`, dove indice = episodio*15 + 11 per un livello 0.
2. Aggiungi una riga alla tabella `mod_levels[]` in `engine/src/bstone/src/bstone_mod.cpp`, per esempio:
   `{2 * 15 + 11, "UNDERGROUND - ABANDONED STATION", "FLOOR: 0"},`
3. Ricompila (`bash scripts/build.sh`). La missione partirà da quel livello.
4. Prove: screenshot (`bash scripts/test/screenshot.sh metro 41`) e soak (`bash scripts/test/soak.sh`).

## Prova con il giocatore in un punto preciso
`TEST_START_41="20,30,1" bash scripts/gen-maps.sh` mette il giocatore in (20,30) rivolto a est.
Poi `bash scripts/test/screenshot.sh prova 41`. **Ricordati di rigenerare senza TEST_START prima del commit.**

## Indici dei livelli della mod
Indice = episodio × 15 + piano (episodio da 0). Usare solo indici liberi.

| Indice | Livello | Come ci si arriva | Come si esce |
|---|---|---|---|
| 41 | metro abbandonata | inizio Missione 3 | ascensore (tessera rossa) |
| 56 | scalo merci | inizio Missione 4 | ascensore |
| 71 | cargo "Auriga" | inizio Missione 5 | timone in plancia → volo → Habitat II piano 1 |
| 86 | scafo di Satellite Defense | inizio Missione 6, dopo il volo | portello est → piano 1 |
| 87 | Villa Goldfire, parco e cantine | dopo Satellite Defense e il briefing "Operation Last Dance" | scala di servizio → 88 |
| 88 | Villa Goldfire, pianterreno e primo piano | da 87 | torre → 89 |
| 89 | Villa Goldfire, appartamenti e tetto | da 88 | morte del boss → finale |

## Creature e veicoli della mod (piano oggetti)
| Codice | Cosa |
|---|---|
| 800, 801, 802 | cane da guardia: sempre / da difficoltà media / solo alta |
| 803, 804, 805 | drone armato: idem |
| 806 | topo (non fa danni, non conta come nemico) |
| 807 | Ufficiale di Rotta (71) |
| 808 | Goldfire, che si trasforma nel boss (89) |
| 810–813 | muletto in movimento, direzione iniziale est, nord, ovest, sud |
| 814, 815 | cannone rotante di Goldfire, nastro da 120 colpi |
| 816 | cartella del dossier (una per missione, in una stanza segreta del livello 0) |
| 819 | kit medico che ricompare |
| 850, 852, 854 | comandi dell'hangar: morsa (`CLAMP`), pompa (`PUMP`), portellone (`GATECTL`). Il codice successivo (+1) è lo stesso comando già azionato |
| 830–847 | arredi di strada (sprite 1040–1057): i primi 16 bloccano il passo |
| 657–699 | arredi: elenco con i nomi in `tools/artgen/levelkit.py` |

## File per livello aggiunti
- `map_<n>_exits.txt`: sei numeri per riga, `x0 y0 x1 y1 piano chiave`: zona che porta a un altro piano della stessa missione (chiave -1 = nessuna).
- `map_<n>_shelter.txt`: aree al chiuso (scafo).
- `map_<n>_stars.txt`: pagine dei muri con le stelle in movimento (oblò).
- In `map_<n>_decals.txt` il prefisso `ceil:` mette la texture sul soffitto. I pavimenti a tappeto si chiamano `fl_<nome>`.
- `lv.verify(...)` nel generatore percorre il livello a fasi, chiave dopo chiave, e si ferma con un errore se un obiettivo è irraggiungibile o se una porta si può aggirare.

## Ascensori della villa
`elevator_up(...)` in `tools/artgen/levels/villa.py` costruisce una cabina vera: porta scorrevole, insegne accese, pannello. Entrando si parte da soli dopo un secondo. Un'uscita non deve mai essere solo una zona invisibile del pavimento. Prova: `bash scripts/test/elevators.sh`, che cammina con la tastiera.

## Livello 0
Pianta in `tools/artgen/gen_map.py`; facciate e pavimenti in `gen_street_textures.py`; arredi in `tools/blender/props.py`. Gli arredi nuovi si aggiungono con `dress([...])`, che scarta quelli che chiuderebbero un passaggio. Per guardarlo da un punto: `bash scripts/test/view0.sh NOME "x,y,dir"`.

## Passaggi segreti
- I segni sul pavimento li mette il motore (`add_secret_marks`) davanti a ogni muro con codice oggetto 98, anche nei piani originali: la mappa non cambia.
- Nei livelli della mod: `lv.secrets(INDEX, [[contenuto], ...], partenza)`, che scava la stanza nel pieno. Va chiamata prima di `lv.paint`.

## Ordine del gioco
Villa Goldfire si apre quando le sei missioni sono finite, in qualunque ordine e partita (`bstone_mod_progress.txt` nella cartella del profilo). Prova: `bash scripts/test/villa-gate.sh`.

## Modelli 3D in mappa
La navetta "Kestrel" e le sale alte degli hangar sono modelli 3D veri, con la luce già calcolata nella texture.

1. `python3 tools/blender/kestrel.py` e `python3 tools/blender/hangar.py` costruiscono i modelli (Blender) e scrivono `tools/blender/meshes/*.npz` e `mod/bstone_mod/hd/mesh_*.png`. Servono solo se si cambia la forma o il colore: qualche minuto di calcolo.
2. Il generatore del livello li monta con `tools/artgen/meshkit.py`: `ship()`, `clamps()`, `hall()`, `stack()`, `tank()`.
3. `save()` scrive `map_<n>.mesh` (pezzi e copie) e `map_<n>_cells.txt` (che cosa fanno le caselle: `mesh`, `glass`, `block`).

Regole: il pavimento resta tutto alla stessa quota (il motore non conosce i dislivelli); dove c'è un pezzo di modello la casella va chiusa con `glass` (si vede oltre) o con un muro (non si vede). Per il motore restano muri, porte e nemici normali.
