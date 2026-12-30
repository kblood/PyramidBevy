# The Hollow Pyramid

A labyrinth by torchlight, for Windows, Linux and the browser. Written in Rust with [Bevy](https://bevy.org) 0.20.
**[Play it in the browser](https://www.dionysus.dk/bevy/hollowpyramid/)** or [get it for Windows and Linux](https://github.com/kblood/PyramidBevy/releases/latest).

It is the 3D sister of the C64 game of the same name in `bevy-retro`.

| | |
|---|---|
| ![The title](docs/pictures/title.jpg) | ![The green floor](docs/pictures/floor2.jpg) |
| ![The Great Cobra](docs/pictures/king.jpg) | ![The altar](docs/pictures/altar.jpg) |

Three floors of a pyramid that moves its walls. On each one there are three golden seals to find; when you take one, the
labyrinth shifts. With all three the altar wakes: lay relics in rows of three until it has what it wishes for, and the great door
opens. At the bottom somebody has been waiting for company for four thousand years, and then you had better run.

- Your torch burns down. A brazier lights it again, scarabs keep away from the fire, and if you fall you wake up at the last one.
- Cobras rear up before they strike. That is the moment to swing.
- The Great Cobra guards the last altar. Its hood is hard while it rears up and strikes; hit it as it catches its breath.
- **Relic Rush** in the menu is the altar by itself, sixty seconds, with a record. The gallery opens after the escape.

| | Mouse and keys | Gamepad |
|---|---|---|
| Walk | W A S D, or hold the right mouse button | left stick |
| Look | mouse, or arrow keys | right stick |
| Swing the torch, use the altar | left button, Space | X, RT, A |
| Jump (the escape) | left button, Space | A |
| Map | Tab, M | Y, Back |
| Menu | Esc | Start |

## Build

    cargo run --release
    node tools/build-web.mjs --out dist/web      # then serve dist/web with any static server

Linux needs `libasound2-dev libudev-dev libx11-dev libxkbcommon-dev libwayland-dev`.

Tests: `cargo test --lib`, and the game plays itself without window or sound:

    cargo run --release -- --smoke --play all --until dawn --out test-results/all

## Files

`docs/DESIGN.md` says what the game wants to be, `art/BRIEF.md` how its pictures are made. All models, textures, music and sounds are
made by the scripts in `art`; `art/build.sh` makes them again.

Code: MIT or Apache-2.0. Models, textures, music and sounds: CC0. See [CREDITS.md](CREDITS.md).
