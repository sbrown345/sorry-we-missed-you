<div align="center">

# Sorry We Missed You

**He Was In All Day**

<img src="assets/play.webp" width="330" alt="Dash fights cardboard soldiers on a pier, a snowy train, a jungle temple, a skyscraper and a floating depot. Each explosion lights up the walls around it.">

A run-and-gun for the Garmin fēnix 9 Pro where every explosion relights the level.

**[▶ Play it in your browser](https://sbrown345.github.io/watch-games/sorry-we-missed-you/)** · [Watch the clip](assets/clip.mp4) (49 s, with sound) · [How the graphics work](#how-the-graphics-work)

</div>

Sgt. Dash Flint waited in all day for a parcel. The card says "Sorry we missed you".

The delivery network is run by M.U.M., a very polite machine who has noticed that people slow her down. So Dash goes to collect it in person, in his dressing gown and bunny slippers. Her soldiers are parcels, taped together out of cardboard boxes, and they spill packing peanuts when he hits them. Her world is lit by cold blue LEDs. He wears blue-light-blocking glasses.

Free the interns. Spare the cat.

## The missions

| | Mission | How you travel | Boss |
| --- | --- | --- | --- |
| <img src="assets/mission-pier.webp" width="150" alt="Explosions at the loading dock"> | **Pier Pressure**<br>A pier, a loading dock, a foundry and a tank yard | Over containers and catwalks | Terms & Conditions, a tank on legs |
| <img src="assets/mission-train.webp" width="150" alt="A laser fight on the roof of the quiet coach"> | **Track & Trace**<br>A night train in the snow | Along the roofs, over the gaps between wagons | Next Day Air, a cargo hexacopter |
| <img src="assets/mission-temple.webp" width="150" alt="Python, a mechanical snake, in the temple"> | **Temple Runtime**<br>A jungle temple full of servers | Down flooded stairs and across a waterfall | Python, a very large python |
| <img src="assets/mission-tower.webp" width="150" alt="Streak Free, a spider robot, hangs over Dash"> | **Elevator Pitch**<br>A skyscraper in the rain | Straight up, by lift and ledge | Streak Free, a window-cleaning spider |
| <img src="assets/mission-cloud.webp" width="150" alt="Dash rides a drone over the clouds at night"> | **Head in the Cloud**<br>M.U.M.'s floating depot | On a stolen drone, then on foot | M.U.M., in five moods |

## Play

<img src="assets/controls.webp" align="right" width="240" alt="The Controls screen: guns round the top and sides, a grenade in each bottom corner, Dash ducking at the bottom, and the SWAP and PAUSE buttons.">

Dash runs and jumps by himself. You tap where you want him to shoot.

| Control | Action |
| --- | --- |
| Tap the screen | Shoot there. Hold to keep firing |
| Tap a bottom corner | Throw a grenade that way |
| Tap the bottom | Dodge: he ducks under a high shot and hops over a low one |
| UP | Shoot straight ahead. Hold to keep firing |
| DOWN | Grenade |
| START | Swap weapon |
| BACK | Pause |

In a browser, click where you want him to shoot. Or use the keys: W, A and D shoot up, left and right, and two together shoot halfway between. S dodges, J shoots ahead, K throws a grenade and L swaps weapon.

- The first mission points out when to shoot, dodge and throw. **How to play** in the menu and **Controls** in the pause menu show the controls.
- An enemy near the bottom of the screen can still be shot: tap right on him.
- The title, menus, story and results take taps too, so you never need a button.
- Tap, don't slide. A sliding finger slows the watch down.
- Dash has six parcels of health and three lives. Falling down a hole costs a parcel.
- The rifle never runs out. The other weapons are picked up along the way: a spreadsheet (spread gun), a laser pointer, a hot take (flamethrower) and push notifications (rockets).
- Quick kills raise a multiplier, up to 8.
- On the stolen drone, a tap on the bottom switches between flying high and flying low.
- **Replays** plays back your last run of each level. Leave the title alone and the game plays itself.

## How the graphics work

The watch can draw flat pictures quickly. It has no 3D and no shaders, and an app can't work out a colour for each pixel in time. So the lighting is worked out before the game ships, and stored in a form the watch can finish with one call.

### 1. Build each level in 3D

![The pier level open in Blender, a long row of buildings, tanks and pipes.](assets/blender.jpg)

Each level is a Blender model, built by a script in [`art/levels`](art/levels). The pier has 957 objects and the temple 3,972.

![The other four levels as 3D models, seen from an angle: the train, the temple, the tower and the cloud depot.](assets/models.jpg)

### 2. Keep more than the picture

A normal render bakes the light in, so nothing could change it later. These renders also save what each surface is and which way it faces.

![The same wall five times: its own colours, the night render, which way each part faces, the version on the watch, and the watch version lit from the left.](assets/materials.png)

[`art/bake.py`](art/bake.py) boils all that down to 255 *materials* for each half of a level. Each one is a colour at night, the firelight it reflects, and one of 32 directions to face. A pixel of the level holds no colour at all, only the number of its material.

### 3. Relight it by swapping the palette

![A light circles a wall with crates and a shutter. The bitmap of numbers stays the same, the palette's colours change, and the wall looks lit from each side in turn.](assets/relight.webp)

When something blows up to the left of a wall, the game picks the 255 colours those materials have with a fire on the left, and hands them to the watch with `setPalette`. The brick edges, the ribs of the shutter and the crates all catch the light on the correct side, and no pixel was touched. It costs one call for each piece of the level near the blast.

The colours for 9 light directions and 5 strengths are worked out while the level loads.

### 4. Stack it up

![A frame of the game pulled apart in 3D, from the sky at the back to the score at the front, beside four steps of it being drawn.](assets/frame.png)

This is one frame in [monkeyjump](https://github.com/sbrown345/monkeyjump)'s DevTools, pulled apart into its 75 draw calls. Soldiers, barrels and smoke are lit the same way as the level. Shadows are soft bitmaps, and strong firelight picks one that stretches away from it.

The sprites and story pictures were generated with Codex, then baked into materials like the levels.

**[More on how it works](docs/how-it-works.md):** the camera zoom, the frame rates, how a two-minute replay fits in 5 KB, and how to rebuild the art.

## Build

The game is built, run and timed with [monkeyjump](https://github.com/sbrown345/monkeyjump)'s `mj`. It needs commit `a0c8d78` or later, for the `highlight` in `web.json`.

```sh
mj build . --release
mj run bin/release/MissedYou.prg "wait 5s; press down; wait 20s; shot out/pier.png"
MJ=path/to/monkeyjump bun test --timeout 30000
```

One test drops Dash down every column of every gap and checks he lands back on firm ground. Another plays with a simulated finger and buttons, and a third checks that every mission leaves room in the graphics pool. Without `MJ` it uses the checkout that `mj` is linked to.

To make the browser version, which `web.json` describes:

```sh
mj web . out/play.html --build --release
```

The same code builds for the fēnix 7X, where it plays one mission, Track & Trace, with beeps for sound:

```sh
mj build . --release --device fenix7x --out bin/fenix7x/MissedYou.prg
```

`release.jungle` and `monkey.jungle` give that watch its own art, `resources-fenix7x/`, and leave out the code marked `(:roomy)`. The fēnix 9 Pro leaves out `(:tight)`. `bun art/fenix7x/bake.ts` makes the 7X's art from the 9 Pro's. On a real fēnix 7X (firmware 22.06) the debug build averages 18 fps in the boss fight.

To see how the game works while you play, run `mj web . out/debug.html --build --debug` and open DevTools. Its Mission, Taps, Enemies and Light tabs show the whole level, what a tap on each part of the screen would do, who shoots next, and how a blast lights the walls.

## Credits

The music and most of the sounds are synthesised by the scripts in `art/`. The meow is [a real cat](https://opengameart.org/content/meow), recorded by IgnasD (CC0). The code is under the [MIT licence](LICENSE).
