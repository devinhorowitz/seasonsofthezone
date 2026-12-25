"""Run the SHIPPED zzz_seasons_of_the_zone.script under a real Lua runtime.

Not a re-implementation: the actual file is loaded into a sandbox whose globals are
stubs for the X-Ray bindings it expects, then calendar_page() is called for real. If the
forecast logic is wrong, these assertions fail.

Every case below has a negative control - a standing or a manager state that MUST NOT
produce the tier under test - so a function that returned a constant would be caught.
"""
import io, sys
import atexit
import shutil
import tempfile
from lua_runtime import LuaRuntime, NAME as LUA_NAME
from test_strings import install, table, translator

import os
SRC = (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
       "mods", "Seasons of the Zone", "gamedata", "scripts",
       "zzz_seasons_of_the_zone.script"))

HOUR = 3600
SCRATCH = tempfile.mkdtemp(prefix="sotz_forecast_")
atexit.register(shutil.rmtree, SCRATCH, True)


def build(standing, surge_left, psi_left, freq=24, psi_freq=48, forecast_on=True,
          coarse=200, exact=700, have_surge=True, have_psi=True, plan=None,
          weather="storm", now_minute=600, have_weather=True, hide_global=False,
          surge_obj_override=None, stock=False, period=6, elapsed_h=1.0,
          in_level=True, planner_globals=None, calls=None, storage=(),
          occurrence=None, wx_exact=False, tail=None, disk=None, faction=None):
    """A sandbox with the engine bindings the script reaches for.

    stock=True builds base Anomaly's weather manager instead of Atmospherics' planner:
    a cycle and the date it last changed, and no day_plan - which is what every stock
    GAMMA install runs, since neither of GAMMA's Atmospherics mods ships a manager.
    `storage` is its weather_storage, the skies it has used since the list last reset,
    and `occurrence` maps a sky to its occurrence option (3 when absent).
    `calls`, if given, is a list the getter appends to, so a case can prove the manager
    was never built from the main menu.
    `tail`, if given, is appended to the script, and whatever it returns is handed back
    as a third value - the way a case reaches the script's file-locals.
    `disk` is level_weathers.script as MO2 serves it, which is all the main menu reads:
    its text for a loose copy, None for the base game's packed one, False for none.
    `standing` is the ecologists' goodwill, every other faction's being 0, or a dict of
    goodwill by community id; `faction` is MCM's forecast_faction, None for its default.
    """
    lua = LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()

    lw_file = os.path.join(SCRATCH, "level_weathers_%d.script" % len(os.listdir(SCRATCH)))
    if isinstance(disk, str):
        io.open(lw_file, "w", encoding="utf-8").write(disk)
    g.getFS = lambda: lua.table_from({
        "exist": lambda self, alias, name: disk is not False,
        "update_path": lambda self, alias, name: lw_file,
    })

    # In game, mgr.last_surge_time is a CTime and diffSec(that) returns how long ago it
    # was. Model it as a table carrying its own elapsed value, which is what the real
    # call reduces to: elapsed = period - remaining.
    def stamp(elapsed):
        return lua.table_from({"elapsed": elapsed})

    g.printf = lambda *a: None
    g.game = lua.table_from({
        "get_game_time": lambda: lua.table_from({
            "diffSec": lambda self, other: (other["elapsed"] if other is not None else 0),
            "get": lambda self, *a: 2026,
        }),
    })
    install(lua, g)
    # No actor is the main menu, which is where MCM is usually opened from.
    g.db = lua.table_from({"actor": lua.table_from({"id": lambda self: 0})}) if in_level \
        else lua.table_from({})
    if isinstance(standing, dict):
        g.relation_registry = lua.table_from({
            "community_goodwill": lambda community, aid: standing.get(community)})
    else:
        g.relation_registry = lua.table_from({
            "community_goodwill": (lambda community, aid:
                                   standing if community == "ecolog" else 0)
            if standing is not None else (lambda community, aid: None),
        })
    opts = {"alife/event/emission_frequency": freq,
            "alife/event/psi_storm_frequency": psi_freq,
            # base Anomaly reads each cycle's length from here, in hours
            "video/weather/%s_period" % weather: period}
    for c, v in (occurrence or {}).items():
        opts["video/weather/%s_occurrence" % c] = v
    g.ui_options = lua.table_from({"get": lambda k: opts.get(k)})
    # [weather_cycles] from dynamic_weather_graphs.ltx, as every weather mod here lists it
    g.ini_file = lambda path: lua.table_from({"path": path})
    g.utils_data = lua.table_from({
        "collect_section": lambda ini, sec: lua.table_from(
            list(CYCLES) if sec == "weather_cycles" else []),
    })

    # Both the module global and the public getter, because the code tries the global
    # first and falls back. have_surge=False means the module exists but neither route
    # yields a manager - the real "nothing has built it yet" case.
    surge_obj = lua.table_from({
        "_delta": freq * HOUR,
        "last_surge_time": stamp(freq * HOUR - surge_left),
    }) if have_surge else None
    if surge_obj_override is not None:
        surge_obj = surge_obj_override
    psi_obj = lua.table_from({
        "_delta": psi_freq * HOUR,
        "last_psi_storm_time": stamp(psi_freq * HOUR - psi_left),
    }) if have_psi else None

    sm = {"get_surge_manager": lambda: surge_obj}
    if surge_obj is not None and not hide_global:
        sm["SurgeManager"] = surge_obj
    g.surge_manager = lua.table_from(sm)

    pm = {"get_psi_storm_manager": lambda: psi_obj}
    if psi_obj is not None:
        pm["PsiStormManager"] = psi_obj
    g.psi_storm_manager = lua.table_from(pm)

    mcm_vals = {"forecast": forecast_on, "forecast_coarse": coarse,
                "forecast_exact": exact, "wx_exact": wx_exact, "forecast_faction": faction}
    g.ui_mcm = lua.table_from({
        "get": lambda p: mcm_vals.get(str(p).split("/")[-1]),
    })
    # Atmospherics' WeatherManager. day_plan is a list of {minute, cycle} rolled 24 game
    # hours ahead; day_plan_index is how far through it the game is.
    def getter(wm):
        def get():
            if calls is not None:
                calls.append("get_weather_manager")
            return wm
        return get

    if have_weather and stock:
        # base Anomaly: a cycle, and when it last changed. Nothing planned, because the
        # stock scheduler picks the next cycle at random at the moment of change.
        wm = lua.table_from({
            "cycle": weather,
            "last_period_change_date": stamp(elapsed_h * HOUR),
            "presets": lua.table_from({}),
            "weather_storage": lua.table_from(list(storage)),
        })
        lw = {"get_weather_manager": getter(wm)}
        if planner_globals:
            lw["record_day_history"] = lambda *a: None
        g.level_weathers = lua.table_from(lw)
    elif have_weather:
        segs = plan if plan is not None else [
            (now_minute - 120, "clear"),   # already fired, must be ignored
            (now_minute + 90, "rain"),
            (now_minute + 240, "rain"),    # a repeat extending the spell, not a change
            (now_minute + 400, "cloudy"),
        ]
        lua_plan = lua.table_from([
            lua.table_from({"minute": m, "cycle": c}) for m, c in segs])
        wm = lua.table_from({
            "cycle": weather,
            "day_plan": lua_plan,
            "day_plan_index": 1,
            "abs_schedule_minute": lambda self: now_minute,
            "presets": lua.table_from({}),
        })
        lw = {"get_weather_manager": getter(wm)}
        # The planner defines this at file scope; weather_source() recognises it by that
        # from the main menu, where it must not build a manager to find out.
        if planner_globals is not False:
            lw["record_day_history"] = lambda *a: None
        g.level_weathers = lua.table_from(lw)
    else:
        g.level_weathers = lua.table_from({})

    g.alife = lambda: None
    g.level = lua.table_from({"name": lambda: "l01_escape"})
    g.axr_main = lua.table_from({})
    g.RegisterScriptCallback = lambda *a: None
    g.time_global = lambda: 0
    g.device = lambda: lua.table_from({"width": 1920, "height": 1080})

    src = io.open(SRC, encoding="utf-8").read()
    if tail:
        return lua, g, lua.execute(src + "\n" + tail)
    lua.execute(src)
    return lua, g


CYCLES = ("clear", "partly", "cloudy", "rain", "storm", "foggy")


def field(t, k):
    try:
        return t[k]
    except Exception:
        return None



def t_getter_fallback():
    """The module global can be unreadable while the getter still works.

    This is the live case: surge_manager.main_loop builds the manager every second, yet
    reading surge_manager.SurgeManager from another script came back nil, so the page
    reported no forecast at all. Falling back to the public getter costs nothing - it
    returns the manager the game already built - and the route is logged so the two are
    never confused again.
    """
    _, g = build(standing=900, surge_left=4 * HOUR, psi_left=9 * HOUR, hide_global=True)
    p = g.forecast_page()
    assert field(p, "mgr_surge") == "getter:ok", field(p, "mgr_surge")
    assert field(p, "surge") == 4 * HOUR, field(p, "surge")
    # and the control: with the global present it must NOT need the fallback
    _, g = build(standing=900, surge_left=4 * HOUR, psi_left=9 * HOUR)
    assert field(g.forecast_page(), "mgr_surge") == "global:ok"
    return "getter fallback returns the same manager, and is only used when needed"


class _UserdataMgr(object):
    """A manager that is NOT a Lua table.

    lupa hands a plain Python object to Lua as userdata, which is exactly what an X-Ray
    class instance is - CSurgeManager included. Every earlier version of the code tested
    `type(mgr) == "table"` and so discarded a manager the game had handed over intact,
    which is why the live forecast read "no reading" while the surge manager was
    answering every call put to it.
    """

    def __init__(self, delta, elapsed, field):
        self._delta = delta
        setattr(self, field, {"elapsed": elapsed})


def t_userdata_manager():
    import lupa
    lua = LuaRuntime(unpack_returned_tuples=True)
    obj = _UserdataMgr(24 * HOUR, 24 * HOUR - 4 * HOUR, "last_surge_time")
    assert lua.eval("function (o) return type(o) end")(obj) == "userdata",         "the harness did not produce userdata, so this proves nothing"

    _, g = build(standing=900, surge_left=4 * HOUR, psi_left=9 * HOUR,
                 surge_obj_override=obj)
    p = g.forecast_page()
    assert field(p, "mgr_surge") == "global:ok", field(p, "mgr_surge")
    assert field(p, "surge") == 4 * HOUR, field(p, "surge")
    return "a userdata manager is accepted and read, not discarded"


def t_alert_flag():
    """The alert is the hook a wearable device pulses on, so the gate has to hold.

    Under two hours at a tier that may know; never at locked, where a strobe would leak
    the one thing being withheld.
    """
    _, g = build(standing=900, surge_left=1 * HOUR, psi_left=30 * HOUR)
    p = g.forecast_page()
    assert field(p, "surge_alert") is True, "no alert an hour out at CLEARED"
    assert field(p, "psi_alert") is False, "alert 30 hours out"

    # the same hour out, one tier down, still warns
    _, g = build(standing=200, surge_left=1 * HOUR, psi_left=30 * HOUR)
    p = g.forecast_page()
    assert field(p, "surge_alert") is True, "no alert an hour out at LIMITED"
    assert field(p, "surge_band") == "WITHIN 2 HOURS", field(p, "surge_band")

    # and locked never raises it, however close the emission is
    _, g = build(standing=0, surge_left=60, psi_left=60)
    p = g.forecast_page()
    assert field(p, "surge_alert") is False, "a locked page raised the alert"
    assert field(p, "surge") is None and field(p, "surge_band") is None
    return "raised under 2h at both open tiers, never at locked"


CASES = []


def case(name, fn):
    CASES.append((name, fn))


# --- the three tiers ------------------------------------------------------------------
def t_locked():
    _, g = build(standing=150, surge_left=2 * HOUR, psi_left=8 * HOUR)
    p = g.forecast_page()
    fc = field(p, "forecast")
    assert field(fc, "tier") == "locked", field(fc, "tier")
    assert field(fc, "standing") == 150
    assert field(fc, "need") == 200
    # negative control: a locked page must not leak the hour or the band
    assert field(p, "surge") is None, "locked tier leaked the exact time"
    assert field(p, "surge_band") is None, "locked tier leaked a band"
    # The manager IS read at every tier now, so a dead manager can be told apart from a
    # withheld one in the log. That flag is engine state, not timing, and must never
    # become a back door to the number itself.
    # The reason is reported at every tier so a withheld reading can be told from a
    # broken one in the log - but it is a description of engine state, never a number.
    assert field(p, "mgr_surge") == "global:ok", field(p, "mgr_surge")
    assert field(p, "surge") is None and field(p, "surge_band") is None
    return "standing 150 < 200 -> locked; manager reported ok, nothing leaked"


def t_coarse():
    _, g = build(standing=200, surge_left=2 * HOUR, psi_left=40 * HOUR)
    p = g.forecast_page()
    fc = field(p, "forecast")
    assert field(fc, "tier") == "coarse", field(fc, "tier")
    # 2h left of a 24h period = 8% -> imminent; 40h of 48h = 83% -> quiet
    assert field(p, "surge_band") == "WITHIN 2 HOURS", field(p, "surge_band")
    assert field(p, "psi_band") == "ALL CLEAR", field(p, "psi_band")
    # negative control: the coarse tier must never expose the number
    assert field(p, "surge") is None, "coarse tier leaked the exact time"
    assert field(p, "psi") is None, "coarse tier leaked the exact time"
    return "standing 200 -> coarse; bands only, no hour"


def t_exact():
    _, g = build(standing=700, surge_left=4 * HOUR, psi_left=9 * HOUR)
    p = g.forecast_page()
    fc = field(p, "forecast")
    assert field(fc, "tier") == "exact", field(fc, "tier")
    assert field(p, "surge") == 4 * HOUR, field(p, "surge")
    assert field(p, "psi") == 9 * HOUR, field(p, "psi")
    assert field(p, "surge_band") is None, "exact tier should not also set a band"
    return "standing 700 -> exact; 4h and 9h returned"


# --- the band boundaries scale with the frequency option -------------------------------
def t_bands_scale():
    """A bracket is fixed hours, and must NOT move with the frequency slider.

    The bands it replaced were a fraction of the period, so "building" quietly became a
    different warning when the slider moved. "two to eight hours" has to mean two to
    eight hours whatever the setting, or it is not a bracket.
    """
    _, g = build(standing=200, surge_left=5 * HOUR, psi_left=1 * HOUR, freq=24)
    a = field(g.forecast_page(), "surge_band")
    _, g = build(standing=200, surge_left=5 * HOUR, psi_left=1 * HOUR, freq=168)
    b = field(g.forecast_page(), "surge_band")
    assert a == b == "2 to 8 hours", (a, b)
    return "5h reads '2 to 8 hours' at freq 24 and at freq 168 alike"


def t_band_edges():
    for hours, want in ((0.5, "WITHIN 2 HOURS"), (2, "WITHIN 2 HOURS"),
                        (3, "2 to 8 hours"), (8, "2 to 8 hours"),
                        (12, "8 to 16 hours"), (20, "ALL CLEAR")):
        _, g = build(standing=200, surge_left=int(hours * HOUR), psi_left=HOUR)
        got = field(g.forecast_page(), "surge_band")
        assert got == want, "at %sh got %s, want %s" % (hours, got, want)
    return "brackets land on 2 / 8 / 16 hours, then ALL CLEAR"


# --- degradation ----------------------------------------------------------------------
def t_no_manager():
    _, g = build(standing=700, surge_left=0, psi_left=0, have_surge=False,
                 have_psi=False)
    p = g.forecast_page()
    assert field(field(p, "forecast"), "tier") == "exact"
    assert field(p, "surge") is None, "invented a time with no manager"
    assert field(p, "psi") is None, "invented a time with no manager"
    return "no manager -> tier stands, times stay nil"


def t_mcm_off():
    _, g = build(standing=700, surge_left=HOUR, psi_left=HOUR, forecast_on=False)
    p = g.forecast_page()
    assert field(p, "forecast") is None, "forecast built while MCM switch is off"
    assert field(p, "surge") is None
    return "MCM off -> no forecast at all"


def t_thresholds_move():
    # the same standing reads differently when the MCM thresholds move, proving the
    # tier comes from the option and not from the constant
    _, g = build(standing=300, surge_left=HOUR, psi_left=HOUR, coarse=200, exact=700)
    a = field(field(g.forecast_page(), "forecast"), "tier")
    _, g = build(standing=300, surge_left=HOUR, psi_left=HOUR, coarse=100, exact=250)
    b = field(field(g.forecast_page(), "forecast"), "tier")
    _, g = build(standing=300, surge_left=HOUR, psi_left=HOUR, coarse=400, exact=800)
    c = field(field(g.forecast_page(), "forecast"), "tier")
    assert (a, b, c) == ("coarse", "exact", "locked"), (a, b, c)
    return "standing 300 reads coarse/exact/locked as the thresholds move"


def t_no_standing():
    _, g = build(standing=None, surge_left=HOUR, psi_left=HOUR)
    fc = field(g.forecast_page(), "forecast")
    assert field(fc, "tier") == "locked", field(fc, "tier")
    assert field(fc, "standing") is None
    return "unreadable goodwill -> locked, standing nil"


def t_marked_day_hold():
    # A marked day holds its cycle. Atmospherics' planner draws only when a plan segment
    # comes due, and the segment brings its own cycle, so the plan itself is held up to
    # the real day's end and the sky drawn now; the base game's manager takes a forced
    # change at its next hour. The real clock is noon: the day has 12 hours, 4320 game
    # minutes at time factor 6, left to run.
    noon = ('local real = os.date\n'
            'os.date = function(fmt, t)\n'
            '  if fmt == "*t" and t == nil then\n'
            '    return {year = 2026, month = 3, day = 20, hour = 12, min = 0, sec = 0}\n'
            '  end\n'
            '  return real(fmt, t)\n'
            'end\n')
    now = 600
    plan = [(now + 90, "rain"), (now + 400, "cloudy"), (now + 5000, "clear")]
    lua, g, hold = build(standing=0, surge_left=HOUR, psi_left=HOUR, plan=plan,
                         weather="partly", now_minute=now, tail="return hold_cycle")
    lua.execute(noon)
    # the managers' methods are Lua functions in the game, and the code checks for that
    method = lua.eval("function(f) return function(self, ...) return f(...) end end")
    wm = g.level_weathers.get_weather_manager()
    wm.presets = lua.table_from({"storm": lua.table_from({"w_storm1": True})})
    wm.abs_schedule_minute = method(lambda: now)
    drawn = []
    wm.select_weather = method(lambda at_once: drawn.append(at_once))
    g.random_key_table = lambda t: list(t.keys())[0]
    g.level["get_time_factor"] = lambda: 6
    assert hold("storm") == "ok"
    cycles = [wm.day_plan[i]["cycle"] for i in range(1, 4)]
    assert cycles == ["storm", "storm", "clear"], cycles
    assert (wm.cycle, wm.preset, drawn) == ("storm", "w_storm1", [False]), (wm.cycle, drawn)
    # the next tick: a segment rolled since is held too, and the sky isn't drawn again
    wm.day_plan[4] = lua.table_from({"minute": now + 700, "cycle": "rain"})
    assert hold("storm") == "ok" and wm.day_plan[4]["cycle"] == "storm" and drawn == [False]
    # the base game's manager: no plan, so the cycle is set and the change forced
    lua, g, hold = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True,
                         weather="clear", tail="return hold_cycle")
    method = lua.eval("function(f) return function(self, ...) return f(...) end end")
    wm = g.level_weathers.get_weather_manager()
    wm.presets = lua.table_from({"storm": lua.table_from({"w_storm1": True})})
    forced = []
    wm.forced_weather_change = method(lambda: forced.append(1))
    g.random_key_table = lambda t: list(t.keys())[0]
    assert hold("storm") == "ok" and wm.cycle == "storm" and forced == [1], wm.cycle
    return "planner: 2 of 3 segments held to the day's end, drawn once; stock: forced"


# Base Anomaly's stock WeatherManager, as much of it as decides the sky, line for line from
# its level_weathers.script: update() 209-240, change_period() 242-262, select_weather()
# 264-381, get_next_weather_cycle() 383-438, is_next_change_date() 451-459,
# forced_weather_change() 461-464. It runs on a game clock of its own, and level.set_weather
# keeps the sky it was last told. hold_day() ticks it the way actor_on_update does, every 5
# real seconds, 30 game seconds at time factor 6. `drawn` is the engine's side: a weather set
# without force waits for the next hourly section (CEnvironment::SetWeather and SelectEnvs),
# which is picked on the hour, before the manager's own look at it.
STOCK_MANAGER = r"""
local CT = {}
CT.__index = CT
function CT:diffSec(other) return self.t - other.t end
clock = {sec = 8 * 3600}
game.get_game_time = function() return setmetatable({t = clock.sec}, CT) end
told = {}
level = {
    get_time_hours = function() return math.floor(clock.sec / 3600) % 24 end,
    get_time_minutes = function() return math.floor(clock.sec / 60) % 60 end,
    set_weather = function(name, now)
        told.name, told.now = name, now
        if now then drawn = name end
    end,
}
drawn = nil
function engine_frame()
    if clock.sec % 3600 < 30 then drawn = told.name end
end
random_key_table = function(t) return next(t) end
local CYCLES = {"clear", "partly", "cloudy", "rain", "storm", "foggy"}

function stock_manager(period)
    local wm = {cycle = "rain", preset = "w_rain1", transition_period = false,
                forced_weather_change_on_time_change = false, presets = {},
                last_period_change_date = game.get_game_time(),
                last_hour = level.get_time_hours()}
    for _, c in ipairs(CYCLES) do wm.presets[c] = {["w_" .. c .. "1"] = true} end
    wm.curr_weather, wm.next_weather = wm.preset, wm.preset
    level.set_weather(wm.preset, true)
    -- once a game hour: is the cycle's time up, then the sky
    function wm:update()
        if self.last_hour ~= level.get_time_hours() then
            self.last_hour = level.get_time_hours()
            self:change_period()
            self:select_weather(false)
        end
    end
    -- its time up, another sky, by way of a transition
    function wm:change_period()
        if self:is_next_change_date(self.cycle) then
            self.cycle = self:get_next_weather_cycle(self.cycle)
            self.preset = next(self.presets[self.cycle])
            self.last_period_change_date = game.get_game_time()     -- reset_change_date(true)
            self.transition_period = true
        end
    end
    -- re-rolled each hour, between two thirds of the cycle's period and all of it
    function wm:is_next_change_date(cycle)
        local hour = math.random(math.ceil(period * 2 / 3), period)
        return math.ceil(game.get_game_time():diffSec(self.last_period_change_date))
               > hour * 3600
    end
    -- never the sky it is leaving
    function wm:get_next_weather_cycle(curr)
        local avail = {}
        for _, c in ipairs(CYCLES) do if c ~= curr then avail[#avail + 1] = c end end
        return avail[math.random(#avail)]
    end
    -- a transition draws a cloudy weather; a forced change lands at once
    function wm:select_weather(now)
        local cycle = self.cycle
        if self.transition_period then cycle, self.transition_period = "cloudy", false end
        if not (self.preset and self.presets[cycle][self.preset]) then
            self.preset = next(self.presets[cycle])
        end
        self.curr_weather, self.next_weather = self.next_weather, self.preset
        if self.forced_weather_change_on_time_change then
            now, self.forced_weather_change_on_time_change = true, false
        end
        level.set_weather(self.preset, now)
    end
    function wm:forced_weather_change() self.forced_weather_change_on_time_change = true end
    level_weathers = {get_weather_manager = function() return wm end}
    return wm
end

-- `days` game days of ticks, holding `name` or not: the ticks past the first game hour, whose
-- draw a hold waits for, on which the sky the engine was last told isn't one of `name`'s;
-- and how many times the sky changed
function hold_day(hold, wm, name, days, holding)
    local held, off, changes, last = wm.presets[name], 0, 0, nil
    for i = 1, days * 2880 do
        clock.sec = clock.sec + 30
        wm:update()
        if holding then hold(name) end
        if told.name ~= last then changes, last = changes + 1, told.name end
        if i > 120 and not held[told.name] then off = off + 1 end
    end
    return off, changes
end
"""


def stock_world(period, seed=7):
    lua, g, hold = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True,
                         weather="rain", tail="return hold_cycle")
    lua.execute(STOCK_MANAGER)
    lua.execute("math.randomseed(%d)" % seed)
    return lua, g, hold, g.stock_manager(period)


def t_stock_hold_keeps_the_sky():
    # The base game's manager checks each hour whether its cycle's time is up, and when it
    # is rolls any other sky, by way of an hour of cloudy transition. Held by its cycle
    # alone, a remembrance day's clear sky went cloudy for an hour every few game hours and
    # snapped back, and an anniversary lost about a third of its storm: run against base
    # Anomaly's own manager, 18% of the day off a clear hold and 29% off a storm one. The
    # hold sets the cycle's time going again at every tick.
    said = []
    for name, period in (("clear", 6), ("storm", 3)):
        lua, g, hold, wm = stock_world(period)
        off, _ = g.hold_day(hold, wm, name, 2, True)
        assert off == 0, "%s held: off it %d of %d ticks" % (name, off, 2 * 2880 - 120)
        # every tick, the ticks with the cycle already held included
        assert wm.last_period_change_date.t == g.clock.sec, \
            (wm.last_period_change_date.t, g.clock.sec)
        # the control: unheld, the same manager turns its sky by itself
        lua, g, hold, wm = stock_world(period)
        _, changes = g.hold_day(hold, wm, name, 2, False)
        assert changes >= 4, "%s: the manager never turned the sky (%d)" % (name, changes)
        said.append("%s holds two game days, unheld it turned %d times" % (name, changes))
    # a cycle the weathers lack can't be held, and the manager's own clock runs on
    lua, g, hold, wm = stock_world(6)
    since = wm.last_period_change_date.t
    g.clock["sec"] = g.clock["sec"] + 600
    got = hold("snow")
    assert "no snow cycle" in str(got) and wm.last_period_change_date.t == since, \
        (got, wm.last_period_change_date.t, since)
    return "; ".join(said) + "; no snow cycle, the clock left alone"


def t_stock_sky_is_the_one_drawn():
    # Base Anomaly names its next cycle on the hour it draws it, and the sky turns to it two
    # hours later, by way of an hour of cloudy. The page named it at once: rain, under a dry
    # sky. Now it names the sky the engine draws, and in those two hours, the one to come.
    lua, g, hold, wm = stock_world(6)
    g.weather_driver = lambda: None
    wrong = early = 0
    turns, coming, windows, last = [], [], [], None
    for i in range(20 * 288):                       # 20 game days, every 5 minutes
        g.clock["sec"] = g.clock["sec"] + 300
        g.engine_frame()
        wm.update(wm)
        minute, sky = g.clock["sec"] // 60, g.drawn[2:-1]
        w = field(g.forecast_page(), "weather")
        now, win, odds = field(w, "now"), field(w, "window"), list(field(w, "odds").values()) \
            if field(w, "odds") else []
        wrong += now != sky
        early += wm.cycle != sky                    # what the page said before
        if last and sky != last:
            turns.append((minute, sky))
        last = sky
        if len(odds) == 1:
            coming.append((minute + win["lo"], odds[0]["cycle"]))
            assert win["lo"] == win["hi"], (win["lo"], win["hi"])
        else:
            windows.append((minute, win["lo"], win["hi"]))
    assert early > 500, "the control: wm.cycle was the sky all along (%d)" % early
    assert wrong == 0, "the page named another sky than the one drawn, %d times" % wrong
    end = turns[-1][0]
    for at, sky in coming:
        assert at > end or (at, sky) in turns, "%s promised for minute %d" % (sky, at)
    for minute, lo, hi in windows:
        t = [m for m, _ in turns if m > minute]
        # the hour's check comes seconds past it, so the last of the window can slip an hour
        assert not t or lo <= t[0] - minute <= hi + 60, (minute, lo, hi, t[0] - minute)
    return "%d turns named as drawn; by its cycle alone, %d readings of %d were early" % (
        len(turns), early, 20 * 288)


def t_faction_picked():
    # whose goodwill buys the forecast: MCM's pick, or the best of the three; a pick the
    # script doesn't know reads as the ecologists, the default
    gw = {"ecolog": 100, "csky": 750, "isg": 300}
    got = {}
    for pick in (None, "ecolog", "csky", "isg", "best", "freedom"):
        _, g = build(standing=gw, surge_left=HOUR, psi_left=HOUR, faction=pick)
        fc = field(g.forecast_page(), "forecast")
        got[pick] = (field(fc, "faction"), field(fc, "tier"), field(fc, "standing"))
    want = {None: ("ecolog", "locked", 100), "ecolog": ("ecolog", "locked", 100),
            "csky": ("csky", "exact", 750), "isg": ("isg", "coarse", 300),
            "best": ("csky", "exact", 750), "freedom": ("ecolog", "locked", 100)}
    assert got == want, got
    # the best of the three passes over a faction it can't read; none read is locked
    _, g = build(standing={"ecolog": None, "csky": None, "isg": 250}, surge_left=HOUR,
                 psi_left=HOUR, faction="best")
    fc = field(g.forecast_page(), "forecast")
    assert (field(fc, "faction"), field(fc, "tier")) == ("isg", "coarse"), fc
    _, g = build(standing={}, surge_left=HOUR, psi_left=HOUR, faction="best")
    fc = field(g.forecast_page(), "forecast")
    assert (field(fc, "faction"), field(fc, "tier"), field(fc, "standing")) == \
        ("ecolog", "locked", None), fc
    return "each of 6 picks reads its own faction; best skips the unreadable"


def t_events_turned_off():
    # Emissions or psi storms off in the game's options: the manager rolls its wait all the
    # same and skips the event when it comes, and the page counted down to it and raised the
    # alarm. No countdown now, no alarm, and the page says why.
    from test_strings import world, page
    for option, part, off in (("emission_state", "surge", "Emission: switched off"),
                              ("psi_storm_state", "psi", "Psi storm: switched off")):
        for standing, reading in ((900, part), (300, part + "_band")):
            for on in (False, True):
                lua, g = build(standing=standing, surge_left=HOUR, psi_left=HOUR)
                was = g.ui_options.get
                g.ui_options["get"] = lambda k: on if str(k).endswith(option) else was(k)
                p = g.forecast_page()
                got = field(p, reading) is not None, field(p, part + "_alert")
                assert got == (on, on), (option, standing, on, got)
                other = "psi" if part == "surge" else "surge"
                assert field(p, other + "_alert") is True, "the other one went quiet too"
        w = world(standing=900)
        was = w.g.ui_options.get
        assert off not in [str(t) for t in page(w, "SeasonsForecast")]
        w.g.ui_options["get"] = lambda k: False if str(k).endswith(option) else was(k)
        texts = [str(t) for t in page(w, "SeasonsForecast")]
        assert off in texts, [t for t in texts if "mission" in t or "Psi" in t]
    return "no countdown and no alarm for the one that's off, and the page says so"


def t_each_faction_says_so_once():
    # the unlock comes in the voice of the faction that unlocked it, once per faction,
    # and the save carries who has spoken
    lua, g = build(standing={"ecolog": 300, "csky": 300, "isg": 0}, surge_left=HOUR,
                   psi_left=HOUR)
    pick = {"v": "ecolog"}
    vals = {"forecast": True, "forecast_coarse": 200, "forecast_exact": 700}
    g.ui_mcm = lua.table_from({"get": lambda p: pick["v"] if str(p).endswith(
        "forecast_faction") else vals.get(str(p).split("/")[-1])})
    sent = []
    g.news_manager = lua.table_from({
        "send_tip": lambda actor, msg, timeout, sender, *a: sent.append(sender)})
    for v in ("ecolog", "ecolog", "csky", "csky", "isg", "ecolog", "best"):
        pick["v"] = v
        g.eco_access_tick()
    assert sent == ["sotz_sakharov", "sotz_lebedev"], sent
    saved = lua.table_from({})
    g.save_state(saved)
    told = saved["sotz_eco_told"]
    assert (told["ecolog"], told["csky"], told["isg"]) == (True, True, None), told
    # a save from before the pick: its true is the ecologists having spoken
    g.load_state(lua.table_from({"sotz_eco_told": True}))
    pick["v"] = "csky"
    g.eco_access_tick()
    pick["v"] = "ecolog"
    g.eco_access_tick()
    assert sent == ["sotz_sakharov", "sotz_lebedev", "sotz_lebedev"], sent
    return "Sakharov, then Lebedev, each once; isg below the line silent; an old save read"




# --- the weather plan -----------------------------------------------------------------
def t_weather_plan():
    p = build(standing=0, surge_left=HOUR, psi_left=HOUR)[1].forecast_page()
    w = field(p, "weather")
    assert field(w, "now") == "storm", field(w, "now")
    segs = field(w, "segments")
    got = [(segs[i]["at"], segs[i]["cycle"], segs[i]["away"])
           for i in range(1, len(segs) + 1)]
    # the past segment is dropped and the repeated "rain" is not a second change
    assert [c for _, c, _ in got] == ["rain", "cloudy"], got
    assert [a for _, _, a in got] == [90, 400], got
    assert got[0][0] == "11:30", got[0][0]     # 600 + 90 = 690 min = 11:30
    return "past dropped, repeat collapsed, clock times correct"


def t_weather_absent():
    p = build(standing=0, surge_left=HOUR, psi_left=HOUR, have_weather=False)[1].forecast_page()
    assert field(p, "weather") is None, "invented weather with no Atmospherics"
    return "no Atmospherics -> no weather block, page still builds"


def t_weather_settled():
    # a plan with nothing but the current cycle is a settled day, not a broken read
    p = build(standing=0, surge_left=HOUR, psi_left=HOUR, weather="clear",
              plan=[(700, "clear"), (900, "clear")])[1].forecast_page()
    w = field(p, "weather")
    assert field(w, "now") == "clear"
    assert len(field(w, "segments")) == 0, "a repeat counted as a change"
    return "all-same plan -> settled, zero segments"


def t_weather_cap():
    p = build(standing=0, surge_left=HOUR, psi_left=HOUR,
              plan=[(600 + 30 * i, "rain" if i % 2 else "clear") for i in range(1, 30)]
              )[1].forecast_page()
    n = len(field(field(p, "weather"), "segments"))
    assert n == 6, n
    return "a long plan is capped at 6 rows"


def t_weather_ungated():
    # the emission tiers are earned; the weather is not
    p = build(standing=-900, surge_left=HOUR, psi_left=HOUR)[1].forecast_page()
    assert field(field(p, "forecast"), "tier") == "locked"
    assert len(field(field(p, "weather"), "segments")) > 0, "weather got gated too"
    return "hostile to the ecologists still sees the weather"




def t_manager_states():
    """Each way a countdown can be unavailable has to be distinguishable.

    One nil covered four situations, and the one that mattered - an emission already due -
    was being reported as no reading at all.
    """
    # a healthy manager
    _, g = build(standing=900, surge_left=4 * HOUR, psi_left=9 * HOUR)
    assert field(g.forecast_page(), "mgr_surge") == "global:ok"

    # nothing has built it yet
    _, g = build(standing=900, surge_left=0, psi_left=9 * HOUR, have_surge=False)
    # the module is there and its getter answers - with nothing, because nothing has
    # built a manager yet. That is a different failure from the module being absent.
    assert field(g.forecast_page(), "mgr_surge") == "getter-gave(nil):no-mgr",         field(g.forecast_page(), "mgr_surge")

    # the wait has already elapsed: an emission is imminent, which is information
    _, g = build(standing=900, surge_left=-600, psi_left=9 * HOUR)
    p = g.forecast_page()
    assert field(p, "mgr_surge") == "global:due", field(p, "mgr_surge")
    assert field(p, "surge") == 0, field(p, "surge")
    return "ok / no-mgr / due are told apart, and 'due' reports zero rather than nothing"

# --- stock GAMMA's weather ---------------------------------------------------------------
#
# Every case above builds Atmospherics' day planner. Stock GAMMA does not have it: neither of
# GAMMA's Atmospherics mods ships a weather manager, so a stock install runs base Anomaly's,
# which has a cycle and a change date and nothing planned. The forecast told every one of
# those players "Atmospherics is not running". These cases build that manager instead.

SCRIPTS = os.path.dirname(SRC)


def expose(fname, names, setup=None):
    """Load a shipped script and hand back some of its file-locals, without editing it.

    The same move test_wd_bridge makes on the markdown: what runs is the shipped text, with
    one `return` appended so a local helper can be called directly.
    """
    lua = LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    lua.execute("""
        class = function(name)
            return function(base) local t = {}; t.__index = t; _G[name] = t; return t end
        end
        super = function() end
    """)
    g.CUIScriptWnd = lua.table_from({})
    g.printf = lambda *a: None
    install(lua, g)
    if setup:
        setup(lua, g)
    src = io.open(os.path.join(SCRIPTS, fname), encoding="utf-8").read()
    src += "\nreturn {" + ", ".join("%s = %s" % (n, n) for n in names) + "}\n"
    return lua, g, lua.execute(src)


def t_stock_weather():
    # storm, a six-hour period, one hour in: base turns it somewhere between hour four
    # and hour six, so three to five hours from now
    _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True,
                 weather="storm", period=6, elapsed_h=1)
    p = g.forecast_page()
    assert field(p, "weather_source") == "stock", field(p, "weather_source")
    w = field(p, "weather")
    assert w is not None, "stock weather produced no reading - the old 'not running' bug"
    assert field(w, "now") == "storm", field(w, "now")
    assert field(w, "source") == "stock", field(w, "source")
    assert len(field(w, "segments")) == 0, "stock invented a planned change"
    win = field(w, "window")
    assert (field(win, "lo"), field(win, "hi")) == (180, 300), \
        (field(win, "lo"), field(win, "hi"))
    # the control: the planner, same save otherwise, is read as a plan
    _, g2 = build(standing=0, surge_left=HOUR, psi_left=HOUR)
    p2 = g2.forecast_page()
    assert field(p2, "weather_source") == "plan", field(p2, "weather_source")
    assert len(field(field(p2, "weather"), "segments")) == 2
    return "stock reads storm, no next, turning in 180-300 min; the planner still plans"


def t_stock_window_edges():
    def win(period, elapsed_h):
        _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True,
                     period=period, elapsed_h=elapsed_h)
        w = field(field(g.forecast_page(), "weather"), "window")
        return field(w, "lo"), field(w, "hi")
    # inside the window: it may turn any hour now, but not later than the period
    assert win(6, 5) == (0, 60), win(6, 5)
    # past the period: base turns it on its next hourly check
    assert win(6, 7) == (0, 0), win(6, 7)
    # freshly changed, nine-hour period: not before six, not after nine
    assert win(9, 0) == (360, 540), win(9, 0)
    return "window opens at 2/3 of the period, closes at the period, never negative"


TRAP = """
-- Reads of the global level_weathers, counted. In game the first read LOADS the script:
-- the engine resolves a missing global by loading the file of that name.
function trap_level_weathers()
    local stub, touched = rawget(_G, "level_weathers"), {n = 0}
    rawset(_G, "level_weathers", nil)
    setmetatable(_G, {__index = function(t, k)
        if k == "level_weathers" then touched.n = touched.n + 1; return stub end
    end})
    return touched
end
"""


def t_source_from_menu():
    """MCM calls this while it builds its pages, at the main menu. Reading level_weathers
    there loads it, and Atmospherics 2.69's copy reads MCM as it loads, so the load failed
    and the page said no weather manager was found. The menu reads the file instead, and
    must never touch the script, or build a manager, which base's getter does if none
    exists."""
    PLANNER = "function record_day_history(weather_type)\nend\n"
    for label, disk, want in (
            ("the planner, loose", PLANNER, "plan"),
            ("another loose copy", "function get_weather_manager()\nend\n", "stock"),
            ("the base game's, packed", None, "stock"),
            ("no script at all", False, "none")):
        calls = []
        lua, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, in_level=False,
                       calls=calls, disk=disk)
        lua.execute(TRAP)
        touched = g.trap_level_weathers()
        got = g.weather_source()
        assert got == want, "%s at the menu read as %r" % (label, got)
        assert touched.n == 0, "%s: the menu touched level_weathers" % label
        assert calls == [], "%s: built a weather manager from the main menu" % label
    # the control: in a level the live manager IS read, so both counters can fire
    calls = []
    lua, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True, calls=calls)
    lua.execute(TRAP)
    touched = g.trap_level_weathers()
    assert g.weather_source() == "stock" and calls, "the live read never happened"
    assert touched.n > 0, "the trap never fired, so it proves nothing at the menu"
    return "menu tells plan / stock / none apart from the file alone"


def t_stock_page_text():
    lua, _, fx = expose("ui_seasons_forecast.script", ["window_text"])

    def wt(lo, hi):
        # the table has to come from the same runtime the helper lives in
        return fx.window_text(lua.table_from({"lo": lo, "hi": hi}))
    got = {w: wt(*w) for w in ((180, 300), (0, 60), (0, 200), (60, 60), (0, 0))}
    want = {
        (180, 300): "turns in 3 to 5 hours",
        (0, 60): "turns within the hour",
        (0, 200): "turns within 3 hours",
        (60, 60): "turns in about an hour",
        (0, 0): "turning any moment",
    }
    assert got == want, got
    for s in got.values():
        assert " 1 hours" not in s, "a singular hour came out plural: %r" % s
    page = io.open(os.path.join(SCRIPTS, "ui_seasons_forecast.script"),
                   encoding="utf-8").read()
    # code only: a comment explaining the old bug may quote it, the page may not say it
    code = "\n".join(line.split("--", 1)[0] for line in page.splitlines())
    assert "not running" not in code, "the false claim is still on the page"
    return "window reads in plain English, and the page never blames Atmospherics"


def t_mcm_status():
    # a row carries its string id, and MCM shows translate_string of it
    shown = translator()

    def run(has_mac, source, raises=False, launcher_tab=None, key=None):
        """launcher_tab: what the PDA's tab bar was read with (None: not read yet, as at the
        main menu); key: the app key as saved (None: unbound)."""
        def setup(lua, g):
            g.mac_mcm = lua.table_from({"add_app": lambda *a: None}) if has_mac else None

            def ws():
                if raises:
                    raise RuntimeError("weather_source broke")
                return source
            g.zzz_seasons_of_the_zone = lua.table_from({"weather_source": ws})
            bar = None if launcher_tab is None else lua.table_from({"launcher": launcher_tab})
            g.modxml_seasons_pda = lua.table_from({"tab_bar": lambda: bar})
            g.sotz_pda = lua.table_from({"app_key": lambda only_saved=None: key})
        lua, g, fx = expose("zzz_seasons_of_the_zone_mcm.script", ["dependency_rows"], setup)
        out = lua.table_from({})
        fx.dependency_rows(out)
        rows = {}
        for i in range(1, len(out) + 1):
            r = out[i]
            rows[r.id] = (shown(r.text), tuple(r.clr[j] for j in range(1, 5)))
        return rows

    red, gray = (255, 238, 96, 72), (255, 165, 165, 165)

    ok = run(True, "stock")
    assert ok["status_mac"][1] == gray, "MAC present but flagged red"
    assert "Mod App Creator launcher" in ok["status_mac"][0], ok["status_mac"][0]
    # stock is how GAMMA and base Anomaly ship: gray, never red
    assert ok["status_weather"][1] == gray, "stock weather flagged as a fault"
    assert "base game's scheduler" in ok["status_weather"][0], ok["status_weather"][0]
    assert "not running" not in ok["status_weather"][0]

    # no MAC and, in this stand-in, no tab registry: no way in but the key
    missing = run(False, "none")
    assert missing["status_mac"][1] == red, "MAC missing but not flagged"
    assert "no tab of its own" in missing["status_mac"][0], missing["status_mac"][0]
    assert missing["status_weather"][1] == red, "no weather manager but not flagged"

    assert run(True, "plan")["status_weather"][1] == gray
    # a failure in the check is reported as the broken case, not swallowed as fine
    assert run(True, "plan", raises=True)["status_weather"][1] == red

    # The app key opens the app without MAC or any PDA tab, so with a key set nothing is red
    keyed = run(False, "stock", key=59)
    assert keyed["status_mac"][1] == gray, "no MAC but a key set, and still red"
    assert "key below" in keyed["status_mac"][0], keyed["status_mac"][0]
    # MAC installed, but the tab bar the game read has no Launcher: another mod's pda_16.xml
    # won. Red until a key is set; gray after.
    lost = run(True, "stock", launcher_tab=False)
    assert lost["status_mac"][1] == red, "the Launcher tab is gone and no key, but not red"
    assert "taken the place" in lost["status_mac"][0], lost["status_mac"][0]
    assert run(True, "stock", launcher_tab=False, key=59)["status_mac"][1] == gray
    # the bar as MAC ships it, or not read yet (the main menu): the plain line
    for tab in (True, None):
        row = run(True, "stock", launcher_tab=tab)["status_mac"]
        assert row[1] == gray and "Mod App Creator launcher" in row[0], (tab, row)
    return ("MAC, the app key and weather flagged red only when broken; a Launcher tab lost "
            "to another mod's tab bar reads red until a key is set")


def t_mcm_key_bind_label():
    """MCM labels an option ui_mcm_<hint>, else ui_mcm_<path>_<id>; opt() gives every
    captioned kind the hint, so a key bind's label is ui_mcm_seasons_zone_<id> on any page,
    as the string table and test_mcm_strings have it."""
    lua, g, fx = expose("zzz_seasons_of_the_zone_mcm.script", ["opt"])
    t = fx.opt(lua.table_from({"id": "app_key", "type": "key_bind", "val": 2, "def": -1}))
    assert t.hint == "seasons_zone_app_key", "the key bind's hint is %r" % t.hint
    d = fx.opt(lua.table_from({"id": "line9", "type": "line"}))
    assert d.hint is None, "a line got a hint: %r" % d.hint
    return "a key bind gets the page-free hint; an unlabeled row gets none"


def t_mcm_reads_the_saved_key():
    """ui_mcm.get asserts while MCM builds its page, so the status line asks for the saved
    value only. A call without it would assert on every open of MCM."""
    calls = []

    def setup(lua, g):
        g.mac_mcm = None
        g.zzz_seasons_of_the_zone = lua.table_from({"weather_source": lambda: "stock"})
        g.modxml_seasons_pda = lua.table_from({"tab_bar": lambda: None})
        g.sotz_pda = lua.table_from({"app_key": lambda only_saved=None: calls.append(
            only_saved)})
    lua, g, fx = expose("zzz_seasons_of_the_zone_mcm.script", ["dependency_rows"], setup)
    fx.dependency_rows(lua.table_from({}))
    assert calls == [True], "dependency_rows asked for the key as %r" % calls
    return "the status line reads the key with app_key(true)"


# --- the realistic forecast --------------------------------------------------------------
#
# The page shows a forecaster's calls on Atmospherics' plan unless MCM asks for exact. A
# call is fixed by the change it describes, closes in on the truth as the change nears, is
# wrong only toward a neighboring sky, and its percentage is how often calls like it come
# true. These cases hold the model to each of those, running the shipped Lua.

MODEL = "return {call = call, NEIGHBOURS = NEIGHBOURS}"


def model():
    return build(standing=0, surge_left=HOUR, psi_left=HOUR, tail=MODEL)[2]


def seq(t):
    return [t[i] for i in range(1, len(t) + 1)]


def t_forecast_calls():
    plan = [(690, "rain"), (1000, "cloudy"), (1300, "clear"), (1700, "storm")]

    def calls_of():
        _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, plan=plan, weather="storm")
        return field(g.forecast_page(), "weather")

    w = calls_of()
    calls = seq(field(w, "forecast"))
    assert field(w, "exact") is False
    assert 1 <= len(calls) <= 4, len(calls)
    prev, last = "storm", 600
    for c in calls:
        assert c["chance"] in (80, 85, 90, 95), c["chance"]
        assert c["cycle"] != prev, "a call repeats the sky before it"
        assert 600 + c["away"] > last, "calls out of order"
        prev, last = c["cycle"], 600 + c["away"]
    # the plan itself is untouched, for the API and for exact mode
    assert [s["cycle"] for s in seq(field(w, "segments"))] == \
        ["rain", "cloudy", "clear", "storm"]
    # and the page opened again says the same thing
    again = seq(field(calls_of(), "forecast"))
    assert [(c["at"], c["cycle"], c["chance"]) for c in calls] == \
        [(c["at"], c["cycle"], c["chance"]) for c in again]
    return "%d calls, in order, each a change, the same on every open" % len(calls)


def t_forecast_calibration():
    import random
    m = model()
    rnd = random.Random(1)
    buckets, off_neighbor = {}, 0
    for _ in range(20000):
        minute = rnd.randrange(0, 1440 * 365)
        lead = rnd.randrange(1, 1441)
        cycle = rnd.choice(CYCLES)
        prev = rnd.choice([c for c in CYCLES if c != cycle])
        said, t, p, step = m.call(minute, cycle, minute - lead, prev)
        b = buckets.setdefault(p, [0, 0])
        b[0] += 1
        b[1] += (said == cycle)
        if said != cycle and (said not in seq(m.NEIGHBOURS[cycle]) or said == prev):
            off_neighbor += 1
        # 2.5 sigma at 8% of the lead, plus half a rounding step
        assert abs(t - minute) <= 0.2 * lead + step / 2.0, (minute, lead, t)
    assert off_neighbor == 0, "%d wrong calls missed toward a far sky" % off_neighbor
    assert max(buckets) <= 95 and min(buckets) >= 80, sorted(buckets)
    report = []
    for p in sorted(buckets):
        n, right = buckets[p]
        rate = right / float(n)
        report.append("%d%% came true %.1f%%" % (p, rate * 100))
        if n >= 500:
            assert abs(rate - p / 100.0) <= 0.035, \
                "calls shown at %d%% came true %.1f%% of the time" % (p, rate * 100)
    return ", ".join(report)


def t_forecast_converges():
    m = model()
    leads = (1400, 1000, 700, 400, 200, 100, 40, 10)
    err = {L: 0 for L in leads}
    relapsed, right_near = 0, 0
    for k in range(400):
        minute = 5000 + 97 * k
        cycle, prev = CYCLES[k % 6], CYCLES[(k + 3) % 6]
        was_right = False
        for L in leads:
            said, t, p, step = m.call(minute, cycle, minute - L, prev)
            if said == cycle:
                was_right = True
            elif was_right:
                relapsed += 1
            err[L] += abs(t - minute) / 400.0
        right_near += (said == cycle)
    assert relapsed == 0, "%d calls went from right back to wrong as the change neared" % relapsed
    means = [err[L] for L in leads]
    assert all(a > b for a, b in zip(means, means[1:])), means
    assert right_near >= 385, "only %d of 400 right ten minutes out" % right_near
    return "time error %.0f min a day out, %.1f at ten minutes; a right call stays right" \
        % (means[0], means[-1])


def t_forecast_horizon():
    lua, _, m = build(standing=0, surge_left=HOUR, psi_left=HOUR,
                      tail="return {forecast_calls = forecast_calls}")
    clock = lua.eval("function(t) return string.format('%02d:%02d', "
                     "math.floor(t % 1440 / 60), math.floor(t % 60)) end")
    plan = ((300, "rain"), (900, "cloudy"), (1430, "clear"))
    dropped = 0
    for k in range(200):
        segs = lua.table_from([lua.table_from({"away": a, "cycle": c}) for a, c in plan])
        calls = seq(m.forecast_calls("storm", segs, 600 + 37 * k, clock))
        assert all(c["away"] <= 1440 for c in calls), [c["away"] for c in calls]
        dropped += (len(calls) < len(plan))
    # about half: the time error pushes a change ten minutes inside the day either way
    assert 40 <= dropped <= 160, "%d of 200 edge changes dropped" % dropped
    return "%d of 200 changes at 23:50 out were pushed past the day and dropped" % dropped


def t_forecast_exact_mode():
    _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, wx_exact=True)
    w = field(g.forecast_page(), "weather")
    assert field(w, "exact") is True
    assert field(w, "forecast") is not None, "exact mode dropped the calls the API offers"
    _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR)
    assert field(field(g.forecast_page(), "weather"), "exact") is False
    return "MCM's switch reaches the page, and the calls stay in the data"


def odds_of(weather, storage=(), occurrence=None):
    _, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=True, weather=weather,
                 storage=storage, occurrence=occurrence)
    o = field(field(g.forecast_page(), "weather"), "odds")
    return {x["cycle"]: x["chance"] for x in seq(o)} if o else None


def t_stock_odds():
    # nothing used yet: every sky but the current one, evenly
    got = odds_of("storm")
    assert set(got) == {"clear", "partly", "cloudy", "rain", "foggy"}, got
    assert all(abs(v - 0.2) < 1e-9 for v in got.values()), got
    # a sky that has come twice is out until the list resets
    got = odds_of("storm", storage=["rain", "rain", "clear"])
    assert "rain" not in got and "clear" in got and len(got) == 4, got
    # occurrence 2 allows one showing; 1 or less allows none
    got = odds_of("storm", storage=["foggy"], occurrence={"foggy": 2, "clear": 1})
    assert "foggy" not in got and "clear" not in got, got
    assert "foggy" in odds_of("storm", occurrence={"foggy": 2}), "occurrence 2 refused"
    # everything used up: the list resets, and any sky with occurrence above 1 can come,
    # the current one included
    got = odds_of("storm", storage=[c for c in CYCLES for _ in (0, 1)])
    assert set(got) == set(CYCLES), got
    assert abs(sum(got.values()) - 1) < 1e-9, got
    return "even over what is left; used-up and switched-off skies out; reset handled"


def t_stock_odds_rows():
    lua, _, fx = expose("ui_seasons_forecast.script", ["odds_rows"])

    def rows(pairs):
        t = lua.table_from([lua.table_from({"cycle": c, "chance": p}) for c, p in pairs])
        return [(r["label"], r["pct"]) for r in seq(fx.odds_rows(t))]
    got = rows([("storm", .25), ("cloudy", .25), ("foggy", .25), ("clear", .25)])
    assert got == [("Storm", 25), ("Overcast or fog", 50), ("Clear", 25)], got
    got = rows([("clear", .2), ("partly", .2), ("cloudy", .2), ("rain", .2), ("foggy", .2)])
    assert got == [("Rain", 20), ("Overcast or fog", 40), ("Clear or partly cloudy", 40)], got
    # nothing wet can come: the row stays, at zero, because no rain next is the news
    assert rows([("clear", .5), ("partly", .5)])[0] == ("Rain or storm", 0)
    assert fx.odds_rows(lua.table_from([])) is None
    return "odds read wet, gray, fair, each named by the skies that can still come"


def wet(lua, g, addon=True, factor=1.0, file=True, rain=(0.0, 0.6)):
    """The engine as falls() reads it: the snowfall addon's script on disk or not, the
    season's snow factor, and the rain cycle's first weather file with rain_density at two
    hours (`rain`), or none."""
    def exist(self, alias, name):
        if name == "yawm_snowfall.script":
            return addon
        return file and name.endswith("w_rain1.ltx")
    g.getFS = lambda: lua.table_from({"exist": exist})
    hours = {"06:00:00": rain[0], "12:00:00": rain[1]}
    g.ini_file = lambda path: lua.table_from({
        "section_exist": lambda self, sec: sec in hours,
        "r_float_ex": lambda self, sec, key: hours[sec] if key == "rain_density" else None,
    })
    g.snow_factor = lambda: factor


def t_falls_reads_the_season_and_the_weather():
    def falls(**k):
        lua, g = build(standing=0, surge_left=HOUR, psi_left=HOUR)
        wet(lua, g, **k)
        return g.falls()
    assert falls() == "sleet", "snow with the weather's rain still falling is not sleet"
    assert falls(rain=(0, 0)) == "snow", "No Rain in Winter's dry weather under snow is not snow"
    assert falls(rain=(0, 0.01)) == "sleet", "one wet hour under the snow did not count"
    assert falls(file=False, rain=(0, 0)) == "sleet", "no weather file read as dry under snow"
    assert falls(factor=0.0) == "rain", "the addon snowed in summer"
    assert falls(factor=0.02) == "rain", "the addon's own floor counted as snow"
    assert falls(addon=False) == "rain", "snow with no snowfall addon"
    assert falls(addon=False, rain=(0, 0)) == "none", "No Rain in Winter's dry weather rained"
    assert falls(addon=False, rain=(0, 0.01)) == "rain", "one wet hour did not count"
    assert falls(addon=False, file=False, rain=(0, 0)) == "rain", "no weather file read as dry"
    lua, g = build(standing=0, surge_left=HOUR, psi_left=HOUR)
    wet(lua, g, addon=False, rain=(0, 0))
    g.ini_file = lambda path: lua.table_from({})       # an ini the binding can't read
    assert g.falls() == "rain", "an unreadable weather file read as dry"
    # the page carries it, from the planner and from base Anomaly's manager
    for stock in (False, True):
        lua, g = build(standing=0, surge_left=HOUR, psi_left=HOUR, stock=stock)
        wet(lua, g, addon=False, rain=(0, 0))
        assert field(field(g.forecast_page(), "weather"), "falls") == "none", stock
    return ("snow with the addon over its floor and a dry weather file, sleet with a wet one; "
            "none from a dry file alone; rain otherwise")


def t_the_page_names_what_falls():
    lua, _, fx = expose("ui_seasons_forecast.script",
                        ["sky", "visible", "odds_rows", "cycle_name", "wx_tex", "CYCLE_RGB"])
    for cycle, falls, want in (("rain", "snow", "snow"), ("storm", "snow", "snowstorm"),
                               ("rain", "sleet", "sleet"), ("storm", "sleet", "sleetstorm"),
                               ("rain", "none", "cloudy"), ("storm", "none", "storm"),
                               ("rain", "rain", "rain"), ("rain", None, "rain"),
                               ("cloudy", "snow", "cloudy"), ("cloudy", "sleet", "cloudy"),
                               ("clear", "none", "clear")):
        assert fx.sky(cycle, falls) == want, (cycle, falls, fx.sky(cycle, falls))
    assert fx.cycle_name(fx.sky("storm", "snow")) == "Snowstorm"
    assert fx.cycle_name(fx.sky("rain", "snow")) == "Snow"
    assert fx.cycle_name(fx.sky("rain", "sleet")) == "Sleet"
    assert fx.cycle_name(fx.sky("storm", "sleet")) == "Sleet storm"
    assert fx.cycle_name(fx.sky("rain", "none")) == "Overcast"
    assert fx.wx_tex(fx.sky("rain", "snow")) == "sotz_wx_snow"
    assert fx.wx_tex(fx.sky("storm", "snow")) == "sotz_wx_snowstorm"
    assert fx.wx_tex(fx.sky("rain", "sleet")) == "sotz_wx_sleet"
    assert fx.wx_tex(fx.sky("storm", "sleet")) == "sotz_wx_sleetstorm"
    for c in ("snow", "snowstorm", "sleet", "sleetstorm"):
        assert fx.CYCLE_RGB[c], "no ribbon color for " + c
    # each glyph the page asks for is drawn and declared
    gd = os.path.dirname(os.path.dirname(SRC))
    descr = io.open(os.path.join(gd, "configs", "ui", "textures_descr", "ui_sotz_weather.xml"),
                    encoding="utf-8").read()
    for c in ("sleet", "sleetstorm"):
        assert os.path.isfile(os.path.join(gd, "textures", "ui_sotz_wx_%s.dds" % c)), c
        assert 'id="sotz_wx_%s"' % c in descr, "sotz_wx_%s is not declared" % c

    def rows(pairs, falls):
        t = lua.table_from([lua.table_from({"cycle": c, "chance": p}) for c, p in pairs])
        return [(r["label"], r["pct"]) for r in seq(fx.odds_rows(t, falls))]
    got = rows([("rain", .2), ("storm", .2), ("cloudy", .2), ("clear", .4)], "snow")
    assert got == [("Snow or snowstorm", 40), ("Overcast", 20), ("Clear", 40)], got
    got = rows([("rain", .25), ("storm", .25), ("foggy", .25), ("clear", .25)], "none")
    assert got == [("Storm", 25), ("Overcast or fog", 50), ("Clear", 25)], got
    assert rows([("rain", .5), ("clear", .5)], "none")[0] == ("Storm", 0)
    assert rows([("clear", .5), ("partly", .5)], "snow")[0] == ("Snow or snowstorm", 0)
    assert rows([("clear", .5), ("partly", .5)], "rain")[0] == ("Rain or storm", 0)
    got = rows([("rain", .2), ("storm", .2), ("cloudy", .2), ("clear", .4)], "sleet")
    assert got == [("Sleet or sleet storm", 40), ("Overcast", 20), ("Clear", 40)], got
    assert rows([("rain", .5), ("clear", .5)], "sleet")[0] == ("Sleet", 50)

    def changes(now, cycles, falls):
        t = lua.table_from([lua.table_from({"cycle": c, "at": i}) for i, c in enumerate(cycles)])
        return [s["cycle"] for s in seq(fx.visible(now, t, falls))]
    assert changes("cloudy", ["rain", "storm", "cloudy", "rain"], "none") == ["storm", "cloudy"]
    assert changes("cloudy", ["rain", "storm", "cloudy", "rain"], "rain") == \
        ["rain", "storm", "cloudy", "rain"]
    assert changes("rain", ["cloudy", "storm"], "snow") == ["cloudy", "storm"]
    assert changes("rain", ["storm", "rain"], "sleet") == ["storm", "rain"]
    return ("rain reads snow or sleet, storm snowstorm or sleet storm, a dry rain overcast; "
            "unseen changes dropped")


def t_the_filled_page_says_what_falls():
    """The page as it fills: the label under each glyph and the rows say what falls, and
    the control, a summer with the same weather, still says rain."""
    from test_strings import world, page
    exact = {"seasons_zone/main/wx_exact": True}       # the plan as is, no wrong calls

    def texts(**k):
        return [str(t) for t in page(world(mcm=exact, **k), "SeasonsForecast")]
    sky_words = ("Rain", "Storm", "Snow", "Snowstorm", "Sleet", "Sleet storm", "Overcast")

    def skies(t):
        """The sky words on the page: whole labels, and the next one's "Sky, when"."""
        return sorted({s.split(",")[0] for s in t if s.split(",")[0] in sky_words})
    deep = (2027, 1, 15)
    # snow with No Rain in Winter's dry weather
    got = skies(texts(date=deep, snowfall=True, rain_file={"12:00:00": 0.0}, cycle="storm",
                      plan=[(690, "rain"), (1000, "cloudy")]))
    assert got == ["Overcast", "Snow", "Snowstorm"], got
    # snow with the weather's own rain still in it: sleet
    got = skies(texts(date=deep, snowfall=True, rain_file={"12:00:00": 0.7}, cycle="storm",
                      plan=[(690, "rain"), (1000, "cloudy")]))
    assert got == ["Overcast", "Sleet", "Sleet storm"], got
    # the rain later in the day, so it is a row of the list, not the next sky
    got = skies(texts(date=deep, snowfall=True, rain_file={"12:00:00": 0.7}, cycle="storm",
                      plan=[(690, "cloudy"), (1000, "rain")]))
    assert got == ["Overcast", "Sleet", "Sleet storm"], got
    # late winter, the thaw: lighter snow, the rain left in
    got = skies(texts(date=(2027, 3, 20), snowfall=True, rain_file={"12:00:00": 0.7},
                      cycle="rain", plan=[(690, "storm"), (1000, "cloudy")]))
    assert got == ["Overcast", "Sleet", "Sleet storm"], got
    t = texts(date=deep, rain_file={"12:00:00": 0.0}, cycle="cloudy",
              plan=[(690, "rain"), (1000, "storm")])
    assert skies(t) == ["Overcast", "Storm"], skies(t)
    # cloudy to a dry rain is no change: the next sky is the storm after it
    nexts = [s.split(",")[0] for s in t if "," in s and s.split(",")[0] in sky_words]
    assert nexts == ["Storm"], nexts
    got = skies(texts(date=(2027, 7, 15), snowfall=True, rain_file={"12:00:00": 0.7},
                      cycle="storm", plan=[(690, "rain"), (1000, "cloudy")]))
    assert got == ["Overcast", "Rain", "Storm"], got
    return ("deep winter reads Snowstorm and Snow, or Sleet with the rain left in, as late "
            "winter does; a dry rain reads Overcast; summer rains")


def t_sleet_in_russian_and_each_glyph_as_drawn():
    """Sleet's names come from the string tables, not the key spelled out: in Russian they
    are Russian. Every glyph the page asks for is one build_weather_icons.py draws, shipped
    as it draws it and declared."""
    russian = dict(table("eng"), **table("rus"))

    def ru(lua, g):
        g.game["translate_string"] = lambda s: russian.get(s, s)
    lua, _, fx = expose("ui_seasons_forecast.script", ["sky", "cycle_name", "odds_rows",
                                                       "WX_GLYPH"], ru)
    assert fx.cycle_name(fx.sky("rain", "sleet")) == "Мокрый снег"
    assert fx.cycle_name(fx.sky("storm", "sleet")) == "Гроза со снегом"
    t = lua.table_from([lua.table_from({"cycle": c, "chance": .5}) for c in ("rain", "storm")])
    assert seq(fx.odds_rows(t, "sleet"))[0]["label"] == "Мокрый снег, гроза"

    import build_weather_icons as b
    from PIL import Image
    drawn = dict(b.GLYPHS)
    gd = os.path.dirname(os.path.dirname(SRC))
    descr = io.open(os.path.join(gd, "configs", "ui", "textures_descr", "ui_sotz_weather.xml"),
                    encoding="utf-8").read()
    wanted = sorted(set(fx.WX_GLYPH[k] for k in fx.WX_GLYPH))
    for tex in wanted:
        key = tex[len("sotz_wx_"):]
        assert key in drawn, "%s is asked for and never drawn" % tex
        buf = io.BytesIO()
        drawn[key]().resize((b.N, b.N), Image.LANCZOS).save(buf, "DDS")
        shipped = open(os.path.join(gd, "textures", "ui_%s.dds" % tex), "rb").read()
        assert buf.getvalue() == shipped, "ui_%s.dds is not what the code draws" % tex
        assert 'id="%s"' % tex in descr, "%s is not declared" % tex
    return "sleet and sleet storm in Russian; %d glyphs shipped as drawn and declared" % len(wanted)


def t_countdown_text():
    """At CLEARED the panel reads "Emission: <countdown>". A bare "2 hours" there read as
    how long the emission lasts, so every countdown says when."""
    lua, _, fx = expose("ui_seasons_forecast.script", ["countdown"])
    got = {s: fx.countdown(s) for s in (5 * HOUR + 1200, 2 * HOUR, 90 * 60, HOUR,
                                        45 * 60, 120, 60, 0)}
    want = {5 * HOUR + 1200: "in 5 hours", 2 * HOUR: "in 2 hours",
            90 * 60: "in an hour", HOUR: "in an hour", 45 * 60: "in 45 minutes",
            120: "in 2 minutes", 60: "any moment", 0: "any moment"}
    assert got == want, got
    return "in 5 hours, in an hour, in 45 minutes, any moment"


def t_barometer_language():
    """The barometer's face carries words, so there is one per language: each shipped face
    is what build_chart_parts.py draws in its language, and the page shows the one the
    game's text table names, English's when it names none or names one not on disk."""
    import build_chart_parts as c
    import lang
    from PIL import Image, ImageChops
    for code, stem, idn in c.FACES:
        with lang.speaking(code) as got:
            assert got == code, "no %s translation to draw %s with" % (code, stem)
            drawn = c.gauge_face().convert("RGBA")
        shipped = Image.open(os.path.join(c.TEXDIR, stem + ".dds")).convert("RGBA")
        assert ImageChops.difference(shipped, drawn).getbbox() is None, \
            "%s.dds is not what the code draws in %s" % (stem, code)
    russian = dict(table("eng"), **table("rus"))     # a missing id falls back to English
    named = russian.get("st_sotz_gauge_face")
    assert ("ru", "ui_" + str(named), named) in c.FACES, \
        "the Russian table names %r, which build_chart_parts.py doesn't draw" % named
    got = []
    for strings, on_disk in ((russian, True), (russian, False), (table("eng"), True), ({}, True)):
        def setup(lua, g, strings=strings, on_disk=on_disk):
            g.game["translate_string"] = lambda s: strings.get(s, s)
            g.getFS = lambda: lua.table_from({"exist": lambda self, alias, name: on_disk and (
                alias, name) == ("$game_textures$", "ui_%s.dds" % named)})
        _, _, fx = expose("ui_seasons_forecast.script", ["gauge_face"], setup)
        got.append(fx.gauge_face())
    assert got == [named, "sotz_gauge_face", "sotz_gauge_face", "sotz_gauge_face"], got
    return ("%d faces as drawn; %s in Russian, English's when not on disk, in English "
            "and with no table" % (len(c.FACES), named))


for n, f in (("locked tier", t_locked), ("coarse tier", t_coarse),
             ("exact tier", t_exact), ("bands scale", t_bands_scale),
             ("band edges", t_band_edges), ("no manager", t_no_manager),
             ("mcm off", t_mcm_off), ("thresholds move", t_thresholds_move),
             ("no standing", t_no_standing),
             ("marked day hold", t_marked_day_hold),
             ("stock hold", t_stock_hold_keeps_the_sky),
             ("stock sky drawn", t_stock_sky_is_the_one_drawn),
             ("events off", t_events_turned_off),
             ("faction picked", t_faction_picked),
             ("faction's word", t_each_faction_says_so_once),
             ("weather plan", t_weather_plan), ("weather absent", t_weather_absent),
             ("weather settled", t_weather_settled), ("weather cap", t_weather_cap),
             ("weather ungated", t_weather_ungated),
             ("manager states", t_manager_states),
             ("getter fallback", t_getter_fallback),
             ("userdata manager", t_userdata_manager),
             ("alert flag", t_alert_flag),
             ("stock weather", t_stock_weather),
             ("stock window", t_stock_window_edges),
             ("source at menu", t_source_from_menu),
             ("stock page text", t_stock_page_text),
             ("mcm status", t_mcm_status),
             ("mcm saved key", t_mcm_reads_the_saved_key),
             ("mcm key label", t_mcm_key_bind_label),
             ("forecast calls", t_forecast_calls),
             ("calibration", t_forecast_calibration),
             ("converges", t_forecast_converges),
             ("horizon", t_forecast_horizon),
             ("exact mode", t_forecast_exact_mode),
             ("stock odds", t_stock_odds),
             ("stock odds rows", t_stock_odds_rows),
             ("what falls", t_falls_reads_the_season_and_the_weather),
             ("snow on the page", t_the_page_names_what_falls),
             ("the page filled", t_the_filled_page_says_what_falls),
             ("sleet in russian", t_sleet_in_russian_and_each_glyph_as_drawn),
             ("countdown text", t_countdown_text),
             ("barometer words", t_barometer_language)):
    case(n, f)

if __name__ == "__main__":
    bad = 0
    for name, fn in CASES:
        try:
            print("  PASS  %-17s %s" % (name, fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-17s %s" % (name, e))
        except Exception as e:
            bad += 1
            print("  ERROR %-17s %s: %s" % (name, type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
