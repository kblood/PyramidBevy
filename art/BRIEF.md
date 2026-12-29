# Brief for everybody who makes assets

Read `docs/DESIGN.md` (look, colours) and look at `assets/pictures/arrival.png` and `dawn.png`: they are the style guide.
The world: 1 unit = 1 m. Explorer 1.75 m, mummy 1.65 m. The player walks through a maze of corridors 3.2 m wide and 3.4 m high,
with the camera 3 m behind the explorer's back: things are seen from 1 to 10 m away, under warm moving torchlight. So close up counts.

## Models

Written in Python with `art/forge.py` (read it whole first: tools `ball tube lathe box spike plate raw`, poses `rx ry rz move size`, `reach`
`step` `plant` for feet). `art/models/jar.py` is a small static example. `C:/Devstuff/GameDev/DungeonBevy/art/creatures/moldling.py` and
`levyman.py` are animated examples (READ ONLY; their clip names and `side=` are not ours).

- One file for each model: `art/models/<id>.py`. Build: `sh art/build.sh <id>`: writes `assets/models/<id>.glb`, `.json` and the picture
  `art/previews/<id>/sheet.png`. LOOK at that picture (Read tool) after every build and mend what is wrong. Blender takes 0.5 to 2 minutes on
  this busy PC; use a timeout of 5 minutes and never run more than two builds at once. `-- --clips a,b` draws clips closer (`look.png`).
- Static things: `Model(id, name, height, static=True)`, everything on the bone `'root'`. Stand on z = 0, centred on x = y = 0, front towards -Y.
- Animated: `m.clip(name, seconds, fn, loop=True)` for loops.
- Materials: default is matt with vertex colour, `metal=True` for gold and bronze, `gloss=True` for eyes and gems, `glow=2..5` for flames.
  `color2` fades the colour towards the top: use it, it gives shape.
- The preview draws flat triangles, some in the wrong order where parts cross; the game shades them smoothly. Judge form, proportion, colour, pose.
- Quality bar: a stylised animated film, not a pile of primitives. Overlap and taper parts so that joints are hidden, exaggerate the silhouette,
  add secondary details (belts, buckles, cuffs, cracks, chips, trim, inlays). Nothing floats, nothing pokes through. Eyes and hands matter most.
- Budget: characters 8k to 25k triangles, large props up to 15k, small props up to 4k.

## Rules

- Touch only your own files. Do not commit; the coordinator does. No git commands that change anything.
- Everything is made by us, from scratch, in code. No downloads.
- Never open a window, never play sound. No background processes, no polling loops.
- Comments and text in English.
