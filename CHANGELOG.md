# Changelog

## 2.17.0 — 2026-12-31

- **Other mods can read the real snow depth.** `play.bat` fetches how deep the snow lies at your
  weather place along with the temperature, and `sotz_api.snow_depth()` gives it by the hour. A
  mod that draws lying snow can let it decide how much sticks. Nothing looks different without
  one, and how often it snows doesn't change.
- **Your snow mods can follow the real snow.** With **Snow mods follow the real snow** on, on
  MCM's Main page, `play.bat` has deep winter's mods on while snow really lies, any day of the
  three winters, and winter's on in a deep winter without any. 2 cm over the day count as lying,
  and under 1 cm it is gone. The season's name, colors, sound and grass, and how often it snows,
  stay with the date. Off by default.

## 2.16.2 — 2026-12-30

- **The Forecast page and the weather messages follow the sky you see.** On GAMMA's weather
  manager they named the next sky up to two game hours before it came. In those two hours the
  page names the one to come.
- **Emissions or psi storms off in the game's options say so.** The page counted down to one that
  never came, with the alarm. It says "switched off" now.
- **A layer switched off in MCM lets go of the season's values.** Now and then it kept them.
- **Every launch is faster.** On a list of 976 mods with Aydin's grass, `play.bat`'s main step
  takes about 1.2 seconds, not 3.3. Texture sets are checked several files at a time, and the
  check for particles and textures the game won't have does less over again.
- **Faster still after your mod list changes.** The check for mods that win each other's files
  took 10 seconds or more on that list, and takes under half a second.
- **A failed weather fetch says why,** in the error's own words, not only its kind. A proxy
  address nothing can connect through, like one whose port isn't a number, no longer stops the
  weather: it is fetched without the proxy. One that doesn't answer is named as the thing to check.
- **The last twenty setups are kept.** Each save of `configure.bat` or a command keeps the setup
  it replaces in `_tools\seasons_config-backups`, with the day and time in its name, so you can go
  back further than one save. `seasons_config.py.bak` is still the one before the last save.
- **A name with a single `"` in it no longer stops the game.** One in a season's, spell's or
  place's name, or in an MCM value, stopped the engine as the game started. `configure.bat` and
  `play.bat` name it now, and nothing is written.
- **`configure.bat` no longer loses a setup without mods.** With only MCM settings, LUTs, accents
  or `KEEP_ORDER` set, it opened to the first run's steps, and Save at the end lost them.
- **A read-only `axr_options.ltx` no longer stops `play.bat`** halfway. It leaves the file, says so
  and goes on.
- **Your own grass density is safer.** The file that remembers it, and a preset saved over an old
  one, are put in place whole.
- **The setup's summary names your own period,** and its mods, when one runs today.
- **The interface guide has new pictures** of MCM's Main and Winter pages and of the Forecast page.

## 2.16.1 — 2026-12-25

- **MCM's texts match the mod.** The Season option's Automatic says it follows the calendar, on
  the real clock or the game's. The exact forecast covers Melancholy Weathers' plan, and PDA
  notifications covers the messages about the weather turning. INVERNO's cold bites at -10 °C or
  below, not only below it. The same in English and Russian.
- **`configure.py --help` lists `dice`, `inverno` and `order`,** which already worked.
- **Two unused icons are out,** 1.6 MB once installed.
- **The README says how to set up on ROMEO,** and the README and guides are up to date and easier
  to read.

## 2.16.0 — 2026-12-24

- **The temperature is the real one, hour by hour.** The game's 14:00 now reads the real 14:00
  of today at your weather place. Before, only the day's high and low were real: the hours
  between were modeled, and the game's sky moved them by up to 3.5 °C. A day without a reading
  is still modeled, and only there does a storm read colder.
- **INVERNO's cold comes and goes by itself.** It takes that same number, so INVERNO's own rule
  bites when the real air is at -10 °C or below, and lets go as it warms.
- **One snowfall.** With INVERNO's survival system beside the older snowfall addon this mod
  patches, only the addon's snow falls. There is nothing to turn off by hand. INVERNO 1.11
  keeps its own.
- **INVERNO's thermometer goes with the frost.** The build for Atmospherics shows it on days
  that freeze and while you're still cold. INVERNO's key brings it up on any other day.

## 2.15.0 — 2026-12-24

- **Works with Melancholy Weathers.** PIPNIK's weather overhaul takes Atmospherics' place.
  With it in, **Weather odds follow the season** tips its odds, the Forecast page reads its
  plan, which runs to 04:00, and the marked days hold their skies. Its light is its own, so
  the season's color, foliage, fog, wind and wetness stay off until you turn on **The season's
  light over Melancholy's** on MCM's Main page. Its license allows no changed copies, so No
  Rain in Winter leaves its rain in, and no seasonal LUT is built on its own. See the README's
  [With Melancholy Weathers](README.md#with-melancholy-weathers).
- **Seasons and INVERNO 1.11, on video.** The README links a 1:27 video of INVERNO 1.11
  following this mod's season: snow building up and melting, puddles freezing, and frost
  on the visor.

## 2.14.1 — 2026-12-23

- **The game keeps its compiled shaders between starts.** Listing the color grade presets in
  `appdata/` made the game forget the shaders saved there, so it compiled them again. With
  upscaling on, that was most of them at every start, and in one test it added 28 seconds to
  the loading. A preset you copy into `appdata/` while the game is running now shows up after
  a restart.

## 2.14.0 — 2026-12-22

For LUT packs that stack several LUTs in one file.

- **A season can take one LUT from an all-in-one pack.** Seasonal LUTs used to refuse a file
  that holds more than one. Each LUT in it is now in the list, by the name its pack gives it
  or by its number, in `configure.bat` and in `configure.py lut`. The README suggests one of
  iamfuzzeh's Amateur Hour LUTs for each season. LUTs already set stay as they are.

## 2.13.1 — 2026-12-22

For INVERNO's two December 2026 builds: 1.11, the full version, which needs Atmospherics off,
and the one for Atmospherics.

- **INVERNO 1.11 follows the season.** 2.13.0 gave it autumn's colors in spring and spring's
  in late winter, and took the rain out of autumn. Each season now has the 1.11 season that
  matches it, and 1.11's own picture settings change with it. The build for Atmospherics
  looks the same as before; only the day the AI and the lights go by is 90 minutes longer in
  autumn and 90 minutes shorter in late winter.
- **The log stays quiet with INVERNO's December builds.** In the winters, 2.13.0 asked them
  on every frame for a fog option they no longer have, and MCM wrote a line to the log each
  time.
- **Set up INVERNO says which INVERNO it takes.** Given one that comes with an installer, it
  now names it, says which one it does set up, and leaves the other to MO2. In the console it
  passes over such an archive when an older one in the downloads folder can be set up.
- **The README covers INVERNO 1.11**: how to run it with this mod, and which seasonal mods to
  take off the calendar.

## 2.13.0 — 2026-12-22

For G.A.M.M.A. 0.9.5.1 and INVERNO's December 2026 build.

- **Set up INVERNO in one step.** `configure.bat`'s Seasonal mods step has **Set up
  INVERNO...**, and the console `py _tools\configure.py inverno`. They take INVERNO's archive
  from MO2's downloads folder and unpack it into three mods:
  - **INVERNO (all year)**: its survival system. `play.bat` turns it on at the next launch,
    once.
  - **INVERNO Winter (seasonal)**: its look and ambience, on the calendar in the three
    winters.
  - **INVERNO Snow Steps (seasonal)**: its step sounds, on the calendar in deep winter.

  Older builds' weathers, cloud and terrain shaders and puddle header are left out. This
  replaces the README's hand split, which is still there.
- **INVERNO's December build follows the season.** That build is winter only. Kept on all
  year, it took the rain and the distant storms out of summer and gave the AI and lights a
  winter day. Its season is now this mod's: summer rains and has long days, spring and autumn
  are cold only below freezing, and the winters stay dry with short days. The Season Preset
  below is for the November update and Fabio's scripts for RC 1.2; the December build has no
  preset.
- **The grade's neutral is G.A.M.M.A. 0.9.5.1's.** 0.9.5.1 retuned `Atmos_Neutral` and loads it
  by default; the old `Atmos_Summer` and `Atmos_Winter` are gone. `Seasons_Neutral`, the grade
  the mod restores when color and light is off and the one a season blends toward below full
  intensity, is now 0.9.5.1's `Atmos_Neutral`. The seasons' own grades are unchanged.
- **A particle no mod has stops the launch.** A script made for another version of its mod
  can make a particle the game doesn't have, a fatal error as the save loads. INVERNO RC 1.2's
  scripts over an older INVERNO did, with `inverno\snow_dust`. `play.bat` now names the
  script and stops, when it can read the game's particle list. It also reads particles made
  through a script's own helper, as INVERNO's `safe_particle` does, which the check had missed
  since INVERNO 1.09.11.
- **Snow steps and Oleh's NPC footsteps.** G.A.M.M.A. 0.9.5.1's Oleh's NPC Footstep Sounds
  gives NPCs eight steps on earth, dirt, sand and grass. The README says to copy a snow set's
  four as the other four, and to keep it above that mod.
- **A .7z opens without py7zr.** Python 3.15 came out before py7zr's compiled parts were
  built for it, so on 3.15 the setup's Install py7zr failed with "Failed building wheel for
  pyppmd", and upgrading pip didn't help. Every GAMMA folder has 7-Zip, shipped with GAMMA's
  own installer, and the setup now opens a `.7z` with it when py7zr isn't there: a texture
  set's archive, a LUT pack, and a mod installed from the setup. It doesn't ask for py7zr
  then. 7-Zip in Program Files or on PATH works too, and GAMMA's copy also unpacks a `.rar`
  for rarfile when neither WinRAR nor another 7-Zip is installed.
- **INVERNO's Season Preset follows the season.** INVERNO's November 2026 update has a Season
  Preset on its MCM page that sets its snow chances and indoor warmth, and no snow in
  summer. With **INVERNO follows the season** on, INVERNO now reads the preset of the season
  this mod runs: spring, summer and autumn their own, the three winters Winter, and a season
  of your own Winter when it has snow. Nothing is written to INVERNO's options, and the
  temperature stays this mod's. The README says to leave the update's new cloud shader out of
  the always-on survival copy.
- **A Year in the Zone, on video.** The README links a 2:41 video of the six seasons in
  Cordon: the same camera moves filmed in each, with the date running on the Zone's own
  calendar and each season's mods named as it arrives.
- **Foliage on Atmospherics RC8.** The README shows each season's leaf translucency beside
  RC8's new SSS24 default, in three Cordon views. The seasons' values stay: the sun tint
  scales the light, so they reach the leaves at about RC8's strength, and warmer.

## 2.12.4 — 2026-10-31

Fixes from a top-down bug sweep.

- **The grade goes back to neutral when the mod lets go of it.** Switching the atmosphere off
  at the main menu, then loading, kept the last season's grade, and user.ltx kept it too.
  Turning "Drive color and light" off during play never gave the grade back. Both now restore
  neutral once, and a grade of your own set after that is left alone.
- **The light follows a sleep.** On the game's clock, a sleep past a turn moved the PDA, the
  LUT and the snow within seconds, but the grade, fog, wind and wetness kept the old season
  for up to 10 minutes. They now follow within 5 seconds.
- **Every marked day opens with its transmission.** On the game's clock, a second marked day
  in one session had none. Moving Intensity no longer says the season "has settled", and a
  season that is off no longer logs a bad MCM path at every load.
- **The save check sees squads, look-only variants and smart terrains.** A seasonal mod that
  adds a squad, a variant of a monster or an artefact that only changes its look, or a smart
  terrain's spawns could be switched, and a save made while it was on then held objects
  that vanished. Such a mod now stays as it is, as one with new items does.
- **No Rain in Winter wins from the first winter launch.** It was made from last season's
  mod list, so a weather mod switched on for the winter won its rain for that launch. A
  weather copy cut short (a full disk) is now made again, a line ending in LF alone in a CRLF
  weather is dried too, and a missing No Rain mod is said to be made, not "changed".
- **A texture set whose files share a size and a time is staged.** robocopy skipped such a
  file, the check after it stopped the launch, and every launch after stopped the same way.
- **play.bat:**
  - It starts an MO2 entry whose name has a comma, a semicolon or an equals sign.
  - A mod set to win over one just installed is placed at once, not on the launch after.
  - A read-only user.ltx is left as it is: play.bat stopped at every grass change, and now
    says once that the grass stays as you set it.
  - Texture sets come from the downloads folder MO2 names, when it was moved.
  - The newest ten copies of MO2's list are kept, as for the other backups; copies made by
    hand are never touched.
  - With MO2 open, no dial is drawn, so "Nothing was changed" is true.
  - "Cold snap" added beside "Cold_snap" no longer takes its PDA message switch.
- **The settings editor:**
  - A broken LUT entry can be cleared or replaced, and `lut` lists it.
  - "on" and "off" typed for a text MCM option stay text.
  - Edit... then Save keeps an event's weeks, like `(1, 3)` or `(-2,)`.
  - A rename onto the name of a season or spell play.bat can't use is refused, instead of
    deleting it.
  - "Start a new one" on a read-only config says so instead of crashing.
  - A new event named like a broken one replaces it.
  - The preview reads a cp1251 config's Cyrillic mod names.
  - `list`, the summary and `preset save` see what play.bat refuses in WEATHER_PLACE and in
    tables set to None.
  - A name past its limit can be shortened with Backspace, here, in the guided setup and in
    the season and spell dialogs.
  - One CRLF line no longer turns a whole LF config CRLF.
- **The setup:**
  - "Today's weather there" shows today, not yesterday.
  - A FOMOD option that installs nothing ("None") can be picked, and a pick-at-most-one
    group has a "None of these".
  - A mod is built beside `mods\`, so closing the setup partway leaves nothing for MO2 to
    list; the window won't close while a mod installs, and Enter starts no second install.
  - An untouched translation is updated rather than merged, and an edited one isn't merged
    again every run.
  - A tools update and the step that sets play.bat's MO2 entry wait out a virus scanner, and
    an update that can't finish changes nothing.
  - The snowfall patch keeps a cp1251 ellipsis in a comment, and finds the mods folder when
    double-clicked in the mod's own `patches` folder.
- **The PDA app:**
  - The LIMITED tier's blowout and psi `fraction` follows the frequency option, as the
    CLEARED tier's does: "8 to 16 hours" of a 48-hour psi storm reads 0.25, not 0.50.
  - The app key waits while the inventory, trade, loot or a talk is up, or a window that
    takes typing.
  - Mod App Creator's tile icon follows the season, the save's after a load.
  - The Year shows no spells heading without rows, and says "and N more".

## 2.12.3 — 2026-10-31

- **The real weather's hours cover the night the clock goes back.** `play.bat` writes
  `[hourly]` for the next 24 hours on the PC's clock. The night the clock went back an hour,
  it stopped after 24 real hours, so the last hour on the clock had no line, and Real Time
  Zone had no sky for it. It now reads the extra hour. The night the clock goes forward, the
  hour it skips still has no line.
- **The PDA app opens whichever way you like.** The README, the guides and MCM no longer
  read as if Mod App Creator were needed: the app opens from a tab of its own in the PDA,
  from Mod App Creator's tile, or on a key, and none needs another mod.

## 2.12.2 — 2026-10-28

- **The PDA's Tomorrow no longer repeats Today in the evening.** Where the place set in
  `configure.bat` is ahead of the PC's clock, its day turns first: at 6 PM in New York it is
  already tomorrow in Chornobyl. `play.bat` fetched the forecast from the place's today, so
  the PC's today had no row of its own, and the PDA showed the place's today as both. It now
  fetches the place's yesterday too; `[weather]` is still the place's today.
- **The anniversary artefacts survive an emission.** Back on a level after an emission on a
  marked day, the seed could run before Dynamic Anomalies refreshed the level, and the
  refresh cleared the seed with the level's other artefacts; the day was then spent for that
  level. The seed now waits for the refresh.
- **The PDA buttons this mod parks have see-through captions.** Seasons, like Mod App
  Creator, puts its PDA sections on buttons with no width past the end of the tab bar. A bar
  laid out by other code can still draw their captions: a player's showed such buttons piled
  at its end. Now they draw nothing; the PDA's title, which copies only the text, still reads.
- **`season.py status` reads Real Time Zone 1.0.7's own file by its place's day.** From
  1.0.7, RTZ dates the file by its place's clock and keeps the place's UTC offset beside the
  date; near midnight, status took the file for another day and named the wrong source.
- **The seasonal soundscape follows an update of its source in place.** Its files were
  rebuilt when the season, the source's name or the cuts changed. A soundscape mod updated in
  place, under the same name, kept its old presets on top until the season turned, and one
  naming a channel the update took out would stop the game as a level loads. The presets'
  names and bytes now count too.
- **A storage cleanup that moves the LUT packs leaves Seasonal LUT on.** The build made from
  them stands; only a change to a season's LUT waits for the pack to be back in MO2's
  downloads folder. Before, the mod went off at the next launch. The G.A.M.M.A. Debloater
  moves `downloads\` by default.
- **Rain for gameplay reaches Silencer Overheat.** With No Rain in Winter, a winter storm
  falls as snow, and the scripts that go by rain are told the rain it would have had. 8BitCat's
  Silencer Overheat reads rain to cool a hot suppressor and steam on it, and now it is told too.
- **README:** MSIG's ice switch covers spent casings from MSIG 2026.10 on; the second one is
  for older copies. From RTZ 1.0.6, rerun RTZ's `setup_rtz.bat` after each RTZ update.
- **INVERNO 1.09.11 snows in the winters only again.** INVERNO's October 25 build no longer
  reads its own snowfall and fog switches, which is where this mod held its snow to the
  winters, and even its clear sky keeps some fog and drifting snow, so it snowed in every
  season. The mod now holds INVERNO's snowfall itself: out of season what it draws fades
  out, its sky stays clear (a sky picked with INVERNO's new weather key stays picked), and
  the key does nothing. INVERNO's snowfall and fog switches, turned off on its page, hold
  again. Its freezing file loads a second copy of the snowfall file under another name,
  whose snow stays where the key was pressed; out of season that copy is stopped too. From
  BamaWater on the CLIKRΔD Discord.
- **Modded Exes 2026.6.21 or later.** That release was the first to check a shader's
  `#include` files against the game's shader cache, so a changed header rebuilds what it
  touches. The seasonal mods bring shader headers in and out (INVERNO's terrain and puddle
  headers), and Seasonal LUT writes the LUT header; older exes keep the shaders built from
  the old ones, which can turn the screen black or rainbow-colored. `play.bat` now reads the
  exes' version from the game's log and shows it in its report. On older exes it warns, and
  sets `appdata\shaders_cache\r4` aside, as `r4.stale`, when those files change, so the game
  builds it again. MCM's Main page shows the same warning in red, and the log at game start.

## 2.12.1 — 2026-10-24

- **`play.bat` stops before a launch the game would stop on as it starts.** The game reads
  every weather before the main menu, and a sun, thunderbolt collection or ambient that the
  `suns.ltx`, `thunderbolt_collections.ltx` or `ambients.ltx` it gets lacks stops it there
  (`Can't open section`). Once the season is staged, `play.bat` reads the weathers that win
  for such names. It says which weathers and mod name it, and which mod has it: off, or under
  another mod's copy of the file, and whether that copy's mod is seasonal. Then it stops
  before the launch. `season.py status` shows the same lines. From Ghoul on the GAMMA
  Discord: No Rain in Winter's copies named Weather Expansion's sun while the Expansion was
  off, and INVERNO's own `suns.ltx`, on for the winter, won over both mods that have it.
- **INVERNO's seasonal textures** (README): delete `gamedata\configs\environment` too. It
  holds INVERNO's own weathers and a `suns.ltx` without `sunset_sunrise` and
  `cloudy_dark_special`, which Atmospherics' and Weather Expansion's weathers name. Delete
  its `clouds.ps` and `deffer_impl_flat.ps` as well: the game's plain cloud shader turns
  IRADC's cloudy skies deep blue in winter, and the other is INVERNO's own terrain shader.
- **Keep my load order.** A box on `configure.bat`'s Seasonal mods step, and above the
  advanced editor's mod list, has `play.bat` leave MO2's load order as it is: it only turns
  mods on and off. A mod MO2 doesn't list yet still goes in once. A mod that is on and sits
  above the mod it wins over in MO2's left pane is named, with the fix, and `season.py
  status` checks the files in the order as it is. `configure.py order keep` and `order move`
  set it from a command prompt; in the config it is `KEEP_ORDER`. Asked for by Ghoul on the
  GAMMA Discord.

## 2.12.0 — 2026-10-24

- **A PDA tab of its own.** On Modded Exes 2026.7.31 or later, the Seasons app can have a tab
  in the PDA's tab bar, after the others, in place of its tile in Mod App Creator's launcher.
  **Seasons tab in the PDA**, under the app key on MCM's Main page, asks for it; it takes the
  tile's place a moment after you are back in the game, and turning it off brings the tile
  back. Without Mod App Creator, or when another mod's PDA tabs have taken the place of its
  Launcher tab, the tab is there either way, so the app has a way in from the PDA itself.
  With the tab, the pages have no Back, and Escape works as on the PDA's other tabs. The
  line at the top of MCM's Main page says which way in the app has.
- **Ice under your own feet** (README): the file for the ICE mod also takes away the water
  splash as you land, and jumps and landings are covered. With MovementSFX from oleh5230's
  GitHub, MSIG's ice patch follows deep winter; with GAMMA's bundled MovementSFX or Dark Signal
  Amplified Footsteps (ROMEO), hard-surface sounds go in the ICE mod's folder under the water
  names. From BamaWater on ROMEO.
- **Fixes from a bug sweep.**
  - **The PDA's tab bar on the Seasons pages.** Since 2.3.0 the mod never found the tab bar,
    so The Year and Forecast showed without it or their caption, and the safety net for
    another mod's tab bar (the parked Launcher, MCM's line, the automatic tab) never ran. It
    now reads the bar with Modded Exes' own XML calls, and the tests run against the game's
    DXML.
  - **Held skies hold on GAMMA's weather.** On the base game's weather, which GAMMA uses, a
    remembrance day's clear sky or an anniversary's storm left its cycle for part of the day
    and blended to cloudy for an hour each time.
  - **Turning a PDA tab on or off keeps your page.** Switching the Seasons tab, or Arsenal's,
    no longer moves the PDA off the other's page.
  - **LUT pack names on MCM's season page keep their spaces.** The Seasonal LUT is rebuilt
    once at the next launch.
  - **The read API at the main menu.** With no level loaded, `temperature()`, `weather()` and
    `blowout()` no longer reach for the weather and emission managers: `weather()` and
    `blowout()` are `nil`, and `temperature()` reads noon with no cycle.
  - **MO2 is seen running on any install path.** On a path with non-English letters, or
    through a junction, MO2 and the game read as closed, so the mod list and settings could
    be written under a running MO2.
  - **A weather mod's name in another alphabet** no longer stops every launch with No Rain
    in Winter.
  - **Turning the soundscape off** removes the generated one and disables it in MO2, and No
    Rain in Winter dropped from the setup is disabled, at the next launch.
  - **Files are written whole or not at all.** A disk error no longer leaves an empty setup,
    `modlist.txt`, `user.ltx` or soundscape file.
  - **Option folders that differ only by case** no longer stop every launch.
  - **A seasonal mod placed by another seasonal mod** lands in place on the first launch.
  - **Python 3.8 or later.** `play.bat` and the tools say so plainly; 3.7 crashed.
  - **`season.py status` with RTZ 1.0.3** says when the hours are a day old and what RTZ
    reads instead.
  - **The game clock's date** is read from MO2's `overwrite\appdata` too, whichever was
    written last.

## 2.11.1 — 2026-10-22

- **Real Time Zone 1.0.2.** RTZ now reads this mod's hours of the sky first. `season.py
  status` says so for RTZ 1.0.2 and later, and keeps its warnings about RTZ's own sample day
  for Ottawa for 1.0.0 and 1.0.1. The README says to update RTZ, and API.md says when
  `[hourly]` is a day old.

## 2.11.0 — 2026-10-21

- **Real Time Zone works with this mod out of the box.** DamageZedd's add-on runs the game's
  clock on real time and takes the sky from the real weather each hour.
  - **The sky's hours.** `play.bat` now fetches the next 24 hours of the sky with the day's
    weather, on your PC's clock, into `season_weather.ltx`'s `[hourly]`, which RTZ reads.
  - **`play.bat`** carries the line RTZ's setup would add, so the setup leaves the file
    alone, and an update of this mod keeps it working.
  - **`season.py status`** names the hours RTZ reads. It warns when that is RTZ's own sample
    file (a day for Ottawa) or another stale file, and says how to fix it.
  - **Remembrance days and anniversaries keep their sky.** RTZ's real weather stands aside
    while this mod holds the sky, instead of the two taking turns with it all day.
  - **MCM.** The weather line on the Main page names RTZ while it sets the sky.
- **Read API.** `sotz_api.weather_hold()` gives the sky this mod holds today, and
  `weather()` gains `held` and `driver`. API.md documents them and `[hourly]`.

## 2.10.2 — 2026-10-19

- **Accents leave a LUT pack as its author made it.** By default the seasons' accents now
  color only the seasons without a LUT pack, on the game's LUT; a season with a pack shows
  the pack as made, mixed by your percent. Accents on top of an authored grade can spoil it,
  say spring's greens on a pack that already pushes green. **Also on seasons with a LUT
  pack**, under the accents' box on `configure.bat`'s Seasons tab, puts them on the packs
  too, as do `configure.py accents --packs` and `SEASON_ACCENTS_ON_PACKS = True`;
  `configure.py accents` names the seasons it leaves out. A LUT pack's author raised it.
- **Preview the looks.** *The look of each season* has **Preview the looks...**: each
  season's LUT on a chart of everyday colors, through the game's LUT, through the season's
  pack as made, and through what the season gets, for the setup in the window, saved or not.
  **Use a screenshot...** shows one of yours. The preview reads each LUT as Screen Space
  Shaders' shader does. In English and Russian.

## 2.10.1 — 2026-10-19

- **The LUTs and accents are in reach.** In `configure.bat`'s advanced editor the Seasons tab
  was twice as tall as its window, and its last box, *The look of each season*, with the
  seasons' LUTs and accents, was cut off. The tab now scrolls. Over a dropdown or a spin box,
  the mouse wheel scrolls the page rather than changing the month, day, LUT or percent under
  it. The guided setup's seasons step now says where LUTs and accents are set, and its
  **LUTs and accents...** button opens the editor there. Its dial note no longer says Save
  offers Pillow for Polesia's dates: only a calendar or names of your own need it. In English
  and Russian. A player couldn't find where to pick their LUTs.

## 2.10.0 — 2026-10-18

- **Seasonal LUTs.** A season can grade the frame with a LUT from a pack you downloaded,
  such as Kumo's or Forester's, moved from the game's LUT toward it by a percent you
  pick: on `configure.bat`'s Seasons tab, under *The look of each season*, or with
  `configure.py lut`. `play.bat` builds a mod called `Seasonal LUT` from them and places
  it above the mod whose LUT the game uses. In the game each level's own LUT gives way to
  the season's mix of it, crossfading as the seasons turn: on G.A.M.M.A.'s own
  Atmospherics, whose levels use five LUTs of its seventeen, and on Atmospherics 2.69.
  Each season's MCM page names its LUT, and **The season's LUT** on the Main page turns
  them off. In English and Russian.
- **Seasonal accents.** Seasons' own color accents, built into each season's LUT: more
  color in spring's new leaves, more contrast under summer's sun, richer reds in autumn, a
  cold, muted winter, crisp blue-white snow in deep winter, and an earthy thaw. They leave
  black and white alone, need no LUT pack and no ReShade, stay off the HUD, and crossfade
  with the seasons. Tick **Seasons' own accents** under *The look of each season* on
  `configure.bat`'s Seasons tab, or run `configure.py accents on`. `SEASON_ACCENTS` in
  `seasons_config.py` takes a table of your own: saturation, contrast, a midtone tint, a
  gain and vibrance, as ReShade's SweetFX effects have them. Building them needs numpy,
  which saving offers to install. Each season's MCM page marks them. In English and
  Russian. They were tuned as ReShade presets in the game first.
- **Where a season's color grade preset is picked.** `configure.bat`'s Seasons tab and the
  guided setup now say that the mod sets each season's look in the game, and that a season
  takes its color grade from a `cfg_load` preset, such as Atmospherics' `Atmos_*` files,
  chosen under **Color grade preset** on its MCM page. In English and Russian. A player had
  looked for the presets in the setup window.
- **W.P.W.M.'s level weather, explained.** CONFIGURING.md now says how W.P.W.M.'s per-level
  weather settings meet the season's weather odds: a level's setting scales the season's
  tilt, an **Always** setting or one that leaves a sky out holds in every season, and the
  marked days' skies still win.

## 2.9.0 — 2026-10-17

- **Grass by the season.** The grass thins out in the cold. Each season's MCM page has
  **Grass this season (%)**, from 20 to 100: by default spring keeps 80, summer and autumn
  all of it, winter and late winter 60, and deep winter 40. A level reads the grass density
  as it loads, so `play.bat` sets `r__detail_density` in `user.ltx` before the game starts,
  to the nearest step the game has, and its report names the share and the value. It counts
  from the density in your video options, never makes the grass denser, and takes a density
  you set with the slider as your own. **Grass follows the season** on the Main page turns
  it off, and the next launch puts your own value back.

## 2.8.3 — 2026-10-17

- **Particles that would fall as squares are named.** `play.bat` already reads the scripts
  that make particles as a save loads; now it looks for those particles' textures too. A
  texture the game can't find crashes nothing, but the particles draw as squares where
  they play, as INVERNO's snowfall did for a player whose mod with its particles had no
  `db\addons\inverno_textures.db`. `play.bat` and `season.py status` name the script, the
  textures and the file to copy from a mod that is off, or say that no mod has them. It
  only warns: the launch goes ahead.

## 2.8.2 — 2026-10-17

- **Rain for gameplay reaches REDone Combat AI.** With No Rain in Winter, REDone's NPC
  sight and detection scripts (in ROMEO) still read a winter storm as dry: each keeps `level`
  in a local of its own, which the `level` Seasons gives a script never reached, though the
  log named them as reached. That local now gets it too, and REDone's `redone_ai_detection`
  joins the scripts that read the storm's rain. The log warns if a script's functions can't
  be told by their file.
- **Rain turning to sleet or snow.** When a wet sky's rain turns to sleet or snow, or back,
  the PDA says so in one line, "The rain is turning to sleet.", where it said "The rain has
  stopped. Sleet is falling." MCM's hover text for **PDA messages as the weather turns**
  now mentions the two-minute wait.

## 2.8.1 — 2026-10-17

- **The weather messages wait two minutes.** A new sky is told once it has held for two
  minutes, not one. Rain that stopped for six game minutes and came back still sent "The rain
  has stopped." and "Rain is setting in." a minute apart; now it says nothing.

## 2.8.0 — 2026-10-17

- **PDA messages as the weather turns.** A new switch on MCM's Main page, off as it ships:
  while you play, your PDA says when the sky changes, as it says when the season turns. Rain
  setting in, a storm breaking, easing or passing, the rain stopping and the sky clearing, fog
  rolling in; in the winters, snow, a snowstorm, sleet or a sleet storm, named as the Forecast
  page names them. A new sky is told once it has held for a minute, so a short pause in the
  rain says nothing. Nothing during an emission or a psi storm, underground, or for the
  weather a game loads under, and nothing on screen but the PDA message. **PDA
  notifications** and the Silence button quiet it with the rest.
- **README: five more mods for the winters.** *Mods that work well this way* now lists
  Winterized Zone's PDA maps, MIDWINTER AURORA's trees, Snow Asphalt, Winter Mutants and
  Fragger's winter main menu, each with the seasons and the mod it wins over, and what needs
  fixing first: Snow Asphalt's and Winter Mutants' textures have no mipmaps, and 33 of
  MIDWINTER AURORA's `.thm` files name bump maps that don't exist. The row for INVERNO's
  "Partly snowy textures" says which of its textures are leaf litter, and how to keep them
  out of the thaw.

## 2.7.4 — 2026-10-16

- **Sleet on the forecast.** Where the snowfall addon snows and the weather still rains, as in
  late winter, when No Rain in Winter is off, the PDA's forecast called it Snow. It now reads
  Sleet, and a storm Sleet storm, with icons and ribbon colors of their own; the odds read
  "Sleet or sleet storm". `sotz_api.weather().falls` is `"sleet"` then. With No Rain in
  Winter's dry weather it still reads Snow.

## 2.7.3 — 2026-10-16

- **A launch that would crash on a particle is stopped.** A script that makes particles
  outside its functions makes them as a save loads, and one the game doesn't have crashes
  it (`Particle effect or group doesn't exist`). INVERNO 1.09's snowfall does this: with its
  script in a mod on all year and its particles only in the seasonal one, every launch
  outside the winters crashed. Once the season is staged, `play.bat` now looks for particles
  such a script needs that only mods off for the launch have. It names the script, its mod
  and the particles, says to copy `gamedata\particles` into the mod with the script, and
  stops before the launch; `season.py status` says the same. With no loose `particles.xr`
  the game's own may have them, so it only warns.

## 2.7.2 — 2026-10-16

- **configure.bat takes the rain out.** The Seasonal mods step has *Rain in the winters*: a
  box, **Snow, not rain**, that makes No Rain in Winter as `configure.py rain --build` does,
  and takes it off again, so no command is needed. With MO2 or the game open, `play.bat`
  makes it at the next launch instead. The mod has its own row in the summary and the review,
  and the list of seasonal mods leaves it out.
- **README: running a command.** Where to open a Command Prompt so `py _tools\...` finds the
  tools (the GAMMA folder, not the user folder a Start-menu prompt opens in), and what
  `invalid choice` means: tools older than the command, updated from the mod's
  `configure.bat`.
- **README: which mod the ice-steps file is for.** *Ice under your own feet* now names Screen
  Space Shaders' ICE option, which GAMMA and ROMEO don't include, and says to skip the step
  without it: the file would only make your own steps in water sound like ice. It also says
  to make the `materials` folder, which the ICE option doesn't have.
- **README: keep only Partly snowy's textures.** INVERNO's "Partly snowy textures" ships more
  than its ground textures: footstep sounds and a `materials` file that take over the
  footsteps, and its own puddle shader header. One player's copy also held a script that
  `play.bat` wouldn't switch. Its row in the mod table now says to keep only
  `gamedata\textures`.

## 2.7.1 — 2026-10-16

- **Rain for gameplay in the winters.** With No Rain in Winter, scripts that use rain for
  gameplay read it as dry: NPCs saw as far in a storm, guns jammed no more, campfires burned
  on and the AI's rain conditions never held. Each copy now keeps the rain it took out, and
  those scripts alone read it back through `level.rain_factor()`, so the rain's sound and
  drops stay off. Useful Idiots' combat range, which NPC sight goes by in GAMMA, reads it
  too. Copies made by 2.7.0 are made again at the next launch.
- **The forecast says what falls.** Atmospherics calls its skies rain and storm all year. In
  the winters, while the patched snowfall addon snows, the PDA's forecast now reads them Snow
  and Snowstorm, with their own icons and colors; with No Rain in Winter and no snowfall, a
  rain sky reads Overcast, and a change to it from overcast isn't listed as one. The
  barometer still reads the pressure. `sotz_api.weather()` has `falls`: `"rain"`, `"snow"` or
  `"none"`; the cycle names stay Atmospherics'.
- **README: INVERNO with Glossy Puddles Overhaul.** INVERNO's puddle shader header crashes
  every winter load with Glossy Puddles Overhaul v2.1, which ROMEO ships, once INVERNO sits
  above it in MO2. The README says to delete that header and keep INVERNO's terrain header;
  LOAD-ORDER.md points there.

## 2.7.0 — 2026-10-15

- **Snow, not rain, in the winters.** The snowfall layer snows in the rain and storm
  weathers, and those weathers kept raining. `configure.py rain --build` makes **No Rain in
  Winter (seasonal)**: copies of every installed weather that rains, with the rain set to 0
  and nothing else changed, on in winter and deep winter. `play.bat` makes it again when one
  of those weathers changes, and keeps it above them in MO2. `configure.py rain` shows what
  it copies, and `rain --off` takes it off the calendar and disables it.
- **Fixed: no snow in weathers the snowfall addon doesn't know.** Weather Expansion's rain
  and storm weathers had none. The patched layer now gives such a weather the snow of
  others of its kind; run `apply_seasonal_snowfall.py` again to bring a patched copy up to
  date.

## 2.6.0 — 2026-10-15

- **INVERNO follows the season.** With Project INVERNO installed, MCM's Main page has
  **INVERNO follows the season**, on by default. INVERNO's snowfall and fog run only in the
  winters. With INVERNO's winter mechanics update, its temperature is this mod's, from the
  real weather, so its cold bites only on the coldest real nights; INVERNO 1.09 alone keeps
  its own temperatures, and its cold runs only on days that freeze. Nothing is written to
  INVERNO's options, and none of its files is shipped here.
- **Fixed in the docs: each save keeps its own quick-use slots.** A save made with a
  switched-off mod's item on a quick-use slot won't load, and editing `user.ltx` doesn't
  help, since the save puts its slots back. `docs/CONFIGURING.md` now says to load it with
  the mod on and put something else on that slot.
- **README:** *Trying a season*, and INVERNO's survival switch, on as it installs. The
  install guide suggests a desktop shortcut to `play.bat`.

## 2.5.0 — 2026-10-15

- **A seasonal mod that puts things into saves is left as it is.** A save keeps each object
  by its section's name. Once a mod with items is switched off, current Modded Exes delete
  its items as a save loads, older exes crash, and one on a quick-use slot stops every load
  with "Can't open section". INVERNO 1.09's base module is such a mod: its frozen drinks
  take the place of your water and beer, and its heating injector is in traders' stock and
  new games. `play.bat` now looks through each seasonal mod's files before it switches it:
  item sections, trade and loadout configs, spawns, scripts that create objects, and the
  file lists of its `.db` archives. A mod with any of them stays as it is in MO2, and
  `play.bat` and `season.py status` name the files. `"save_content": True` in its entry
  switches it anyway. `configure.py add` and `list`, the setup's Seasonal mods step, its
  dialog and Review, and the advanced editor say so too, and the MCM page leaves out the
  checkbox that couldn't switch it.
- **The warnings say what happens to a save**, in the setup and the docs, and
  `docs/CONFIGURING.md` says how to get one back: delete the item's quick-use slot line from
  `user.ltx`, or load the save with the mod on.
- **README: INVERNO 1.09's textures seasonal, its survival system on all year.** How to
  split the install, and how to gate the survival system by season with
  `configure.py mcm project_inverno/enable_inverno_mechanics`.

## 2.4.2 — 2026-10-11

- **Fixed: a load with a Seasons page open in its own window crashed the game.** Quickloading
  while The Year or Forecast was open on the app key crashed as the save came up: the load
  frees the window while the game still draws it. Both pages now close when the level goes.
- **Install with Claude Code.** `docs/INSTALL-WITH-CLAUDE.md` is the install written for
  Claude Code to follow, with the setup, updating and removing. It checks the download
  against GitHub's checksum, works with MO2 closed, asks before each change and keeps your
  setup. The README's Install section has the line to paste.
- **README:** Grizzly's CCon Overhaul joins *Mods that work well this way*: a standalone
  C Consciousness, installed once per season, with Overgrown grass for the warm seasons if you
  like.

## 2.4.1 — 2026-10-10

- **The setup window picks the soundscape's source.** In `configure.bat`, under **Texture
  sets and ambient sound**, **Ambient sound follows the season** has a list of the enabled
  mods with ambient sound files, highest in MO2 first. Picking Dark Signal Amplified there
  does what `configure.py sound` does, so no command line is needed. The line shows
  whenever you have such a mod, even with no source set yet.
- **The window says when another pack hides the soundscape.** Under the list, it names a
  pack above your pick that wins its files back, as `season.py status` does, and a source
  that isn't an enabled mod with ambient sound files is said in red.
- **Status points to the window.** When a pack hides the soundscape, `season.py status` and
  `play.bat` now say to pick it in `configure.bat`, as well as the command.

## 2.4.0 — 2026-10-10

- **Dark Signal Amplified's soundscape is gated by season.** Shrike's Dark Signal Amplified
  Soundscape, which ROMEO ships, names its insects `bugs_day`, `bugs_night` and
  `bugs_swamp`, and adds leaf rustle. The seasons now cut those too: the daytime insects
  from autumn, every insect from the winters, crickets from spring nights, and in winter,
  deep winter and late winter the rustle of leaves (`Foliage`, `foliage_lite`,
  `tree_lush`, `tree_small`), since bare trees don't rustle. Gusts through the trees,
  branch snaps and the crows stay. GAMMA's Dark Signal is cut as before.
- **`configure.py sound` picks the soundscape's source.** `sound` names the mod it is taken
  from and lists the enabled mods with ambient sound files; `sound "<mod>"` switches to one,
  and `sound --off` turns the layer off. Before, only a preset or an edit to
  `seasons_config.py` changed it.
- **Status says when another pack hides the soundscape.** The generated files sit directly
  above the source mod, so a pack installed above it, as ROMEO puts Dark Signal Amplified
  above GAMMA's Dark Signal, wins them back, and the seasons stopped reaching those places
  without a word. `season.py status` and `play.bat` now name the pack, how many files it
  wins, and the command that makes it the source.
- **A new source takes effect at the next launch.** The generated files record the source
  as well as the cuts, so switching it rebuilds them right away instead of when the season
  next turns.
- **The README has a section on ROMEO**: its soundscape, its color grade, its new-game date
  and the PDA app.

## 2.3.0 — 2026-10-07

- **The Seasons app opens on a key.** MCM's Main page has **Open the Seasons app**, unset
  until you pick a key. It opens The Year in a window of its own, drawn in the 2D PDA's
  frame; the switch moves to Forecast, and Escape, the key again or Back closes it. This way
  in needs no PDA tab and no Mod App Creator, and with the 3D PDA on, the window is sharper
  than the screen in hand.
- **Silence the mod's PDA messages.** MCM's Main page has **PDA notifications**, on as it
  ships. Off, the mod sends nothing to your PDA: not the report on loading in, the season
  turning in play, remembrance days, forecast access or your calendar's messages, whatever
  their own settings say. The app has the same setting as **Silence**, at the foot of both
  pages beside Back, lit while the messages are off. A message sent while they are off is
  dropped, not held for later. The on-screen announcement of a season change keeps its own
  setting.
- **The app names its version.** A line at the foot of both pages names the mod, its version
  and its author, so a screenshot of the app says which release it shows. The release build
  refuses a package where that version is not the tools' own.
- **Mods that ship their own PDA tab bar.** The bar is one file, `ui/pda_16.xml`, which Mod
  App Creator ships whole, and so do mods that add tabs of their own, such as INTERFECTOR's
  PDA Trading. The game uses one copy, so the other's tabs are gone: with MAC's, the other
  mod's tabs; with the other mod's, MAC's Launcher, and the Seasons tile with it. MCM's Main
  page now says when the Launcher tab is missing and the app needs its key. With MAC
  installed, the mod adds a hidden Launcher section to a bar without one, so MAC's own
  launcher key and the app's Back button still reach the launcher.
- **The PDA hook changes the tab bar and nothing else.** It added the app's two hidden
  sections to the first tab control in every PDA layout file, `ui/pda*.xml`, where it meant
  only the tab bar's two; the Relations page's layout has one, which it doesn't use. Now it
  changes `ui/pda.xml` and `ui/pda_16.xml` only, and only the tab control that holds the
  PDA's own sections.
- **The README links every mod in its list.** Each mod in *Mods that work well this way*
  links to its download, and the swamp fog has its name: Man I Love Fog, by Sickhowl.
  INVERNO's partly snowy ground, winter PDA maps and frozen grass for C-Consciousness are in
  the Google Drive folder its ModDB page links to. Flora Optimize is off the list: it came
  from one player's setup, and no source for it could be found.
- **The snowfall section says INVERNO 1.09 no longer includes the snowfall addon** the
  patch works on, and what 1.09's own snowfall brings: a cold-survival system with items of
  its own, which can tie a save to INVERNO once it is a seasonal mod.

## 2.2.0 — 2026-10-03

- **The dice can roll the season at launch.** MCM's Main page has **Roll the season at
  launch** and **Chance per launch**, and `configure.bat` sets the same on its Seasons step,
  in the advanced editor, and with `configure.py dice`. With the dice on, each launch
  through `play.bat` draws 1 to 100; at or under the chance, 25 by default, another season
  your calendar has on, picked at random, runs until the next launch: the light and the
  weather, the seasonal mods, texture sets and sound, and the PDA's message and MCM's Main
  page say so. At 100 every launch rolls. A pinned season is never rolled over, and a hit
  sets a spell's season aside, as a pin does. `sotz_api.season()` gives `rolled`.
- **The PDA's Year page shows what your setup is doing.** It heads with the season the
  world runs, and says why under the date: pinned, by the dice, or a spell and its last day,
  beside what the calendar reads. **Now** lists what is on today beyond the season, each to
  its last day: your seasons, events, periods and spells, the kinds of weather `play.bat`
  found, and a day the Zone marks. **Coming up** has the next of everything, soonest first.
  The grid draws a line over the days of your seasons, dated events, periods and spells on,
  and a spell that brings its season tints its days. Beside the dial, your periods join the
  season starts, and the spells that can start today are listed with their chance a day.
  What is on glows, so you can see the PDA has it. The launcher tile and the Forecast page's
  bar follow the running season too. `play.bat` and `configure.bat` hand your seasons,
  events, periods and spells to the game; `sotz_api.calendar()` gives `on`.
- **PDA messages for your own, and for a turn while you play.** MCM has a **Your calendar**
  page with a switch for each of your seasons, events, periods and spells: on, your PDA says
  when one is on as the game starts, and when it begins while you play. **PDA messages as
  the season turns in play**, on MCM's Main page, tells you when the next season draws near
  and when it comes, which the game's clock makes happen mid-session; with texture swapping
  on, the second adds that the ground follows at the next launch.
- **With the dice on, no message promises the next season.** The report on loading in and
  the Year page say the dice roll again at the next launch instead.
- **A marked day says what its MCM switches leave it doing.** With the anniversary storm off,
  the Year page says *Artefacts surface.*; with every switch off, the day isn't marked.
- **The anniversary artefacts reach a level you are visiting for the first time.** Dynamic
  Anomalies sets a level up on its own first update, which runs after the mod's, so on a
  new level the call failed (`drx_da_main.script:1503: attempt to index a nil value` in the
  log) and the day still counted as done. The mod now waits until Dynamic Anomalies has the
  level, which takes a few seconds.

## 2.1.1 — 2026-10-02

- **A seasonal mod keeps working when an update renames the mod it wins over.** Mods put
  their version in their folder name, so updating one, Atmospherics 2.69 RC7.2 to RC7.3 say,
  left every seasonal mod set to win over it skipped by `play.bat`. Now `play.bat` uses the
  mod whose name matches up to its version number, and `status` and `configure.bat` name it
  until you pick it. A preset, the GAMMA example included, finds the renamed mod the same
  way.
- **`status` no longer reports files that are not lost.** A file another mod ships byte for
  byte, like the ice footstep sounds that SSS's ICE module and INVERNO's footsteps share, no
  longer counts as lost to it.
- **README: ice under your own feet.** MSIG, MovementSFX and Dark Signal's footsteps set the
  player's steps on water back to splashes after the ICE module's table; the README gives a
  small file that puts them back to ice while the ice is on.

## 2.1.0 — 2026-10-01

- **The seasons can run on the game's own clock.** MCM's new **Calendar runs on** picks the
  real date, as before, or the game's clock: the Zone keeps its own date, the in-game date
  sped up by **Zone days per game day** from the day the game starts, so a night's sleep
  moves it on. The light, weather, marked days, spells, PDA and MCM follow it at once. The
  game writes the date to `appdata\seasons_clock.txt` as it saves and loads, and `play.bat`
  switches the seasonal mods by it at the next launch; nothing goes into your saves. The
  real weather is set aside then, since it is of another day: the temperature comes from
  the place's climate on the Zone's date.
- **The forecast can come from Clear Sky or UNISG.** MCM's **Forecast: whose network** picks
  whose goodwill buys the emission forecast: the ecologists, as before, Clear Sky, UNISG, or
  the best of the three. The Forecast page wears that faction's shield, and the first time a
  faction's network opens to you, its leader says so on the PDA. `sotz_api.blowout()` gives
  the faction.
- **Weather odds can follow the season.** Off by default, MCM's **Weather odds follow the
  season** tips Atmospherics 2.69's odds for each sky by the season: more clear days and
  thunderstorms in summer, more rain and fog in autumn, more overcast in the winters, more
  fog in the thaw. Your Atmospherics weights stay the base.
- **Russian.** The setup, the advanced editor, `play.bat` and the commands are in Russian
  too, and so are the PDA's pages and messages, the MCM pages, the year dial and the
  barometer. The setup starts in the game's language, with a switch for the other one; the
  game's text and pictures follow the game's own language setting, and a dial drawn for a
  calendar of your own is drawn in it.
- **The setup installs py7zr and rarfile itself.** A texture set or a mod's archive that
  needs one shows an Install button on the Seasonal mods step, `.rar` included, and says
  when WinRAR or 7-Zip is missing too. `play.bat`'s message points there, and says to type
  the command in Command Prompt, not in Python.
- The setup also looks for seasonal archives in the downloads folder MO2's settings name,
  and its archive picker opens there.
- `sotz_api.season()` gives the date the seasons run on and its clock.
- MCM's pinned read-out and each seasonal mod's checkbox say they take effect at the next
  start with `play.bat`.
- The README says up front that the mod ships no textures, and its list of mods that work
  well adds six from players' setups.
- Fixed: the real weather stopped updating. Open-Meteo can return no values for the last
  of its 16 days, and every launch said "weather unavailable (TypeError)". That day is now
  left out.
- Fixed: an MO2 profile named in Cyrillic, or with a parenthesis in its name, stopped
  `play.bat` and the setup with "This does not look like a Mod Organizer install". MO2's
  settings are now read as MO2 writes them. When the profile MO2 names isn't there,
  `play.bat` now lists the ones that are.
- Fixed: under Atmospherics 2.69's day planner the marked days' weather never reached the
  sky: the plan's next segment brought its own. The plan itself is now held for the day,
  so the Forecast page shows the clear day or the storm too.
- Fixed: a `.rar` texture set failed on a PC with 7-Zip and no WinRAR.
- Fixed: a translation was left out, and shown in English, when a plural's first form used
  a count the English singular leaves out, as Russian's must for 21 and 31.
- Fixed: the Wearable Devices doc wired the watch to a function it doesn't have.

## 2.0.0 — 2026-09-26

- **Seasons of your own.** Name a stretch of the year, a week or longer, and put mods on in
  it: a wormhole anomaly mod in "Wormhole season", August 1 to 31. It runs on top of the
  season it falls in, so its mods come on for those days and the season's own mods stay on.
  Up to 52, one for each week of the year. The Seasons step makes them, and so do the
  advanced editor and `configure.py season`; `status` names the ones on today.
- **Spells: a season by chance.** A spell starts by chance on a day of the seasons you
  pick, 3% a day in summer, say, and runs 1 to 6 days. It can bring another season with it:
  a spell of winter in summer switches the winter mods on and summer's off, and the game's
  light and weather follow it until it ends; the PDA says so as the game loads. Or it
  leaves the season be and switches on only the mods you put on during it. The date
  decides, so every launch that day agrees, and the setup says how often each comes on
  average. An MCM pin still wins over a spell.
- **MCM settings that follow the season.** A mod you keep on all year can follow the season
  through its own MCM options: a cold-weather mod's winter mode on in the winter seasons
  and on freezing days, off the rest of the year. `play.bat` sets each option in MCM's saved
  options before the game starts, changing only those lines; the mod needs to know nothing
  about this one. The Seasonal mods step finds an option by a word of its name, and so
  does `configure.py mcm --find`.
- **The season, for other mods.** `sotz_api.season()` gives the season the world runs - an
  MCM pin's, a spell's, or the calendar's - with the blend and the ground's snow, and
  `sotz_api.climate(month, day)` the climate for any day of the year. docs/API.md has
  them.
- **`play.bat` is for switching, not for playing.** Started from MO2, the light, weather,
  PDA, MCM and the API go on by the date, and what `play.bat` switched stays as it left it.
  It now keeps the 16 days of forecast it fetches, so the weather stays real that long
  without it, or without a connection; after that the temperature comes from the place's
  climate, so a mod that reads it never goes without.
- **Switch with care.** Whenever a mod joins the seasonal rotation, the setup, the
  advanced editor and `configure.py add` say what is at stake: switching off a mod that
  changes looks and sounds is safe, and one that adds locations, quest lines or items can
  leave a save that won't load until its season comes back.
- **An install guide.** [docs/INSTALL-GUIDE.md](docs/INSTALL-GUIDE.md) goes through a first
  install window by window, from MO2 to the first `play.bat`, with a screenshot of each.
- **Ready for translation.** The tools' words - the setup, the advanced editor, the
  commands, `play.bat`'s lines - and the game's own text on the PDA, the Forecast page and
  MCM now come from translation files, so a translation needs no code. None is included
  yet; docs/TRANSLATING.md says how to make one, starting from the Russian file, which has
  every string ready to fill in. The setup shows a language switch once a translation has
  text in it, and starts in the game's language when there is one for it.
- When two seasonal mods ship the same files, the setup now works out whether they are on
  at the same time from their dates, so a mod in a season of your own is asked about
  against the mods of the season it falls in, and an event's mods against theirs.
- **`configure.bat` walks you through the setup.** Opened from the mod's folder - in MO2,
  right-click the mod, Open in Explorer - it puts `play.bat`, `configure.bat` and `_tools`
  in your GAMMA folder, and updates them there after a new zip, keeping your setup and the
  MO2 entry `play.bat` starts. Then it goes a step at a time: where to start from (the GAMMA
  example, for the seasonal mods you have installed, or a preset of your own), the seasonal
  mods as a checklist, the seasons, the weather, a review of what `play.bat` will switch
  today, and which MO2 entry `play.bat` starts. After that it opens to a summary, with a
  Change button for each part. Nothing needs editing by hand, and copying files into the
  GAMMA folder is no longer a step.
- **Install a seasonal mod from its archive.** On the Seasonal mods step, it installs a
  mod you've downloaded into MO2's mods folder - its installer's options as checkboxes, a
  fix file from its author put where its name says - and makes it seasonal. Archives in the
  GAMMA and downloads folders whose names say a season are listed there to install. When a
  seasonal mod shares files with another one on at the same time, the setup asks whose the
  game should use, instead of picking quietly.
- **The advanced editor, a button away,** for everything the steps leave out: a window
  that lists your mods as MO2 does, separators and all, and makes events and sets which
  mod wins over which, working out the one each has to win over from the files they
  share. Anything `play.bat` would refuse shows at the top, with a button to the fix, and
  **Preview the next launch** shows what `play.bat` would switch, today or in any season,
  before you save.
- **Your own calendar.** The setup's Seasons step moves the day each season starts and
  turns seasons off, for a year of only summer and deep winter, or one on the
  meteorological dates. Polesia's stays the default. A season turned off gives its days to
  the one before it; the game follows from its next start, MCM shows pages and pins for the
  seasons that are on, and the year dial is redrawn for your dates. The step draws the dial
  as you type. Redrawing needs Pillow, which the tool offers to install; without it the
  dial is hidden.
- **Names of your own for the seasons.** Call deep winter "The Long Cold" and the PDA, the
  messages, MCM's pages and the dial all say so.
- **Weather from a place of your own.** The Weather step looks a town up by name, or takes
  its coordinates, and the PDA's temperature, the Forecast page and the freezing, thaw and
  heat days follow the real weather there. Chornobyl stays the default. For a place of your
  own the tools also fetch its climate once, so the game can model a day there without a
  connection. `status` says where the weather comes from.
- **Credit for the live data.** The weather comes from Open-Meteo.com, under CC BY 4.0, and
  is now credited wherever it is shown: on the PDA's Forecast page, in `configure.bat` next
  to everything it looks up, and in `play.bat`'s output. The place search is based on
  GeoNames, and the climate history on Copernicus' ERA5.
- **Presets.** Save your setup under a name - the calendar and names, the events, the
  seasonal mods, texture sets and sound - and load it again, or load someone else's.
  Loading shows what each part would replace first, leaves out mods you don't have, and
  places the rest for your install. From a command prompt it asks for `--force` before it
  replaces anything of yours. A preset never holds your weather place. Four calendars come
  with the tool, and a GAMMA example with the setup these tools were made on.
- **Events that repeat.** Besides a window of dates, an event can be days of the week, days
  of the month, the first or last of a weekday in the month, some months, or any mix of
  them: weekends, paydays, Friday the 13th.
- **The same from a command prompt,** for when someone is helping you: `configure.py add`,
  `remove`, `event`, `calendar`, `name`, `place`, `preset` and `list`, each with `--help`.
  A mod name MO2 doesn't have gets suggestions instead of a silent skip, and a command says
  what it changed only once the change is saved.
- **Every save is checked with `season.py`'s own rules first,** keeps the previous file as
  `seasons_config.py.bak`, and rewrites only the entries that changed, so comments and
  anything written by hand stay. It repairs two common mistakes - an empty
  `TOGGLE_MODS = {}` left below the real table, and `("summer,spring")` - and refuses
  rather than guess: a file in another encoding, a table sharing its line with another
  statement, or a file changed since it was opened is left as it is, with a message.
- **Plainer messages everywhere.** `season.py`, `configure.bat`, `play.bat`, MCM and the PDA
  now say what happens in the same words: seasonal mods, the mod each one wins over,
  seasons by name. `status` shows each seasonal mod's state and why ("today: off -
  unchecked for this season in MCM"), and every hint to run a command gives it in full.
- **`season.py` refuses more broken configs with a plain message** instead of a traceback
  or a wrong reading: dates written as text or decimals, periods and events on days that
  don't exist, a mod set to win over itself or in a loop with another, this mod on its own
  calendar, a file saved as UTF-16 or ANSI, and `exit()` in the config. It reads the
  config fresh on every run.
- The weather a mod can be on for - `freezing`, `thaw` and `heat`, as docs/API.md
  describes - is accepted in `when`.
- MCM says what its switches do: turning the mod off returns the color grade to neutral and
  hands foliage, fog, wind and wetness back to Screen Space Shaders; the remembrance and
  anniversary PDA messages repeat through the day; and the texture switch disables every
  seasonal mod. Season pages ask for a first start with `play.bat` before they can list the
  seasonal mods.
- The PDA writes dates month first, "September 25, 2026", and so does `calendar().today` in
  the API. Forecast countdowns read "in 2 hours", and "broken cloud" is "partly cloudy".
- Fixed: a `LAYOUT` archive missing from `downloads/` stopped the whole run, so `play.bat`
  launched with nothing switched. Now only that texture set is skipped.
- Fixed: `status` could tell you to make a mod win over another right after you had; it
  now judges the order `apply` leaves.
- Fixed: with ambient sound gating off in MCM, `status` said the soundscape would change
  with the season.
- Fixed: a LAYOUT mod that isn't installed, or has no option for the season, stopped
  staging with a traceback. It is now left as it is.
- Fixed: a TOGGLE_MODS name that differs from the mod's folder only in case wrote a line
  for a mod MO2 doesn't have into modlist.txt.
- Fixed: in the week before each season turned, the log warned that the textures were
  staged for the wrong season.
- Fixed: the PDA message could say a season "begins in 1 days".
- Fixed: in December of a leap year, and the December before one, the PDA message on load
  counted a day wrong to late winter. February 29 itself was always handled.
- Fixed: the 1.8 zips carried the old `play.bat` comment about `SHORTCUT`.

## 1.8.3 — 2026-09-23

- **Fixed: MCM said no weather manager was found** on installs with Atmospherics 2.69. The
  Main page loaded Atmospherics' weather script while MCM was still building its menus,
  which fails there and left "Failed to load script level_weathers" in the log. At the
  main menu the page now reads the file instead of loading it.
- **Fixed: the Temperature units dropdown showed a raw key** instead of Celsius and
  Fahrenheit.
- When `when` is one name with commas in it, like `("summer,spring")`, `season.py` now
  says to give each season its own quotes, instead of pointing at a trailing comma.

## 1.8.2 — 2026-09-23

- **A mistake in `seasons_config.py` is reported in one plain message** with the line at
  fault, instead of a Python traceback. That covers a misplaced or missing comma, a name
  without quotes, and anything else Python can't read.
- **Fixed: a table set twice was thrown away without a word.** An entry added above the
  template's empty `TOGGLE_MODS = {}` counted for nothing, since Python keeps the last
  one, and every MCM page said no mods were set. `season.py` now names both lines.
- A config that imports something missing is reported instead of being treated as no
  config.
- `whowins` still runs while the config has a mistake in it.

## 1.8.1 — 2026-09-23

- **Fixed: `whowins` could name your own mod as its anchor.** MO2 enables a new install at
  the top of the list, so the mod you asked about was often the one winning the file, and
  `whowins` told you to put it above itself. Name your mod with `--for "<your mod>"` and it
  is left out of the answer. Without `--for`, the mod under the top one is named as well.
- `whowins` runs even when `seasons_config.py` has a mistake in it, since it's the tool
  you fill in `above` with.
- When an `above` mod isn't in the modlist, the warning gives the `whowins` command that
  finds the right one.

## 1.8.0 — 2026-09-23

- **Late winter, a sixth season.** March 5 to April 14 is the thaw: patchy snow, mud and
  bare trees, and the wettest weeks of the year. Spring now starts April 15, with the
  green-up. It has its own grade, fog, wind and wetness, light snow, a `Seasons_LateWinter`
  preset, an MCM page and a pin, and a place on the dial and The Year. `--mapping met` puts
  it in March.
- **Your `seasons_config.py` needs `late_winter`** on the mods that should stay through the
  thaw. The example adds it to INVERNO, Partly Snowy, the CCon dead set, the winter loading
  screens and PDA maps, and swamp fog. Without it, those mods switch off on March 5, and
  spring's don't come on until April 15.
- **Its own soundscape.** The marsh birds are back and the insects are not.
- **The snowfall patch updates in place.** Run `apply_seasonal_snowfall.py` again after an
  update and it replaces the layer in a patched copy; before, it said "already patched" and
  stopped. Late winter gets its light snow either way, but the thaw mist needs the update.
- The Year lists the seasons from spring, like the MCM pages.
- `calendar().season` can be `late_winter`.
- `play.bat` explains that `SHORTCUT` is the name of an MO2 entry, not an .exe, so a custom
  exe copied over the stock one needs no change.

## 1.7.0 — 2026-09-23

- **Installs through MO2.** *Install a new mod from archive* now accepts the zip; before,
  MO2 said it "does not look valid". `_tools/` and `play.bat` come along in the mod's
  folder. Copy them to your GAMMA folder for real-world temperatures and the texture and
  sound layers.
- **A forecast, not a timetable.** With Atmospherics 2.69's day planner, the Forecast page
  calls the weather the way a forecaster would: times are rounded and can be an hour or two
  out a day ahead, about one call in ten is wrong, and both improve as the change gets
  closer. Each call shows how likely it is, and calls shown at 90% come true about 90% of
  the time. MCM's **Exact weather forecast** shows the plan itself.
- **Odds on the base game's weather**, which GAMMA uses. Under **Next sky**, the page gives the
  chance that the next sky is rain or storm, overcast or fog, or clear or broken cloud. The
  scheduler draws it at random from a list it keeps, so these odds are exact.
- **Works outside GAMMA.** Tested on Anomaly 1.5.3 with Modded Exes, MCM and Mod App
  Creator. On base Anomaly the ecologist panel shows base Anomaly's own ecologist icon (the
  shield is from GAMMA's UI), and without DXML the mod no longer logs a stack trace at every
  start.
- **Fixed: real-world temperatures never worked from a release.** The 1.5.0 and 1.6.0 zips
  left out `fetch_weather.py`, so the forecast always used the climate model.
- **Fixed: a season change stopped halfway when it restaged the soundscape.** `season.py
  apply` swapped the textures and the soundscape, then failed before switching the seasonal
  mods. It only happened with `SOUND_SRC` set, and dates back to 1.4.0.
- The list under the chart is headed **Next 24 hours**, since it covers a full day.
- MCM names the weather scheduler as the base game's rather than GAMMA's, since it's the same
  one outside GAMMA.
- `weather()` adds `forecast` (the calls, each with `chance`) and, on stock, `odds`.
- The tools find the mod by its files, so it can have any name in MO2. `season.py status`
  warns when the mod is installed twice.
- The zip no longer includes `seasons_config.py`, so copying `_tools/` on an update keeps
  yours. It also drops a stale MO2 `meta.ini` and the build machine's fetched weather.
- `play.bat` says so when it's run from the wrong folder.
- Fixed: MCM's description of the warning-level forecast named brackets the page doesn't
  use.

## 1.6.0 — 2026-09-23

- **Fixed: the forecast said "Atmospherics is not running" on stock GAMMA.** GAMMA's
  Atmospherics mods don't include a weather manager, so a stock install uses the base game's,
  which doesn't plan ahead. The forecast now shows the current sky and when it will change
  ("turns in 3 to 5 hours"). With Atmospherics 2.69 installed separately, it still shows the
  whole day.
- **One app instead of two.** The Year and Forecast are now a single Seasons tile in Mod App
  Creator, with a switch at the top of each page. The page you're on is lit.
- **MCM shows what the app needs.** The top of the Main page says whether Mod App Creator is
  installed (red if not, since the app can't open without it) and which weather scheduler is
  running.
- **`weather()` adds `source` and `window`.** `source` is `"plan"` or `"stock"`, and stock adds
  the window the next change falls in, so an empty plan on stock GAMMA no longer reads as
  settled weather.
- **Running outside GAMMA** is covered in the README.
- For modders: `sotz_pda.script` routes the app's PDA pages without MAC, so a standalone
  version only needs its own way to open the app. See the note at the top of that file.

## 1.5.0 — 2026-09-23

- **Two PDA pages**, opened from Mod App Creator's launcher.
  - **The Year**: a twelve-month grid with today lit and the six marked days underlined,
    a list of the marked days with how far off each is and what it does, and the season
    start dates. On a marked day, its line and cell pulse red.
  - **Forecast**: the current and next sky, a barometer, a day chart of the weather and
    temperature, the day's coming changes, and tomorrow's range. A °C/°F button that
    matches the MCM option.
  - **The ecologist forecast**: how precisely the page times the next emission depends on
    your standing with the ecologists. Below 200 it's CLASSIFIED; at 200 it gives a
    bracket (`ALL CLEAR`, `8 to 16 hours`, `2 to 8 hours`, `WITHIN 2 HOURS`); at 700 it
    gives the hour, and strobes red under two hours. Sakharov messages you when you reach
    200. Both thresholds are MCM sliders.
- **Real-world temperature.** `play.bat` fetches Chornobyl's observed high and low before
  launch, and the in-game weather adjusts it, so a storm reads colder than clear sky.
  Without a connection it falls back to a climate model, and the page says which it's
  using. It never blocks a launch.
- **Temperature periods for staging.** A below-zero day adds a `freezing` period (also
  `thaw` and `heat`), so a mod can be scoped to `when = ["freezing"]` the way it's scoped
  to a season.
- **A read API**, `sotz_api.script`: `temperature()`, `weather()`, `blowout()` (with an
  `alert` flag for devices), `calendar()` and `tomorrow()`. See [docs/API.md](docs/API.md).
- **A Wearable Devices integration proposal** in
  [docs/WEARABLE-DEVICES.md](docs/WEARABLE-DEVICES.md), with its snippet tested against the
  API.
- Fixed: the emission countdown never showed a time, the barometer could show the wrong
  weather, opening either page could crash the game, and the launcher tiles were blank.
- Developer checks: `check_layout.py`, `check_locals.py`, `check_engine_api.py` and
  `check_ui_xml.py`, plus Lua tests for the API, both pages, and the Wearable Devices
  snippet.

## 1.4.0 — 2026-09-22

- **Six fixed days**, laid over the season rather than replacing it.
  - *Remembrance days*: April 26 (International Chernobyl Disaster Remembrance Day) and
    December 14 (Liquidators' Day). The weather is held clear and the PDA carries the day.
    No reward, no drop, no marker.
  - *Anniversaries*: March 20, August 22, October 2 and November 20, the mainline release
    dates. The weather is pushed to storm and a few extra artifacts are seeded on each
    level you visit, about zero to five, once per level per day.
  - Each day has three opening transmissions and a pool of fifteen more, 108 in all, sent
    every eight to twenty minutes. Every line is signed and carries its speaker's
    portrait. The pool is shuffled, so nothing repeats until it's used up.
  - Anniversary lines count the years in-world, from the in-game year and the year each
    game is set in. A fresh save hears "6 years since Operation Fairway." Heart of
    Chornobyl is set after Anomaly's start date, so its lines carry no count.
  - Five MCM switches, all on by default.
- The extra artifacts use Dynamic Anomalies Overhaul's own spawner and persist in the save
  like any spawned artifact.
- **The calendar is open.** `PERIODS` adds base periods alongside the five seasons, and
  `EVENTS` adds windows that overlay the period they land in, so a Christmas event keeps
  deep winter's snow. A window can be a single day or wrap the year end.
- `when` is the config key for a mod's periods. `seasons` still works.
- A season pin fixes only the base period; events still follow the real date.
- `--season` and the config check accept any declared period or event name.
- Fixed: `season_mods.ltx` recorded the wrong period, and the soundscape cut count came from
  the wrong season.
- `build_release.py` refuses to build while a test rig is still active in the scripts.
- New [docs/SCHEDULING.md](docs/SCHEDULING.md): the model, the config reference, recipes,
  and what the calendar can't express yet.

## 1.3.0 — 2026-09-20

- The season pinned in MCM now drives the staged layers too; before, a pin changed only
  the in-engine layers. Precedence is `--season`, then the pin, then the calendar.
- `status` names the pin and what the calendar would have said.
- The in-world screenshots are retaken on the current textures.

## 1.2.0 — 2026-09-20

- The seasonal soundscape now differs in all five seasons. Spring drops the night crickets
  and keeps the dawn chorus; autumn drops the daytime insects but keeps crickets until the
  first frost; the winters are unchanged.
- Editing `SOUND_CUT` now rebuilds the generated presets.

## 1.1.1 — 2026-09-20

- `seasons_config.example.py` rewritten as a worked example. Nothing in the mod changed.

## 1.1.0 — 2026-09-20

- The MCM entry is six pages: Main, and one for each season. A season's page has its color
  grade preset, the values that season resolves to, and a tick for each texture mod scoped
  to it.
- Mod ticks are per season, so a mod used by both winters can be left out of one. Earlier
  per-mod choices reset to on.
- Mod captions no longer repeat the season.
- A dropdown on each season's page picks the `cfg_load` preset its color grade comes from:
  the mod's own six, Atmospherics' Cold/Neutral/Warm, or any preset in `appdata/`.
- The mod's six grades ship as `Seasons_*.ltx` presets, and `play.bat` copies them into
  `appdata/` without overwriting.
- `GRADE_PRESETS` from 1.0.3 is replaced by the dropdowns.
- Fixed before release: reading `appdata/` could make saves fail to load with "Cannot find
  the specified saved game". The build now checks for the repair.

## 1.0.3 — 2026-09-19

- `GRADE_PRESETS` in `seasons_config.py`: a season's color grade can come from a
  `cfg_load` preset at each launch. Only the grade keys are rewritten.
- The user.ltx color grade layer and the Season Flora staging layer are removed from
  `season.py`; the mod sets those values itself. `status` output is shorter.
- Shorter documentation and comments, with corrections: the blend is linear, nine of the
  twenty values are SSS's, and MCM's store is `gamedata/configs/axr_options.ltx`.

## 1.0.2 — 2026-09-19

The mod can sit anywhere in MO2: no other mod ships its files, and script order doesn't
follow MO2 priority. [docs/LOAD-ORDER.md](docs/LOAD-ORDER.md) covers what does need placing
and how to recover from a GAMMA launcher Update.

- `season.py status` checks season-scoped mods against every mod above them and reports
  shadowed files, dormant conflicts, and overlaps. `apply` runs the check when the modlist
  changes.
- A missing `above` anchor skips that entry with a warning instead of stopping the run.
- `season.py` warns when the mod is missing or disabled, and when Season Flora is enabled
  beside it.
- Seasonal Soundscape follows its source mod.
- The running-game check only matches this install, so another GAMMA install on the same
  PC doesn't block it.
- MCM's settings file is found by MO2's rules, not by timestamp.
- Dynamic Tonemap Extended is detected at load and its five values are left to it.
- The snowfall patcher refuses INVERNO's FOMOD Light/Heavy scripts, warns about a nearby
  `level_weathers.script`, and has `--disable-weathers`.
- Winter PDA Maps in the example config is anchored above both INVERNO mods.
- `play.bat` refuses a missing MO2 shortcut and stops if `season.py` fails.
- README: which folder to copy, the shortcut step, the engine requirement, SSS sliders
  while a layer is on, and removing the snowfall patch.

## 1.0.1 — 2026-09-19

- `season.py apply` failed on other installs ("missing grade preset"); that layer is now
  skipped when the presets are absent.
- The generated Seasonal Soundscape mod is now added to the modlist, above its source.
- `patches/` ships a patcher, `apply_seasonal_snowfall.py`, instead of a modified copy of
  INVERNO's script.
- Archive hashes are cached, so identifying seasons no longer re-extracts every archive on
  every launch.
- Concurrent runs no longer share a staging folder.
- The running-game check recognizes every Anomaly executable.
- A malformed `seasons_config.py` entry is rejected by name, including `("winter")` written
  as a string instead of a tuple.
- Missing `py7zr` / `rarfile` packages are reported with the install command.
- `build_seasons_ltx.py` stores the grade values as data.
- `play.bat` prefers the `py` launcher.
- Switching the mod off in MCM restores the neutral color grade.
- Month names are always English.
- The release build tests `status`, `apply --dry-run` and `apply` against a fresh install.

## 1.0.0 — 2026-09-19

First release.

- Five seasons for Polesia, resolved from the real-world date, blended across a 14-day
  window centered on each boundary, with an intensity slider.
- Twenty console values per season: color grading, saturation, gamma, exposure, sun
  lumscale, sunshafts, tonemap, HUD hemi, flora fixes, fog, wind and wetness. Every value
  is clamped, read back, and given up on after five refusals.
- MCM page: year dial, today's date, master switch, season pin, transition length,
  intensity, one switch per layer, a generated list of season-scoped mods grouped by
  season, master switches for the texture and sound layers, hover text, and a PDA message
  on load.
- `season.py`: `status`, `apply` (`--season`, `--mapping`, `--dry-run`,
  `--no-textures`) and `whowins`. Paths come from `ModOrganizer.ini`. Per-mod switches
  are read from MCM's `axr_options.ltx`.
- `TOGGLE_MODS` (switch a mod per season), `LAYOUT` (restage a mod's contents from its
  archive), `SOUND_SRC` (season-gated ambient presets generated from your own).
- `patches/apply_seasonal_snowfall.py` for INVERNO's snowfall addon.
- `play.bat`: stage, then launch.
- No third-party assets are included. The three generated files in the mod ship empty.
