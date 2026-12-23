# How it works

The details behind [the game](../README.md): the lighting, the camera, the timings, the replays and the art scripts.

## Lighting

The README [shows the idea](../README.md#how-the-graphics-work). `art/bake.py` picks each set's 255 materials with k-means, `Book.palette` works out their colours for one light, and `setPalette` swaps them in. The palettes for 9 directions and 5 strengths are made while the loading bar is up. During play, relighting a 168 × 152 piece of level is one `setPalette`, however many pixels it has.

- **The level** is a grid of these pieces. Their edges are dithered into each other, so a lit piece doesn't end in a hard line.
- **Soldiers, drones, barrels and smoke** need a buffer for each light, because several can share the screen with different lights. The hero and the bosses change palette instead.
- **A soldier's lit copies come and go.** He is loaded in his night colours, and the copies for the other lights are drawn from that picture, one a frame, when he is about 300 pixels of the camera's way from coming on (`Figure`). They are dropped once he is neither on nor due.
- **Shadows** are soft bitmaps. Strong firelight picks one that stretches away from it.
- The lowest bits of each palette colour hold its index. RGB565 drops them, but they keep any two colours from being equal, which would merge their materials.

## Camera zoom

Each mission opens close on Dash and pulls back. The camera jumps in when a boss blows up, and closes on Dash when the level ends. While it is close, the frame is drawn into a full-screen 16-bit buffer and `drawBitmap2` scales that onto the screen. Scenery and enemies outside what will show are skipped. The buffer takes 437 KB of the graphics pool, so it exists only during a zoom, and the lit copies of everyone who isn't on are dropped to make room for it. If it doesn't fit, the game skips the zoom.

## Keeping it quick

`mj` predicts these times for the release build on the fēnix 9 Pro 51 mm, firmware 8.26. They haven't been checked on the watch. A finger that slides costs more, because the watch charges for each move of it.

The autopilot never plays a mission the same way twice, so one run says little. The temple's gorge makes 43 fps with nobody else on and 23 with ten enemies on. Each scene here was run six times, with 4 to 9 seconds on the title first, and the times are from the slowest run. On the title, `press up` once for each mission after the first, then `press down; wait N; frames 200`. The figures are over all 200 frames. `mj`'s own summary covers only the last 60.

| Scene | Script | fps, six runs | p50, slowest | p95, slowest |
| --- | --- | --- | --- | --- |
| Loading dock | mission 1, 14s | 22.2 to 23.1 | 42.7 ms | 73.0 ms |
| Foundry | mission 1, 24s | 19.8 to 23.6 | 46.7 ms | 82.0 ms |
| Train, rear wagons | mission 2, 16s | 26.2 to 28.5 | 35.4 ms | 63.6 ms |
| Train, further on | mission 2, 24s | 27.3 to 36.4 | 34.3 ms | 55.6 ms |
| Temple, server hall | mission 3, 16s | 26.4 to 39.7 | 36.1 ms | 58.9 ms |
| Temple, the gorge | mission 3, 52s | 23.4 to 43.2 | 42.1 ms | 66.6 ms |
| Tower, the street | mission 4, 30s | 23.2 to 41.3 | 40.9 ms | 66.9 ms |
| Cloud, drone ride | mission 5, 16s | 25.9 to 26.2 | 37.6 ms | 55.5 ms |
| M.U.M. | mission 5, 75s | 25.0 to 26.2 | 38.2 ms | 57.8 ms |

- The scenery is drawn before the game logic runs, followed by 13 tiny circles. The circles fill the GPU's command list, so the GPU starts on the scenery while the code is still busy (`Stage.submit`). In `mj` this costs 2 ms and saves 8. **It is untested on the watch.**
- Smoke, sparks, scrap and packing peanuts are never moved. Each remembers where, when and how fast it started, and drawing works out where it is now. When frames get long, fewer are made.
- A bullet knows its target and arrival time when it is fired, so bullets in flight are never tested against enemies.
- The level is relit every other frame.
- A level and its enemies are loaded when it starts and released before the next full-screen picture.
- A sky ends where the far layer hides it, and the far layer ends where the camera does.
- A frame starts one sound at most, the last it asked for. Each start stops the app for 14 ms in `mj`, and a second one would cut the first off before anyone heard it.
- Drawing a letter into a buffer takes as long as seven onto the screen. So the health is a ready picture for each number of hearts left, and only the score is painted when it changes. M.U.M.'s lines are laid out while the level loads and painted a letter a frame.
- A silent clip plays when nothing else has for 1.5 seconds. Starting a sound after a longer silence froze a frame for 267 ms in `mj`.

## Room in the graphics pool

Buffers stay locked in the watch's 8 MB graphics pool. A fēnix 9 Pro once restarted, the whole watch, while an app drew new pictures with 85% of it locked, so this game keeps below 82%. These are the most `mj` counts while the autopilot wins each mission, from the title to the tally. They haven't been read on a watch.

| Mission | Most locked | While a picture is decoded |
| --- | --- | --- |
| Pier Pressure | 71.0% | 52.8% |
| Track & Trace | 65.8% | 48.5% |
| Temple Runtime | 79.9% | 63.9% |
| Elevator Pitch | 70.1% | 55.8% |
| Head in the Cloud | 73.9% | 57.3% |

A level's pictures are decoded while it loads, and the most comes later, in play. `test/pool.test.ts` plays all five missions and fails above 82%.

## Replays

The game records each level you play. **Replays** in the menu plays the last run of each level back, START fast-forwards at four times the speed, and BACK stops.

A tape holds the inputs, not the pictures. A frame is one byte, its length in milliseconds, plus one or two more when the buttons or the finger changed. The rules in `World.update` read only those bytes and one seeded random generator, so playing them back plays the level again. Smoke, sparks, scrap and peanuts draw from a second generator, because how many appear depends on the frame rate. A two-minute level takes about 5 KB. Tapes are kept in `Application.Storage`, up to 24 KB a level.

To check it, a test build recorded the autopilot through all five levels in `mj` and played each tape back. The clock, score, position, health, lives and ammunition at the end were the same for every level.

## Rebuild the art

The finished art and sounds are checked in under `resources/`, and the generated sheets they come from are in `art/sheets/`. [art/sheets/RULES.md](../art/sheets/RULES.md) is the brief every sheet was drawn to, so a new one matches.

To redo a sprite, replace its sheet and bake its set:

```sh
uv run art/bake.py hero
```

The lettering and the menu icons are drawn as rows of `#` in `art/lettering.txt` and `art/icons.txt`. Both are baked by the `letters` set.

To change a level, edit its model in `art/levels/` or its script in `art/missions.py`, then rebuild it with Blender 5.3 and [uv](https://docs.astral.sh/uv/). A change to the script alone needs only the second command. The renders go in `out/raw`, which isn't checked in, so a fresh clone has to render a level before it can bake it.

```sh
blender -b --factory-startup --python art/levels/pier.py -- out/raw
uv run art/bake.py pier
uv run art/music.py title
uv run art/sfx.py goose
```

### The README's pictures

`uv run art/figures/relight.py` makes `materials.png` and `relight.webp` from the art the game loads. The others are laid out from screenshots:

```sh
blender -b out/raw/train.blend --python art/figures/angle.py -- train.png 26,-17,9 40,1,1.5 35 cycles
blender --factory-startup out/raw/pier.blend --python art/figures/window.py -- blender.png
uv run art/figures/sheets.py models train.png temple.png tower.png cloud.png
```

`frame.png` comes from [mj's DevTools](https://github.com/sbrown345/monkeyjump#play-an-app-in-a-browser-mj-web). Export the page with `--debug`, pause on a frame and open **Layers**, then **Every draw**. Such a page holds the source code, so don't publish it.
