"""No Rain in Winter (winter_rain.py): copies of the weathers that rain, with no rain, made from
whichever copy wins in MO2, and told apart from their sources once those change.

Each case builds a small GAMMA folder in a scratch directory: mods/, MO2's overwrite/, and
weather files with rain_density lines the way Atmospherics writes them.

  python _tools/test_winter_rain.py
"""
import hashlib
import io
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import winter_rain as wr  # noqa: E402

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def weather(rain, nl="\r\n", extra=()):
    """A small weather file: two hours, the given rain_density at each, a commented line and
    an inline comment, the way Atmospherics lays them out."""
    lines = ["[00:00:00]",
             "        ambient                          = ambient_rain",
             "        rain_density                     = %s" % rain[0],
             ";       rain_density                     = 0.9",
             "        rain_color                       = 0.3, 0.3, 0.3",
             "",
             "[12:00:00]",
             "        rain_density                     = %s ; heaviest at noon" % rain[1],
             "        fog_density                      = 0.4"] + list(extra)
    return nl.join(lines) + nl


def tree(d, layout, overwrite=None):
    """mods/<mod>/gamedata/configs/environment/weathers/<file> = text, and overwrite's."""
    mods = os.path.join(d, "mods")
    for mod, files in layout.items():
        w = os.path.join(mods, mod, *wr.WEATHERS)
        os.makedirs(w, exist_ok=True)
        for f, text in files.items():
            with open(os.path.join(w, f), "wb") as fh:
                fh.write(text.encode("latin-1"))
    if overwrite:
        w = os.path.join(d, wr.OVERWRITE, *wr.WEATHERS)
        os.makedirs(w, exist_ok=True)
        for f, text in overwrite.items():
            with open(os.path.join(w, f), "wb") as fh:
                fh.write(text.encode("latin-1"))
    return mods


def copy_of(mods, f):
    return open(os.path.join(mods, wr.MOD, *wr.WEATHERS, f), "rb").read()


def kept_dry(src):
    """The copy's body as it should be, worked out here: each rain_density over 0 set to 0,
    its comment kept, and under it the rain it had as sotz_rain_density, '=' in place."""
    nl = "\r\n" if "\r\n" in src else "\n"
    out = []
    for line in src.split(nl):
        m = re.match(r"^( +rain_density +=  ?)([0-9.]+)( ;.*)?$", line)
        if m and float(m.group(2)) > 0:
            out.append(m.group(1) + "0" + (m.group(3) or ""))
            out.append(m.group(1).replace("rain_density     ", "sotz_rain_density") + m.group(2))
        else:
            out.append(line)
    return nl.join(out)


def sha(text):
    return hashlib.sha256(text.encode("latin-1")).hexdigest()


LAYOUT = {
    "Weather Expansion": {"w_rain5.ltx": weather(("0.66", "1")),
                          "w_clear4.ltx": weather(("0", "0.0"))},
    "Atmospherics": {"w_rain1.ltx": weather(("0.8", "0.5"), nl="\n"),
                     "w_storm1.ltx": weather(("1", "0.9"))},
    "GAMMA Weathers": {"w_rain1.ltx": weather(("0.2", "0.2"))},
    "Disabled pack": {"w_rain2.ltx": weather(("0.7", "0.7"))},
}
ORDER = [("Disabled pack", False), ("Weather Expansion", True), ("Atmospherics", True),
         ("GAMMA Weathers", True)]


@case
def t_the_winning_rainy_weathers_are_copied_dry():
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        sources, lines = wr.build(mods, ORDER)
        assert sources == {"Atmospherics": ["w_rain1.ltx", "w_storm1.ltx"],
                           "Weather Expansion": ["w_rain5.ltx"]}, sources
        assert lines == 6, "turned off %d rain lines, not 6" % lines
        for f, mod in (("w_rain1.ltx", "Atmospherics"), ("w_rain5.ltx", "Weather Expansion"),
                       ("w_storm1.ltx", "Atmospherics")):
            src = LAYOUT[mod][f]
            nl = "\r\n" if "\r\n" in src else "\n"
            got = copy_of(mods, f).decode("latin-1")
            first, body = got.split(nl, 1)
            assert first == wr.head_line(mod, sha(src)), "%s: first line %r" % (f, first)
            assert ", format %d." % wr.FORMAT in first, first
            want = kept_dry(src)
            assert body == want, "%s: the copy differs beyond its rain\n%r\n%r" % (f, body, want)
            assert ";       rain_density                     = 0.9" in body, "a comment changed"
            assert body.count(nl) == src.count(nl) + 2, "%s: not one kept line per change" % f
            assert "\n" not in body.replace("\r\n", "") or nl == "\n", "line endings mixed"
        names = sorted(os.listdir(os.path.join(mods, wr.MOD, *wr.WEATHERS)))
        assert names == ["w_rain1.ltx", "w_rain5.ltx", "w_storm1.ltx"], (
            "a dry weather, a losing copy or a disabled mod's was copied: %s" % names)
        assert os.path.isfile(os.path.join(mods, wr.MOD, "meta.ini")), "no meta.ini"
    return "3 rainy winners copied, 6 rain lines to 0, every other byte and line end kept"


@case
def t_a_changed_source_is_seen_and_made_again():
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        wr.build(mods, ORDER)
        assert wr.stale(mods, ORDER) == ([], [], []), "a fresh build reads as stale"
        newer = weather(("0.3", "0.3"), nl="\n")
        tree(d, {"Atmospherics": {"w_rain1.ltx": newer}})
        assert wr.stale(mods, ORDER) == ([], ["w_rain1.ltx"], []), wr.stale(mods, ORDER)
        wr.build(mods, ORDER)
        assert wr.stale(mods, ORDER) == ([], [], []), "a rebuild left it stale"
        assert sha(newer) in copy_of(mods, "w_rain1.ltx").decode("latin-1"), "old copy kept"

        order = [(n, on and n != "Weather Expansion") for n, on in ORDER]
        assert wr.stale(mods, order) == ([], [], ["w_rain5.ltx"]), wr.stale(mods, order)
        wr.build(mods, order)
        left = sorted(os.listdir(os.path.join(mods, wr.MOD, *wr.WEATHERS)))
        assert left == ["w_rain1.ltx", "w_storm1.ltx"], "a copy whose mod is off stayed: %s" % left

        tree(d, {"Atmospherics": {"w_rain3.ltx": weather(("0.5", "0.5"))}})
        assert wr.stale(mods, order) == (["w_rain3.ltx"], [], []), wr.stale(mods, order)
    return "a changed source, a mod switched off and a new weather each read as stale; rebuilt"


@case
def t_a_second_build_writes_nothing():
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        wr.build(mods, ORDER)
        folder = os.path.join(mods, wr.MOD)
        stamps = {}
        for r, _, fs in os.walk(folder):
            for f in fs:
                p = os.path.join(r, f)
                stamps[p] = os.stat(p).st_mtime_ns
        meta = os.path.join(folder, "meta.ini")
        os.utime(meta, ns=(10 ** 9, 10 ** 9))       # an old stamp a rewrite would replace
        stamps[meta] = os.stat(meta).st_mtime_ns
        wr.build(mods, ORDER)
        moved = [p for p, t in stamps.items() if os.stat(p).st_mtime_ns != t]
        assert not moved, "rewritten though unchanged: %s" % moved
    return "%d files left alone" % len(stamps)


@case
def t_files_that_are_not_ours_stay():
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        wr.build(mods, ORDER)
        mine = os.path.join(mods, wr.MOD, *wr.WEATHERS, "w_custom.ltx")
        with open(mine, "wb") as fh:
            fh.write(weather(("0.4", "0.4")).encode("latin-1"))
        wr.build(mods, [(n, on and n != "Weather Expansion") for n, on in ORDER])
        assert os.path.isfile(mine), "a file without our first line was removed"
        assert "w_custom.ltx" not in wr.made(mods), "a file without our first line counts as ours"
    return "a hand-made file in the folder is never touched"


@case
def t_overwrite_wins_and_the_mod_is_never_its_own_source():
    with tempfile.TemporaryDirectory() as d:
        ow = weather(("0.25", "0.25"))
        mods = tree(d, LAYOUT, overwrite={"w_rain1.ltx": ow})
        order = [(wr.MOD, True)] + ORDER
        first = wr.build(mods, order)
        assert wr.made(mods)["w_rain1.ltx"][:2] == (wr.OVERWRITE, sha(ow)), wr.made(mods)
        # built again with the mod enabled at the top of MO2's list: its own dry copies would
        # win, rain nowhere, and the weathers they were made from would drop out
        again = wr.build(mods, order)
        assert again == first, "the second build read the mod's own copies: %s" % (again,)
        assert sorted(wr.made(mods)) == ["w_rain1.ltx", "w_rain5.ltx", "w_storm1.ltx"], (
            "the mod's own copies counted as sources: %s" % sorted(wr.made(mods)))
        assert wr.anchor(mods, order, ["w_rain1.ltx", "w_rain5.ltx"]) == "Weather Expansion"
        assert wr.anchor(mods, order, ["w_storm1.ltx"]) == "Atmospherics"
        assert wr.anchor(mods, order, ["w_rain2.ltx"]) is None, "a disabled mod was picked"
        assert wr.anchor(mods, order, ["w_nothing.ltx"]) is None
    return "MO2's overwrite folder first, the mod itself never; it wins over the top source"


@case
def t_rain_lines_are_read_as_numbers():
    for text, want in (("rain_density = 0", False), ("rain_density = 0.0", False),
                       ("  rain_density=0.001", True), ("\train_density = 1 ; storm", True),
                       ("; rain_density = 0.9", False), ("rain_density_x = 0.9", False),
                       ("rain_density = ", False)):
        assert wr.rains(text) is want, "%r read as %s" % (text, not want)
    body, n = wr.dry("a = 1\nrain_density = 0.7 ; wet\nrain_density = 0\n")
    assert (body, n) == ("a = 1\nrain_density = 0 ; wet\nsotz_rain_density = 0.7\n"
                         "rain_density = 0\n", 1), (body, n)
    assert not wr.rains(body), "the kept rain counts as rain"
    return "zero, blank, commented and longer keys don't rain; one line changed, its rain kept"


@case
def t_a_line_with_an_ending_of_its_own_is_dried_too():
    """A CRLF weather with a line that ends in LF alone, as an edit in another editor
    leaves it: rains() saw the rain on or after that line, but dry() split on CRLF only,
    so the line didn't match and its rain stayed on in the winters. The game ends a line
    at a CR or an LF, as rains() does; each line keeps its own ending."""
    src = ("[00:00:00]\r\nrain_density = 0.6\r\nsky = 1\r\n"
           "[01:00:00]\nrain_density = 0.8\r\n"          # the line before ends in LF alone
           "[02:00:00]\r\nrain_density = 0.7\nfog = 300\r\n"   # the rain line itself does
           "[03:00:00]\rrain_density = 0.5\r")                # a CR alone, an old Mac's
    body, n = wr.dry(src)
    assert not wr.rains(body), "rain left on: %s" % [l for l in body.splitlines()
                                                      if l.startswith("rain_density = 0.")]
    assert (body, n) == (
        "[00:00:00]\r\nrain_density = 0\r\nsotz_rain_density = 0.6\r\nsky = 1\r\n"
        "[01:00:00]\nrain_density = 0\r\nsotz_rain_density = 0.8\r\n"
        "[02:00:00]\r\nrain_density = 0\nsotz_rain_density = 0.7\nfog = 300\r\n"
        "[03:00:00]\rrain_density = 0\rsotz_rain_density = 0.5\r", 4), (body, n)
    body, n = wr.dry("rain_density = 0.4")
    assert (body, n) == ("rain_density = 0\nsotz_rain_density = 0.4", 1), (body, n)
    # cp1251's ellipsis, read as latin-1, is a line break to str.splitlines(), not the game
    assert not wr.rains("; heavy\x85rain_density = 0.9\r\n"), "a comment read as rain"
    return "an LF line before the rain and on it, and a CR alone: all 4 dried, each " \
           "ending kept; lines read as the game reads them"


@case
def t_a_copy_cut_short_is_made_again():
    """A copy cut short as it was written (a full disk, a lock) kept its first line, which
    names the right source, so it read as current, and the broken weather loaded every
    winter. A copy is written beside its place and moved in whole."""
    def cut(path, mode="r", *args, **kw):
        fh = open(path, mode, *args, **kw)
        if "w" not in mode:
            return fh

        class Full:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                fh.close()

            def write(self, data):
                fh.write(data[:len(data) // 3])
                raise OSError(28, "No space left on device")
        return Full()

    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        wr.build(mods, ORDER)
        newer = weather(("0.3", "0.3"), nl="\n")
        tree(d, {"Atmospherics": {"w_rain1.ltx": newer}})
        wr.open = cut
        try:
            wr.build(mods, ORDER)
            raise AssertionError("the full disk went unsaid")
        except OSError:
            pass
        finally:
            del wr.open
        got = wr.stale(mods, ORDER)
        assert got != ([], [], []), "a copy cut short reads as current"
        assert got == ([], ["w_rain1.ltx"], []), got
        w = os.path.join(mods, wr.MOD, *wr.WEATHERS)
        assert sorted(os.listdir(w)) == ["w_rain1.ltx", "w_rain5.ltx", "w_storm1.ltx"], \
            "left behind: %s" % sorted(os.listdir(w))
        old = LAYOUT["Atmospherics"]["w_rain1.ltx"]
        assert copy_of(mods, "w_rain1.ltx").decode("latin-1") == \
            wr.head_line("Atmospherics", sha(old)) + "\n" + kept_dry(old), "the old copy changed"
        wr.build(mods, ORDER)
        assert wr.stale(mods, ORDER) == ([], [], []), wr.stale(mods, ORDER)
        assert sha(newer) in copy_of(mods, "w_rain1.ltx").decode("latin-1"), "not made again"
    return "the write that fails leaves the old copy whole, read as changed; made again"


@case
def t_an_older_format_is_made_again():
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, LAYOUT)
        wr.build(mods, ORDER)
        p = os.path.join(mods, wr.MOD, *wr.WEATHERS, "w_rain5.ltx")
        raw = open(p, "rb").read().decode("latin-1")
        first, rest = raw.split("\r\n", 1)
        old = first.replace(", format %d." % wr.FORMAT, ".")
        assert old != first, "no format on the first line"
        open(p, "wb").write((old + "\r\n" + rest).encode("latin-1"))
        assert wr.made(mods)["w_rain5.ltx"][3] == 1, "a line without a format is not format 1"
        assert wr.stale(mods, ORDER) == ([], ["w_rain5.ltx"], []), wr.stale(mods, ORDER)
        wr.build(mods, ORDER)
        assert wr.made(mods)["w_rain5.ltx"][3] == wr.FORMAT
        assert wr.stale(mods, ORDER) == ([], [], []), "still stale after the rebuild"
    return "a 2.7.0 copy reads as changed, and the build brings it to format %d" % wr.FORMAT


MELANCHOLY = "Melancholy Weathers by PIPNIK"


def with_melancholy(d):
    """Melancholy Weathers' folder: two weathers that rain, one that doesn't, and a
    level_weathers.script that names itself in its first lines, as its own does."""
    mods = tree(d, {MELANCHOLY: {"w_rain1.ltx": weather(("0.35", "0.6")),
                                 "w_storm9.ltx": weather(("0.9", "0.9")),
                                 "w_clear4.ltx": weather(("0", "0"))}})
    s = os.path.join(mods, MELANCHOLY, "gamedata", "scripts")
    os.makedirs(s)
    io.open(os.path.join(s, "level_weathers.script"), "w").write(
        "-- Melancholy Weathers scheduler\nfunction get_weather_manager() end\n")
    return mods


@case
def t_melancholys_weathers_are_never_copied():
    """Its license allows no changed copy of them. The control is the same files in a mod
    whose level_weathers.script is another's."""
    with tempfile.TemporaryDirectory() as d:
        tree(d, LAYOUT)
        mods = with_melancholy(d)
        wr.build(mods, ORDER)                           # made before Melancholy came
        assert "w_rain1.ltx" in wr.made(mods)
        order = [(MELANCHOLY, True)] + ORDER
        assert sorted(wr.wanted(mods, order)) == ["w_rain5.ltx", "w_storm1.ltx"]
        assert wr.reserved(mods, order) == 2 and wr.reserved(mods, ORDER) == 0
        # Atmospherics' dry w_rain1 would win over Melancholy's all winter: it comes out
        assert wr.stale(mods, order) == ([], [], ["w_rain1.ltx"]), wr.stale(mods, order)
        wr.build(mods, order)
        assert sorted(wr.made(mods)) == ["w_rain5.ltx", "w_storm1.ltx"], sorted(wr.made(mods))
        assert wr.stale(mods, order) == ([], [], [])
        # below Atmospherics, what Atmospherics has is copied still
        assert "w_rain1.ltx" in wr.wanted(mods, ORDER + [(MELANCHOLY, True)])
        s = os.path.join(mods, MELANCHOLY, "gamedata", "scripts", "level_weathers.script")
        io.open(s, "w").write("function record_day_history() end\n")
        assert wr.wanted(mods, order)["w_rain1.ltx"][0] == MELANCHOLY and \
            wr.reserved(mods, order) == 0
    return "2 left out and counted; the old dry copy of one comes out; another mod's are copied"


# --- configure.py rain and play.bat, run as shipped against a scratch install -------------

RAIN_MODS = [("Weather Expansion", True, {"w_rain5.ltx": weather(("0.66", "1")),
                                          "w_clear4.ltx": weather(("0", "0"))}),
             ("Atmospherics", True, {"w_rain1.ltx": weather(("0.8", "0.5")),
                                     "w_storm1.ltx": weather(("1", "0.9"))})]


def sandbox(d, mods=RAIN_MODS):
    """A scratch GAMMA folder: the weather mods [(name, enabled, {file: text})], highest
    priority first, then Seasons of the Zone. Returns test_configure, which runs the tools."""
    import test_configure as tc
    tc.install(d, mods=[(n, on, []) for n, on, _ in mods]
               + [("Seasons of the Zone", True, ["scripts/zzz_seasons_of_the_zone.script"])])
    tc.with_mod(d)
    tree(d, {n: files for n, _, files in mods})
    return tc


def modlist(d):
    return io.open(os.path.join(d, "profiles", "Default", "modlist.txt"),
                   encoding="utf-8").read().splitlines()


def above_of(d):
    """The mod the rain mod sits just above in MO2's list, and whether it is enabled."""
    lines = modlist(d)
    i = [l[1:] for l in lines].index(wr.MOD)
    return lines[i + 1][1:], lines[i][:1] == "+"


@case
def t_configure_builds_it_and_play_bat_switches_it():
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        rc, out = tc.run(d, "rain")
        assert rc == 0 and "rain --build" in out, out
        assert "Atmospherics" in out and "2 weathers" in out, "no count by mod:\n" + out
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 0 and "3 weathers" in out, out
        cfg = tc.table(d)[0].get(wr.MOD)
        assert cfg == {"when": ("winter", "winter_snow"), "above": "Weather Expansion"}, cfg
        mods = os.path.join(d, "mods")
        assert sorted(wr.made(mods)) == ["w_rain1.ltx", "w_rain5.ltx", "w_storm1.ltx"]
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 0 and "Nothing changed" not in out, "a second build said nothing:\n" + out
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0, out
        assert above_of(d) == ("Weather Expansion", True), (above_of(d), modlist(d))
        rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and above_of(d) == ("Weather Expansion", False), out
    return "built, on the calendar, on above its anchor in deep winter and off in summer"


@case
def t_play_bat_makes_it_again_and_follows_a_new_weather_mod():
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        tc.run(d, "rain", "--build")
        tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        mods = os.path.join(d, "mods")
        newer = weather(("0.4", "0.4"))
        tree(d, {"Atmospherics": {"w_rain1.ltx": newer}})
        rc, out = tc.run(d, "status", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "out of date: 1 weather changed" in out, out
        assert wr.made(mods)["w_rain1.ltx"][1] != sha(newer), "status wrote the mod"
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "made again: 1 weather changed" in out, out
        assert wr.made(mods)["w_rain1.ltx"][1] == sha(newer), "apply left the old copy"

        # a new pack on top of the list, with a rainy weather of its own: the mod takes it
        # in and moves above it, or the pack's rain wins
        p = os.path.join(d, "profiles", "Default", "modlist.txt")
        lines = modlist(d)
        lines.insert(1, "+Rain Pack")
        io.open(p, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        tree(d, {"Rain Pack": {"w_rain9.ltx": weather(("0.5", "0.5"))}})
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and 'wins over "Rain Pack" for this launch' in out, out
        assert "rain --build" in out, "no word on keeping it:\n" + out
        assert above_of(d) == ("Rain Pack", True), modlist(d)
        assert "w_rain9.ltx" in wr.made(mods), sorted(wr.made(mods))
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 0 and tc.table(d)[0][wr.MOD]["above"] == "Rain Pack", out
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "for this launch" not in out and "made again" not in out, out
    return "a changed weather: status says so, apply makes it again; a new pack on top: " \
        "taken in and won over"


WINTER = "Winter Weathers (seasonal)"


@case
def t_a_weather_mod_switched_on_for_winter_is_won_over_that_launch():
    """A seasonal weather mod on in winter, set to win over Weather Expansion as No Rain in
    Winter is. On the first winter launch, No Rain was made and placed from last season's
    list, where that mod was off: the mod came on above it, and its rain won that launch.
    It is made and placed from the list as the launch switches it, and as it places a mod
    MO2's list doesn't have yet."""
    mods = [(WINTER, False, {"w_rain5.ltx": weather(("0.9", "0.9")),
                             "w_snow2.ltx": weather(("0.5", "0.5"))})] + RAIN_MODS
    for listed in (True, False):
        with tempfile.TemporaryDirectory() as d:
            tc = sandbox(d, mods)
            if not listed:
                lines = [l for l in modlist(d) if l[1:] != WINTER]
                io.open(os.path.join(d, "profiles", "Default", "modlist.txt"), "w",
                        encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
            tc.run(d, "rain", "--build")
            io.open(os.path.join(d, "_tools", "seasons_config.py"), "w",
                    encoding="utf-8").write("TOGGLE_MODS = {\n%s}\n" % "".join(
                        '    "%s": {"when": ("winter", "winter_snow"), '
                        '"above": "Weather Expansion"},\n' % n for n in (WINTER, wr.MOD)))
            if listed:
                rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py")
                assert rc == 0 and "-" + WINTER in modlist(d), out
            rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
            assert rc == 0, out
            made = {f: m[0] for f, m in wr.made(os.path.join(d, "mods")).items()}
            assert made.get("w_rain5.ltx") == WINTER and "w_snow2.ltx" in made, \
                "made from last season's list%s: %s" % ("" if listed else ", %s not in it"
                                                        % WINTER, made)
            names = [l[1:] for l in modlist(d)]
            assert names.index(wr.MOD) < names.index(WINTER), \
                "%s is above it, and its rain wins: %s" % (WINTER, modlist(d))
            assert above_of(d) == (WINTER, True), modlist(d)
            rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
            assert rc == 0 and "made again" not in out and "No Rain in Winter made" not in out, \
                out
    return "made from its weathers and above it on that launch, listed or added; the next " \
           "has nothing to do"


@case
def t_a_missing_mod_is_said_to_be_made():
    """With its folder gone, every weather it copies is new to it: it said "3 weathers
    changed since it was made", of a mod that wasn't there."""
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        tc.run(d, "rain", "--build")
        tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        import shutil
        shutil.rmtree(os.path.join(d, "mods", wr.MOD))
        rc, out = tc.run(d, "status", "--season", "winter_snow", tool="season.py")
        said = [l.strip() for l in out.splitlines() if l.lstrip(" -").startswith("No Rain")]
        assert rc == 0 and "changed since it was made" not in out, said or out
        assert "No Rain in Winter isn't made yet: play.bat makes it from 3 weathers." in out, out
        rc, out = tc.run(d, "rain")
        assert rc == 0 and "changed since it was made" not in out, out
        assert "No Rain in Winter isn't made yet: play.bat makes it from 3 weathers." in out, out
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        said = [l.strip() for l in out.splitlines() if l.lstrip(" -").startswith("No Rain")]
        assert rc == 0 and "No Rain in Winter made from 3 weathers." in out, said or out
        assert sorted(wr.made(os.path.join(d, "mods"))) == [
            "w_rain1.ltx", "w_rain5.ltx", "w_storm1.ltx"], "not made"
        assert above_of(d) == ("Weather Expansion", True), modlist(d)
    return "status and rain: it isn't made yet; apply: made from 3 weathers, and on"


@case
def t_rain_off_takes_it_off_and_disables_it():
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        rc, out = tc.run(d, "rain", "--off")
        assert rc == 1 and "not set up" in out, out
        tc.run(d, "rain", "--build")
        tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert above_of(d)[1], "not on in deep winter"
        rc, out = tc.run(d, "rain", "--off")
        assert rc == 0 and "disabled in MO2" in out, out
        assert wr.MOD not in tc.table(d)[0], tc.table(d)[0]
        assert not above_of(d)[1], "still enabled: %s" % modlist(d)
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and not above_of(d)[1], "apply switched it back on:\n" + out
    return "off the calendar and disabled, and play.bat leaves it off"


@case
def t_the_tools_say_melancholys_rain_stays():
    says = "Melancholy Weathers' license allows no changed copies"
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        mods = with_melancholy(d)
        tc.run(d, "rain", "--build")
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and says not in out, out         # in mods, but not in MO2's list
        # in Atmospherics' place, with Weather Expansion still on
        p = os.path.join(d, "profiles", "Default", "modlist.txt")
        lines = ["-Atmospherics" if l == "+Atmospherics" else l for l in modlist(d)]
        lines.insert(1, "+" + MELANCHOLY)
        io.open(p, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and out.count(says) == 1 and "2 weathers that rain are left" in out, out
        assert sorted(wr.made(mods)) == ["w_rain5.ltx"], sorted(wr.made(mods))
        rc, out = tc.run(d, "rain")
        assert rc == 0 and says in out and "Weather Expansion" in out, out
        # and with nothing else that rains: said, and nothing built
        lines = ["-Weather Expansion" if l == "+Weather Expansion" else l for l in modlist(d)]
        io.open(p, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 1 and says in out and "no rain to take out" not in out, out
        rc, out = tc.run(d, "rain", "--off")
        assert rc == 0, out
        rc, out = tc.run(d, "rain")
        assert rc == 0 and says in out and "rain --build" not in out, out
    return "a line in play.bat and configure.py rain; --build refused when nothing else rains"


@case
def t_nothing_to_build_from_is_refused():
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d, [("Dry Pack", True, {"w_clear1.ltx": weather(("0", "0"))})])
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 1 and "no rain to take out" in out, out
        assert not os.path.isdir(os.path.join(d, "mods", wr.MOD)), "built an empty mod"
        assert tc.config(d) is None or wr.MOD not in tc.table(d)[0], "put on the calendar"
        tree(d, {}, overwrite={"w_rain1.ltx": weather(("0.5", "0.5"))})
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 1 and "overwrite folder" in out, out
        rc, out = tc.run(d, "rain")
        assert rc == 0 and "overwrite folder wins over every mod" in out, out
    return "no rainy weather, or only MO2's overwrite folder's: refused, nothing written"


# Cyrillic, a curly quote and an en dash: none of them is in latin-1
NAMED = "Погода Зоны – Kim’s Weathers"


@case
def t_a_weather_mod_named_past_latin_1_is_copied():
    """The first line names the mod a copy came from, and was written as latin-1, which has
    no Cyrillic, curly quote or en dash: a weather mod named with one stopped every launch
    before any mod was switched, and configure.py rain --build with it."""
    src = weather(("0.8", "0.5"))
    order = [(NAMED, True)]
    with tempfile.TemporaryDirectory() as d:
        mods = tree(d, {NAMED: {"w_rain1.ltx": src}})
        sources, lines = wr.build(mods, order)
        assert sources == {NAMED: ["w_rain1.ltx"]} and lines == 2, (sources, lines)
        first, body = copy_of(mods, "w_rain1.ltx").split(b"\r\n", 1)
        assert first.decode("utf-8") == wr.head_line(NAMED, sha(src)), first
        assert body.decode("latin-1") == kept_dry(src), "the weather changed beyond its rain"
        assert wr.made(mods)["w_rain1.ltx"][0] == NAMED, wr.made(mods)
        assert wr.stale(mods, order) == ([], [], []), "a fresh build reads as stale"
        # a copy made before, its first line latin-1 too, still reads as its mod's
        old = "Météo Pack"
        mods = tree(d, {old: {"w_rain1.ltx": src}})
        p = os.path.join(mods, wr.MOD, *wr.WEATHERS, "w_rain1.ltx")
        open(p, "wb").write((wr.head_line(old, sha(src)) + "\r\n" + kept_dry(src))
                            .encode("latin-1"))
        assert wr.stale(mods, [(old, True)]) == ([], [], []), wr.made(mods)
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d, [(NAMED, True, {"w_rain1.ltx": src})])
        rc, out = tc.run(d, "rain", "--build")
        assert rc == 0 and "1 weather" in out, out
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and above_of(d) == (NAMED, True), (above_of(d), out)
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "made again" not in out, "made again though nothing changed:\n" + out
    return "named in UTF-8 on its first line, read back the same, an older latin-1 one too; " \
        "built and switched from the commands"


@case
def t_off_the_calendar_it_goes_off_at_the_next_launch():
    """Taken off the calendar while it was on in MO2 (the window's Save with MO2 open), it
    stayed on, and no season had rain: the next launch turns it off, as Seasonal LUT is.
    A mod of that name with none of these copies in it is the player's, and left alone."""
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d)
        tc.run(d, "rain", "--build")
        tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert above_of(d)[1], "not on in deep winter"
        io.open(os.path.join(d, "_tools", "seasons_config.py"), "w",
                encoding="utf-8").write("TOGGLE_MODS = {}\n")
        rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and not above_of(d)[1] and "enabled -> disabled" in out, (
            "still on: %s\n%s" % (modlist(d), out))
        w = os.path.join(d, "mods", wr.MOD, *wr.WEATHERS)
        for f in os.listdir(w):
            os.remove(os.path.join(w, f))
        p = os.path.join(d, "profiles", "Default", "modlist.txt")
        lines = [("+" + l[1:]) if l[1:] == wr.MOD else l for l in modlist(d)]
        io.open(p, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and above_of(d)[1], "a mod this didn't make was turned off:\n" + out
    return "off the calendar, off at the next launch; one of that name it didn't make stays"


@case
def t_a_weather_mod_turned_off_takes_its_copies_with_it():
    """Weather Expansion off, as GAMMA retires it: its copies named its own sun, and with WE's
    suns.ltx gone the game stops as it starts (a player's crash, 2026-10-24). The next launch
    with MO2 closed makes No Rain in Winter again without them before it checks the weathers,
    and wins over the mod it now copies; rain --build keeps that in the setup."""
    suns = "[sunset_sunrise]\r\nsun_color = 1, 1, 1\r\n"
    mods = [("Weather Expansion", True, {
                "w_rain5.ltx": weather(("0.66", "1"), extra=["        sun = cloudy_dark_special"]),
                "w_clear4.ltx": weather(("0", "0"))}),
            RAIN_MODS[1]]
    with tempfile.TemporaryDirectory() as d:
        tc = sandbox(d, mods)
        for mod, text in (("Weather Expansion", suns + "[cloudy_dark_special]\r\nsun_color = 1\r\n"),
                          ("Atmospherics", suns)):
            io.open(os.path.join(d, "mods", mod, "gamedata", "configs", "environment",
                                 "suns.ltx"), "w", encoding="latin-1", newline="").write(text)
        tc.run(d, "rain", "--build")
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "w_rain5.ltx" in wr.made(os.path.join(d, "mods")), out
        p = os.path.join(d, "profiles", "Default", "modlist.txt")
        lines = [("-" + l[1:]) if l[1:] == "Weather Expansion" else l for l in modlist(d)]
        io.open(p, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        rc, out = tc.run(d, "apply", "--season", "winter_snow", tool="season.py")
        assert rc == 0 and "cloudy_dark_special" not in out, out
        assert sorted(wr.made(os.path.join(d, "mods"))) == ["w_rain1.ltx", "w_storm1.ltx"], \
            sorted(wr.made(os.path.join(d, "mods")))
        names = [l[1:] for l in modlist(d)]
        assert names.index(wr.MOD) < names.index("Atmospherics") and above_of(d)[1], modlist(d)
        assert "rain --build" in out, "no word that the setup still names Weather Expansion:\n" + out
        rc, out = tc.run(d, "rain", "--build")
        cfg = tc.table(d)[0].get(wr.MOD)
        assert rc == 0 and cfg["above"] == "Atmospherics", (cfg, out)
    return "its copy and its sun gone at the next launch; wins over Atmospherics, kept by rain --build"


if __name__ == "__main__":
    print("  No Rain in Winter, in a scratch GAMMA folder")
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-48s %s" % (fn.__name__[2:], fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-48s %s" % (fn.__name__[2:], e))
        except Exception as e:
            bad += 1
            print("  ERROR %-48s %s: %s" % (fn.__name__[2:], type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
