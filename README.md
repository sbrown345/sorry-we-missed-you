# Sorry We Missed You: He Was In All Day

A run-and-gun for the fēnix 9 Pro where every explosion relights the level. Sgt. Dash Flint waited in all day for a parcel. The card says "Sorry we missed you". The delivery network is run by M.U.M., a polite machine who has noticed that people slow her down, so Dash goes to collect it in person, in his dressing gown and bunny slippers. Her soldiers are parcels: she tapes them together out of cardboard boxes, and they spill packing peanuts when he hits them. Her world is lit by cold blue LEDs. He wears blue-light-blocking glasses.

The scenery was modelled in Blender. The sprites and story pictures were generated with Codex. The music and most of the sounds are synthesised by the scripts in `art/`. The meow is [a real cat](https://opengameart.org/content/meow), recorded by IgnasD (CC0).

![The title screen, the pier, the tower and M.U.M.](assets/title.png)

[Watch the clip](assets/clip.mp4) (MP4 with sound).

## Play

| Control | Action |
| --- | --- |
| Hold the left or right side of the screen | Run |
| Tap the top | Hop. Hold it for a full jump, and tap again in the air for a second one |
| Hold a top corner | Jump that way |
| Hold the bottom | Duck. He can still fire |
| UP | Fire, aimed at the nearest target ahead. Hold to keep firing |
| DOWN | Grenade |
| START | Swap weapon |
| BACK | Pause: resume, start again, see the controls or give up |

A soldier who stands shoots high, so duck. One who kneels shoots low, so jump. A finger can also slide from a side to the top. On the stolen drone, the top climbs and the bottom dives.

Your first game starts with a lesson: one move at a time, with rings where your thumb goes or a light on the watch's edge beside the button. It goes on when you've made the move, and BACK skips it. In the first mission DUCK! and JUMP! appear while a round is still on its way, and **Controls** in the pause menu shows every control where it is on the watch, with a picture of what it does. **How to play** in the menu repeats the lesson, then leaves you to try everything.

To play it in a browser, export it as a web page:

```sh
mj web . out/play.html --build --release
```

`web.json` holds the page's title, colours, control labels and keys. On a computer, W A S D is the thumb on the screen (jump, left, duck, right, and W with D jumps right), J fires, K throws a grenade and L swaps weapon.

Dash has six parcels of health and three lives. Falling down a hole costs a parcel and puts him back where he last stood. Kills in quick succession raise a multiplier, up to 8. The five-round rifle never runs out, and the other four weapons are picked up along the way: a spreadsheet (spread gun), a laser pointer, a hot take (flamethrower) and push notifications (rockets). Finishing a level pays extra for time, health and taking no hits. The eight best scores keep their initials.

| Mission | Where | How you travel | Boss |
| --- | --- | --- | --- |
| Pier Pressure | Pier, loading dock, foundry, tank yard | Over containers and catwalks | Terms & Conditions, a tank on legs |
| Track & Trace | A night train in the snow | Along the roofs, over the gaps between wagons | Next Day Air, a cargo hexacopter |
| Temple Runtime | A jungle temple full of servers | Down flooded stairs and across a waterfall | Python, a very large python |
| Elevator Pitch | A skyscraper in the rain | Straight up, by lift and ledge | Streak Free, a window-cleaning spider |
| Head in the Cloud | M.U.M.'s floating depot | On a stolen drone, then on foot | M.U.M., in five moods |

Free the interns. Spare the cat.

Leave the title alone and the game plays itself. On the title, DOWN starts a demo and UP moves on to the next mission's.

## Replays

The game records each level you play. **Replays** in the menu plays the last run of each level back, START fast-forwards at four times the speed, and BACK stops.

A tape holds the inputs, not the pictures. A frame is one byte, its length in milliseconds, plus one or two more when the buttons or the finger changed. The rules in `World.update` read only those bytes and one seeded random generator, so playing them back plays the level again. Smoke, sparks, scrap and peanuts draw from a second generator, because how many appear depends on the frame rate. A two-minute level takes about 5 KB. Tapes are kept in `Application.Storage`, up to 24 KB a level.

To check it, a test build recorded the autopilot through all five levels in `mj` and played each tape back. The clock, score, position, health, lives and ammunition at the end were the same for every level.

## Normal maps out of palettes

A watch app can't run a shader, but it can change a bitmap's palette in one call. So each pixel's 8-bit index names a *material*: its colour at night, the firelight it reflects, and one of 32 directions its surface faces. `art/bake.py` picks the 255 materials for each set of art with k-means.

To light a bitmap from the left, `Book.palette` works out all 255 colours for a light on the left, and `setPalette` swaps them in. The palettes for 9 directions and 5 strengths are made while the loading bar is up. During play, relighting a 128 × 152 piece of level is one `setPalette`, however many pixels it has.

- **The level** is a grid of these pieces. Their edges are dithered into each other, so a lit piece doesn't end in a hard line.
- **Soldiers, drones, barrels and smoke** keep a buffer for each light, because several can share the screen with different lights. The hero and the bosses change palette instead.
- **Shadows** are soft bitmaps. Strong firelight picks one that stretches away from it.
- The lowest bits of each palette colour hold its index. RGB565 drops them, but they keep any two colours from being equal, which would merge their materials.

## Camera zoom

Each mission opens close on Dash and pulls back. The camera jumps in when a boss blows up, and closes on Dash when the level ends. While it is close, the frame is drawn into a full-screen 16-bit buffer and `drawBitmap2` scales that onto the screen. The buffer takes 436 KB of the graphics pool, so it exists only during a zoom. If it doesn't fit, the game skips the zoom.

## Keeping it quick

`mj` predicts these times for the release build on the fēnix 9 Pro 51 mm, firmware 8.26, over 200 frames of the autopilot's run. They haven't been checked on the watch. A finger that slides costs more, because the watch charges for each move of it. On the title, `press up` once for each mission after the first, then `press down; wait N; frames 200`.

| Scene | Script | fps | p50 | p95 |
| --- | --- | --- | --- | --- |
| Loading dock | mission 1, 14s | 27.9 | 33.9 ms | 70.5 ms |
| Foundry | mission 1, 24s | 21.6 | 43.1 ms | 79.0 ms |
| Train, rear wagons | mission 2, 16s | 30.8 | 30.8 ms | 50.7 ms |
| Train, further on | mission 2, 24s | 42.9 | 23.0 ms | 24.6 ms |
| Temple, server hall | mission 3, 16s | 42.8 | 23.3 ms | 24.1 ms |
| Temple, the gorge | mission 3, 52s | 43.4 | 22.6 ms | 23.9 ms |
| Tower, the street | mission 4, 30s | 33.5 | 26.4 ms | 39.8 ms |
| Cloud, drone ride | mission 5, 16s | 28.7 | 31.9 ms | 55.7 ms |
| M.U.M. | mission 5, 75s | 27.0 | 35.6 ms | 49.1 ms |

- The scenery is drawn before the game logic runs, followed by 13 tiny circles. The circles fill the GPU's command list, so the GPU starts on the scenery while the code is still busy (`Stage.submit`). In `mj` this costs 2 ms and saves 8. **It is untested on the watch.**
- Smoke, sparks, scrap and packing peanuts are never moved. Each remembers where, when and how fast it started, and drawing works out where it is now. When frames get long, fewer are made.
- A bullet knows its target and arrival time when it is fired, so bullets in flight are never tested against enemies.
- The level is relit every other frame.
- A level and its enemies are loaded when it starts and released before the next full-screen picture. The art locked in the 8 MB graphics pool stays at 82% or less, because a watch restarted when 85% was locked.
- A silent clip plays when nothing else has for 1.5 seconds. Starting a sound after a longer silence froze a frame for 267 ms in `mj`.

## Build

The game is built, run and timed with [monkeyjump](https://github.com/sbrown345/monkeyjump)'s `mj`. It needs commit `24214f6` or later, for the `keys` in `web.json`.

```sh
mj build . --release
mj run . "wait 5s; press down; wait 20s; shot out/pier.png"
MJ=path/to/monkeyjump bun test --timeout 30000
```

One test drops Dash down every column of every gap and checks he lands back on firm ground. The other plays with a simulated finger and buttons. Without `MJ` it uses the checkout that `mj` is linked to.

## Rebuild the art

The finished art and sounds are checked in under `resources/`, and the generated sheets they come from are in `art/sheets/`. [art/sheets/RULES.md](art/sheets/RULES.md) is the brief every sheet was drawn to, so a new one matches.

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
