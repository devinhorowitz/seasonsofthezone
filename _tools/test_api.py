"""Run the SHIPPED sotz_api.script under a real Lua runtime.

This harness is stricter than test_forecast.py in one way that matters: it gives each
script its OWN environment table and publishes it under the script's filename, which is
what X-Ray actually does. So sotz_api's calls to zzz_seasons_of_the_zone.forecast_page()
are resolved the same way the engine resolves them, and a bare-name reference that would
silently fail in game fails here too. (The Wearable Devices PDA Messages mod documents
that exact trap in zz_wd_pda_redirect.script, having hit it the hard way.)

Every case has a control that must move the other way, so a constant would be caught.
"""
import io
import os
import re
import sys
import tempfile

from lua_runtime import LuaRuntime, NAME as LUA_NAME
from test_strings import install

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "mods", "Seasons of the Zone", "gamedata", "scripts")

HOUR = 3600


def build(hour=12.0, cycle="clear", month=None, day=15, standing=900,
          surge_left=4 * HOUR, psi_left=9 * HOUR, clock_ms=0, observed=None,
          units=None, level_extra=None, before=None):
    """`level_extra` adds functions to `level` before the scripts load, as the engine's are
    there when they do. `before`, called with the runtime and its globals just then, puts in
    a case's own files and options."""
    lua = LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()

    g.printf = lambda *a: None
    g.time_global = lambda: clock_ms
    lv = {
        "get_time_hours": lambda: int(hour),
        "get_time_minutes": lambda: int(round((hour - int(hour)) * 60)),
        "name": lambda: "l01_escape",
    }
    lv.update(level_extra or {})
    g.level = lua.table_from(lv)
    g.db = lua.table_from({"actor": lua.table_from({"id": lambda self: 0})})
    g.relation_registry = lua.table_from({
        "community_goodwill": lambda faction, aid: standing})
    opts = {"alife/event/emission_frequency": 24,
            "alife/event/psi_storm_frequency": 48}
    g.ui_options = lua.table_from({"get": lambda k: opts.get(k)})
    g.game = lua.table_from({"get_game_time": lambda: lua.table_from({
        "diffSec": lambda self, other: other["elapsed"] if other is not None else 0,
        "get": lambda self, *a: 2026,
    })})
    install(lua, g)
    g.surge_manager = lua.table_from({"SurgeManager": lua.table_from({
        "_delta": 24 * HOUR,
        "last_surge_time": lua.table_from({"elapsed": 24 * HOUR - surge_left})})})
    g.psi_storm_manager = lua.table_from({"PsiStormManager": lua.table_from({
        "_delta": 48 * HOUR,
        "last_psi_storm_time": lua.table_from({"elapsed": 48 * HOUR - psi_left})})})

    wm = lua.table_from({
        "cycle": cycle,
        "day_plan": lua.table_from([lua.table_from({"minute": 700, "cycle": "rain"})]),
        "day_plan_index": 1,
        "abs_schedule_minute": lambda self: 600,
    })
    g.level_weathers = lua.table_from({"get_weather_manager": lambda: wm})
    mcm_vals = {"forecast": True, "forecast_coarse": 200, "forecast_exact": 700}
    if units is not None:
        mcm_vals["units"] = units
    g.ui_mcm = lua.table_from({
        "get": lambda p: mcm_vals.get(str(p).split("/")[-1]),
    })
    # ini_file, section-aware like the engine's. `observed` is a dict of the [weather]
    # section, or None for "the file is not there".
    def make_ini(name):
        if "season_weather" not in str(name) or observed is None:
            return lua.table_from({
                "section_exist": lambda self, s: False,
                "r_float_ex": lambda self, s, k: None,
                "r_string_ex": lambda self, s, k: None,
            })
        sec = {"weather": observed}
        if isinstance(observed, dict) and observed.get("_next"):
            sec["weather_next"] = observed["_next"]
        return lua.table_from({
            "section_exist": lambda self, s: s in sec,
            "r_float_ex": lambda self, s, k: (
                float(sec.get(s, {}).get(k)) if sec.get(s, {}).get(k) is not None
                else None),
            "r_string_ex": lambda self, s, k: (
                str(sec.get(s, {}).get(k)) if sec.get(s, {}).get(k) is not None
                else None),
        })
    g.ini_file = make_ini

    g.alife = lambda: None
    g.axr_main = lua.table_from({})
    g.RegisterScriptCallback = lambda *a: None
    g.device = lambda: lua.table_from({"width": 1920, "height": 1080})

    # Pin the date the model sees. The mod reads os.date, so override it rather than
    # pretending: the real function still serves every format it is not asked about.
    if month is not None:
        lua.execute("""
            local real = os.date
            local M, D = %d, %d
            os.date = function(fmt, t)
                if fmt == "*t" then
                    local r = real("*t"); r.month = M; r.day = D; return r
                elseif fmt == "%%d" then return string.format("%%02d", D)
                elseif fmt == "%%j" then
                    return string.format("%%03d", (M - 1) * 30 + D)
                end
                return real(fmt, t)
            end
        """ % (month, day))

    if before:
        before(lua, g)

    # X-Ray gives each file its own table and exposes it under the FILE's name.
    loader = lua.eval("""
        function (src, name, shared)
            local env = setmetatable({}, {__index = shared, __newindex =
                function (t, k, v) rawset(t, k, v) end})
            local f, err = load(src, name, "t", env)
            if not f then error(name .. ": " .. tostring(err)) end
            f()
            return env
        end
    """)
    for fname in ("zzz_seasons_of_the_zone", "sotz_api"):
        src = io.open(os.path.join(SCRIPTS, fname + ".script"), encoding="utf-8").read()
        g[fname] = loader(src, fname, g)
    return lua, g


def F(t, k):
    try:
        return t[k]
    except Exception:
        return None


# --- the contract resolves the way the engine resolves it ------------------------------
def t_namespacing():
    _, g = build()
    assert g.sotz_api is not None, "sotz_api did not publish under its filename"
    assert F(g.sotz_api, "VERSION") == 1, F(g.sotz_api, "VERSION")
    # the API reaches the other script only through its file table
    assert g.sotz_api.temperature() is not None
    assert g.sotz_api.weather() is not None
    assert g.sotz_api.blowout() is not None
    assert g.sotz_api.calendar() is not None
    return "all four accessors resolve across files"


# --- with no level: the main menu, or a level loading ------------------------------------
# Reads of the managers' scripts, and of anything on level but present(), counted. In game
# the first read of a script's global LOADS it, and a manager's getter BUILDS the manager
# when none exists: base Anomaly's WeatherManager and CSurgeManager read the game's clock
# and the level's name as they are made, and with no level there is neither to read.
NO_LEVEL_TRAP = r"""
function trap_world()
    local seen, stubs = {}, {}
    for _, k in ipairs({"level_weathers", "surge_manager", "psi_storm_manager"}) do
        stubs[k] = rawget(_G, k)
        rawset(_G, k, nil)
    end
    setmetatable(_G, {__index = function(t, k)
        if stubs[k] ~= nil then seen[#seen + 1] = k; return stubs[k] end
    end})
    local real = rawget(_G, "level")
    rawset(_G, "level", setmetatable({present = real.present}, {__index = function(t, k)
        seen[#seen + 1] = "level." .. k
        return real[k]
    end}))
    return seen
end
"""


def no_level_world(present, actor, hour=6.5):
    """The read API with level.present() answering `present`, and the actor there or not.
    As at the main menu, nothing has built a manager yet, so only the getters can give one,
    and each records that it was asked."""
    lua, g = build(hour=hour, cycle="clear")
    built = []

    def getter(name, obj):
        def get():
            built.append(name)
            return obj
        return get
    sm, pm = g.surge_manager.SurgeManager, g.psi_storm_manager.PsiStormManager
    wm = g.level_weathers.get_weather_manager()
    g.surge_manager = lua.table_from({"get_surge_manager": getter("surge", sm)})
    g.psi_storm_manager = lua.table_from({"get_psi_storm_manager": getter("psi", pm)})
    g.level_weathers = lua.table_from({"get_weather_manager": getter("weather", wm)})
    g.level["present"] = lambda: present
    if not actor:
        g.db["actor"] = None
    lua.execute(NO_LEVEL_TRAP)
    return lua, g, g.trap_world(), built


def t_no_level_reads_nothing():
    """With no level - the main menu, or a level still loading - there is no actor, no
    manager and no game clock, and asking a getter for a manager would build one. API.md
    promises nil rather than an error there, and a temperature always. So the temperature is
    read at noon under no sky in particular, with every number; weather() and blowout() are
    nil; season() and calendar() answer as they always do; and nothing on level but
    present() is touched, nor any manager's script. level.present() and the actor both
    have to say there is a level."""
    for label, present, actor in (("the main menu", False, False),
                                  ("a level loading", True, False),
                                  ("an actor, no level", False, True)):
        _, g, seen, built = no_level_world(present, actor)
        api = g.sotz_api
        t = api.temperature()
        assert F(t, "hour") == 12.0 and F(t, "cycle") is None, (label, F(t, "hour"),
                                                                 F(t, "cycle"))
        for k in ("low", "high", "now", "base_low", "base_high", "sky_shift"):
            assert isinstance(F(t, k), (int, float)), (label, k, F(t, k))
        assert F(t, "band") and F(t, "source") == "model", (label, F(t, "band"))
        assert api.weather() is None and api.blowout() is None, label
        assert F(api.season(), "key") and api.calendar() is not None, label
        touched = list(seen.values())
        assert touched == [] and built == [], (label, touched, built)
    # the control: in a level, the same world reads the clock, the sky and every manager
    _, g, seen, built = no_level_world(True, True)
    api = g.sotz_api
    t = api.temperature()
    assert F(t, "hour") == 6.5 and F(t, "cycle") == "clear", (F(t, "hour"), F(t, "cycle"))
    assert api.weather() is not None and F(api.blowout(), "tier") == "exact"
    touched = set(seen.values())
    assert {"level.get_time_hours", "level_weathers", "surge_manager"} <= touched, touched
    assert set(built) == {"weather", "surge", "psi"}, built
    return "menu, loading, no level: noon, no sky, nil, no manager built; in a level, all"


# --- temperature -----------------------------------------------------------------------
def t_curve_shape():
    # coldest near 05:00, warmest near 15:00, and nothing outside the endpoints
    readings = {}
    for h in (0, 3, 5, 9, 12, 15, 18, 21):
        _, g = build(hour=float(h), month=4)
        t = g.sotz_api.temperature()
        readings[h] = F(t, "now")
        assert F(t, "low") <= readings[h] <= F(t, "high"), (h, t)
    coldest = min(readings, key=lambda k: readings[k])
    warmest = max(readings, key=lambda k: readings[k])
    assert coldest == 5, (coldest, readings)
    assert warmest == 15, (warmest, readings)
    return "min at 05:00, max at 15:00, always within the day's band"


def t_rising_flag():
    _, g = build(hour=9.0, month=4)
    assert F(g.sotz_api.temperature(), "rising") is True
    _, g = build(hour=20.0, month=4)
    assert F(g.sotz_api.temperature(), "rising") is False
    return "rising true while climbing, false after the peak"


def t_seasonal():
    _, g = build(hour=12.0, month=1)
    jan = F(g.sotz_api.temperature(), "now")
    _, g = build(hour=12.0, month=7)
    jul = F(g.sotz_api.temperature(), "now")
    assert jan < 5 and jul > 15, (jan, jul)
    assert jul - jan > 15, (jan, jul)
    return "January %d C, July %d C" % (jan, jul)


def t_month_blend():
    # late January must lean toward February, not jump on the 1st
    _, g = build(hour=15.0, month=1, day=15)
    mid = F(g.sotz_api.temperature(), "high")
    _, g = build(hour=15.0, month=1, day=30)
    late = F(g.sotz_api.temperature(), "high")
    # strict: >= would be satisfied by no blending at all, which is the whole thing
    # under test. January's high is -2 mid-month and must lean toward February's -1.
    assert late > mid, (mid, late, "the month is stepping, not sliding")
    return "the month slides rather than steps (%d -> %d)" % (mid, late)


def t_weather_compresses():
    _, g = build(hour=15.0, month=6, cycle="clear")
    clear = g.sotz_api.temperature()
    _, g = build(hour=15.0, month=6, cycle="storm")
    storm = g.sotz_api.temperature()
    cs = F(clear, "high") - F(clear, "low")
    ss = F(storm, "high") - F(storm, "low")
    assert ss < cs, (cs, ss)
    assert F(storm, "high") < F(clear, "high"), (clear, storm)
    return "storm narrows the swing %d -> %d and cools the day" % (cs, ss)


def t_weather_says_what_falls():
    """weather().falls is what the rain and storm cycles bring, read across the two files
    the way the engine resolves them; the cycle names stay Atmospherics' either way."""
    def read(addon, factor, dry):
        lua, g = build(hour=12.0, cycle="clear")
        g.getFS = lambda: lua.table_from({"exist": lambda self, alias, name: (
            addon if name == "yawm_snowfall.script" else name.endswith("w_rain1.ltx"))})
        hours = {"12:00:00": 0.0 if dry else 0.7}
        weather = lua.table_from({"section_exist": lambda self, s: s in hours,
                                  "r_float_ex": lambda self, s, k: hours.get(s)})
        others = g.ini_file
        g.ini_file = lambda name: weather if "w_rain1" in str(name) else others(name)
        g.zzz_seasons_of_the_zone.snow_factor = lambda: factor
        w = g.sotz_api.weather()
        return F(w, "falls"), F(w, "now"), F(F(w, "next"), "cycle")
    assert read(True, 1.0, True) == ("snow", "clear", "rain"), read(True, 1.0, True)
    assert read(True, 1.0, False) == ("sleet", "clear", "rain"), read(True, 1.0, False)
    assert read(False, 1.0, True) == ("none", "clear", "rain"), read(False, 1.0, True)
    assert read(True, 0.0, False) == ("rain", "clear", "rain"), read(True, 0.0, False)
    return "snow, sleet, none and rain come through; the next cycle is still called rain"


def t_model_is_labelled():
    _, g = build()
    t = g.sotz_api.temperature()
    assert F(t, "source") == "model", F(t, "source")
    assert F(t, "unit") == "C"
    return "reading is labelled a model, not a sensor"


# --- blowout ---------------------------------------------------------------------------
def t_blowout_fraction():
    _, g = build(standing=900, surge_left=4 * HOUR)
    b = g.sotz_api.blowout()
    assert F(b, "tier") == "exact"
    em = F(b, "emission")
    assert F(em, "seconds") == 4 * HOUR, F(em, "seconds")
    # 4h of a 24h period
    assert abs(F(em, "fraction") - 4.0 / 24.0) < 0.01, F(em, "fraction")
    return "exact tier carries seconds and a 0-1 fraction"


def t_blowout_fraction_moves():
    # the control: a nearer emission must give a smaller fraction
    _, g = build(standing=900, surge_left=2 * HOUR)
    near = F(F(g.sotz_api.blowout(), "emission"), "fraction")
    _, g = build(standing=900, surge_left=20 * HOUR)
    far = F(F(g.sotz_api.blowout(), "emission"), "fraction")
    assert near < far, (near, far)
    return "fraction tracks the wait (%.2f near, %.2f far)" % (near, far)


def t_blowout_locked():
    _, g = build(standing=0)
    b = g.sotz_api.blowout()
    assert F(b, "tier") == "locked"
    em = F(b, "emission")
    assert F(em, "seconds") is None and F(em, "band") is None, "locked tier leaked"
    assert F(em, "fraction") is None, "locked tier leaked a gauge position"
    return "locked tier exposes nothing a gauge could read"


def t_blowout_coarse():
    _, g = build(standing=300, surge_left=1 * HOUR)
    b = g.sotz_api.blowout()
    assert F(b, "tier") == "coarse"
    assert F(b, "faction") == "ecolog", F(b, "faction")
    em = F(b, "emission")
    assert F(em, "seconds") is None, "coarse tier leaked the number"
    assert F(em, "band") == "WITHIN 2 HOURS", F(em, "band")
    # and the gauge position must come from THAT bracket, not the fallback. When the
    # brackets were renamed this mapping was left behind and every coarse reading landed
    # on 0.70 - a needle near "quiet" beside a panel reading WITHIN 2 HOURS.
    assert F(em, "fraction") is not None, "coarse tier gave a gauge nothing to sit on"
    assert F(em, "fraction") < 0.2, F(em, "fraction")
    return "coarse tier: bracket, a matching gauge position, no number"


def _with_frequency(g, lua, hours):
    """Both frequency options at `hours`, as the player's options slider sets them."""
    opts = {"alife/event/emission_frequency": hours, "alife/event/psi_storm_frequency": hours}
    g.ui_options = lua.table_from({"get": lambda k: opts.get(k)})


def t_a_coarse_gauge_follows_the_frequency():
    """A bracket is fixed hours, so where it sits on a 0-1 gauge depends on the period, as the
    exact tier's fraction does. Fixed places (0.06/0.20/0.50/0.85) were right only for a
    24-hour period: here the psi storm is 48 hours apart, and "8 to 16 hours" read 0.50."""
    lua, g = build(standing=300, psi_left=12 * HOUR)
    psi = F(g.sotz_api.blowout(), "psi")
    assert F(psi, "band") == "8 to 16 hours", F(psi, "band")
    assert abs(F(psi, "fraction") - 0.25) < 0.01, \
        "8 to 16 hours of a 48-hour period read %.2f" % F(psi, "fraction")
    # Every option the slider has, a wait in each bracket: the gauge sits in the middle of the
    # bracket's hours over the period, where the exact tier would put a wait there. A wait
    # never runs past the period (the managers roll it in [freq/2, freq]), so a bracket stops
    # there and ALL CLEAR ends there.
    seen = {}
    for freq in (12, 24, 48, 96):
        for left in (1, 5, 12, 20, 40, 90):
            if left > freq:
                continue
            lua, g = build(standing=300, surge_left=left * HOUR)
            _with_frequency(g, lua, freq)
            em = F(g.sotz_api.blowout(), "emission")
            band, frac = F(em, "band"), F(em, "fraction")
            lo, hi = {"WITHIN 2 HOURS": (0, 2), "2 to 8 hours": (2, 8),
                      "8 to 16 hours": (8, 16), "ALL CLEAR": (16, freq)}[band]
            hi = min(hi, freq)
            assert abs(frac - (lo + hi) / 2.0 / freq) < 0.01, \
                "%dh, %dh left (%s): %.3f, not the middle of %d-%dh over the period" % (
                    freq, left, band, frac, lo, hi)
            seen[(freq, band)] = frac
    # the control: the same bracket moves down the gauge as the period grows
    assert seen[(12, "8 to 16 hours")] > seen[(24, "8 to 16 hours")] > \
        seen[(48, "8 to 16 hours")] > seen[(96, "8 to 16 hours")], seen
    return "8 to 16 hours of 48 reads %.2f; each bracket at its middle hour, 12-96h" % (
        seen[(48, "8 to 16 hours")])


# --- the cache is real ------------------------------------------------------------------
def t_cache():
    lua, g = build(hour=6.0, month=4, clock_ms=0)
    first = F(g.sotz_api.temperature(), "now")
    # move the game clock a long way WITHOUT advancing the real clock the cache reads
    g.level["get_time_hours"] = lambda: 15
    same = F(g.sotz_api.temperature(), "now")
    assert same == first, (first, same, "cache did not hold")
    # now let the cache expire
    g.time_global = lambda: 9999
    fresh = F(g.sotz_api.temperature(), "now")
    assert fresh != first, (first, fresh, "cache never expired")
    return "held inside the window (%d), recomputed after it (%d)" % (same, fresh)


# --- the real Zone's numbers -----------------------------------------------------------
def _pinned(month, day):
    """The date the harness pins os.date to, as the ltx would spell it.

    build() overrides os.date to a fixed month and day, so a reading stamped with the
    real calendar date looks days old to the code under test - which is what made the
    first version of these cases fail against perfectly good code.
    """
    import datetime
    return "%04d-%02d-%02d" % (datetime.date.today().year, month, day)


def t_observed_used():
    obs = {"high": 14.5, "low": 7.8, "cycle": "rain", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    _, g = build(hour=15.0, month=9, cycle="clear", observed=obs)
    t = g.sotz_api.temperature()
    assert F(t, "source") == "observed", F(t, "source")
    assert F(t, "place") == "Chornobyl"
    # clear weather leaves the swing alone, so the endpoints survive to the page
    assert F(t, "high") == 14 or F(t, "high") == 15, F(t, "high")
    assert F(t, "low") == 8, F(t, "low")
    # the control: without the file the same call must fall back and say so
    _, g = build(hour=15.0, month=9, cycle="clear", observed=None)
    assert F(g.sotz_api.temperature(), "source") == "model"
    return "observed endpoints used, and marked observed"


def t_observed_stale():
    obs = {"high": 14.5, "low": 7.8, "cycle": "rain", "date": "2020-01-05",
           "place": "Chornobyl"}
    _, g = build(hour=15.0, month=9, observed=obs)
    t = g.sotz_api.temperature()
    assert F(t, "source") == "model", "a five-year-old reading was used"
    return "a reading from another day is ignored"


def t_freezing_flags():
    obs = {"high": 2.0, "low": -6.0, "cycle": "snow", "date": _pinned(1, 15),
           "place": "Chornobyl"}
    # 05:00 is the daily minimum, so `now` sits at the low
    _, g = build(hour=5.0, month=1, cycle="clear", observed=obs)
    cold = g.sotz_api.temperature()
    assert F(cold, "frost") is True, "frost false on a day with a sub-zero low"
    assert F(cold, "freezing") is True, F(cold, "now")
    # 15:00 is the maximum: the day still dips below zero, but right now it does not
    _, g = build(hour=15.0, month=1, cycle="clear", observed=obs)
    warm = g.sotz_api.temperature()
    assert F(warm, "frost") is True, "frost should describe the whole day"
    assert F(warm, "freezing") is False, F(warm, "now")
    return "frost is the day, freezing is the moment"


def t_no_frost_when_mild():
    obs = {"high": 14.5, "low": 7.8, "cycle": "rain", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    _, g = build(hour=5.0, month=9, observed=obs)
    t = g.sotz_api.temperature()
    assert F(t, "frost") is False and F(t, "freezing") is False, (F(t, "low"), F(t, "now"))
    return "a mild day raises neither flag"


def t_tomorrow():
    obs = {"high": 14.5, "low": 7.8, "cycle": "rain", "date": _pinned(9, 15),
           "place": "Chornobyl",
           "_next": {"high": 2.0, "low": -4.0, "cycle": "snow", "date": _pinned(9, 16)}}
    _, g = build(hour=12.0, month=9, observed=obs)
    tm = g.sotz_api.tomorrow()
    assert F(tm, "high") == 2 and F(tm, "low") == -4, (F(tm, "high"), F(tm, "low"))
    assert F(tm, "cycle") == "snow", F(tm, "cycle")
    assert F(tm, "frost") is True, "a -4 low did not raise frost"
    # the control: today must NOT come back as tomorrow. Both sections carry the same
    # key names, and a flat read hands over the wrong day looking perfectly valid.
    today = g.sotz_api.temperature()
    assert F(today, "low") != F(tm, "low"), "today and tomorrow returned the same low"
    # and with no fetched file at all there is no modelled stand-in
    _, g = build(hour=12.0, month=9, observed=None)
    assert g.sotz_api.tomorrow() is None, "invented a tomorrow with no observations"
    # a file from an earlier day holds that day's tomorrow, which is today or before
    for stale in (_pinned(9, 15), _pinned(9, 10)):
        _, g = build(hour=12.0, month=9, observed=dict(obs, _next=dict(obs["_next"],
                                                                       date=stale)))
        assert g.sotz_api.tomorrow() is None, "an old file's tomorrow was shown: " + stale
    return "tomorrow read from its own section, no modelled fallback, none from an old file"


def t_the_game_s_clock_sets_the_real_weather_aside():
    # with MCM's calendar on the game's clock, no real reading is of the Zone's day: the
    # temperature comes from the climate, and there is no tomorrow
    obs = {"high": 14.5, "low": 7.8, "cycle": "rain", "date": _pinned(9, 15),
           "place": "Chornobyl",
           "_next": {"high": 2.0, "low": -4.0, "cycle": "snow", "date": _pinned(9, 16)}}
    _, g = build(hour=12.0, month=9, observed=obs)
    assert F(g.sotz_api.temperature(), "source") == "observed"       # the control
    assert g.sotz_api.tomorrow() is not None
    lua, g = build(hour=12.0, month=9, observed=obs)
    vals = {"forecast": True, "forecast_coarse": 200, "forecast_exact": 700,
            "clock": "game"}
    g.ui_mcm = lua.table_from({"get": lambda p: vals.get(str(p).split("/")[-1])})
    t = g.sotz_api.temperature()
    assert F(t, "source") == "model" and F(t, "place") is None, (F(t, "source"))
    assert g.sotz_api.tomorrow() is None, "a real tomorrow on the game's clock"
    s = g.sotz_api.season()
    assert re.match(r"^\d{4}-\d\d-\d\d$", str(F(s, "date"))) and F(s, "clock") == "real", \
        (F(s, "date"), F(s, "clock"))           # no level, no clock file: the real date
    return "observed, then modeled with no tomorrow on the game's clock; season() dates"


def t_units_both_shapes():
    """MCM hands a list option back as a string OR as an index, depending.

    Reading only for the string is what made the page's degrees button work once and
    then stop: every later click saw something that was not "fahrenheit" and wrote
    "fahrenheit" again. Both shapes have to mean the same thing.
    """
    obs = {"high": 10.0, "low": 0.0, "cycle": "clear", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    seen = {}
    for label, val in (("default", None), ("string c", "celsius"),
                       ("string f", "fahrenheit"), ("index 1", 1)):
        _, g = build(hour=15.0, month=9, cycle="clear", observed=obs, units=val)
        seen[label] = F(g.sotz_api.temperature(), "unit")
    assert seen["default"] == "C", seen
    assert seen["string c"] == "C", seen
    assert seen["string f"] == "F", seen
    assert seen["index 1"] == "F", seen
    return "C by default and for 'celsius'; F for 'fahrenheit' and for index 1"


def t_units_convert():
    obs = {"high": 10.0, "low": 0.0, "cycle": "clear", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    _, g = build(hour=5.0, month=9, cycle="clear", observed=obs, units="celsius")
    c = g.sotz_api.temperature()
    _, g = build(hour=5.0, month=9, cycle="clear", observed=obs, units="fahrenheit")
    f = g.sotz_api.temperature()
    assert F(c, "low") == 0 and F(f, "low") == 32, (F(c, "low"), F(f, "low"))
    assert F(c, "high") == 10 and F(f, "high") == 50, (F(c, "high"), F(f, "high"))
    # zero is a property of water, not of the unit: a 0 C low is frost in both
    assert F(c, "frost") is True and F(f, "frost") is True, "frost changed with the unit"
    return "0/10 C reads 32/50 F, and frost is unchanged by the unit"


def t_sky_moves_a_modeled_day_only():
    """A real day's numbers are what the air there does, so no sky in the game moves them.
    A modeled day has only the month's climate, and the sky says what kind of day it is:
    there a storm reads colder than clear sky, and base_high and base_low keep the climate's.
    """
    obs = {"high": 14.0, "low": 4.0, "cycle": "rain", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    keys = ("low", "high", "now", "base_low", "base_high", "sky_shift")
    real, model = {}, {}
    for sky in ("clear", "partly", "cloudy", "foggy", "rain", "storm"):
        _, g = build(hour=15.0, month=9, cycle=sky, observed=obs)
        t = g.sotz_api.temperature()
        real[sky] = tuple(F(t, k) for k in keys) + (round(t.curve[1], 3), round(t.curve[8], 3))
        _, g = build(hour=15.0, month=9, cycle=sky, observed=None)
        t = g.sotz_api.temperature()
        model[sky] = dict((k, F(t, k)) for k in keys)
    assert set(real.values()) == {real["clear"]} and real["clear"][:6] == (4, 14, 14, 4, 14, 0), \
        real
    # the control: the same skies over the climate
    clear, storm = model["clear"], model["storm"]
    assert storm["now"] < clear["now"] and storm["sky_shift"] < 0 == clear["sky_shift"], model
    assert storm["base_high"] == clear["base_high"] and storm["base_low"] == clear["base_low"]
    return "14 under every sky on a real day; modeled, storm %d, clear %d" % (
        storm["now"], clear["now"])


# a real December day that is coldest at noon and warmest at midnight, as a front can make it,
# which no model of a day would draw
FRONT = [4.0, 3.0, 2.0, 1.0, 0.0, -1.0, -3.0, -5.0, -7.0, -9.0, -10.0, -11.0, -12.0, -11.0,
         -10.0, -9.5, -9.0, -8.0, -8.0, -8.0, -7.0, -6.0, -6.0, -6.0]


def t_the_real_hours():
    """fetch_weather.py's [temperatures]: the game's hour reads the same hour of the real day,
    straight between one and the next, whatever the sky; the curve is those 24 from now on,
    and `rising` goes by them. A line short of an hour is not used."""
    def at(hour, line, cycle="storm"):
        secs = {"weather": {"date": _pinned(12, 15), "high": "4.0", "low": "-12.0",
                            "cycle": "snow", "place": "Chornobyl"},
                "forecast": {_pinned(12, 15): "4.0,-12.0,snow"}}
        if line:
            secs["temperatures"] = {_pinned(12, 15): line}
        lua, g = build(hour=hour, month=12, cycle=cycle)
        g.ini_file = lambda name: lua.table_from({
            "section_exist": lambda self, s: s in secs,
            "line_exist": lambda self, s, k: k in secs.get(s, {}),
            "r_float_ex": lambda self, s, k: (float(secs[s][k]) if k in secs.get(s, {})
                                              else None),
            "r_string_ex": lambda self, s, k: secs.get(s, {}).get(k)})
        return g.sotz_api.temperature()
    # the engine's reader drops the spaces of a value
    line = ",".join("%.1f" % c for c in FRONT)
    for hour in range(24):
        t = at(float(hour), line)
        got = [round(t.curve[i], 3) for i in range(1, 25)]
        assert got == FRONT[hour:] + FRONT[:hour], (hour, got)
        assert F(t, "source") == "observed" and F(t, "sky_shift") == 0, (hour, F(t, "sky_shift"))
    half = at(6.5, line).curve[1]
    assert abs(half - -4.0) < 1e-6, half
    night = at(23.5, line).curve[1]          # the day's end runs into its start
    assert abs(night - -1.0) < 1e-6, night
    assert F(at(9.0, line), "rising") is False and F(at(13.0, line), "rising") is True
    assert F(at(17.0, line), "rising") is True, "three hours at -8, then warmer"
    noon = at(12.0, line)
    assert (F(noon, "low"), F(noon, "high"), F(noon, "now")) == (-12, 4, -12)
    # the controls: with no hours, or 23 of them, the curve between the endpoints is modeled
    for short in (None, line.rsplit(",", 1)[0]):
        m = at(12.0, short)
        assert F(m, "source") == "observed" and F(m, "now") > 0, (short, F(m, "now"))
    return "-12 at noon by the real hours, above zero by the model; 23 hours aren't used"


# a January day whose snow comes down and thaws, in whole centimeters as Open-Meteo gives them
LYING = [0, 0, 0, 1, 1, 2, 3, 3, 4, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1, 1, 0, 0]


def t_the_snow_that_lies():
    """fetch_weather.py's [snow_depth]: centimeters at the game's hour of the real day. 0 is a
    reading; nil is for a day without one, and for a season that isn't the real calendar's."""
    line = ",".join("%g" % c for c in LYING)

    def world(hour=12.0, depth=line, at=None, mcm=None, calendar=None, units=None, air=True):
        """The scripts at `hour` on January 15: `depth` is the line of the day `at`, and
        `calendar` season_calendar.ltx."""
        day = _pinned(1, 15)
        secs = {"weather": {"date": day, "high": "1.0", "low": "-6.0", "cycle": "snow",
                            "place": "Chornobyl"}}
        if air:
            secs["forecast"] = {day: "1.0,-6.0,snow"}
            secs["temperatures"] = {day: ",".join(["-2.0"] * 24)}
        if depth is not None:
            secs["snow_depth"] = {at or day: depth}

        def before(lua, g):
            g.ini_file = lambda name: lua.table_from({
                "section_exist": lambda self, n: n in secs,
                "line_exist": lambda self, n, k: k in secs.get(n, {}),
                "r_float_ex": lambda self, n, k: (float(secs[n][k]) if k in secs.get(n, {})
                                                  else None),
                "r_string_ex": lambda self, n, k: secs.get(n, {}).get(k)})
            vals = dict({"units": units} if units else {}, **(mcm or {}))
            g.ui_mcm = lua.table_from({"get": lambda p: vals.get(str(p).split("/")[-1])})
            path = os.path.join(d, "season_calendar.ltx")
            if calendar:
                io.open(path, "w", encoding="cp1251").write(calendar)
            g.getFS = lambda: lua.table_from({
                "exist": lambda self, alias, name: (bool(calendar)
                                                    and name == "season_calendar.ltx"),
                "update_path": lambda self, alias, name: path})
        with tempfile.TemporaryDirectory() as d:
            return build(hour=hour, month=1, before=before)[1]

    def cm(**kw):
        return world(**kw).sotz_api.snow_depth()
    got = [cm(hour=float(h)) for h in range(24)]
    assert got == LYING, got
    assert abs(cm(hour=4.5) - 1.5) < 1e-9 and abs(cm(hour=2.25) - 0.25) < 1e-9, cm(hour=4.5)
    # bare ground is a reading, and a unit of the temperature has no part in it
    assert cm(depth=",".join(["0"] * 24)) == 0 and cm(units="fahrenheit") == 4
    # not known: no section, another day's line, a line an hour short
    unknown = {"no section": cm(depth=None), "yesterday's": cm(at=_pinned(1, 14)),
               "23 hours": cm(depth=line.rsplit(",", 1)[0])}
    assert set(unknown.values()) == {None}, unknown
    # the depth stands without the air's hours, and the air without the depth
    assert cm(air=False) == 4 and F(world(depth=None).sotz_api.temperature(), "now") == -2
    both = world().sotz_api                 # one after the other, from one script's cache
    assert F(both.temperature(), "now") == -2 and both.snow_depth() == 4, both.snow_depth()
    # a season that isn't the real calendar's has no real depth, though the file does
    day = _pinned(1, 15)
    spell = "[spell]\nseason = summer\nname = Warm spell\nfirst = %s\nlast = %s\n" % (
        _pinned(1, 1), _pinned(12, 31))          # %Y-%m-%d isn't pinned, so any day of it
    roll = "[roll]\nseason = summer\ndraw = 5\nchance = 50\nday = %s\n" % day
    for why, kw in (("pinned", {"mcm": {"mode": "winter_snow"}}), ("rolled", {"calendar": roll}),
                    ("spell", {"calendar": spell}), ("game", {"mcm": {"clock": "game"}})):
        g = world(**kw)
        assert F(g.sotz_api.season(), why) or g.zzz_seasons_of_the_zone.clock_mode() == why, \
            (why, "not set up")
        assert g.sotz_api.snow_depth() is None, (why, g.sotz_api.snow_depth())
    # and it leaves the season's own amount alone
    assert F(world().sotz_api.season(), "snow") == F(world(depth=None).sotz_api.season(), "snow")
    return "0 to 4 cm by the hour, 1.5 at half past; nil with no reading, a pin, dice or a spell"


def t_bands_and_thaw():
    def at(hi, lo, hour):
        obs = {"high": hi, "low": lo, "cycle": "clear", "date": _pinned(1, 15),
               "place": "Chornobyl"}
        _, g = build(hour=hour, month=1, cycle="clear", observed=obs)
        return g.sotz_api.temperature()

    hard = at(-2.0, -9.0, 15.0)        # never gets above zero
    thaw = at(6.0, -3.0, 15.0)         # froze, now above
    warm = at(24.0, 14.0, 15.0)
    assert F(hard, "frost") is True and F(hard, "thaw") is False, "a hard freeze thawed"
    assert F(thaw, "frost") is True and F(thaw, "thaw") is True, "freeze-thaw missed"
    assert F(hard, "band") == "freezing", F(hard, "band")
    assert F(warm, "band") == "warm", F(warm, "band")
    assert F(warm, "frost") is False and F(warm, "thaw") is False
    return "bands name the moment; thaw needs a freeze AND a rise above zero"


def t_alert_hook():
    """`alert` is what a wearable device pulses on, so it must be gated like the rest.

    A device re-deriving it from `seconds` would drift out of step with the page the
    moment either threshold moved, which is the whole reason it is published.
    """
    obs = {"high": 10.0, "low": 4.0, "cycle": "clear", "date": _pinned(9, 15),
           "place": "Chornobyl"}
    _, g = build(hour=12.0, month=9, observed=obs, standing=900,
                 surge_left=1 * HOUR, psi_left=30 * HOUR)
    b = g.sotz_api.blowout()
    assert F(F(b, "emission"), "alert") is True, "no alert an hour out"
    assert F(F(b, "psi"), "alert") is False, "alert 30 hours out"

    _, g = build(hour=12.0, month=9, observed=obs, standing=0,
                 surge_left=1 * HOUR, psi_left=1 * HOUR)
    b = g.sotz_api.blowout()
    assert F(b, "tier") == "locked"
    assert F(F(b, "emission"), "alert") is False, "a locked tier leaked an alert"
    return "published, gated by tier, and false when the tier may not know"


def t_kept_forecast_and_climate():
    """play.bat's last fetch keeps 16 days: with the file days old, today's and tomorrow's
    come from those rows and say the day they were fetched; past the last row, the climate
    model takes over. climate() answers for any day of the year with no file at all, and
    nil for a day that doesn't exist."""
    import datetime
    year = datetime.date.today().year

    def with_file(g, lua, secs):
        g.ini_file = lambda name: lua.table_from({
            "section_exist": lambda self, s: s in secs,
            "line_exist": lambda self, s, k: k in secs.get(s, {}),
            "r_float_ex": lambda self, s, k: (float(secs[s][k]) if k in secs.get(s, {})
                                              else None),
            "r_string_ex": lambda self, s, k: secs.get(s, {}).get(k)})
    secs = {"weather": {"date": _pinned(9, 10), "high": "30.0", "low": "20.0",
                        "cycle": "clear", "place": "Kyiv", "fetched_at": "%d-09-1007:30" % year},
            "forecast": {_pinned(9, 15): "3.0,-2.0,snow", _pinned(9, 16): "1.0,-5.0,snow"}}
    lua, g = build(hour=12.0, month=9)
    with_file(g, lua, secs)
    t = g.sotz_api.temperature()
    assert F(t, "source") == "observed" and F(t, "base_low") == -2 \
        and F(t, "fetched") == _pinned(9, 10) and F(t, "date") == _pinned(9, 15), \
        (F(t, "source"), F(t, "base_low"), F(t, "fetched"), F(t, "date"))
    tm = g.sotz_api.tomorrow()
    assert F(tm, "low") == -5 and F(tm, "date") == _pinned(9, 16), (F(tm, "low"), F(tm, "date"))
    # past the last kept day: the model, and no tomorrow
    lua, g = build(hour=12.0, month=9, day=20)
    with_file(g, lua, secs)
    t = g.sotz_api.temperature()
    assert F(t, "source") == "model" and g.sotz_api.tomorrow() is None, F(t, "source")
    # climate(), with no file at all
    lua, g = build(hour=12.0, month=9, observed=None)
    jan, feb30, bad = (g.sotz_api.climate(1, 15), g.sotz_api.climate(2, 30),
                       g.sotz_api.climate(13, 1))
    assert (F(jan, "high"), F(jan, "low")) == (-2, -8) and F(jan, "unit") == "C" \
        and feb30 is None and bad is None, (F(jan, "high"), F(jan, "low"), feb30, bad)
    # the last of March is more than half April's, whatever day it is now
    mar31 = g.sotz_api.climate(3, 31)
    assert (F(mar31, "high"), F(mar31, "low")) == (10, 0), (F(mar31, "high"), F(mar31, "low"))
    # what the Forecast page says of a day from a fetch days ago
    import test_forecast as tf
    lua2, _g2, fx = tf.expose("ui_seasons_forecast.script", ["source_line"])
    line = fx.source_line(lua2.table_from({"source": "observed", "place": "Kyiv",
                                           "date": _pinned(9, 15), "fetched": _pinned(9, 10)}))
    assert line == "Kyiv's forecast from Sep 10 - weather data by Open-Meteo.com", line
    return "today's and tomorrow's from the kept rows, the model after them; climate any day"


CASES = [
    ("namespacing", t_namespacing),
    ("no level", t_no_level_reads_nothing),
    ("kept forecast", t_kept_forecast_and_climate),
    ("curve shape", t_curve_shape),
    ("rising flag", t_rising_flag),
    ("seasonal", t_seasonal),
    ("month blend", t_month_blend),
    ("weather swing", t_weather_compresses),
    ("what falls", t_weather_says_what_falls),
    ("model labelled", t_model_is_labelled),
    ("blowout fraction", t_blowout_fraction),
    ("fraction moves", t_blowout_fraction_moves),
    ("blowout locked", t_blowout_locked),
    ("blowout coarse", t_blowout_coarse),
    ("coarse by period", t_a_coarse_gauge_follows_the_frequency),
    ("cache", t_cache),
    ("observed used", t_observed_used),
    ("observed stale", t_observed_stale),
    ("freezing flags", t_freezing_flags),
    ("mild day", t_no_frost_when_mild),
    ("tomorrow", t_tomorrow),
    ("game's clock", t_the_game_s_clock_sets_the_real_weather_aside),
    ("units both shapes", t_units_both_shapes),
    ("units convert", t_units_convert),
    ("a real day stands", t_sky_moves_a_modeled_day_only),
    ("the real hours", t_the_real_hours),
    ("lying snow", t_the_snow_that_lies),
    ("bands and thaw", t_bands_and_thaw),
    ("alert hook", t_alert_hook),
]

if __name__ == "__main__":
    bad = 0
    for name, fn in CASES:
        try:
            print("  PASS  %-18s %s" % (name, fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-18s %s" % (name, e))
        except Exception as e:
            bad += 1
            print("  ERROR %-18s %s: %s" % (name, type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
