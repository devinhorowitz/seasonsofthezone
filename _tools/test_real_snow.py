"""MCM's "Snow mods follow the real snow": play.bat sets up the three winters' mods, texture sets
and MCM settings by the snow that really lies, and leaves everything else with the date.

Run against scratch installs whose calendar has today in the season the case needs, with the
depths in season_weather.ltx as fetch_weather.py writes them.

  python _tools/test_real_snow.py
"""
import concurrent.futures
import datetime
import io
import os
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import config_edit as ce                                        # noqa: E402
import fetch_weather as fw                                      # noqa: E402
import guide                                                    # noqa: E402
import season                                                   # noqa: E402
import test_calendar as tcal                                    # noqa: E402
import test_configure as tc                                     # noqa: E402
import test_dice as td                                          # noqa: E402
import test_grass as tg                                         # noqa: E402

CASES = []
TODAY = datetime.date.today()
YEAR = ("winter", "winter_snow", "late_winter", "spring", "summer", "autumn")
ON = list(season.SEASONS)
KEY = "seasons_zone/main/real_snow"
AMB = "configs/environment/ambients/presets/"

# highest priority first, as modlist.txt lists them
MODS = [
    ("White Trees", False, ["textures/trees/t.dds"]),
    ("Bare Trees", False, ["textures/trees/t.dds"]),
    ("Thaw Mud", False, ["textures/mud/m.dds"]),
    ("Winter Maps", False, ["textures/map/m.dds"]),
    ("Base Pack", True, ["textures/trees/t.dds", "textures/mud/m.dds", "textures/map/m.dds"]),
    ("Old Ambience", True, [AMB + "environment_field.ltx"]),
    ("Ground Set", True, []),
    ("Seasons of the Zone", True, ["scripts/zzz_seasons_of_the_zone.script"]),
]
WHEN = {"White Trees": ("winter_snow",), "Bare Trees": ("winter", "late_winter"),
        "Thaw Mud": ("late_winter",), "Winter Maps": ("winter", "winter_snow", "late_winter")}


def case(fn):
    CASES.append(fn)
    return fn


def side_by_side(fn, items):
    """fn over `items`, each in an install of its own, at once: the results, in order."""
    with concurrent.futures.ThreadPoolExecutor(5) as ex:
        return list(ex.map(fn, items))


def calendar(now, off=()):
    """A CALENDAR with today a month into `now`, the seasons after it two months apart."""
    day = datetime.date(2026, TODAY.month, min(TODAY.day, 28)) - datetime.timedelta(days=30)
    i = YEAR.index(now)
    out = {}
    for n in range(6):
        at = day + datetime.timedelta(days=60 * n)
        out[YEAR[(i + n) % 6]] = (at.month, at.day)
    return {s: md for s, md in out.items() if s not in off}


def config(now, off=(), **more):
    lines = ["CALENDAR = %r" % calendar(now, off), 'SOUND_SRC = "Old Ambience"',
             "TOGGLE_MODS = %r" % {n: {"when": w, "above": "Base Pack"}
                                   for n, w in WHEN.items()},
             'MCM_SETTINGS = {"casings/ice": {"winter_snow": True, "else": False}}']
    return "\n".join(lines + ["%s = %r" % kv for kv in more.items()]) + "\n"


WRITING = threading.Lock()              # fetch_weather.py's OUTS is one for all of them


def depth(d, cm, day=TODAY, place=None):
    """season_weather.ltx with `cm` lying on `day`, one number for all day or its 24 hours, by
    fetch_weather.py's own writer. The days beside it have half a meter, so a wrong day shows."""
    p = os.path.join(d, "mods", season.SOTZ, "gamedata", "configs", "season_weather.ltx")
    one = datetime.timedelta(days=1)
    snow = {(day + one).isoformat(): [50.0] * 24, (day - one).isoformat(): [50.0] * 24}
    if cm is not None:
        snow[day.isoformat()] = list(cm) if isinstance(cm, (list, tuple)) else [cm] * 24
    rows = [{"date": (TODAY + n * one).isoformat(), "high": 9.0, "low": 4.0, "code": 3,
             "cycle": "cloudy"} for n in range(-1, 3)]
    with WRITING:
        was, fw.OUTS = fw.OUTS, [p]
        try:
            fw.write(rows, place or fw.DEFAULT, None, [], snow=snow)
        finally:
            fw.OUTS = was
    return p


def sandbox(d, now, mcm=None, off=(), **more):
    """A scratch install in `now`, with a game folder whose user.ltx has the grass and MCM's
    file with `mcm` in it. The ambient preset has the birds only deep winter silences."""
    tc.install(d, config=config(now, off, **more), mods=MODS)
    tc.with_mod(d)
    amb = os.path.join(d, "mods", "Old Ambience", "gamedata", *AMB.split("/"))
    io.open(os.path.join(amb, "environment_field.ltx"), "w").write(
        "[environment_field]\nsound_channels_dynamic = wind_normal, birds, Insects\n")
    user = tg.game(d)
    td.store(d, {KEY: "true"} if mcm is None else mcm)
    return user


def apply(d, *args, **kw):
    rc, out = tc.run(d, kw.get("cmd", "apply"), *args, tool="season.py",
                     env=dict(os.environ, SOTZ_DICE_SEED="1", PYTHONIOENCODING="utf-8"))
    assert rc == 0, out
    return out


def on(d):
    """The seasonal mods on in the scratch install's mod list."""
    lines = io.open(os.path.join(d, "profiles", "Default", "modlist.txt"),
                    encoding="utf-8").read().split("\n")
    return sorted(l.strip()[1:] for l in lines if l[:1] == "+" and l.strip()[1:] in WHEN)


DEEP = ["White Trees", "Winter Maps"]
FIRST = ["Bare Trees", "Winter Maps"]
LATE = ["Bare Trees", "Thaw Mud", "Winter Maps"]


class Reading(object):
    """ground_for() with a depth, what the last start found and the clock given."""

    def __init__(self, cm, lay=False, clock="real"):
        self.now = {"snow_today": lambda: cm, "snow_lay": lambda: lay, "CLOCK": clock}

    def __enter__(self):
        self.was = {k: getattr(season, k) for k in self.now}
        for k, v in self.now.items():
            setattr(season, k, v)

    def __exit__(self, *a):
        for k, v in self.was.items():
            setattr(season, k, v)


@case
def t_the_rule_over_every_season_and_depth():
    """ground_for(): off, or in spring, summer and autumn, the calendar's season as it is, and
    no word of it. In the winters, snow from 2 cm makes any of them deep winter, and a deep
    winter without any the first winter; between 1 and 2 cm it is as the last start had it."""
    prefs = {"real_snow": True}
    for cm in (0.0, 30.0):
        with Reading(cm):
            for s in ON + ["mud_week"]:
                assert season.ground_for(s, {"real_snow": False}, ON) == (s, None, None), s
                assert season.ground_for(s, {}, ON) == (s, None, None), s
            for s in ("spring", "summer", "autumn", "mud_week"):
                assert season.ground_for(s, prefs, ON + ["mud_week"]) == (s, None, None), s
    bare = {"winter": "winter", "winter_snow": "winter", "late_winter": "late_winter"}
    for cm, lay, lies in ((0.0, False, False), (0.0, True, False), (0.99, True, False),
                          (1.0, True, True), (1.0, False, False), (1.99, False, False),
                          (1.99, True, True), (2.0, False, True), (40.0, False, True)):
        with Reading(cm, lay):
            for s in season.WINTERS:
                got = season.ground_for(s, prefs, ON)
                assert got[:2] == ("winter_snow" if lies else bare[s], lies), (cm, lay, s, got)
                assert season.season_label(got[0]) in got[2], got
    return "off and out of the winters untouched; on at 2 cm, off under 1, held in between"


@case
def t_what_leaves_it_to_the_date():
    """A season something else picked, the game's clock, no reading, and a season the calendar
    has off: the calendar's season, nothing for the next start's margin, and why. Each beside
    the reading that would have moved it."""
    prefs = {"real_snow": True}
    with Reading(0.0):
        assert season.ground_for("winter_snow", prefs, ON)[0] == "winter"       # the control
        got = [season.ground_for("winter_snow", prefs, ON, fixed=True),
               season.ground_for("winter_snow", prefs, [s for s in ON if s != "winter"])]
    with Reading(0.0, clock="game"):
        got.append(season.ground_for("winter_snow", prefs, ON))
    with Reading(None, lay=True):
        got.append(season.ground_for("winter_snow", prefs, ON))
    with Reading(9.0):
        assert season.ground_for("winter", prefs, ON)[0] == "winter_snow"       # the control
        got.append(season.ground_for("winter", prefs, [s for s in ON if s != "winter_snow"]))
    assert [g[:2] for g in got] == [("winter_snow", None)] * 4 + [("winter", None)], got
    for g, says in zip(got, ("the season was picked", "has winter off", "the game's clock",
                             "no reading for today", "has deep winter off")):
        assert says in g[2], (says, g)
    return "picked, off in the calendar, the game's clock and no reading: by the date, each said"


@case
def t_the_depth_is_today_s_there_or_unknown():
    """snow_today(): the day's average at the weather's place. No file, no row for today, one
    short of an hour, one that isn't numbers or can't be a depth, and another place's are not
    known, never 0."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, season.SOTZ, "gamedata", "configs"))
        was, season.MODS = season.MODS, d

        def put(cm, place=None):
            return depth_in(d, cm, place)
        place, season.WEATHER_PLACE = season.WEATHER_PLACE, None
        try:
            assert season.snow_today() is None, "a depth with no file"
            put([0.0] * 18 + [6.0] * 6)
            assert season.snow_today() == 1.5, season.snow_today()
            put(0.0)
            assert season.snow_today() == 0.0, season.snow_today()
            for bad in (None, [3.0] * 23, [3.0] * 25, [3.0] * 23 + [float("nan")],
                        [3.0] * 23 + [-1.0]):
                put(bad)
                assert season.snow_today() is None, (bad, season.snow_today())
            p = put(3.0)
            text = io.open(p, encoding="cp1251", newline="").read()
            head, rows = text.split("[snow_depth]\r\n" if "\r\n" in text else "[snow_depth]\n")
            assert rows.count("3") >= 24, rows
            io.open(p, "w", encoding="cp1251", newline="").write(
                head + "[snow_depth]\n" + rows.replace("3", "x"))
            assert season.snow_today() is None, "words were read as a depth"
            lviv = {"name": "Lviv", "lat": 49.84, "lon": 24.03}
            put(3.0, place=lviv)
            assert season.snow_today() is None, "another place's snow"
            season.WEATHER_PLACE = lviv
            assert season.snow_today() == 3.0, (season.weather_place(), season.snow_today())
        finally:
            season.MODS, season.WEATHER_PLACE = was, place
    return "the average over 24 hours; seven kinds of no reading are None"


def depth_in(mods, cm, place=None):
    """depth() for a bare mods folder."""
    import shutil
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "mods", season.SOTZ, "gamedata", "configs"))
        p = depth(d, cm, place=place)
        to = os.path.join(mods, season.SOTZ, "gamedata", "configs", "season_weather.ltx")
        shutil.copyfile(p, to)
    return to


@case
def t_a_deep_winter_is_set_up_by_the_snow():
    """Launch after launch in deep winter. Never set in MCM: its own mods. On, with none lying:
    winter's; a little snow changes nothing; 3 cm bring deep winter's; a thaw to 1.5 keeps them;
    under 1 takes them off. The MCM setting goes with them. A status says it and changes
    nothing."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, "winter_snow", mcm={})             # an MCM file from before the option
        depth(d, 0.0)
        out = apply(d)
        assert on(d) == DEEP and td.mcm(d)["casings/ice"] == "true", (on(d), out)
        assert td.row(out, "real snow") is None, "a line for an option that is off:\n" + out
        assert "snow" not in td.section(d, "staged", "season_staged.ltx")
        td.store(d, {KEY: "true", "casings/ice": "true"})
        said = apply(d, cmd="status")
        assert on(d) == DEEP and "need switching" in said, said
        steps = [(0.0, FIRST, "0 cm today, under the 2 that count as lying: set up as winter"),
                 (1.5, FIRST, "1.5 cm today, under the 2 that count as lying: set up as winter"),
                 (3.0, DEEP, "3 cm lying today: set up as deep winter"),
                 (1.5, DEEP, "1.5 cm lying today: set up as deep winter"),
                 (0.9, FIRST, "0.9 cm today, under the 2 that count as lying: set up as winter")]
        for cm, mods, line in steps:
            depth(d, cm)
            before = on(d)
            assert td.row(apply(d, cmd="status"), "real snow") == line, (cm, line)
            assert on(d) == before, "status switched mods"
            out = apply(d)
            staged = td.section(d, "staged", "season_staged.ltx")
            assert on(d) == mods, (cm, on(d), out)
            assert td.row(out, "real snow") == line, out
            assert td.row(out, "season") == "deep winter", out
            assert td.mcm(d)["casings/ice"] == ("true" if mods == DEEP else "false"), (cm, out)
            assert (staged["season"], staged["snow"]) == (
                "winter_snow", "lying" if mods == DEEP else "none"), staged
            assert "nothing to do" in apply(d), "the same launch again switched something"
    return "off: deep; 0, 1.5, 3, 1.5 and 0.9 cm: winter, winter, deep, deep, winter"


@case
def t_the_first_and_last_winters_take_the_snow_too():
    """Snow lying makes winter and late winter deep winter's; without any, each has its own. A
    mod unchecked on Deep winter's page stays off as deep winter is set up."""
    def launches(it):
        now, own = it
        with tempfile.TemporaryDirectory() as d:
            sandbox(d, now)
            for cm, want in ((0.0, own), (20.0, DEEP if own else [])):
                depth(d, cm)
                out = apply(d)
                assert on(d) == want, (now, cm, on(d), out)
                assert (td.row(out, "real snow") is None) == (now == "autumn"), out
            if now == "winter":
                td.store(d, {KEY: "true", "seasons_zone/winter_snow/mod_winter_maps": "false",
                             "seasons_zone/winter/mod_white_trees": "false"})
                apply(d)
                assert on(d) == ["White Trees"], on(d)
    side_by_side(launches, (("winter", FIRST), ("late_winter", LATE), ("autumn", [])))
    return "winter and late winter, 0 and 20 cm; autumn is left alone"


@case
def t_everything_else_stays_with_the_date():
    """A bare deep winter set up as winter keeps deep winter's name, grass and soundscape, and
    the game is told deep winter: the texture check stays quiet and MCM's list is deep
    winter's. A snowy late winter, set up as deep winter, keeps late winter's."""
    def launch(it):
        now, cm, mods, share, value = it
        with tempfile.TemporaryDirectory() as d:
            user = sandbox(d, now, mcm={KEY: value})
            depth(d, cm)
            out = apply(d)
            assert (on(d) == mods) == (value == "true"), (value, on(d), out)
            made = os.path.join(d, "mods", "Seasonal Soundscape", "gamedata", *AMB.split("/"))
            sound = io.open(os.path.join(made, "environment_field.ltx")).read()
            assert ("birds" in sound) == (now == "late_winter"), (now, sound)
            grass = [l for l in io.open(user).read().split("\n") if "r__detail_density" in l]
            assert grass == ["r__detail_density " + share], (now, grass)
            panel = td.section(d, "mods", "season_mods.ltx")
            told = (panel["staged_for"], td.section(d, "staged", "season_staged.ltx")["season"])
            assert told == (now, now), told
            return td.row(out, "season"), td.row(out, "grass"), sound, panel["sound_cuts"]
    bare, snowy = ("winter_snow", 0.0, FIRST, "0.4"), ("late_winter", 20.0, DEEP, "0.34")
    got = side_by_side(launch, [k + (v,) for k in (bare, snowy) for v in ("false", "true")])
    assert got[0] == got[1] and got[2] == got[3], got
    assert got[0][0] == "deep winter" and got[2][0] == "late winter", got
    return "the name, the grass, the soundscape and what the game is told, on as off"


@case
def t_a_picked_season_keeps_its_own_mods():
    """A pin, --season, the dice and a spell pick deep winter with no snow lying: its own mods
    come on, as sotz_api.snow_depth() has no depth for one either. A spell that brings no
    season picks nothing, so the snow still decides."""
    def launch(now, cm, *args, **kw):
        with tempfile.TemporaryDirectory() as d:
            sandbox(d, now, mcm=dict({KEY: "true"}, **kw.pop("mcm", {})), **kw)
            depth(d, cm)
            out = apply(d, *args)
            return on(d), td.row(out, "real snow"), \
                "snow" in td.section(d, "staged", "season_staged.ltx"), out
    picked = "not followed: the season was picked, not the calendar's"
    dice = {"seasons_zone/main/dice": "true", "seasons_zone/main/dice_chance": "100"}
    snap = {"in": ("summer",), "chance": 100, "days": 1, "as": "winter_snow"}
    fog = {"in": ("winter_snow",), "chance": 100, "days": 1}
    rows = side_by_side(lambda f: f(), [
        lambda: launch("winter_snow", 0.0, mcm={"seasons_zone/main/mode": "winter_snow"}),
        lambda: launch("winter_snow", 0.0, "--season", "winter_snow"),
        lambda: launch("summer", 0.0, mcm=dice, off=("spring", "autumn", "winter",
                                                     "late_winter")),
        lambda: launch("summer", 0.0, SPELLS={"Cold snap": snap}),
        lambda: launch("winter_snow", 0.0, SPELLS={"Odd fog": fog})])
    plain = rows.pop()
    for got in rows:
        assert got[:3] == (DEEP, picked, False), got
    assert plain[0] == FIRST and plain[2], plain
    return "a pin, --season, the dice and a spell's season; a spell without one changes nothing"


@case
def t_a_texture_set_follows_too():
    """LAYOUT's sets go by what is set up: winter's over deep winter's when none lies, and back
    as it does, each known again at the next launch."""
    import py7zr
    layout = {"Ground Set": {"archive": "ground.7z", "options": {"winter": ["Bare"],
                                                                  "winter_snow": ["White"]}}}
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, "winter_snow", LAYOUT=layout)
        os.makedirs(os.path.join(d, "downloads"), exist_ok=True)
        with py7zr.SevenZipFile(os.path.join(d, "downloads", "ground.7z"), "w") as z:
            for opt in ("Bare", "White"):
                p = os.path.join(d, "_arch", opt, "gamedata", "textures", "g.dds")
                os.makedirs(os.path.dirname(p))
                io.open(p, "w").write(opt)
                z.writeall(os.path.join(d, "_arch", opt), opt)
        live = os.path.join(d, "mods", "Ground Set", "gamedata", "textures", "g.dds")
        os.makedirs(os.path.dirname(live))
        io.open(live, "w").write("White")
        for cm, want in ((0.0, "Bare"), (8.0, "White"), (0.0, "Bare")):
            depth(d, cm)
            out = apply(d)
            assert "VERIFIED" in out and io.open(live).read() == want, (cm, out)
            assert "-> %s" % ("winter" if want == "Bare" else "deep winter") in out, out
            assert td.section(d, "staged", "season_staged.ltx")["season"] == "winter_snow"
            assert "nothing to do" in apply(d), "restaged again"
    return "0, 8 and 0 cm: bare, white and bare ground, once each"


@case
def t_the_setup_s_summary_has_the_mods_the_snow_brings():
    """configure.bat's summary names the mods play.bat will have on: winter's in a deep winter
    without snow, deep winter's own with the season pinned, on the game's clock or with the
    option off."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "seasons_config.py")
        io.open(p, "w", encoding="utf-8").write(config("winter_snow"))
        cal = ce.Calendar(p)
        assert not cal.error and not cal.problems, (cal.error, cal.problems)
        kept, clock = guide.left_as_is, guide.season.clock_today
        guide.left_as_is = lambda c: []
        got = {}
        try:
            for name, prefs, runs in (("on", {"real_snow": True}, "real"), ("off", {}, "real"),
                                      ("held", {"real_snow": True, "off": {
                                          "winter": {"bare_trees"}}}, "real"),
                                      ("pin", {"real_snow": True, "mode": "winter_snow"}, "real"),
                                      ("clock", {"real_snow": True}, "game")):
                guide.season.clock_today = lambda p, runs=runs: (TODAY, runs)
                with Reading(0.0):
                    got[name] = guide.on_today(cal, dict({"mode": "auto", "off": {},
                                                          "stage_textures": True}, **prefs))
        finally:
            guide.left_as_is, guide.season.clock_today = kept, clock
    assert all(g[0] == "winter_snow" for g in got.values()), got
    assert {k: sorted(g[1]) for k, g in got.items()} == {
        "on": FIRST, "off": DEEP, "held": ["Winter Maps"], "pin": DEEP, "clock": DEEP}, got
    assert got["held"][2] == ["Bare Trees"], got["held"]
    return "winter's mods in a bare deep winter; its own when off, pinned or on the game's clock"


@case
def t_the_game_s_side():
    """MCM's Main page has the switch, off by default. The PDA's message as a winter turns
    promises new ground at the next launch only when the turn brings it."""
    lua, g = tcal.build(2026, 12, 20)
    src = io.open(os.path.join(tcal.SCRIPTS, "zzz_seasons_of_the_zone_mcm.script"),
                  encoding="utf-8").read()
    op = g.load_in(src, "zzz_seasons_of_the_zone_mcm", g).on_mcm_load()
    main = [op.gr[i] for i in range(1, len(op.gr) + 1) if op.gr[i].id == "main"][0]
    rows = {main.gr[i].id: main.gr[i] for i in range(1, len(main.gr) + 1)}
    assert "real_snow" in rows and rows["real_snow"].type == "check", sorted(rows)
    assert rows["real_snow"]["def"] is False, "on without being asked for"

    def turn(frm, to, staged):
        lua, g = tcal.build(2026, frm[0], frm[1], staged=dict(staged, staging="on"))
        lua.execute(tcal.CLOCK)
        g.os = clock = g.clock_os()
        sent = []
        g.CreateTimeEvent = lambda ev, act, delay, fn, *a: fn()
        g.news_manager = lua.table_from({"send_tip": lambda a, msg, *r: sent.append(msg)})
        for m, day in (frm, to):
            clock.set(2026, m, day)
            del sent[:]
            g.zzz_seasons_of_the_zone.turn_tick()
        assert len(sent) == 1 and "has come to the Zone." in sent[0], sent
        return "ground follows" in sent[0]
    deep, late = ((11, 30), (12, 1)), ((3, 4), (3, 5))
    spring, first = ((4, 14), (4, 15)), ((10, 31), (11, 1))
    got = [turn(*deep, staged={"season": "winter"}),
           turn(*deep, staged={"season": "winter", "snow": "none"}),
           turn(*deep, staged={"season": "winter", "snow": "lying"}),
           turn(*late, staged={"season": "winter_snow", "snow": "lying"}),
           turn(*late, staged={"season": "winter_snow", "snow": "none"}),
           turn(*spring, staged={"season": "late_winter", "snow": "lying"}),
           turn(*first, staged={"season": "autumn"})]
    assert got == [True, False, False, False, True, True, True], got
    # play.bat tells the game the calendar's season, so its texture check has nothing to say
    assert not tcal.first_update(year=2026, month=12, day=20, staged={
        "season": "winter_snow", "staging": "on", "snow": "none"}), tcal.LOG
    assert tcal.first_update(year=2026, month=12, day=20, staged={
        "season": "winter", "staging": "on", "snow": "none"}), "the check never warns"
    return "off by default; no ground promised for deep winter, nor for late winter under snow"


if __name__ == "__main__":
    print("  the real snow, under %s for the game's side" % tcal.LUA_NAME)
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
