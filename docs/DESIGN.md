# The Hollow Pyramid 3D: design

A 3D remake of the C64 game in [bevy-retro/games/pyramid](https://github.com/kblood/bevy-retro/tree/main/games/pyramid).
Same story and the same parts, but each part is redesigned for a world with depth, light and weight.

## The look

Realistic light and materials on cartoon shapes: chunky proportions, rounded edges, big readable silhouettes, warm torchlight
against violet shadows. The two paintings in `assets/pictures` (`arrival.png`, `dawn.png`) are the style guide.

| Use | Colours |
|---|---|
| Sandstone | `#e8a75c` lit, `#c07a3e` middle, `#7d4a35` dark |
| Shadow | `#3b2358`, `#5a3576` |
| Explorer | jacket and trousers teal `#2f8f8a` / `#1f6b6d`, shirt cream `#f4e6c8`, hat and bag brown `#8a4b2b`, boots `#6b2f2a`, skin `#e2a070` |
| Mummy | wraps `#ead9b0` / `#cbb385`, dark face gap `#24160f`, glowing eyes `#ffe27a` |
| Gold | `#f2b632` (metal) |
| Trim | turquoise `#2f8f8a`, lapis `#2b4fa8`, carnelian `#c8452c` |

## Graphics, in this order

From our own list `REALISTISK-GRAFIK-ORDLISTE.md`: name the technique, the place and the effect, and set a limit.

1. **Light, shadows, haze.** The player's torch is a point light with real soft shadows; the maze is black beyond it. Braziers light their own
   corridor only. Height haze is warm near fire and violet far away. Outside: one low sun with cascaded shadows.
2. **Tone mapping.** Flames roll off to yellow, they never burn out to white. Shadows stay violet, never black.
3. **Roughness.** Dry sandstone is matt, the worn middle of the floor and the gold inlays shine when the torch passes.
4. **Procedural noise and decals.** Sand drifts against the walls, soot over the braziers, no two courses of stone the same shade.
5. **Normal maps** on walls, floor and carved hieroglyphs: they catch the moving torch.
6. **Baked ambient occlusion** in vertex colours where wall meets floor and ceiling.
7. **Light through thin things**: a cheap warm rim on wraps and leaves.
8. **Camera last**: bloom on fire only, a little vignette. No depth of field and no motion blur while playing.

Targets: 60 pictures a second at 1080p on a middling card; the web version drops extra shadows and particles, not the look.

## The labyrinth

The pyramid is a real maze, seen from behind the explorer's shoulder, with high walls and a ceiling, so nobody can look over it.

- Three floors, each a maze of cells of 3.2 m that is made anew from a seed: 9x9, 11x11 and 13x13. Long corridors, dead ends, a few loops
  (so that one can get round a snake) and some halls where walls are taken out.
- A dead end is never empty: jar, treasure, brazier or trap.
- The map draws itself on papyrus as one explores (small in the corner, large with Tab). Lit braziers stay on it: they are the thread of Ariadne.
- **The labyrinth moves.** When a seal is taken, the ground shakes and stone walls sink or rise. The way back is another one than the way there,
  and it always exists (checked by a search).
- Spikes in the floor go up and down in a beat.

## What changed from the C64 game

| C64 | Here | Why |
|---|---|---|
| Three open rooms seen from above | Three mazes seen from behind the explorer | Getting lost, corners to look round |
| The torch is only a weapon | The torch is light, weapon and clock: it burns down, and braziers refill it | One thing to think about in every corridor |
| Scarabs follow the player | Scarabs hunt in the dark and shy away from lit braziers | Light a brazier to make a safe place |
| Snakes walk back and forth | Cobras rear up as a warning, then strike | The bite can be read and dodged |
| Match-3 on a 5x5 board | 6x6 stone relics on a real altar; four in a row leave a sun stone that clears its row and column | Room for plans |
| The mummy is picked up | The mummy wakes, is friendly, and follows | A companion to bring home |
| A flat run over pits | A run down a collapsing gallery: pits, fallen pillars, a boulder behind | Pressure from behind, choices to the side |
| Hearts only | Jars hide hearts; golden scarabs are hidden in dead ends | A reason to look in the corners |
| Relic Rush, record until power off | Relic Rush with chains; record and gallery are kept | |

## Order of the game

Title, arrival, entry maze (cobras, first altar), scarab maze (dark, second altar), royal maze (great cobra, third altar at the
sarcophagus), the mummy wakes, escape, dawn. Relic Rush is open from the title screen. The gallery opens after the first dawn.

Platforms: Windows, Linux and the web (WebGL2). Keyboard and mouse, or gamepad.
