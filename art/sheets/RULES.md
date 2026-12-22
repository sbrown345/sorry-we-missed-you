# Rules for every generated sprite sheet

Match the sheets already here, and give hero_run.png, hero_act.png, soldier_act.png, trooper.png, boss.png and props.png to the image tool as references for style and characters. [The README](../../README.md) has the story.

- Use your built-in image generation tool, not code drawing, SVG or PIL shapes. Write only into art/sheets/.
- Flat pure magenta #FF00FF background and nothing else: no ground, no cast shadow, no text, no labels, no grid lines, no frames.
- One row (or the rows stated) of items, evenly spaced in equal-width cells, clear magenta between them so a script can cut by columns. Nothing touches its neighbour or the image edge.
- Same scale and same character within a sheet. Feet on the same baseline unless in the air.
- Crisp detailed 16-bit arcade pixel art, chunky readable silhouettes, dark 1px outline, cartoon-military with personality. Shown small, so bold shapes beat fine detail.
- LIGHTING: even, soft, frontal, neutral white. No side light, rim light, coloured light or glow, because the game relights everything. Mid-to-bright local colours.
- Strict side view unless stated. The hero faces RIGHT, enemies face LEFT.
- Original designs. No existing game's characters, no real brands, logos, flags or insignia, no gore, no readable text.
- Look at each result. Regenerate a sheet with a wrong count, touching items, wrong facing or a non-magenta background. Two or three tries, then keep the best.
- Report per file: pixel size, item count, anything off.
- M.U.M.'s soldiers copy soldier_model.png. Two straight strips of orange tape, corner to corner, make one big X on the front of the body, and the belt crosses exactly over the middle. Each strip carries on in the same line below the belt.
