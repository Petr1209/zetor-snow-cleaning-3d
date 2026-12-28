# Zetor 7245 — Odklízení sněhu 3D

3D hra s legendárním českým traktorem **Zetor 7245** a **prohnutou zadní radlicí** na tříbodovém závěsu. Vše je generováno procedurálně v kódu — deformovatelná 3D sněhová síť, GLSL shadery, odpružený podvozek, zvuk motoru i modely budov, stromů a aut.

## Spuštění
- **Windows (bez instalace):** stáhni a spusť `ZetorSnih3D.exe`.
- **Ze zdrojového kódu (Python 3.12+):**
  ```bash
  pip install -r requirements.txt
  python zetor3d/main.py
  ```

## Ovládání
| Klávesa | Akce |
| --- | --- |
| `W` `A` `S` `D` / Šipky | Jízda (dopředu / couvání) a řízení |
| `Shift` | **4×4 Turbo / Uzávěrka** (větší tah do těžkého sněhu) |
| `Mezerník` | Zadní radlice dolů / nahoru |
| `Q` / `E` | Natočení radlice vlevo / vpravo |
| `C` | Změna kamery (4 pohledy) |
| Myš / Kolečko | Otáčení a zoom kamery |
| `B` / `L` / `M` | Maják / Světla / Zvuk |
| `R` / `Esc` | Restart úrovně / Menu |

## Hlavní funkce
- **Deformovatelný 3D sníh** (96×64 bodů) — zadní radlice sníh reálně odřezává a nahrnuje do 3D mantinelů, po průjezdu zůstávají stopy kol.
- **Per-pixel GLSL shader** — třpyt sněhových krystalků, zimní *subsurface scattering*, lesk mokrého asfaltu, dynamický maják a světlomety (s automatickým fallbackem).
- **Procedurální 3D modely** (`zetor3d/procedural.py`) — Zetor 7245 se zkosenou kapotou, koly se šípovým vzorkem, oblými blatníky, kabinou se sedačkou a volantem, prohnutou radlicí, smrky, auty a chalupami.
- **Fyzika odpružení** — podvozek vzorkuje výšku sněhu pod všemi 4 koly (*pitch & roll*), kamera reaguje na náraz do závěje, ocelový břit hází jiskry na holém asfaltu.
- **3 české zimní mapy** + mini-mapa vpravo dole + procedurální zvuk dieselového motoru a škrábání sněhu.

## Struktura projektu
- `zetor3d/main.py` — herní smyčka, fyzika, kamera, zvuk a HUD
- `zetor3d/procedural.py` — procedurální 3D modely (OpenGL display listy)
- `zetor3d/engine_fx.py` — GLSL shadery, horský horizont, kontaktní stíny a objemová světla
- `requirements.txt` — Python závislosti
