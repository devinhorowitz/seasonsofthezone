# Future possibilities

Ideas looked at and set aside for now, with why and what each would take.

## Melancholy Weathers: the rest

Melancholy Weathers, by PIPNIK, is a weather overhaul with its own weather manager, skies and
lighting, and Shrike's Dark Signal soundscape rebuilt for it (DSSO Melancholy). It takes the
place of Atmospherics. This mod reads its plan, tips its odds, holds its skies on the marked
days and leaves its light alone; the README's
[With Melancholy Weathers](README.md#with-melancholy-weathers) says how the two meet.

**What is left,** from a review of 1.2 (December 2026):

- **A look for each season.** The seasons' colors were tuned over Atmospherics. Melancholy uses
  `r2_tonemap_lowlum` as its brightness setting and has light of its own, so it needs season
  values of its own, judged on a slate of its skies.
- **Seasonal LUTs and dry winters.** Its LUT and its weathers are all rights reserved, with no
  changed copies allowed even for a player's own use, so both need PIPNIK's permission first.
- **Sound:** a cut list for DSSO Melancholy's ambience, which doesn't use Dark Signal
  Amplified's insect and bird names.
- **Winters:** Melancholy has no snow, so the winters are bare, dead textures without falling
  snow.

## VAsgen's Falling Stars

VAsgen's Falling Stars, by vasgen9769 (ModDB), adds starry-night weathers with shooting
stars, and an aurora. BamaWater suggested it in ROMEO's Seasons thread (2026-10-31): the
aurora's chance by season, meteor showers by date, and a place among the recommended mods.

**Why not yet:** its aurora is built from 32 alife objects, so a save made while one shows
keeps them, and removing the addon can then break that save. It is never a seasonal mod:
it stays on all year, and Seasons would only set what it exposes.

**What it would take,** from a review of v0.8 (November 2026):

- **A bridge script,** active only when the addon is there, like the INVERNO and RTZ bridges,
  with an MCM switch.
- **Shooting stars by season:** set `vasgen_nightsky_weathers.CHANCE.clear`/`.partly` (0.40 a
  night) from a table of Seasons' at each apply. Both are module globals.
- **Meteor showers by date:** on the peak nights of the seven yearly showers (Quadrantids,
  Lyrids, Eta Aquariids, Perseids, Orionids, Leonids, Geminids), raise that chance near 1.0
  and add a fast profile to `vasgen_nightsky_stars.PROFILES` and `PROFILE_WEIGHTS`. Never
  touch `COLORS`: a particle name without its file is a hard fatal. A PDA message and a
  "Coming up" line on The Year would fit the marked days.
- **The aurora by season:** its `CHANCE` is a file local. Ask the author to make it a module
  global, rather than reaching it through `debug` upvalues.
- **For the author:** remove the NumPad 7 debug key v0.8 still ships, and build the aurora
  without alife objects if the engine allows it.
- **Unaffected today:** it keeps the cycle and swaps only the preset, so the weather
  messages, the Forecast page, marked days' held skies and No Rain in Winter don't change.
  None of its files is in another mod, so MO2's order doesn't matter.

## The launcher tools in Rust

`play.bat` and `configure.bat` run about 21,500 lines of Python, so every player needs Python
3.8 or later, and some need a package or two. One program in their place would end that.

**Why not yet:** it is the largest job this repo could take on. The setup is a Python file
that the tools run, the window is tkinter, Real Time Zone plugs in with a Python script, and
42 test files import the Python directly. Nobody has counted how many players Python has
stopped, or timed a launch.

**What it would take,** from a review of 2.16.1 (December 2026): [RUST-PLAN.md](RUST-PLAN.md)
has the gains, the costs, three cheaper routes to try first, what to find out before
deciding, and an order of work.
