# Notes for agents working on Sorry We Missed You

Sorry We Missed You is a Connect IQ game for the fēnix 9 Pro, with one mission on the fēnix 7X. Both are built from this branch: `(:roomy)` code is the 9 Pro's, `(:tight)` the 7X's. README.md explains how it works and how to build it.

- Follow monkeyjump's `skills/monkeyjump/` when you build, debug, speed up or push it.
- Run `bun test --timeout 30000` before saying a change is done, then play the change in `mj` and look at the screenshots.
- Timings from `mj` are predictions. Give the firmware, build and script with each one, and say the game hasn't run on the watch until it has.
- A rule in `World.update` may read only the frame's inputs and the seeded random generator. Anything else breaks replays.
- All art and names must be original. Don't copy characters, vehicles, logos or sounds from another game.
- Keep keys, local paths and Garmin's files out of the repo.
