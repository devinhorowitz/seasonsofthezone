# The launcher tools in Rust: a plan to consider

Written December 30, 2026, from a read of this repo at 2.16.1 (commit `2d80feb`). Nothing was built or measured. It is a proposal for the next working session and for Devin. **Nothing here is decided. Don't start it without his word.**

The mod itself is Lua and stays Lua. This is only about what `play.bat` and `configure.bat` run: the Python in `_tools/`.

## What to do with this page

1. Check its claims against the code, and correct the page where it is wrong.
2. Work through [Find out first](#find-out-first). The first two need a PC with GAMMA, and the answers may end the idea.
3. Say whether it is worth doing. "Not yet" is a fair answer: this would be the largest job the repo has taken on.

## What players would gain

- **No Python to install.** The README asks for 3.8 or later, and both `.bat` files stop to explain when it is missing. The changelog shows what that has cost so far: 3.7 crashed, Python 3.15 couldn't install py7zr, and the setup had to say that a pip command is typed in Command Prompt, not in Python.
- **No packages.** rarfile, py7zr, pillow, and numpy would be built in or not needed.
- **A lighter launch.** `play.bat` starts Python four times, five with Real Time Zone, and `season.py` hashes the live mod folder on every run.

## What it would cost

- **Size.** About 21,500 lines of tools: `season.py` (7,671), `configure.py` (5,036), `guide.py` (2,534), `config_edit.py` (2,163), `mod_install.py` (1,158), and the smaller ones. The 42 test files, about 27,400 lines, import that Python directly.
- **The setup is a Python file.** `season.py` loads `seasons_config.py` by running it, and `config_edit.py` rewrites it through Python's own parser so that comments and hand edits survive. A Rust program can read plain tables. It can't run Python.
- **The window is tkinter:** the guided setup in `guide.py` and the tabbed editor in `configure.py`.
- **Real Time Zone plugs in with Python.** RTZ's setup puts `fetch_rtz_hourly.py` in `_tools`, and `play.bat` runs it.
- **A program in a mod.** Today every tool is text a player can read. An unsigned `.exe` asks for more trust, and antivirus programs can flag one.
- **Two code bases for a while,** in a mod that went from 2.14.1 to 2.16.1 in three days.
- **Translations.** `lang.py` reads `.po` files as they are, with plurals, contexts, and the `qps` test language, and `build_messages.py` collects the strings from the Python source. Both would need a Rust counterpart for the 1,621 entries in `ru.po` to keep working.

## Cheaper routes to most of the gain

Try these before any Rust. None has been tried.

1. **Ship a Python with the mod.** A bundled runtime removes the install step with no rewrite, for a larger download. The embeddable Python has no tkinter, as far as this session knows, so the window would need a full bundle.
2. **One Python start per launch, not four.** A single `season.py` command could print the lines, fetch the weather, and apply.
3. **Hash less.** Skip files whose size and date haven't changed, the way the archive side is already cached.

## Find out first

1. **Is Python costing players?** Count the reports on ModDB, in the Discord threads, and on GitHub that are about Python, pip, or a package. Devin can see those, and a session can't see Discord.
2. **How long does a launch spend in the tools?** Time each step of `play.bat` on a real GAMMA folder. If the whole thing is a second or two, speed is no reason.
3. **What would DamageZedd want for RTZ?** Ask before building. Either RTZ's fetcher changes, or RTZ players keep Python.
4. **How do ModDB and the GAMMA community take a mod that ships an `.exe`?** Not known here.

## If it goes ahead: an order of work

Each stage ends with something that works and can ship, and the work can stop after any of them.

1. **Settle the setup's format, in Python.** Presets are already JSON, so that a posted preset can be loaded without running anything. Make that kind of plain data the setup's home too: convert `seasons_config.py` once, keep a backup, and read the old file for a few releases. Players who compute a table in Python would lose that, and the changelog has to say so. This stage helps even with no Rust after it, because a setup could no longer run code.
2. **Tests that compare files.** Many tests already build throwaway GAMMA folders. Record everything `season.py status`, `apply`, `dial`, and `say` write and print for a set of dates and setups: the `.ltx` files it generates, the changes to `modlist.txt` and to MCM's saved options, the grass setting, the LUT atlas, and the sound presets. Tests of that kind can judge the Python and a Rust program alike.
3. **The launch path as one program:** `say`, `status`, `apply`, `dial`, and the weather fetch. `play.bat` uses it when it is there and Python when it isn't, and a release ships both. RTZ's script still runs when Python and the script are present.
4. **The setup's commands:** the twenty or so that `configure.py` takes, on the new format.
5. **The window.** A Rust toolkit has to draw Cyrillic and take the translations. The window could also stay in Python the longest, as an extra for players who have it.
6. **The rest:** `mod_install.py` and its FOMOD reading, `installer.py`, `inverno_setup.py`, and the snowfall patch.
7. **Retire the Python tools.** `build_release.py` packs the program, the release job builds it on Windows, and the notes carry its checksum.

The build and check scripts (`build_*.py`, `check_*.py`) and the harness that runs the Lua can stay Python throughout. Only developers run them.

## Where a port can go wrong

- **What the tools hand to the game.** `season_calendar.ltx` carries the calendar, the names, and the roll, and the Lua reads it as written. The season for a date is also worked out on both sides. The Lua is the reference, and the tests that run it show where.
- **Hashes that are kept or compared:** the archive cache in `_baseline/season-archive-hashes.json`, the short ids made with MD5, the SHA-256 behind a spell's draw for a day, and a cache key built from Python's `repr()`. Each has to come out the same, or its cache has to be allowed to rebuild.
- **MO2's files.** `ModOrganizer.ini` in Qt's escaping (`qt_value`), the order rules of `modlist.txt`, and never writing while MO2 is open.
- **Encodings.** The game's files are cp1251, and a setup saved as UTF-16 by Notepad is caught and explained today.
- **Archives.** `.zip` can be read natively. For `.7z` and `.rar`, keep calling the 7-Zip that GAMMA ships, as the tools already can.
- **Pictures.** The year dial is drawn with Pillow and the color accents are built with numpy. Both end up as DDS.
- **Messages.** The plain-words errors are a feature: a wrong setup names its line. Keep every one.

## Devin's decisions

- Whether to do it at all, and whether a cheaper route is enough.
- Whether the setup may stop being a Python file.
- Whether the mod may ship an `.exe`, and whether to sign it.
- What happens with RTZ.

## Not checked by the session that wrote this

- No Rust was written or built, and no launch was timed.
- How many players have had trouble with Python.
- Whether a bundled Python would work under MO2.
