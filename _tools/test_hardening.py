"""The shipped season.py against configs built to break it.

Each case is a config someone could write, or a state an install could be in, that once
crashed season.py with a traceback, was read as something else without a word, or wrote
something wrong into modlist.txt. season.py promises a plain message naming the entry
instead, and nothing changed on a refusal. Every case runs the real tools in a scratch
install, and each fails on the code before it was fixed.

  python _tools/test_hardening.py
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import test_configure as tc                                     # noqa: E402

BASE = '''LAYOUT = {}
TOGGLE_MODS = {}
SOUND_SRC = None
PERIODS = {}
EVENTS = {}
CALENDAR = None
NAMES = None
'''


def cfg(**tables):
    """BASE with the named tables replaced by the given source text."""
    lines = []
    for line in BASE.splitlines():
        var = line.split(" = ")[0]
        lines.append("%s = %s" % (var, tables.pop(var)) if var in tables else line)
    assert not tables, tables
    return "\n".join(lines) + "\n"


def status(d, *args):
    """season.py status (or another command) in `d`: (exit code, output). run() fails the
    case on a traceback, which is what most of these are about."""
    return tc.run(d, *(args or ("status",)), tool="season.py")


def refused(text, says, command="status"):
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=text)
        tc.with_mod(d)
        rc, out = status(d, command)
        assert rc != 0 and "needs fixing" in out and says in out, \
            "%r did not refuse with %r:\n%s" % (text, says, out)


CASES = []


def case(fn):
    CASES.append(fn)
    return fn


@case
def t_a_calendar_of_the_wrong_shape_is_a_message():
    shape = "CALENDAR['summer']: the start must be (month, day)"
    for table, says in (
            ('{"summer": {"month": 5, "day": 20}}', shape),
            ('{"summer": "5-20"}', shape),
            ('[("summer", 5, 20)]', "CALENDAR must be a table"),
            ('{"summer": "51"}', shape),
            ('{"summer": (5.9, 20)}', shape),
            ('{"summer": (True, 1)}', shape),
            ('{"summer": (5, 20), "winter": (float("inf"), 1)}', "CALENDAR['winter']")):
        refused(cfg(CALENDAR=table), says)
    # whowins runs before the config is read, so a broken calendar never blocks it
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(CALENDAR='{"summer": "5-20"}'))
        rc, out = status(d, "whowins", "textures/grass/a.dds")
        assert rc == 0 and "Base Grass" in out, out
    return "7 shapes refused with the entry named; whowins still answers"


@case
def t_periods_and_events_are_checked():
    for tables, says in (
            (dict(PERIODS='{"high_summer": (2, 29)}'), "February 29"),
            (dict(PERIODS='{"high_summer": (13, 1)}'), "PERIODS['high_summer']: the start"),
            (dict(PERIODS='{"high_summer": "7-1"}'), "PERIODS['high_summer']: the start"),
            (dict(PERIODS="None"), "PERIODS must be a table"),
            (dict(PERIODS='{"early_autumn": (9, 15)}'), "the same day as autumn"),
            (dict(PERIODS='{"summer": (7, 1)}'),
             "PERIODS['summer']: that is already a season"),
            (dict(EVENTS='{"christmas": ("12-24", "12-26")}'),
             "EVENTS['christmas']: give its first and last day"),
            (dict(EVENTS='{"christmas": ((12, 24),)}'),
             "EVENTS['christmas']: give its first and last day"),
            (dict(EVENTS='{"summer": ((9, 20), (9, 30))}'),
             "EVENTS['summer']: that is already a season"),
            (dict(EVENTS='{"odd": {"days": (31,), "months": (2,)}}'), "never happens"),
            (dict(EVENTS='{"x": ((12, 24), (12, 26))}', PERIODS='{"x": (7, 1)}'),
             "both a period and an event")):
        refused(cfg(**tables), says)
    return "11 bad periods and events refused, each named"


@case
def t_mods_that_cannot_work_are_refused():
    entry = '{"when": ("winter",), "above": "Grass Compat"}'
    for table, says in (
            ('{"Seasons of the Zone": %s}' % entry, "that is this mod itself"),
            ('{"Winter Pack": {"when": ("winter",), "above": "Winter Pack"}}',
             '"above" is the mod itself'),
            ('{"Winter Pack": {"when": ("winter",), "above": "Map Pack"}, '
             '"Map Pack": {"when": ("winter",), "above": "Winter Pack"}}', "in a circle"),
            ('{"Winter Pack": {"when": ("winter",), "seasons": ("winter",), '
             '"above": "Grass Compat"}}', 'both "when" and "seasons"'),
            ('{"Winter Pack ": %s}' % entry, "spaces at its start or end"),
            ('{5: %s}' % entry, "is not a name in quotes"),
            ('{"Winter Pack": {"When": ("winter",), "above": "Grass Compat"}}',
             '(it has "When")'),
            ('{"Winter Pack": {"when": (), "above": "Grass Compat"}}', '"when" is empty')):
        refused(cfg(TOGGLE_MODS=table), says)
    return "8 kinds of entry refused, from the mod itself to a loop of anchors"


@case
def t_the_weather_a_mod_can_be_scoped_to_is_accepted():
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("freezing", "thaw"), '
                                               '"above": "Grass Compat"}}'))
        rc, out = status(d)
        assert rc == 0 and "needs fixing" not in out, out
    return "freezing and thaw, as docs/API.md says"


@case
def t_texture_sets_that_cannot_be_read_are_refused():
    for table, says in (
            ('{"Base Grass": {"archive": "grass.zip", "options": {"summer": ["Summer"]}}}',
             "must be a .7z or .rar"),
            ('{"Base Grass": {"archive": "grass.7z", "options": {"christmas": ["X"]}}}',
             '"christmas" in "options" is not a season or a period')):
        refused(cfg(LAYOUT=table, EVENTS='{"christmas": ((12, 24), (12, 26))}'), says)
    return "a .zip and an event's options"


@case
def t_the_config_is_read_fresh_every_time():
    """Python's bytecode cache trusts a copy whose source has the same size and whole-second
    time. configure.py can save twice in a second, and season.py then ran the first."""
    a = cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("spring",), "above": "Grass Compat"}}')
    b = a.replace('("spring",)', '("autumn",)')
    assert len(a) == len(b)
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=a)
        path = os.path.join(d, "_tools", "seasons_config.py")
        st = os.stat(path)
        import subprocess
        # without -B, as play.bat runs it: the old import would cache this version
        ask = [sys.executable, os.path.join(d, "_tools", "season.py"), "status", "--season", "autumn"]
        r = subprocess.run(ask, capture_output=True, text=True, cwd=d)
        assert "(today: off)" in r.stdout, "the first config wasn't read:\n" + r.stdout + r.stderr
        io.open(path, "w", encoding="utf-8").write(b)
        os.utime(path, (st.st_atime, st.st_mtime))
        r = subprocess.run(ask, capture_output=True, text=True, cwd=d)
        out = r.stdout + r.stderr
        # autumn, whatever today is, so the new version switches Winter Pack on
        assert "(today: on)" in out, "ran the old config:\n" + out
    return "a second save in the same second, same size, is what runs"


@case
def t_a_config_in_another_encoding_is_a_message():
    head = "# Зимние текстуры\n"
    with tempfile.TemporaryDirectory() as d:
        tc.install(d)
        path = os.path.join(d, "_tools", "seasons_config.py")
        io.open(path, "w", encoding="utf-16").write(BASE)
        rc, out = status(d)
        assert rc != 0 and "UTF-16" in out, out
        io.open(path, "w", encoding="cp1251").write(head + BASE)
        rc, out = status(d)
        assert rc != 0 and "not saved as UTF-8" in out, out
        io.open(path, "w", encoding="cp1251").write("# -*- coding: cp1251 -*-\n" + head + BASE)
        rc, out = status(d)
        assert rc == 0 and "needs fixing" not in out, out
    return "UTF-16 and cp1251 named; cp1251 with a coding line runs"


@case
def t_exit_in_the_config_is_a_message():
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config="import sys\nsys.exit(0)\n" + BASE)
        rc, out = status(d)
        assert rc != 0 and "stops the program" in out and "line 2" in out, out
    return "line 2, and a message, not a silent exit 0"


@case
def t_every_assignment_to_a_table_is_seen():
    refused(cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}')
            + "if True:\n    TOGGLE_MODS = {}\n", "sets TOGGLE_MODS again")
    refused(cfg(TOGGLE_MODS='{\n    "Winter Pack": {"when": ("winter",), "above": "Grass Compat"},'
                            '\n    "Winter Pack": {"when": ("spring",), "above": "Grass Compat"},'
                            '\n}'), 'lists "Winter Pack" twice')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=BASE.replace("CALENDAR = None",
                                          "CALENDAR: dict\nCALENDAR = None"))
        rc, out = status(d)
        assert rc == 0 and "needs fixing" not in out, "a bare annotation was counted:\n" + out
    return "a table replaced in an if, an entry listed twice; a bare annotation is no assignment"


STAMP = 1700000000                  # 2023-11-14: one time for every file of a set


def with_archive(d, when=None, downloads="downloads"):
    """downloads/grass.7z with a Summer and a Winter set, and Base Grass holding Summer.
    Their a.dds are the same size; `when`, a time, is given to all three, as a packer that
    stamps one time and an install from the archive leave them. `downloads` is the folder
    the archive goes in."""
    import py7zr
    src = os.path.join(d, "_arch")
    for opt in ("Summer", "Winter"):
        p = os.path.join(src, opt, "gamedata", "textures", "grass", "a.dds")
        os.makedirs(os.path.dirname(p))
        io.open(p, "w").write(opt)
        if when is not None:
            os.utime(p, (when, when))
    os.makedirs(os.path.join(d, downloads), exist_ok=True)
    with py7zr.SevenZipFile(os.path.join(d, downloads, "grass.7z"), "w") as z:
        for opt in ("Summer", "Winter"):
            z.writeall(os.path.join(src, opt), opt)
    live = os.path.join(d, "mods", "Base Grass", "gamedata", "textures", "grass")
    for f in os.listdir(live):
        os.remove(os.path.join(live, f))
    io.open(os.path.join(live, "a.dds"), "w").write("Summer")
    if when is not None:
        os.utime(os.path.join(live, "a.dds"), (when, when))
    return os.path.join(live, "a.dds")


@case
def t_gaps_in_the_texture_sets_do_not_stop_a_launch():
    """A LAYOUT mod that is not installed, or has no option for today's season, is left as
    it is. Both crashed apply, which play.bat runs before every launch."""
    layout = ('{"Ghost Grass": {"archive": "grass.7z", "options": {"autumn": ["Summer"]}}, '
              '"Base Grass": {"archive": "grass.7z", "options": {"summer": ["Summer"], '
              '"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout))
        with_archive(d)
        rc, out = status(d, "apply", "--season", "autumn")
        assert rc == 0, out
        assert "not in mods/ - left alone" in out, out
        assert "no option for autumn in LAYOUT - what it has stays" in out, out
        assert not os.path.isdir(os.path.join(d, "mods", "Ghost Grass")), "made Ghost Grass"
        grass = os.path.join(d, "mods", "Base Grass", "gamedata", "textures", "grass", "a.dds")
        assert io.open(grass).read() == "Summer", "restaged the textures"
    return "Ghost Grass and a missing autumn option: named, and left alone"


@case
def t_a_mod_name_in_the_wrong_case_is_kept_out_of_the_modlist():
    """Windows finds "winter pack" for "Winter Pack"; modlist.txt does not, and apply wrote
    a line for a mod MO2 has no folder for."""
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"winter pack": {"when": ("autumn",), '
                                                '"above": "Grass Compat"}}'))
        ml = os.path.join(d, "profiles", "Default", "modlist.txt")
        before = io.open(ml, encoding="utf-8").read()
        rc, out = status(d, "apply")
        assert rc == 0 and "not installed" in out and 'MO2 has "Winter Pack"' in out, out
        assert io.open(ml, encoding="utf-8").read() == before, "modlist.txt was changed"
    return "not installed, with the right name; modlist.txt untouched"


@case
def t_a_skipped_mod_is_not_reported_as_done():
    """An anchor no mod in the list answers to skips its mod, and the summary counts it.
    A typo in the letters: since 2.1.1 a difference only in case or punctuation is taken
    as the same mod renamed by an update."""
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("autumn",), '
                                                '"above": "Grass Compot"}}',
                                 SOUND_SRC='"No Such Mod"'))
        rc, out = status(d)
        assert "skipped: the mod it wins over" in out and "1 seasonal mod skipped" in out, out
        assert "already on" not in out, out
        assert '"No Such Mod" is not in MO2\'s mod list' in out, out
    return "the anchor typo counted in the summary; the sound source named"


@case
def t_names_reach_the_game():
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(NAMES='{"winter_snow": "The Long Cold"}'))
        game, tex = tc.with_mod(d)
        rc, out = status(d, "dial")
        body = io.open(game, encoding="cp1251").read()
        assert rc == 0 and "custom = true" in body and "name_winter_snow = The Long Cold" in body, \
            out + body
        assert tc.drawn(tex) == 32, "no dial drawn for the name"
    for table, says in (('{"winter_snow": "x" * 21}', "21 characters"),
                        ('{"winter_snow": "Χειμώνας"}', "letters the game can't show"),
                        ('{"summer": "Winter"}', "would both be called"),
                        ('{"winter_snow": "a;b"}', "can't contain"),
                        ('{"deep winter": "Cold"}', "not a season")):
        refused(cfg(NAMES=table), says)
    return "a name drawn and handed on; five bad ones refused"


@case
def t_a_missing_archive_skips_only_its_texture_set():
    """An archive gone from downloads/ stopped status and apply whole, so play.bat launched
    with no seasonal mod switched. Only that texture set is skipped now, and one with no
    option for the day is named but not counted: it would not have changed."""
    layout = ('{"Base Grass": {"archive": "gone.7z", "options": {"summer": ["Summer"], '
              '"autumn": ["Autumn"]}}, "Grass Compat": {"archive": "gone.rar", '
              '"options": {"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout, TOGGLE_MODS='{"Winter Pack": {"when": '
                                 '("autumn",), "above": "Grass Compat"}}'))
        grass = os.path.join(d, "mods", "Base Grass", "gamedata", "textures", "grass")
        before = {f: io.open(os.path.join(grass, f)).read() for f in os.listdir(grass)}
        rc, out = status(d, "apply", "--season", "autumn")
        assert rc == 0, out
        assert "gone.7z is not in downloads" in out and "gone.rar is not in downloads" in out \
            and "1 texture set skipped" in out, out
        ml = io.open(os.path.join(d, "profiles", "Default", "modlist.txt"),
                     encoding="utf-8").read()
        assert "+Winter Pack" in ml, "the seasonal mods were not switched:\n" + out
        after = {f: io.open(os.path.join(grass, f)).read() for f in os.listdir(grass)}
        assert after == before, "the texture set was changed"
    return "both archives named, one set skipped and left alone; Winter Pack still switched"


@case
def t_the_file_check_judges_the_order_apply_leaves():
    """The check ran on MO2's order as it was, not as apply leaves it, so right after a mod
    was set to win over another it still said the other won, and to swap them."""
    def run(mods=tc.MODS, **tables):
        with tempfile.TemporaryDirectory() as d:
            tc.install(d, config=cfg(**tables), mods=mods)
            rc, out = status(d, "status")
            assert rc == 0, out
            return out.splitlines()

    def naming(lines, *names):
        return [i for i, l in enumerate(lines) if all(n in l for n in names)]

    # Winter Overlay is above Winter Pack in MO2, and Winter Pack is set to win over it
    lines = run(TOGGLE_MODS='{"Winter Overlay": {"when": ("winter",), "above": "Base Grass"}, '
                            '"Winter Pack": {"when": ("winter",), "above": "Winter Overlay"}}')
    assert not naming(lines, "Winter Overlay", "Winter Pack"), "\n".join(lines)
    # the control: set to win over Grass Compat, Winter Pack stays under Winter Overlay,
    # which wins one of its files; said beside the mods, not above the date
    lines = run(TOGGLE_MODS='{"Winter Overlay": {"when": ("winter",), "above": "Base Grass"}, '
                            '"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}')
    both = naming(lines, "Winter Overlay", "Winter Pack")
    assert both and both[0] > naming(lines, "  season ")[0], "\n".join(lines)
    # at the bottom, under both grass mods: apply lifts it above them, so nothing wins
    low = ([m for m in tc.MODS if m[0] != "Winter Pack"]
           + [m for m in tc.MODS if m[0] == "Winter Pack"])
    lines = run(low, TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), '
                                 '"above": "Grass Compat"}}')
    assert not [l for l in lines if l.startswith("  ! Winter Pack")], "\n".join(lines)

    # A mod MO2 does not list yet, and an "above" changed while MO2's list stays as it was:
    # apply runs the check again, and places the mod where apply will add it
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), '
                                             '"above": "Grass Compat"}}'))
        ml = os.path.join(d, "profiles", "Default", "modlist.txt")
        text = io.open(ml, encoding="utf-8", newline="").read()
        io.open(ml, "w", encoding="utf-8", newline="").write(
            text.replace("-Winter Pack\r\n", ""))
        rc, out = status(d, "status")
        assert rc == 0 and "  ! Winter Pack" not in out, out
        io.open(os.path.join(d, "_tools", "seasons_config.py"), "w", encoding="utf-8").write(
            cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), "above": "Base Grass"}}'))
        rc, out = status(d, "apply", "--dry-run")
        assert rc == 0 and '  ! Winter Pack loses 1 file to "Grass Compat"' in out, out
    return "no swap asked for; the rival, the lift and a new above each judged as apply leaves"


@case
def t_sound_gating_switched_off_is_said_as_off():
    """With gating off in MCM apply takes the soundscape out, but status said it would move
    to the season."""
    presets = "configs/environment/ambients/presets/a.ltx"
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(SOUND_SRC='"Ambience"'),
                   mods=tc.MODS + [("Ambience", True, [presets])])
        staged = os.path.join(d, "mods", "Seasonal Soundscape", "gamedata",
                              *presets.split("/"))
        os.makedirs(os.path.dirname(staged))
        io.open(staged, "w").write(";; seasonal-soundscape season=summer cuts=0\n")
        ow = os.path.join(d, "overwrite", "gamedata", "configs")
        os.makedirs(ow)
        io.open(os.path.join(ow, "axr_options.ltx"), "w").write(
            "[mcm]\nseasons_zone/main/stage_sound = false\n")
        rc, out = status(d, "status", "--season", "autumn")
        said = [l for l in out.splitlines() if l.startswith("  => sound")]
        assert rc == 0 and said == ["  => sound   : summer -> off (gating is off in MCM)"], out
        rc, out = status(d, "apply", "--season", "autumn")
        assert rc == 0 and not os.path.exists(staged), out
    return "summer -> off, and apply takes it out"


@case
def t_season_lists_what_it_can_stage():
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(EVENTS='{"xmas": ((12, 24), (12, 26))}'))
        rc, out = status(d, "status", "--season", "wintr")
        assert rc != 0 and ("These are: spring, summer, autumn, winter, winter_snow, "
                            "late_winter, xmas") in out, out
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(CALENDAR='{"summer": (5, 1), "winter_snow": (11, 15)}'))
        rc, out = status(d, "status", "--season", "late_winter")
        assert rc != 0 and "has late winter off. These are: summer, winter_snow" in out, out
    return "the seasons in their usual order, then events; a season that is off said so"


@case
def t_a_mod_set_to_win_through_another_is_not_a_note():
    """Winter Overlay wins over Winter Maps, which wins over Winter Pack: that Overlay wins
    Pack's files is the setup, not a mistake to point at. And the hint to check again after
    enabling a mod is said once, not under every mod it applies to."""
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=(
            '{"Winter Overlay": {"when": ("winter",), "above": "Winter Maps"}, '
            '"Winter Maps": {"when": ("winter",), "above": "Winter Pack"}, '
            '"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}')))
        rc, out = status(d, "status")
        assert rc == 0 and "Winter Overlay\" wins" not in out, out
    # the control: set to win over something else, the same overlap is worth a note
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=(
            '{"Winter Overlay": {"when": ("winter",), "above": "Base Grass"}, '
            '"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}')))
        rc, out = status(d, "status")
        assert rc == 0 and "\"Winter Overlay\" wins 1 of Winter Pack" in out, out
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=(
            '{"Grass Compat": {"when": ("winter",), "above": "Base Grass"}, '
            '"Map Pack": {"when": ("winter",), "above": "Lonely Mod"}}')))
        rc, out = status(d, "status")
        assert out.count("would win some of") == 2, out
        assert out.count("After enabling one") == 1, out
    return "an overlap through the chain left alone, the control noted; one hint for two mods"


@case
def t_a_clash_is_found_from_folder_listings():
    """The check asked the disk for each file of each seasonal mod in each mod above it, a
    million times on an install of 976 mods. It lists the folders they share now, once each,
    and finds the same files: the plain way is the reference here."""
    import random
    import season
    rnd = random.Random(7)
    names = ["textures", "Textures", "lfo", "LFO", "a.dds", "A.DDS", "b.dds", "maps", "x"]
    checked = found = 0
    with tempfile.TemporaryDirectory() as d:
        tops = [os.path.join(d, "mod%d" % i) for i in range(12)]
        for top in tops[:-1]:                           # the last one has no folder at all
            os.makedirs(top)
            for _ in range(rnd.randint(1, 25)):
                rel = [rnd.choice(names) for _ in range(rnd.randint(1, 4))]
                p = os.path.join(top, *rel)
                try:                                    # "x" is a file here, a folder there
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    io.open(p, "a").close()
                except OSError:
                    pass
        listings, asked, real = season._Listings(), [], os.scandir
        season.os.scandir = lambda p: asked.append(p) or real(p)
        try:
            for a in tops:
                tree = {}
                for r, _, fs in os.walk(a):
                    rel = "" if r == a else os.path.relpath(r, a)
                    if fs:
                        tree[rel] = [os.path.join(rel, f) for f in fs]
                del asked[:]
                for b in tops:
                    want = {p for ps in tree.values() for p in ps
                            if os.path.isfile(os.path.join(b, p))}
                    got = listings.having(b, tree)
                    assert got == want, (a, b, sorted(got ^ want))
                    checked, found = checked + 1, found + len(want)
                assert len(asked) == len(set(asked)), "a folder was listed twice"
            for b in tops:                              # all of it again, from memory
                del asked[:]
                listings.having(b, tree)
                assert not asked, asked
        finally:
            season.os.scandir = real
    assert found > 100, found
    return "%d pairs of mods, %d shared files, as the disk itself says" % (checked, found)


@case
def t_files_the_same_byte_for_byte_are_no_clash():
    """A difference past the first piece read counts, and so does a file that is shorter."""
    import season
    big = bytes(range(256)) * 1200                      # 300 KB, past the first piece
    with tempfile.TemporaryDirectory() as d:
        def made(name, data):
            p = os.path.join(d, name)
            with io.open(p, "wb") as f:
                f.write(data)
            return p
        a = made("a", big)
        same = {n: season._same_file(a, made(n, data)) for n, data in (
            ("copy", big), ("first byte", b"x" + big[1:]), ("last byte", big[:-1] + b"x"),
            ("just past the piece", big[:65536] + b"x" + big[65537:]), ("shorter", big[:-1]))}
        assert same.pop("copy") and not any(same.values()), same
        assert season._same_file(made("e", b""), made("f", b"")), "two empty files"
        assert not season._same_file(a, os.path.join(d, "gone")), "a file that isn't there"
    return "a copy is; one off at the start, at the end, past the first piece or short is not"


@case
def t_files_hashed_side_by_side_come_out_as_one_by_one():
    """What is staged is known by its files' hashes, so each has to be its own file's:
    sizes on both sides of the piece read at a time, more files than are hashed at once,
    and two of one size and one time that differ."""
    import hashlib
    import season
    piece, season.HASH_PIECE = season.HASH_PIECE, 4096
    try:
        with tempfile.TemporaryDirectory() as d:
            want = {}
            for i in range(60):
                size = (0, 1, 4095, 4096, 4097, 8192, 50000 + i)[i % 7]
                rel = "%s/f%02d.dds" % (("a", "b/c")[i % 2], i)
                data = (b"%d " % i * (size // 2 + 1))[:size]
                p = os.path.join(d, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with io.open(p, "wb") as f:
                    f.write(data)
                os.utime(p, (STAMP, STAMP))
                want[rel] = hashlib.md5(data).hexdigest()
            got = season.hashes(d)
            assert got == want, [k for k in want if got.get(k) != want[k]]
            assert got["a/f04.dds"] != got["b/c/f11.dds"], "two files of one size and time"
            assert season.hashes(os.path.join(d, "gone")) == {}, "a folder that isn't there"
            try:
                season.md5_each([os.path.join(d, "a", "f00.dds"), os.path.join(d, "gone")])
                raise AssertionError("a file that can't be read went by without a word")
            except OSError:
                pass
    finally:
        season.HASH_PIECE = piece
    return "60 files, empty to 12 pieces, each its own hash; one that can't be read is said"


@case
def t_every_seasonal_mod_has_a_section_and_a_checkbox_of_its_own():
    """Mods whose names differ only in punctuation, long names that start alike, and names in
    letters the game's files can't hold got one key between them, so season_mods.ltx had a
    section twice, which stops the game as it loads; and an MCM uncheck for a Polish name
    was never read back."""
    import season
    long = "Seasonal Grass and Trees Overhaul by Someone Winter Edition "
    names = ["Winter Pack", "Winter-Pack", long + "A", long + "B", "雪地",
             "冬天", "Śnieg na drzewach"]
    mods = tc.MODS + [(n, False, ["textures/x/%d.dds" % i]) for i, n in enumerate(names)]
    toggle = "{%s}" % ", ".join('%r: {"when": ("winter",), "above": "Base Grass"}' % n
                                for n in names)
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=toggle), mods=mods)
        tc.with_mod(d)
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0, out
        ltx = io.open(os.path.join(d, "mods", "Seasons of the Zone", "gamedata", "configs",
                                   "season_mods.ltx"), encoding="cp1251").read()
        sections = [l for l in ltx.splitlines() if l.startswith("[")]
        assert len(set(sections)) == len(sections) == len(names) + 1, sections
        assert not [s for s in sections if "?" in s], sections
        # a mod that ships one file says so in the singular in its MCM hover; Winter Pack
        # has the files of the one by that name in the usual set too
        xml = io.open(os.path.join(d, "mods", "Seasons of the Zone", "gamedata", "configs",
                                   "text", "eng", "ui_mcm_seasons_mods.xml"),
                      encoding="cp1251").read()
        assert xml.count(". 1 file, ") == len(names) - 1 and "1 files" not in xml, xml
        ow = os.path.join(d, "overwrite", "gamedata", "configs")
        os.makedirs(ow)
        io.open(os.path.join(ow, "axr_options.ltx"), "w", encoding="cp1251").write(
            "[mcm]\nseasons_zone/winter/mod_%s = false\n" % season.mod_keys(names)[names[-1]])
        rc, out = status(d, "status", "--season", "winter")
        line = [l for l in out.splitlines() if "nieg na drzewach" in l]
        assert rc == 0 and line and "unchecked for this season in MCM" in line[0], out
    return "%d sections, each once; the Polish uncheck read back" % len(sections)


@case
def t_a_file_that_cant_be_written_stops_apply_in_words():
    """A read-only season_staged.ltx, met after apply has switched a mod, ended in a
    traceback; and play.bat then said the mods stayed as they were. apply says why it
    stopped, and play.bat's words, its own English and season.py's alike, say to read what
    it did."""
    import season
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"Lonely Mod": {"when": ("winter",), '
                                             '"above": "Base Grass"}}'))
        tc.with_mod(d)
        staged = os.path.join(d, "mods", "Seasons of the Zone", "gamedata", "configs",
                              "season_staged.ltx")
        io.open(staged, "w").write("[staged]\n")
        os.chmod(staged, 0o444)
        try:
            rc, out = status(d, "apply", "--season", "winter")
        finally:
            os.chmod(staged, 0o666)
        assert rc == 1 and "Stopped: [Errno 13] Permission denied" in out \
            and "Run play.bat again." in out, out
    bat = io.open(os.path.join(os.path.dirname(HERE), "play.bat"), encoding="utf-8").read()
    for key in ("checking", "stopped", "starting"):
        assert "season.py\" say %s " % key in bat, key
    # the English play.bat echoes when season.py can't say it: the lines of the ( ) block
    lines = bat.splitlines()
    start = next(n for n, l in enumerate(lines) if "say stopped" in l) + 1
    end = next(n for n in range(start, len(lines)) if lines[n].strip() == ")")
    fallback = [l.strip()[len("echo  "):] for l in lines[start:end]]
    assert "\n".join(fallback) == season.play_words("stopped"), fallback
    return "stopped in words; play.bat's English is season.py's"


@case
def t_a_profile_named_in_another_alphabet():
    # MO2 keeps the profile's name as UTF-8 bytes in Qt's escapes; read as written, it named
    # a folder that doesn't exist and play.bat said this was no Mod Organizer install
    names = {"NPC \\xd0\\xbe\\xd1\\x82 GFY": "NPC от GFY",
             "GAMMA (test)": "GAMMA (test)"}
    toggle = cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), "above": "Base Grass"}}')
    for written, name in names.items():
        with tempfile.TemporaryDirectory() as d:
            tc.install(d, config=toggle)
            tc.with_mod(d)
            os.rename(os.path.join(d, "profiles", "Default"), os.path.join(d, "profiles", name))
            io.open(os.path.join(d, "ModOrganizer.ini"), "w", encoding="utf-8").write(
                "[General]\r\nselected_profile=@ByteArray(%s)\r\n" % written)
            rc, out = status(d)
            assert rc == 0 and "Mod Organizer install" not in out, out
            assert "Winter Pack" in out and "(today:" in out, out
            rc, out = status(d, "apply")
            lines = io.open(os.path.join(d, "profiles", name, "modlist.txt"),
                            encoding="utf-8").read().splitlines()
            assert rc == 0 and len(lines) == len(tc.MODS) + 1, (out, lines)
    # a profile MO2 names that isn't there: the ones that are, and what to do
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=toggle)
        tc.with_mod(d)
        io.open(os.path.join(d, "ModOrganizer.ini"), "w", encoding="utf-8").write(
            "[General]\r\nselected_profile=@ByteArray(Gone)\r\n")
        rc, out = status(d)
        assert rc == 2 and "profiles\\Gone\\modlist.txt" in out and ": Default" in out \
            and "pick the profile you play in" in out and "Open in Explorer" not in out, out
    return ("a Cyrillic profile and one with parentheses: status reads them, apply writes "
            "them; a missing one names those there")


@case
def t_the_game_s_clock_stages_the_zone_s_season():
    # With MCM's calendar on the game's clock, play.bat goes by the Zone's date the game
    # last wrote to appdata, not the real one; with none written yet, by the real date,
    # and says so. The Zone's date is put in a season the real date isn't in.
    import datetime
    sys.path.insert(0, HERE)
    import season
    real = datetime.date.today()
    zone = datetime.date(2018, 7, 1) if season.season_for(real) == "winter_snow" \
        else datetime.date(2018, 12, 15)
    want = season.season_label(season.season_for(zone))
    toggle = cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("%s",), "above": "Base Grass"}}'
                 % season.season_for(zone))
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=toggle)
        tc.with_mod(d)
        game = os.path.join(d, "ANOMALY")
        io.open(os.path.join(d, "ModOrganizer.ini"), "a", encoding="utf-8").write(
            "gamePath=@ByteArray(%s)\r\n" % game.replace("\\", "\\\\"))
        store = os.path.join(d, "overwrite", "gamedata", "configs", "axr_options.ltx")
        os.makedirs(os.path.dirname(store))
        io.open(store, "w", encoding="cp1251").write(
            "[mcm]\nseasons_zone/main/clock = game\n")
        os.makedirs(os.path.join(game, "appdata"))
        rc, out = status(d)
        assert rc == 0 and real.isoformat() in out and "no date saved yet" in out, out
        io.open(os.path.join(game, "appdata", "seasons_clock.txt"), "w").write(
            "; written by the game\nzone = %s\ngame = 2018-11-02 14:31\nspeed = 7\n"
            % zone.isoformat())
        rc, out = status(d)
        assert rc == 0 and "%s   (the Zone's date, by the game's clock)" % zone.isoformat() \
            in out, out
        line = [l for l in out.splitlines() if l.strip().startswith("season ")]
        assert line and want in line[0], (want, line)
        assert "Winter Pack" in out and "(today: on)" in out, out
        # on the real date again: the file is left alone and the real date decides
        io.open(store, "w", encoding="cp1251").write("[mcm]\nseasons_zone/main/clock = real\n")
        rc, out = status(d)
        assert rc == 0 and real.isoformat() in out and "game's clock" not in out, out
    return "no date yet: the real one, said; the Zone's %s: %s staged; real again" % (
        zone.isoformat(), want)


@case
def t_the_clock_file_mo2_put_in_overwrite_counts():
    """The game makes seasons_clock.txt in appdata, a folder Atmospherics ships files to, so
    MO2 can put the new file in its overwrite folder; season.py read only the game folder's,
    and ran on the real date. Of the two, the one written last counts."""
    import datetime
    first, later = datetime.date(2018, 12, 15), datetime.date(2019, 7, 1)
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=BASE)
        tc.with_mod(d)
        game = os.path.join(d, "ANOMALY")
        io.open(os.path.join(d, "ModOrganizer.ini"), "a", encoding="utf-8").write(
            "gamePath=@ByteArray(%s)\r\n" % game.replace("\\", "\\\\"))
        store = os.path.join(d, "overwrite", "gamedata", "configs", "axr_options.ltx")
        os.makedirs(os.path.dirname(store))
        io.open(store, "w", encoding="cp1251").write("[mcm]\nseasons_zone/main/clock = game\n")
        os.makedirs(os.path.join(game, "appdata"))
        moved = os.path.join(d, "overwrite", "appdata", "seasons_clock.txt")
        os.makedirs(os.path.dirname(moved))
        mine = os.path.join(game, "appdata", "seasons_clock.txt")
        now = time.time()

        def clock(p, day, t):
            io.open(p, "w").write("zone = %s\ngame = 2018-11-02 14:31\nspeed = 7\n"
                                  % day.isoformat())
            os.utime(p, (t, t))

        def date_row():
            rc, out = status(d)
            assert rc == 0, out
            return [l for l in out.splitlines() if l.strip().startswith("date ")][0]

        clock(moved, first, now - 300)
        row = date_row()
        assert first.isoformat() + "   (the Zone's date" in row, "overwrite's unread: " + row
        clock(mine, later, now - 200)
        row = date_row()
        assert later.isoformat() in row, "the older file won: " + row
        os.utime(moved, (now - 100, now - 100))
        row = date_row()
        assert first.isoformat() in row, "the newer file lost: " + row
    return "overwrite\\appdata's file read; of two, the one written last"


@case
def t_a_failed_write_leaves_each_file_as_it_was():
    """seasons_config.py, modlist.txt and user.ltx were opened for writing, which empties
    them, then written: a write that failed (a full disk) left 0 bytes. The window said "Not
    saved" over an emptied config, and play.bat then ran on none. A write's failure is
    stood in for here; the rest is the shipped code."""
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS='{"Winter Pack": {"when": ("winter",), '
                                                '"above": "Grass Compat"}}'))
        drive = os.path.join(d, "full.py")
        io.open(drive, "w", encoding="utf-8").write(FULL_DISK)
        r = subprocess.run([sys.executable, "-B", drive, os.path.join(d, "_tools")], cwd=d,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        assert r.returncode == 0 and "Traceback" not in out, out
        for line in ("CONFIG False True Not saved: [Errno 28] No space left",
                     "DISABLE 28 True", "APPLY 28 True", "USER 28 True"):
            assert line in out, (line, out)
    return "seasons_config.py, modlist.txt (twice) and user.ltx: refused, each as it was"


FULL_DISK = r'''
import builtins, io, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import config_edit as ce
import season
real_open, real_io_open = builtins.open, io.open
FAIL = ("modlist.txt", "seasons_config.py", "user.ltx")


class Full(object):
    """A file open for writing whose writes all fail, as on a full disk."""
    def __init__(self, f):
        self.f = f

    def write(self, data):
        raise OSError(28, "No space left on device")

    def close(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.f.close()


def failing(opener):
    def open_(path, mode="r", *a, **k):
        f = opener(path, mode, *a, **k)
        name = os.path.basename(str(path))
        if "w" in mode and (name in FAIL or name.endswith(".tmp") and name[:-4] in FAIL):
            return Full(f)
        return f
    return open_


def same(p, before):
    return real_open(p, "rb").read() == before and not os.path.exists(p + ".tmp")


builtins.open, io.open = failing(real_open), failing(real_io_open)
cal = ce.Calendar()
before = real_open(ce.CONFIG, "rb").read()
cal.events["new_year"] = ((12, 31), (1, 1))
saved, lines = cal.save()
print("CONFIG", saved, same(ce.CONFIG, before), lines[0])
ml = season._modlist_path()
before = real_open(ml, "rb").read()
for what, run in (("DISABLE", lambda: season.disable_mod("Grass Compat")),
                  ("APPLY", lambda: season.apply_toggles(["winter"]))):
    try:
        run()
        print(what, "WROTE")
    except OSError as e:
        print(what, e.errno, same(ml, before))
atlas = os.path.join(season.MODS, "Grass Compat", "gamedata", "textures", "shaders",
                     "lut_atlas.dds")
os.makedirs(os.path.dirname(atlas))
with real_open(atlas, "wb") as f:
    f.write(season._dds_header(1) + bytes(season.LUT_GROUP))
user = os.path.join(season.ROOT, "user.ltx")
with real_open(user, "wb") as f:
    f.write(b"_preset Default\r\nssfx_lut (1.000000, 3.000000, 3.000000, 0.000000)\r\n")
before = real_open(user, "rb").read()
try:
    season.lut_reset(user)
    print("USER WROTE")
except OSError as e:
    print("USER", e.errno, same(user, before))
'''


@case
def t_a_set_that_spells_a_path_in_another_case_is_staged():
    """Two option folders that spell a path in different case: robocopy writes the new set
    over the old under the name the file already has, and the check after it went by the
    names' case, so it stopped the launch, and the next launch called the copy unrecognized
    and stopped again. The two a.dds are the same size and have one time, as two files
    written in one tick of the clock do: robocopy skipped the copy back to summer."""
    import py7zr
    layout = ('{"Base Grass": {"archive": "grass.7z", "options": {"summer": ["Summer"], '
              '"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout))
        src = os.path.join(d, "_arch")
        for opt, rel in (("Summer", ("textures", "grass", "a.dds")),
                         ("Winter", ("textures", "Grass", "A.dds"))):
            p = os.path.join(src, opt, "gamedata", *rel)
            os.makedirs(os.path.dirname(p))
            io.open(p, "w").write(opt)
            os.utime(p, (STAMP, STAMP))
        os.makedirs(os.path.join(d, "downloads"), exist_ok=True)
        with py7zr.SevenZipFile(os.path.join(d, "downloads", "grass.7z"), "w") as z:
            for opt in ("Summer", "Winter"):
                z.writeall(os.path.join(src, opt), opt)
        live = os.path.join(d, "mods", "Base Grass", "gamedata", "textures", "grass")
        for f in os.listdir(live):
            os.remove(os.path.join(live, f))
        io.open(os.path.join(live, "a.dds"), "w").write("Summer")
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "VERIFIED" in out and "MISMATCH" not in out, out
        assert io.open(os.path.join(live, "a.dds")).read() == "Winter", "not restaged"
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "installed: winter" in out and "VERIFIED" not in out, out
        rc, out = status(d, "apply", "--season", "summer")
        assert rc == 0 and "VERIFIED" in out, out
        assert io.open(os.path.join(live, "a.dds")).read() == "Summer", "not staged back"
    return "winter over summer's a.dds, known again at the next launch, and back to summer"


@case
def t_without_py7zr_a_set_swaps_with_gamma_s_own_7zip():
    """pip couldn't install py7zr on Python 3.15 at its release: its compiled parts weren't
    built for it. GAMMA's installer ships 7-Zip, and a texture set swaps from a .7z with
    that. With neither, the launch says what to install and changes no texture."""
    layout = ('{"Base Grass": {"archive": "grass.7z", "options": {"summer": ["Summer"], '
              '"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout))
        live = with_archive(d)
        env = tc.no_py7zr_env(d)
        rc, out = tc.run(d, "apply", "--season", "winter", tool="season.py", env=env)
        assert "need the py7zr package" in out and "No texture has been changed" in out, out
        assert io.open(live).read() == "Summer", "a texture changed with nothing to read it"
        if not tc.with_gamma_7zip(d):
            return "no 7-Zip here to copy - skipped"
        rc, out = tc.run(d, "apply", "--season", "winter", tool="season.py", env=env)
        assert rc == 0 and "VERIFIED" in out and "py7zr" not in out, out
        assert io.open(live).read() == "Winter", "not restaged"
        rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py", env=env)
        assert rc == 0 and "VERIFIED" in out, out
        assert io.open(live).read() == "Summer", "not staged back"
    return "refused with neither; with GAMMA's 7-Zip, winter staged and back to summer"


@case
def t_a_set_whose_files_have_the_other_s_size_and_time_is_staged():
    """robocopy skips a file whose size and time are the target's. A season's DDS can have
    both of the other season's: the same dimensions, and the one time a packer stamps on
    every file, kept by the install from the archive. The check after the copy stopped the
    launch, and every launch after it stopped the same way."""
    layout = ('{"Base Grass": {"archive": "grass.7z", "options": {"summer": ["Summer"], '
              '"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout))
        live = with_archive(d, when=STAMP)
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "VERIFIED" in out and "MISMATCH" not in out, out
        assert io.open(live).read() == "Winter", "not restaged"
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "installed: winter" in out and "VERIFIED" not in out, out
        # and back, from a winter set that has the archive's time again
        os.utime(live, (STAMP, STAMP))
        rc, out = status(d, "apply", "--season", "summer")
        assert rc == 0 and "VERIFIED" in out and "MISMATCH" not in out, out
        assert io.open(live).read() == "Summer", "not staged back"
    return "winter over summer's a.dds of the same size and time, and back"


@case
def t_a_mod_set_to_win_over_one_just_installed_is_placed_at_once():
    """Two seasonal mods configure.bat has just installed are in no list yet, and the first
    is set to win over the second. apply skipped the first for that launch, the second not
    being in MO2's list when it came to it, and said to pick another in its Wins over box."""
    toggle = ('{"Winter Overlay": {"when": ("winter",), "above": "Winter Pack"}, '
              '"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=toggle))
        ml = os.path.join(d, "profiles", "Default", "modlist.txt")
        text = io.open(ml, encoding="utf-8", newline="").read()
        io.open(ml, "w", encoding="utf-8", newline="").write(
            text.replace("-Winter Overlay\r\n", "").replace("-Winter Pack\r\n", ""))
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "skipped" not in out and "Wins over" not in out, out
        body = io.open(ml, encoding="utf-8").read().splitlines()[1:]
        at = body.index("+Grass Compat")
        assert body[at - 2:at] == ["+Winter Overlay", "+Winter Pack"], body
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "added" not in out and "moved" not in out, out
    return "both added, Overlay over Pack over Grass Compat; nothing left for the next launch"


@case
def t_the_newest_ten_copies_of_mo2_s_list_are_kept():
    """apply keeps a copy of MO2's list before it changes it, and kept every one: 52 on one
    install. Ten are kept, as of user.ltx and MCM's file. The folder holds copies made by
    hand too, named alike, and those stay."""
    toggle = '{"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}'
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=toggle))
        bk = os.path.join(d, "_baseline", "modfile-backups")
        os.makedirs(bk)
        old = ["modlist-202001%02d-120000-pre-toggle.txt" % n for n in range(1, 13)]
        by_hand = ["modlist-20191231-235959-pre-bisect.txt",
                   "modlist-20260913-095301-pre-lennic.txt", "modlist.txt.pre-painter",
                   "user.ltx-20261017-120000-pre-3dpda-off"]
        for f in old + by_hand:
            io.open(os.path.join(bk, f), "w").write(f)
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "disabled -> enabled" in out, out
        kept = sorted(os.listdir(bk))
        ours = [f for f in kept if f.endswith("-pre-toggle.txt")]
        assert len(ours) == 10 and ours[:9] == old[3:] and ours[9] not in old, kept
        assert "-Winter Pack" in io.open(os.path.join(bk, ours[9]), encoding="utf-8").read()
        assert [f for f in by_hand if f not in kept] == [], kept
    return "13 copies down to the newest 10, the one just made among them; 4 by hand stay"


@case
def t_texture_sets_come_from_the_downloads_folder_mo2_names():
    """MO2's settings can move its downloads folder, and configure.bat installs from the one
    they name; play.bat looked only in GAMMA\\downloads, so it skipped every texture set as
    not in downloads."""
    layout = ('{"Base Grass": {"archive": "grass.7z", "options": {"summer": ["Summer"], '
              '"winter": ["Winter"]}}}')
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(LAYOUT=layout))
        live = with_archive(d, downloads="Moved Downloads")
        io.open(os.path.join(d, "ModOrganizer.ini"), "a", encoding="utf-8", newline="").write(
            "\r\n[Settings]\r\ndownload_directory=%BASE_DIR%/Moved Downloads\r\n")
        rc, out = status(d, "apply", "--season", "winter")
        assert rc == 0 and "not in downloads" not in out and "VERIFIED" in out, out
        assert io.open(live).read() == "Winter", "not restaged"
    return "%BASE_DIR%/Moved Downloads, as MO2 writes it: winter staged from there"


OLD_PYTHON = r'''
import collections, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
sys.version_info = collections.namedtuple("version_info", "major minor micro releaselevel "
                                          "serial")(3, 7, 9, "final", 0)
import %s
print("IMPORTED")
'''


@case
def t_an_older_python_is_told_in_words():
    """Python 3.7: the config's checks read 3.8's syntax tree, so play.bat's first apply
    stopped on a traceback, and configure.bat's window on another. The tools say so in
    words before anything runs, whichever of the two starts them."""
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=BASE)
        drive = os.path.join(d, "old.py")
        for tool in ("season", "configure"):
            io.open(drive, "w", encoding="utf-8").write(OLD_PYTHON % tool)
            r = subprocess.run([sys.executable, "-B", drive, os.path.join(d, "_tools")], cwd=d,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            out = r.stdout + r.stderr
            assert r.returncode == 1 and "IMPORTED" not in out and "Traceback" not in out \
                and "need Python 3.8 or later, and this is Python 3.7.9" in out, (tool, out)
    return "season.py and configure.py each stop at once, naming the version"


RUNNING = r'''
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import season
print("RUNNING", season.running())
'''


def stand_in(where, name):
    """A program called `name` running from the folder `where`: cmd.exe under that name,
    waiting on its input, so it runs until the input is closed. No window; nothing sent."""
    exe = os.path.join(where, name)
    shutil.copy2(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32",
                              "cmd.exe"), exe)
    return subprocess.Popen([exe, "/d", "/q", "/k"], stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def seen_running(d, mo2_in):
    """season.running() in the scratch install at `d`, with a stand-in MO2 running from the
    folder `mo2_in`: the line it prints."""
    mo2 = stand_in(mo2_in, "ModOrganizer.exe")
    try:
        drive = os.path.join(d, "running.py")
        io.open(drive, "w", encoding="utf-8").write(RUNNING)
        r = subprocess.run([sys.executable, "-B", drive, os.path.join(d, "_tools")], cwd=d,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        mo2.stdin.close()
        mo2.wait(timeout=30)
    assert "Traceback" not in r.stdout + r.stderr, r.stdout + r.stderr
    return ([l for l in r.stdout.splitlines() if l.startswith("RUNNING")] or [r.stdout])[0]


@case
def t_mo2_open_is_seen_on_any_path():
    """MO2 open, in a GAMMA folder whose path has a letter past ASCII: PowerShell wrote the
    path in the console's code page and season.py read it as Windows' own, so with an
    a-umlaut MO2 read as closed, and modlist.txt was written under it; with a u-umlaut the
    path didn't decode, and running() stopped on a traceback. And MO2 started from the
    folder's own path while the tools ran from a junction to it read as closed too."""
    seen = []
    for folder in ("Sp\u00e4ter", "J\u00fcrgen", "\u0418\u0433\u0440\u044b"):
        with tempfile.TemporaryDirectory(prefix=folder + " ") as d:
            tc.install(d)
            got = seen_running(d, d)
            assert got == "RUNNING ['modorganizer.exe']", (folder, got)
            seen.append(folder)
    with tempfile.TemporaryDirectory() as d:
        real = os.path.join(d, "GAMMA")
        os.makedirs(real)
        tc.install(real)
        link = os.path.join(d, "Link to GAMMA")
        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", link, real], check=True,
                       capture_output=True)
        try:
            got = seen_running(link, real)
        finally:
            os.rmdir(link)                  # the junction only, never what it points to
        assert got == "RUNNING ['modorganizer.exe']", ("through a junction", got)
    return "MO2 seen under %s, and from a junction's other side" % ", ".join(seen)


@case
def t_with_mo2_open_no_dial_is_drawn():
    """A launch with MO2 open drew the dial for a new calendar first, which MO2 doesn't see
    until it starts again, then stopped at the seasonal mods saying nothing was changed.
    MO2 is asked about first now."""
    toggle = '{"Winter Pack": {"when": ("winter_snow",), "above": "Grass Compat"}}'
    calendar = '{"summer": (5, 1), "winter_snow": (11, 15)}'
    with tempfile.TemporaryDirectory() as d:
        tc.install(d, config=cfg(TOGGLE_MODS=toggle, CALENDAR=calendar))
        game, tex = tc.with_mod(d)
        mo2 = stand_in(d, "ModOrganizer.exe")
        try:
            rc, out = status(d, "apply", "--season", "winter_snow")
        finally:
            mo2.stdin.close()
            mo2.wait(timeout=30)
        assert rc == 1 and "Close modorganizer.exe first. Nothing was changed." in out, out
        assert tc.drawn(tex) == 0 and not os.path.exists(game), \
            "%d dial files drawn with MO2 open" % tc.drawn(tex)
        # the control: with MO2 closed it is drawn
        rc, out = status(d, "apply", "--season", "winter_snow")
        assert rc == 0 and tc.drawn(tex) == 32 and os.path.exists(game), out
    return "stopped before the dial, nothing written; drawn once MO2 is closed"


if __name__ == "__main__":
    print("  breaking the shipped season.py")
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-52s %s" % (fn.__name__[2:], fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-52s %s" % (fn.__name__[2:], e))
        except Exception as e:
            bad += 1
            print("  ERROR %-52s %s: %s" % (fn.__name__[2:], type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
