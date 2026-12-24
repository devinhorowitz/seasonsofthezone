"""Seasons of the Zone beside Melancholy Weathers, PIPNIK's overhaul with a weather manager of
its own: told apart at the menu and in play, its odds tipped by the season, its plan on the
Forecast page, a marked day's sky held, and its light left alone until MCM asks for the
season's.

None of Melancholy's code or weights is here. The manager these cases run against is a
stand-in, written for them from what its scheduler does (1.2, December 2026): the fields this
mod reads and sets, a day's changes rolled at 04:00, and an emission's sky kept apart from the
day's own. The game side is the shipped scripts, under LuaJIT.

  python _tools/test_melancholy.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import test_calendar as tcal                                    # noqa: E402
import test_strings as ts                                       # noqa: E402

CASES = []
HEAD = "-- Melancholy Weathers scheduler\nfunction get_weather_manager()\nend\n"
SKIES = ("clear", "partly", "cloudy", "cloudy_light", "cloudy_dark", "rain", "storm", "foggy",
         "dream")


def case(fn):
    CASES.append(fn)
    return fn


STAND_IN = r"""
-- `at` is the minute the game starts at, counted from midnight on October 20, 2018
function stand_in(at, seed, natural)
    math.randomseed(seed)
    local w = {t = at, wfx = false, under = false, drawn = {}}
    local function hour() return math.floor(w.t / 60) % 24 end
    level.get_time_hours = hour
    level.get_time_minutes = function() return math.floor(w.t) % 60 end
    level.is_wfx_playing = function() return w.wfx end
    level.present = function() return true end
    local since = game.get_game_time
    game.get_game_time = function()
        local t = since and since() or {}
        return {diffSec = t.diffSec, get = function()
            return 2018, 10, 20 + math.floor(w.t / 1440), hour(), math.floor(w.t) % 60, 0, 0
        end}
    end

    local function today()
        return 365 * 8 + 273 + 20 + math.floor(w.t / 1440) - (hour() < 4 and 1 or 0)
    end
    local function minute()
        local m = math.floor(w.t) % 1440
        return m < 240 and m + 1440 or m
    end
    local function draw(weights)
        local keys, sum = {}, 0
        for k, v in pairs(weights) do keys[#keys + 1] = k; sum = sum + v end
        table.sort(keys)
        local r = math.random() * sum
        for _, k in ipairs(keys) do
            r = r - weights[k]
            if r <= 0 then return k end
        end
        return keys[#keys]
    end

    local wm = {presets = {}, start_weights = {}, transition_weights = {}, day_plan = {}}
    for _, c in ipairs(skies) do
        wm.presets[c] = {["w_" .. c .. "1"] = true, ["w_" .. c .. "2"] = true}
        wm.start_weights[c] = 10
        wm.transition_weights[c] = {}
        for _, to in ipairs(skies) do
            if to ~= c then wm.transition_weights[c][to] = 10 end
        end
    end
    wm.natural_cycle, wm.natural_preset = natural, "w_" .. natural .. "1"
    wm.cycle, wm.preset = natural, wm.natural_preset

    function wm:choose_preset(c)
        return self.presets[c] and next(self.presets[c]) and "w_" .. c .. math.random(2) or nil
    end
    function wm:roll()
        self.day_id, self.day_plan = today(), {}
        local n, from = math.random(2, 5), self.natural_cycle
        for i = 1, n do
            local slot = 870 / n
            local to = draw(self.transition_weights[from])
            self.day_plan[i] = {start_min = math.floor(240 + slot * (i - 1) + math.random() * slot),
                                category = to, preset = self:choose_preset(to), consumed = false}
            from = to
        end
    end
    function wm:show(c, preset)
        self.cycle, self.preset = c, preset
        w.drawn[#w.drawn + 1] = preset
    end
    function wm:reconcile(force)
        if w.under then return end
        if self.day_id ~= today() or #self.day_plan == 0 then self:roll() end
        local due
        for _, tr in ipairs(self.day_plan) do
            if not tr.consumed and tr.start_min <= minute() then
                tr.consumed, due = true, tr
                self.natural_cycle, self.natural_preset = tr.category, tr.preset
            end
        end
        if w.wfx or (self.pre_blowout and self.pre_blowout.active) then return end
        if due or force then self:show(self.natural_cycle, self.natural_preset) end
    end
    function wm:forced_weather_change() self:reconcile(true) end
    -- an emission on its way brings its own sky, and the day's own comes back after
    function wm:event(c)
        if c then
            self.pre_blowout = {active = true, category = c}
            self:show(c, "w_" .. c .. "1")
        else
            self.pre_blowout = nil
            self:reconcile(true)
        end
    end
    -- the game starts under `natural`, with the day's earlier changes behind it
    wm:roll()
    for _, tr in ipairs(wm.day_plan) do tr.consumed = tr.start_min <= minute() end
    w.wm = wm
    level_weathers = {bLevelUnderground = false, get_weather_manager = function() return wm end}
    function w.under_ground(on) w.under, level_weathers.bLevelUnderground = on, on end
    function w.go(minutes, each)
        for _ = 1, minutes do
            w.t = w.t + 1
            wm:reconcile(false)
            if each then each() end
        end
    end
    return w
end
"""


def manager(lua, g, at=600, seed=3, natural="cloudy"):
    """The stand-in put in `g` as level_weathers, the game's clock with it; .wm is the manager,
    .t the minute, .go(minutes, each) runs it."""
    g.skies = lua.table_from(list(SKIES))
    lua.execute(STAND_IN)
    return g.stand_in(at, seed, natural)


def plan(lua, w, *changes):
    """The day's plan set to these: (minute, sky) or (minute, sky, already made)."""
    w.wm.day_plan = lua.table_from([lua.table_from(
        {"start_min": c[0], "category": c[1], "preset": "w_%s1" % c[1],
         "consumed": len(c) > 2 and c[2]}) for c in changes])


def seq(t):
    return [t[i] for i in range(1, len(t) + 1)]


def game(at=600, natural="cloudy", mcm=None, date=(2026, 10, 10), seed=3):
    """The shipped main script over the stand-in, in play."""
    lua, g = tcal.build(*date, mcm=mcm)
    w = manager(lua, g, at, seed, natural)
    return lua, g, w, g.zzz_seasons_of_the_zone


def held(at=600, natural="cloudy", seed=3):
    """(lua, g, the stand-in, hold_cycle), the real clock stopped at noon."""
    import test_forecast as tf
    lua, g, hold = tf.build(standing=0, surge_left=3600, psi_left=3600,
                            tail="return hold_cycle")
    lua.execute("""
        local real = os.date
        os.date = function(fmt, t)
            if fmt == "*t" and t == nil then
                return {year = 2026, month = 4, day = 26, hour = 12, min = 0, sec = 0}
            end
            return real(fmt, t)
        end""")
    g.level["get_time_factor"] = lambda: 6
    return lua, g, manager(lua, g, at, seed, natural), hold


# --- telling it apart -------------------------------------------------------------------
@case
def t_it_is_told_apart_in_play():
    lua, g, w, z = game()
    assert z.weather_source() == "melancholy", z.weather_source()
    # W.P.W.M., which comes with Atmospherics, plans its days too, and has its own clock
    w.wm.abs_schedule_minute = lua.eval("function() return 600 end")
    assert z.weather_source() == "plan", z.weather_source()
    w.wm.abs_schedule_minute = None
    for gone in ("transition_weights", "start_weights", "day_plan"):
        lua, g, w, z = game()
        w.wm[gone] = None
        assert z.weather_source() == "stock", "without %s: %s" % (gone, z.weather_source())
    # a class instance is userdata in the game, and a missing manager is nil
    lua, g, w, z = game()
    g.level_weathers.get_weather_manager = lambda: None
    assert z.weather_source() == "none" and g.sotz_melancholy["is"](None) is False
    return "by its fields; W.P.W.M.'s plan and the base game's manager read as before"


@case
def t_it_is_told_apart_at_the_menu():
    """From the file, by its first lines, with the script itself never touched."""
    import test_forecast as tf
    for src, want in ((HEAD, "melancholy"), (HEAD.replace("Melancholy", "Other"), "stock"),
                      ("function record_day_history(x)\nend\n", "plan")):
        calls = []
        lua, g = tf.build(standing=0, surge_left=3600, psi_left=3600, in_level=False,
                          calls=calls, disk=src)
        lua.execute(tf.TRAP)
        touched = g.trap_level_weathers()
        assert g.weather_source() == want, (src[:30], g.weather_source())
        assert touched.n == 0 and calls == [], "%s: the menu loaded level_weathers" % want
    return "its name in the first lines; the script not loaded, no manager built"


# --- a marked day's sky -----------------------------------------------------------------
@case
def t_a_marked_day_holds_its_sky():
    """Three game days with the hold at every tick, over 04:00 each day, when a new day's
    changes are rolled. The control is the same manager left alone."""
    said = []
    for name, natural in (("clear", "rain"), ("storm", "clear")):
        for seed in range(1, 6):
            lua, g, w, hold = held(natural=natural, seed=seed)
            off = []

            def tick():
                assert hold(name) == "ok", hold(name)
                if w.wm.cycle != name or w.wm.natural_cycle != name:
                    off.append(w.t)
            tick()
            w.go(3 * 1440, tick)
            assert not off, "%s, seed %d: off it at %s" % (name, seed, off[:5])
            assert w.wm.preset.startswith("w_%s" % name), w.wm.preset
            # once, and again only after a change that came due the minute it was rolled
            assert len(w.drawn) <= 6, "drawn %d times" % len(w.drawn)
        lua, g, w, hold = held(natural=natural)
        seen = []
        w.go(3 * 1440, lambda: seen.append(w.wm.cycle))
        turns = sum(a != b for a, b in zip(seen, seen[1:]))
        assert turns >= 4, "the control turned only %d times" % turns
        said.append("%s holds three game days, left alone it turned %d times" % (name, turns))
    return "; ".join(said)


@case
def t_the_hold_ends_with_the_day():
    """Only the changes due before the day ends are marked done; the next one comes."""
    lua, g, w, _ = held()
    plan(lua, w, (500, "rain", True), (700, "rain"), (900, "partly"), (1000, "storm"))
    g.sotz_melancholy.hold(w.wm, "clear", 300)              # to 15:00, minute 900
    assert [t.consumed for t in seq(w.wm.day_plan)] == [True, True, True, False]
    assert (w.wm.cycle, w.wm.natural_cycle) == ("clear", "clear"), w.wm.cycle
    w.go(399)
    assert w.wm.cycle == "clear", w.wm.cycle
    w.go(1)
    assert w.wm.cycle == "storm", "the change after the day didn't come: %s" % w.wm.cycle
    # after midnight the minutes run on: 01:00 is 1500, and 04:00 is the end of its day
    lua, g, w, _ = held(at=1500)
    plan(lua, w, (300, "rain"), (1100, "partly"))
    g.sotz_melancholy.hold(w.wm, "clear", 60)
    assert [t.consumed for t in seq(w.wm.day_plan)] == [True, True]
    return "2 of 3 changes left out; the third turned the sky at 16:40"


@case
def t_an_emission_keeps_its_own_sky():
    """The sky before an emission or a psi storm is the manager's to show. The hold sets the
    day's own under it, and doesn't draw; after, the held sky is what comes back."""
    lua, g, w, hold = held(natural="cloudy")
    assert hold("clear") == "ok" and w.wm.cycle == "clear"
    w.wm.event(w.wm, "foggy")
    drawn = len(w.drawn)
    w.go(60, lambda: hold("clear"))
    assert w.wm.cycle == "foggy" and len(w.drawn) == drawn, "the hold drew over the emission"
    w.wm.event(w.wm, None)
    assert w.wm.cycle == "clear", w.wm.cycle
    # started under it, the same; and while the emission itself plays
    lua, g, w, hold = held(natural="cloudy")
    w.wm.event(w.wm, "foggy")
    hold("storm")
    assert (w.wm.cycle, w.wm.natural_cycle) == ("foggy", "storm")
    lua, g, w, hold = held(natural="cloudy")
    w.wfx, drawn = True, len(w.drawn)
    hold("storm")
    assert (w.wm.cycle, w.wm.natural_cycle, len(w.drawn)) == ("cloudy", "storm", drawn)
    w.wfx = False
    hold("storm")
    assert w.wm.cycle == "storm", w.wm.cycle
    return "not drawn over; the held sky comes back after"


@case
def t_a_sky_it_lacks_changes_nothing():
    """The hold says so, and the manager is as it was: its plan, its sky, its day's own."""
    for how in ("no kind", "no weather"):
        lua, g, w, hold = held(natural="rain")
        plan(lua, w, (700, "partly"))
        w.wm.presets["storm"] = None if how == "no kind" else lua.table_from({})
        got = hold("storm")
        assert "no storm cycle" in str(got), (how, got)
        assert (w.wm.cycle, w.wm.natural_cycle) == ("rain", "rain"), how
        assert w.wm.day_plan[1].consumed is False, how
    return "no storm cycle, for a kind it lacks and for one with no weather"


# --- the odds ---------------------------------------------------------------------------
AUTUMN = {"clear": .7, "partly": .9, "cloudy": 1.3, "cloudy_light": 1.3, "cloudy_dark": 1.3,
          "rain": 1.4, "storm": .8, "foggy": 1.4, "dream": .7}


def tables(w):
    out = {"start": dict(w.wm.start_weights)}
    for c in SKIES:
        out[c] = dict(w.wm.transition_weights[c])
    return out


@case
def t_the_season_tips_its_odds():
    mcm = {"seasons_zone/main/wx_season": True}
    lua, g, w, z = game(mcm=mcm)
    before = tables(w)
    z.weather_tilt_tick()

    def tipped(base):
        return {n: {c: round(v * AUTUMN[c], 6) for c, v in t.items()} for n, t in base.items()}

    def now():
        return {n: {c: round(v, 6) for c, v in t.items()} for n, t in tables(w).items()}
    assert now() == tipped(before), now()
    z.weather_tilt_tick()                               # not twice
    assert now() == tipped(before)
    # one table changed by something else is the player's own, tipped from there; the rest stay
    w.wm.transition_weights["rain"]["clear"] = 50
    for c in SKIES:
        if c not in ("rain", "clear"):
            w.wm.transition_weights["rain"][c] = 10
    z.weather_tilt_tick()
    changed = dict(before, rain=dict(before["rain"], clear=50))
    assert now() == tipped(changed), now()["rain"]
    mcm["seasons_zone/main/wx_season"] = False
    z.weather_tilt_tick()
    assert tables(w) == changed, "off did not give them back"
    # off from the start, nothing is touched
    lua, g, w, z = game()
    z.weather_tilt_tick()
    assert tables(w) == before
    return "10 tables tipped for autumn, once; another's change kept; off gives them back"


@case
def t_the_days_it_plans_follow_the_season():
    """What the odds are for: the changes it rolls. In autumn rain comes about twice as often
    as clear skies, in summer clear skies more often than rain; left alone, about alike."""
    def share(date, on):
        lua, g, w, z = game(date=date, mcm={"seasons_zone/main/wx_season": on})
        z.weather_tilt_tick()
        n = dict.fromkeys(SKIES, 0)
        for _ in range(4000):
            w.wm.roll(w.wm)
            for t in seq(w.wm.day_plan):
                n[t.category] += 1
        return n["rain"] / n["clear"]
    autumn, summer = share((2026, 10, 10), True), share((2026, 7, 10), True)
    alone = share((2026, 10, 10), False)
    assert 0.93 < alone < 1.07 and 1.7 < autumn < 2.2 and 0.55 < summer < 0.72, \
        (alone, autumn, summer)
    return "rain to clear %.2f in autumn, %.2f in summer, %.2f left alone" % (
        autumn, summer, alone)


@case
def t_another_managers_skies_keep_their_names():
    """cloudy_light, cloudy_dark and dream are Melancholy's. Under another manager a sky of
    that name is that pack's own: no season's odds for it, and its name as it is."""
    lua, g = tcal.build(2026, 10, 10, mcm={"seasons_zone/main/wx_season": True})
    ww = lua.table_from({"clear": 10, "dream": 10, "cloudy_dark": 10})
    wm = lua.table_from({"cycle": "dream"})
    g.level_weathers = lua.table_from({"weather_weights": ww,
                                       "get_weather_manager": lambda: wm})
    g.zzz_seasons_of_the_zone.weather_tilt_tick()
    got = {c: round(v, 6) for c, v in dict(ww).items()}
    assert got == {"clear": 7, "dream": 10, "cloudy_dark": 10}, got
    assert g.sotz_melancholy.shown(wm) == "dream"
    lua, g, w, z = game(natural="dream")
    assert g.sotz_melancholy.shown(w.wm) == "clear"
    return "only its own manager's are read as the six"


# --- the forecast -----------------------------------------------------------------------
def weather(at=600, natural="cloudy", changes=(), exact=True, set_up=None):
    lua, g, w, z = game(at, natural, {"seasons_zone/main/wx_exact": exact})
    plan(lua, w, *changes)
    if set_up:
        set_up(w)
    page = z.forecast_page()
    assert page.weather_source == "melancholy", page.weather_source
    return page.weather


def segs(x):
    return [(s.at, s.cycle, s.away) for s in seq(x.segments)]


@case
def t_the_forecast_reads_its_plan():
    x = weather(changes=[(300, "partly", True), (690, "rain"), (900, "cloudy_dark"),
                         (1000, "cloudy_light"), (1100, "dream")])
    assert (x.now, x.source) == ("cloudy", "plan"), (x.now, x.source)
    assert segs(x) == [("11:30", "rain", 90), ("15:00", "cloudy", 300), ("18:20", "clear", 500)]
    assert (x.known.away, x.known.at) == (1080, "04:00"), (x.known.away, x.known.at)
    # one of its cloudy skies giving way to another is no change to the page
    assert segs(weather(changes=[(700, "cloudy_dark"), (800, "cloudy_light")])) == []
    # a change the hold marked done isn't coming
    assert segs(weather(changes=[(700, "rain", True), (800, "storm")])) == [
        ("13:20", "storm", 200)]
    # the sky that shows, an emission's too, is the sky now
    x = weather(changes=[(700, "rain")], set_up=lambda w: w.wm.event(w.wm, "foggy"))
    assert (x.now, segs(x)) == ("foggy", [("11:40", "rain", 100)])
    return "3 of 5 changes, by the page's own names, known until 04:00"


@case
def t_after_dark_its_plan_is_done():
    """Its day runs past midnight to 04:00, with no change after 18:30, and what comes after
    04:00 isn't rolled yet."""
    done = [(300, "rain", True), (1000, "cloudy", True)]
    for at, away in ((1200, 480), (1440 + 30, 210), (1440 + 239, 1)):
        x = weather(at=at, changes=done)
        assert segs(x) == [] and x.known.away == away, (at, x.known.away)
    x = weather(at=240, changes=[(700, "rain")])
    assert (x.known.away, segs(x)) == (1440, [("11:40", "rain", 460)]), x.known.away
    return "8 hours known at 20:00, 1 minute at 03:59, the whole day at 04:00"


@case
def t_underground_an_old_plan_is_not_read():
    """Its manager stands still underground, so yesterday's changes still to come would read
    as today's."""
    lua, g, w, z = game()
    plan(lua, w, (700, "rain"), (1000, "storm"))
    w.under_ground(True)
    w.go(60)
    x = z.forecast_page().weather
    assert segs(x) == [("11:40", "rain", 40), ("16:40", "storm", 340)], segs(x)
    w.go(100)                                           # 12:40, the first one's time gone by
    assert segs(z.forecast_page().weather) == [("16:40", "storm", 240)]
    w.go(15 * 60 + 19)                                  # 03:59, still the day it was rolled for
    x = z.forecast_page().weather
    assert (w.t, x.known.away) == (1440 + 239, 1), (w.t, x.known.away)
    w.go(7 * 60)
    x = z.forecast_page().weather
    assert w.wm.day_id == 365 * 8 + 273 + 20 and w.t == 1440 + 659, w.t
    assert segs(x) == [] and x.known.away == 0, (segs(x), x.known.away)
    w.under_ground(False)                            # back up, today's is rolled
    w.go(1)
    assert z.forecast_page().weather.known.away == 1680 - 660
    return "the same day's plan is read, what is still to come; the day after, nothing until it is rolled again"


@case
def t_the_calls_differ_from_day_to_day():
    """A forecaster's call is fixed by the change it is about, so reopening the PDA shows the
    same forecast. The day is part of it: its minutes start over every morning."""
    def calls(day):
        x = weather(at=250 + 1440 * day, natural="clear", exact=False,
                    changes=[(900, "rain"), (1100, "cloudy")])
        assert x.exact is False
        return [(c.at, c.cycle, c.chance) for c in seq(x.forecast)]
    assert calls(0) == calls(0) and calls(0), calls(0)
    days = {tuple(calls(d)) for d in range(12)}
    assert len(days) > 6, "%d different forecasts in 12 days" % len(days)
    for d in days:
        for at, cycle, chance in d:
            assert cycle in ("clear", "partly", "cloudy", "rain", "storm", "foggy"), cycle
            assert 80 <= chance <= 95, chance
    return "%d forecasts for one plan on 12 days, each the same when opened again" % len(days)


def filled(at, changes, natural="cloudy", old=False, exact=True, strings=None):
    """The texts on the filled Forecast page, and the weather ribbon's bands."""
    w = ts.world(mcm={"seasons_zone/main/wx_exact": exact}, weather="none", strings=strings)
    m = manager(w.lua, w.g, at, 3, natural)
    plan(w.lua, m, *changes)
    if old:
        m.under_ground(True)
        m.t = m.t + 1440
    return [str(t) for t in ts.page(w, "SeasonsForecast")], w


@case
def t_the_page_says_how_far_it_knows():
    t, w = filled(600, [(690, "rain"), (900, "partly")])
    assert "Until 04:00" in t and "Next 24 hours" not in t, t
    assert any(s.startswith("Rain, ") for s in t) and "Partly cloudy" in t, t
    t, w = filled(600, [(690, "rain")])
    assert "Nothing further planned." in t, t
    t, w = filled(1300, [(690, "rain", True)])
    assert "settled until 04:00" in t and "settled" not in t, t
    assert "Settled - no change planned." in t and "Until 04:00" in t, t
    # underground with an old plan it claims nothing
    t, w = filled(600, [(690, "rain")], old=True)
    assert "The new day's weather isn't planned yet." in t, t
    assert not [s for s in t if "ettled" in s or s.startswith("Until")], t
    # Russian, from its own table
    # world()'s Lua takes bytes as latin-1, so the Windows-1251 text is handed over as that
    ru = {k: v.encode("cp1251").decode("latin-1") for k, v in
          dict(ts.table("eng"), **ts.table("rus")).items()}
    t, w = filled(1300, [(690, "rain", True)], strings=ru)
    for sid in ("st_sotz_fc_until", "st_sotz_fc_settled_until"):
        assert ru[sid] != ts.table("eng")[sid] and "$at" in ru[sid], sid
        assert ru[sid].replace("$at", "04:00") in t, (sid, t)
    return "headed Until 04:00; settled until then after dark; nothing claimed from an old plan"


@case
def t_the_ribbon_stops_at_04():
    """The ribbon draws the sky across the 24 hours ahead; past 04:00 nothing is known, so its
    last band ends there. Atmospherics' plan still runs to the edge."""
    import test_forecast as tf

    lua, g, fx = tf.expose("ui_seasons_forecast.script",
                           ["SPAN_MIN", "PLOT_W", "AXIS_W", "RIBBON_Y", "RIBBON_H"])

    def bands(known, segments):
        """Where each band of the ribbon ends, in minutes from now."""
        got = []

        def bar(self, x, y, wide, tall, *a):
            if (y, tall) == (fx.RIBBON_Y, fx.RIBBON_H):     # the hour lines start there too
                got.append(round((x + wide - fx.AXIS_W) * fx.SPAN_MIN / fx.PLOT_W))
        page = lua.eval("function(cls, bar) return setmetatable("
                        "{chart = true, bars = {}, Bar = bar}, {__index = cls}) end")(
                            g.SeasonsForecast, bar)
        w = lua.table_from({"now": "cloudy", "source": "plan", "falls": "rain", "known":
                            None if known is None else
                            lua.table_from({"away": known, "at": "04:00"})})
        page.DrawChart(page, lua.table_from({"weather": w}), None, lua.table_from(
            [lua.table_from({"away": a, "cycle": c}) for a, c in segments]))
        return got
    one = bands(480, [])
    assert len(one) == 1 and abs(one[0] - 480) <= 4, one
    two = bands(1080, [(90, "rain")])
    assert len(two) == 2 and abs(two[1] - 1080) <= 4, two
    assert bands(0, []) == [], bands(0, [])
    edge = bands(None, [])
    assert len(edge) == 1 and abs(edge[0] - 1440) <= 4, "the control stopped short: %s" % edge
    return "to 04:00 with 8 and 18 hours known, nothing at 0, to the edge for Atmospherics"


@case
def t_the_api_and_the_messages_name_its_skies():
    w = ts.world(weather="none")
    m = manager(w.lua, w.g, 600, 3, "cloudy_dark")
    plan(w.lua, m, (690, "cloudy_light"), (800, "storm"))
    x = w.g.sotz_api.weather()
    assert (x.now, x.source, x.next.cycle, x.next.away_min) == ("cloudy", "plan", "storm", 200)
    assert (x.known.away, x.known.at) == (1080, "04:00")
    assert w.g.sotz_api.temperature().cycle == "cloudy", w.g.sotz_api.temperature().cycle
    w = ts.world()                                      # Atmospherics: no such limit
    assert w.g.sotz_api.weather().source == "plan" and w.g.sotz_api.weather().known is None
    # a PDA message as the weather turns: none between its cloudy skies
    lua, g, m, z = game(natural="cloudy", mcm={"seasons_zone/main/pda_weather": True})
    sent, clock = [], {"t": 0}
    g.time_global = lambda: clock["t"]
    g.CreateTimeEvent = lambda ev, act, delay, fn, *a: fn()
    g.news_manager = lua.table_from({"send_tip": lambda a, msg, *r: sent.append(msg)})
    for cycle in ("cloudy", "cloudy_dark", "cloudy_light", "dream"):
        m.wm.cycle = cycle
        for _ in range(2):
            z.weather_tick()
            clock["t"] += 120000
    assert sent == ["The sky is clearing."], sent
    return "cloudy, storm in 200 minutes, known until 04:00; one message for four skies"


# --- its light --------------------------------------------------------------------------
def played(mcm=None, console=None, options=None, theirs=True, **k):
    return tcal.in_play(mcm=mcm or {}, console=console, options=options,
                        weathers=(lambda lua, g: manager(lua, g)) if theirs else None, **k)


@case
def t_its_light_is_left_alone():
    """With Melancholy in, no console value is set until MCM's switch asks for the season's;
    then the same ones, to the same values, as with Atmospherics."""
    w = played()
    w.play(120000)
    assert w.cmds == [], "set %s" % sorted(set(w.cmds))
    here = w.g.zzz_seasons_of_the_zone.season_now().key
    assert here == "autumn", "the calendar stopped with the light: %s" % here
    on = played(mcm={"seasons_zone/main/mel_light": True})
    control = played(theirs=False)
    assert control.console and on.console == control.console, "not the season's light"
    # a layer's own switch still holds under it
    some = played(mcm={"seasons_zone/main/mel_light": True, "seasons_zone/main/do_grade": False})
    assert some.console and not set(some.console) & set(tcal.GRADE)
    return "nothing set in two minutes; with the switch, the %d values as elsewhere" % len(
        on.console)


@case
def t_its_colors_are_not_undone():
    """user.ltx carries the last season's grade into the first start with Melancholy, whose
    own comes from cfg_load melancholy. Putting neutral back would undo that, so nothing is
    written, once and for good; without Melancholy, neutral is still put back."""
    console, options = {}, {}
    played(console=console, options=options, theirs=False)
    assert set(tcal.GRADE) <= set(console), "control: no grade was set before"
    for n in tcal.GRADE:
        console[n] = "melancholy's own"
    before = dict(console)
    w = played(console=console, options=options)
    w.play(120000)
    assert console == before and w.cmds == [], w.cmds
    said = [line for line in tcal.LOG if "cfg_load melancholy" in line]
    assert len(said) == 1, said
    w = played(console=console, options=options)
    assert not [line for line in tcal.LOG if "cfg_load melancholy" in line], "said again"
    # the switch turned off in play: let go of, and left as it is
    mcm = {"seasons_zone/main/mel_light": True}
    w = played(mcm=mcm, console=console, options=options)
    held_now = dict(console)
    mcm["seasons_zone/main/mel_light"] = False
    del w.cmds[:]
    w.option()
    w.play(120000)
    assert w.cmds == [] and console == held_now, w.cmds
    # the control: the same hand-back with Atmospherics, "Drive color and light" off
    options, console = {}, {}
    played(console=console, options=options, theirs=False)
    w = played(mcm={"seasons_zone/main/do_grade": False}, console=console, options=options,
               theirs=False)
    assert set(tcal.GRADE) <= set(w.cmds), "neutral was not put back without Melancholy"
    return "nothing written over cfg_load melancholy; said once; neutral elsewhere as before"


def main_page(w):
    op = w.g.zzz_seasons_of_the_zone_mcm.on_mcm_load()
    return seq(op.gr[1].gr)


@case
def t_mcm_offers_the_switch_only_with_it():
    """The switch and the status line, in play and at the main menu; the switch comes before
    the five it governs, off, and its option is asked for only when it is there."""
    def ids(w):
        return [o.id for o in main_page(w)]
    w = ts.world()
    assert "mel_light" not in ids(w), "offered with Atmospherics"
    w = ts.world(weather="none")
    manager(w.lua, w.g)
    page = main_page(w)
    names = [o.id for o in page]
    opt = page[names.index("mel_light")]
    assert (opt.type, opt["def"]) == ("check", False), (opt.type, opt["def"])
    assert names.index("mel_light") + 1 == names.index("do_grade"), names
    status = page[names.index("status_weather")]
    text = ts.table("eng")[status.text]
    assert "Melancholy Weathers" in text and "04:00" in text, text
    assert seq(status.clr) == [255, 165, 165, 165], "the status line isn't gray"
    # at the menu: no actor, and the file on disk
    w = ts.world(weather="none")
    path = os.path.join(tcal.TMP, "level_weathers.script")
    open(path, "w").write(HEAD)
    w.g.db = w.lua.table_from({})
    w.g.getFS = lambda: w.lua.table_from({
        "exist": lambda self, alias, name: name == "level_weathers.script",
        "update_path": lambda self, alias, name: path})
    assert "mel_light" in ids(w), "not offered at the main menu"
    # MCM logs "!MCM given bad path" for an option it doesn't have
    there = {"seasons_zone/main/" + i for i in ids(ts.world())}
    tcal.in_play(pages=there)
    bad = [line for line in tcal.LOG if "bad path" in line and "mel_light" in line]
    assert not bad, bad
    return "above Drive color and light, off; gray status; in play and at the menu"


if __name__ == "__main__":
    print("  beside Melancholy Weathers")
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-44s %s" % (fn.__name__[2:], fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-44s %s" % (fn.__name__[2:], e))
        except Exception as e:
            bad += 1
            print("  ERROR %-44s %s: %s" % (fn.__name__[2:], type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
