# Load order

Where each part of Seasons of the Zone sits in MO2, and which parts do not care. Line
numbers below are from the reference install's `profiles/G.A.M.M.A/modlist.txt` and are
examples only. On this page, "above" and "below" go by that file too, where above wins; MO2's
window shows the list the other way up ([below](#how-mo2-priority-works)).

---

## The short answer

- **Seasons of the Zone itself: anywhere.** It only has to be enabled.
- **The mods in `TOGGLE_MODS`** each sit directly above the mod they must beat. `play.bat`
  puts them there at every launch; `whowins` tells you which mod that is, and
  `season.py status` reports anything higher up that would override them.
- **Seasonal Soundscape** is generated at launch and placed directly above its source mod.
- **Seasonal LUT**, with seasonal LUTs or accents set, is generated at launch and placed
  directly above the mod whose LUT the game uses.
- **INVERNO's old snowfall addon, if you have it: anywhere, once `level_weathers.script` is
  removed from it.**
- **Real Time Zone, if you have it: anywhere.** It shares no file with this mod; the
  README's *Optional: Real Time Zone* covers its weather file.
- **Never enable** the old Season Flora prototype alongside this mod.
- A GAMMA launcher **Update** drops all of the above from MO2's mod list. Recover from a
  snapshot, not by re-checking mods where MO2 put them.

---

## How MO2 priority works

MO2 keeps the load order in `profiles/<selected profile>/modlist.txt`. Line 1 is a header;
line 2 is the highest-priority mod and the last line the lowest; `+` is enabled, `-`
disabled. When two enabled mods ship the same file, the higher-priority one (the lower
line number) wins. That is all priority does. It has no effect on a mod that shares no
file with anyone, and it does not order scripts at runtime.

Two things catch people. The MO2 window shows the list upside down relative to the file:
line 2 is the bottom of the window. And a folder dropped into `mods/` by hand is added
disabled, at the top of the file (highest priority), so a newly installed mod is not
enabled until you check it.

---

## Seasons of the Zone itself

No other mod, enabled or disabled, ships any of the paths the mod has under `gamedata/`,
so there is nothing for it to win or lose at any line.

Script order is not MO2's either. MO2 merges every enabled mod's `gamedata/scripts` into
one directory; the engine lists that directory and calls each script's `on_game_start()`
in filename order (`axr_main.script`, the `file_list_open_ex` loop). That is why the
two main scripts are named `zzz_*`: they run after `ssfx_*`, `level_weathers`, `ui_mcm` and
`yawm_snowfall`. The name is a convention rather than a requirement: the mod's first apply
runs on `actor_on_first_update`, after every `on_game_start`, and it re-applies after any
MCM change and re-asserts drifted values every 5 seconds. MCM finds the settings page by
the `*mcm.script` filename mask and sorts pages by title.

What does matter:

- It must be **enabled**. `season.py` never enables it; it warns when the mod is missing
  or disabled in the selected profile.
- Keep the file names. `_mcm.script` is MCM's discovery suffix, and the snowfall patch and
  the MCM script both refer to the module name `zzz_seasons_of_the_zone`. With the module
  gone, the snowfall gate lets it snow whenever the weather says so.
- Keep one copy. Two enabled copies resolve file by file to the higher one. To update,
  replace the folder.
- The engine must know all twenty commands. GAMMA's Modded Exes DX11 build does; an older
  or non-modded exe lacks the `ssfx_` ones, and under DX9/DX10 they do not exist. The mod
  gives up on a command the engine does not know and says so in the log.

---

## The seasonal mods

Each entry in `TOGGLE_MODS` names the mod it wins over, its `above`. On every run
`season.py` puts the mod just above that one in `modlist.txt` - just below it in MO2's left
pane - if it is missing or lower, and enables or disables it for the season. If the mod it
wins over is no longer in the list, it looks for that mod under a new name: an update
often renames a mod's folder, because the version is part of it (`Atmospherics 2.69 RC7.2
SSS24` became `Atmospherics 2.69 RC7.3 hotfix SSS24`). The mod whose name matches up to the
first word with a digit in it, GAMMA's number aside, is used instead, and `apply` and
`status` say so until you pick it in `configure.bat`. With no such mod, or more than one,
the entry is skipped with a warning.

What the main ones win over on the reference install. `_tools\seasons_config.example.py`
has all of its entries:

| Mod | Wins over | Why |
|---|---|---|
| INVERNO Winter Textures | `388- Aydins Grass Tweaks SSS Terrain LOD Compatibility` | 14 shared `textures/terrain/*_lod_textures.dds`. INVERNO also carries `settings_screenspace_TERRAIN.h` / `_PUDDLES.h`, so it must win over SSS and Atmospherics too, and 388 already does. With Glossy Puddles Overhaul v2.1, delete its `_PUDDLES.h`, or every winter load crashes (README, *INVERNO with Glossy Puddles Overhaul*). |
| INVERNO Partly Snowy | `INVERNO Winter Textures` | All 52 of its files are also in base INVERNO; it is an overlay. |
| Winter PDA Maps | `INVERNO Partly Snowy` | Wins over both INVERNO mods: INVERNO ships its own `textures/ui/ui_global_map.dds` and is on in the same seasons. |
| Grizzly's CCon Spring / Summer / Autumn / Dead | `388- Aydins …` | Wins over the Aydin packs, and loses to INVERNO, so its snow still wins in the winters. Only one of the four is ever on. |
| Winter Loading Screens | `282- GAMMA Loading Screens` | 132 `textures/intro` files. |
| Winter Footsteps | `Oleh's NPC Footstep Sounds` | Wins over every footstep mod. On G.A.M.M.A. 0.9.5.1 this one is the highest, and shares 12 NPC step names with it. Oleh's MovementSFX, kept above GAMMA's own sound mods, ships 24 of the same player step sounds. |
| SSS24 ICE Module | `190- Screen Space Shaders 24` | 15 shared water shaders; above SSS it also wins `gamemtl.xr` over G.A.M.M.A. Footsteps. |
| Swamp Ground Fog | `Atmospherics 2.69 hotfix 1 SSS24` | Shares nothing; it is there only to keep it with the weather mods. |

**Choosing the mod it wins over.** `configure.bat` picks it from the files the mods share.
To check by hand, run `py _tools\season.py whowins <path inside gamedata> --for "<the mod>"`
on a file the mod ships. It lists every mod shipping that file, enabled or not, in
priority order, and names the highest enabled one other than the mod itself. That is the
one. It can't see inside `.db` archives, and it needs the full path:
`configs/environment/ambients/presets/x.ltx`, not `x.ltx`.

**The check.** `above` only keeps a mod just above that one mod. A mod with a higher
priority that also ships one of the files still wins. `season.py status` tests every file
of every seasonal mod against every other mod, in the order `apply` leaves them, and
reports the following. A file the other mod ships byte for byte is not counted, since
nothing is lost to it.

- `! <mod> loses N files to "<other>"` — an enabled mod still wins some of its files. In
  `configure.bat`, make it win over that mod, or disable that mod.
- `- N disabled mods in MO2 would win some of <mod>'s files if enabled` — on the reference
  install, Lifestorock's Bleak Fall Redux shares 160 files with INVERNO. Fine until one is
  enabled; check with `status` afterwards.
- `- "<other>" wins N of <mod>'s files in <seasons>` — two seasonal mods that are both on in
  some season overlap. Partly Snowy over INVERNO is intended; the check can't tell intent
  from mistake, so it stays quiet only when one is set to win over the other.

`play.bat` runs the same check whenever MO2's mod list has changed.

INVERNO shares 239 paths with PanceRide Autumn and 222 with PanceRide Summer. That is fine
while their seasons stay disjoint. INVERNO's `textures/anamflares` also overrides seven
Atmospherics sun textures and Roadside's Lens Flares every winter; delete the folder from
INVERNO unless you want that.

---

## The generated Seasonal Soundscape

`SOUND_SRC` names the ambience mod that wins your `configs/environment/ambients/presets/`
files. At launch the tool writes season-gated copies of that mod's presets into a mod
called `Seasonal Soundscape` and places it directly above the source. Do not move it. If
you disable the source mod, or set `SOUND_SRC` to `None`, the generated mod is disabled and
its files removed at the next launch.

Because it sits directly above the source, a soundscape pack installed above the source
wins those files back: Dark Signal Amplified Soundscape, above GAMMA's Dark Signal, is one.
`py _tools\season.py status` names the pack. Make it the source in `configure.bat`
(pick it beside **Ambient sound follows the season**) or with
`py _tools\configure.py sound "<the pack>"`, and the generated mod moves above it at the
next launch.

---

## The generated Seasonal LUT

`SEASON_LUTS` gives seasons LUTs from packs you downloaded, and `SEASON_ACCENTS` gives
them accents built into the same LUTs. At launch the tool builds a mod called `Seasonal
LUT` from them and the game's LUT, from the enabled mod highest in MO2 that ships
`textures\shaders\lut_atlas.dds`: Atmospherics', in G.A.M.M.A. It places the mod directly
above that one. Do not move it. With no LUTs or accents set, it is disabled at the next
launch.

A LUT mod you install becomes the game's LUT at the next launch: the seasons are built on
it, and `Seasonal LUT` moves above it. A mod above it that ships only the LUT shader
header, `shaders\r3\settings_screenspace_LUT.h`, wins that back; the game script then
leaves the LUT alone and says so in the log. Keep such a mod below Atmospherics.

---

## INVERNO's snowfall addon

The standalone "Snowfall (light + Dynamic Fog)" addon came with INVERNO up to 1.08, and 1.09
no longer includes it. The patch does not apply to 1.09's own snowfall, which is part of a
cold-survival system in its base module (see the README's
[seasonal snowfall](../README.md#optional-seasonal-snowfall)). The rest of this section is
for a copy of the old addon.

With the addon installed, run `patches/apply_seasonal_snowfall.py` on it. Its position does
not matter: nothing else ships `yawm_snowfall.script`, its snow particle files are identical
to the stock Particles Cinematic VFX copies, and the gate finds Seasons of the Zone by
module name. Keep the addon enabled all year; the gate decides what plays in each season. Do
not put it in `TOGGLE_MODS`.

**The one hazard.** The addon also ships `gamedata/scripts/level_weathers.script`, an older
version of the weather manager. Remove it before enabling the addon (delete it, hide it in
MO2, or run the patcher with `--disable-weathers`). Wherever MO2 puts the addon, that file
beats the base game's copy; above your weather-manager mod it beats that too, and you lose
weather weights, the progression matrix and the MCM starting-weather option with no error
anywhere. On stock GAMMA no mod ships the file, so there is nothing to place the addon
below; removal is the only fix.

Check with `py _tools\season.py whowins scripts/level_weathers.script`. Only your
weather-manager mod, or no mod at all, should appear.

If you own the all-in-one FOMOD (v1.08.4) instead:

- Its "Light Snowfall" / "Heavy Snowfall" options install a cut-down script without the
  seed, leaf and fog particles the seasonal layer uses. The patcher refuses it. Use the
  standalone addon.
- The addon's particle textures are in INVERNO's base-module archive
  `db/addons/inverno_textures.db`. That archive, and the `particles/graupel` and
  `particles/yawm` definitions, must be in a mod that is enabled all year, never in a
  seasonal INVERNO texture mod. `play.bat` warns when the textures are missing.

---

## Things that must not be enabled together

None of these is a file conflict, so no position fixes them.

- **Season Flora**, the earlier prototype (not shipped). It writes five of the same SSS
  values. `season.py` warns when both are enabled.
- **37- Dynamic Tonemap Extended.** Off by default in GAMMA. It sets five of the grade
  values on a timer. The mod detects it at load and leaves those five to it, so the two do
  not fight; the other values still follow the season.
- **A second copy of Seasons of the Zone.**

While a layer is on, SSS's own MCM sliders for fog, wind, flora fixes and wetness, the
vanilla sunshafts slider and `r__gamma` are overridden within five seconds, and a
`cfg_load` of a preset that sets those values is reverted. Switch the layer off first.
The values are also saved into `appdata/user.ltx` on exit; switching the mod off restores
the mod's `[neutral]` values, which are GAMMA's defaults, not necessarily yours. Keep a
copy of `user.ltx` if you want your exact pre-mod look back.

---

## A GAMMA launcher Update

The launcher's **Update** button overwrites the profile's `modlist.txt` with GAMMA's stock
list and restores the stock `appdata/user.ltx`, even when nothing has changed upstream. It
does not delete anything in `mods/`. Seasons of the Zone, the snowfall addon, Seasonal
Soundscape and every seasonal mod drop out of the load order — on the reference
install so do SSS 24, Atmospherics 2.69 and the Modded Exes gamedata mod — and MO2 re-adds
the folders disabled.

Nothing reports this. The modded exe is untouched, so every console command still lands
and the mod logs every value OK while the SSS shaders that use them are no longer mounted.
`season.py` re-inserts the `TOGGLE_MODS`, the soundscape and `Seasonal LUT` on the next
launch, never the main mod or the snowfall addon; it warns that the main mod is missing,
and `play.bat` stops for a keypress instead of launching.

**Recovery:**

1. Close MO2. It rewrites `modlist.txt` from memory on exit.
2. Restore `profiles/<profile>/modlist.txt` from a snapshot. `season.py` takes one before
   each change it makes to the list, and keeps the newest ten in
   `_baseline/modfile-backups/`. Do not recover by re-checking the re-added mods where MO2
   put them: at the top of the file, SSS and Atmospherics would then win over mods that are
   meant to win over them.
3. Without a snapshot: check Seasons of the Zone and the snowfall addon, re-enable SSS,
   Atmospherics and Modded Exes and drag them back to where they were, check every
   `above` name in `seasons_config.py` still exists, and run `season.py status`.
4. Run `play.bat` and read its output.
5. Restore your `user.ltx` if you kept one.

Snapshot `modlist.txt` and `user.ltx` before any GAMMA update.

---

## Checklist

- [ ] `Seasons of the Zone` is enabled in the selected profile.
- [ ] One copy of the mod in `mods/`. `season.py status` names any second copy.
- [ ] Screen Space Shaders is enabled and you launch the Modded Exes DX11 build.
- [ ] `whowins scripts/level_weathers.script` shows your weather mod or nothing.
- [ ] The snowfall addon is enabled all year and not in `TOGGLE_MODS`.
- [ ] `season.py status` reports no `! ... loses N files` line.
- [ ] Season Flora is disabled.
- [ ] `play.bat`'s `SHORTCUT=` names the Anomaly entry you use.
- [ ] You have a snapshot of `modlist.txt` and `user.ltx`.
