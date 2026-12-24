"""Project INVERNO by the season: the shipped sotz_inverno.script against the shipped sotz_api.

INVERNO is FabioConte's and licensed for ModDB only, so none of its files can be here. The
stand-ins below hold what the bridge relies on and nothing of INVERNO's own: options read
through project_inverno_mcm.get_config, a freezing file that reads its temperature by name
on every tick, and a snowfall file that asks for enable_snowfall. A run against INVERNO's
real scripts needs them on disk, so it lives outside the repo.

Every case has a control without the bridge that comes out the other way.

  python _tools/test_inverno.py
"""
import io
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import test_api as ta                                           # noqa: E402
import test_calendar as tcal                                    # noqa: E402

SCRIPTS = ta.SCRIPTS
BRIDGE = io.open(os.path.join(SCRIPTS, "sotz_inverno.script"), encoding="utf-8").read()
MCM = io.open(os.path.join(SCRIPTS, "zzz_seasons_of_the_zone_mcm.script"),
              encoding="utf-8").read()

OPTIONS = """
-- stand-in for INVERNO's options file: every option is read through get_config
function get_config(key)
    return ui_mcm.get("project_inverno/" .. key)
end
"""

FREEZING = """
-- stand-in for INVERNO's freezing file: a temperature of its own, read by name on every
-- tick, and what the cold costs
current_temperature_c = -25.0
freeze_level = 0.0
function update_ambient_temperature()
    current_temperature_c = -25.0
end
function tick()
    if project_inverno_mcm.get_config("enable_inverno_mechanics") == false then
        freeze_level = 0.0
        return
    end
    update_ambient_temperature()
    COST
end
"""
# the winter mechanics update: a freeze at -10 C or below, and it saves its state
UPDATE = FREEZING.replace("COST", """if current_temperature_c <= -10.0 then
        freeze_level = freeze_level + 0.01
    else
        freeze_level = math.max(0.0, freeze_level - 0.0005)
    end""") + "function save_state(m_data) end\n"
# 1.09: a freeze at any temperature, by its absolute value
OLD = FREEZING.replace("COST", "freeze_level = freeze_level + math.abs(current_temperature_c) / 1000")
# the mechanics update of November 2026: its own roll goes by the Season Preset on its MCM page
# (season_mode: 1 winter, 2 autumn, 3 spring, 4 summer; winter when unset)
PRESET_UPDATE = UPDATE.replace("""function update_ambient_temperature()
    current_temperature_c = -25.0
end""", """PRESET_TEMPS = {-25.0, 3.0, 6.0, 20.0}
function update_ambient_temperature()
    local s = project_inverno_mcm.get_config("season_mode") or 1
    current_temperature_c = PRESET_TEMPS[s] or -25.0
end""")
assert PRESET_UPDATE != UPDATE

# INVERNO's December 2026 build: no preset; get_effective_season() always answers 4, winter
DECEMBER = UPDATE + "function get_effective_season() return 4, 0.0, 4 end\n"

# its weather hooks, as that build has them: the season from the freezing file, cold always in
# 4 and never in 1, else below freezing; rain zeroed after a weather is picked while cold; the
# day's length by the season
WEATHER_HOOKS = """
-- stand-in for INVERNO's December weather hooks
rain = 0.0
function get_active_season()
    if _G.inverno_freezing_mechanic and _G.inverno_freezing_mechanic.get_effective_season then
        return _G.inverno_freezing_mechanic.get_effective_season()
    end
    return 4
end
function is_subzero_or_winter()
    local season = get_active_season()
    if season == 1 then return false end
    if season == 4 then return true end
    local t = (_G.inverno_freezing_mechanic and _G.inverno_freezing_mechanic.current_temperature_c) or 10.0
    return 0.5 >= t
end
function get_seasonal_daylight_bounds()
    local season = get_active_season()
    if season == 4 then return 8.0, 17.0
    elseif season == 3 then return 7.0, 18.5
    elseif season == 2 or season == 5 then return 6.5, 19.5
    end
    return 5.5, 21.5
end
function select_weather()
    rain = 0.7
    if is_subzero_or_winter() then rain = 0.0 end
end
"""

# INVERNO 1.11, for a game without Atmospherics: the season from its own calendar, late autumn
# here, and beside the December hooks a flora file that colors the leaves and the ground by it,
# and dry weathers in late autumn and winter
FULL = UPDATE + "function get_effective_season() return 3, 0.25, 4 end\n"
FLORA = """
-- stand-in for INVERNO 1.11's flora file: leaf tint, late season, dry grass, winter (spring -1)
local TARGETS = {{0, 0, 0, 0}, {0.92, 0, 0.85, 0}, {1, 1, 1, 0}, {1, 1, 1, 1}, {0, 0, 0, -1}}
function colors()
    local season = inverno_freezing_mechanic.get_effective_season()
    return unpack(TARGETS[season])
end
function dry_weathers()
    local season = inverno_freezing_mechanic.get_effective_season()
    return season == 3 or season == 4
end
"""

# 1.11's picture settings by the season: set once for each, off with its own option. Its freezing
# file asks for them where it rolls the temperature, when the season has changed.
FULL = FULL.replace("    current_temperature_c = -25.0\nend", """    current_temperature_c = -25.0
    if inverno_season_grading then
        inverno_season_grading.apply_season_grading((get_effective_season()))
    end
end""")
assert "apply_season_grading" in FULL
GRADING = """
-- stand-in for INVERNO 1.11's picture settings
picture = nil
times = 0
function apply_season_grading(season, force)
    if project_inverno_mcm.get_config("enable_season_grading") == false then return end
    if picture == season and not force then return end
    picture = season
    times = times + 1
end
"""

SNOWFALL = """
-- stand-in for INVERNO's snowfall file
falling = false
function tick()
    falling = project_inverno_mcm.get_config("enable_snowfall") ~= false
end
"""

# 1.09.11 asks for no option: a roll picks the sky, its actor_on_update calls its steps by
# name, and even a clear sky keeps some fog and drifting snow. Its manual key draws at once.
SNOWFALL_11 = """
-- stand-in for INVERNO 1.09.11's snowfall file
STATE_CLEAR = 1
STATE_SNOW = 2
current_weather_state = STATE_CLEAR
target_weather_state = STATE_CLEAR
is_manual_weather = false
local function particle()
    local p = {on = false}
    function p:playing() return self.on end
    function p:stop() self.on = false end
    function p:play_at_pos() self.on = true end
    return p
end
particles = {snow = particle(), drift = particle(), fog2 = particle(), fog3 = particle()}
function force_stop_all_particles()
    for _, k in pairs(particles) do
        if k:playing() then k:stop() end
    end
end
function process_dynamic_weather_logic()
    if is_manual_weather then return end
    target_weather_state = STATE_SNOW
end
function get_target_particle_intensities()
    if current_weather_state == STATE_CLEAR then
        return {fog3 = 0.3, drift = 0.15}
    end
    return {snow = 0.8, drift = 0.75, fog2 = 0.5}
end
function update_particle_interpolation()
    current_weather_state = target_weather_state
    local targets = get_target_particle_intensities()
    for name, k in pairs(particles) do
        if (targets[name] or 0) > 0 then
            if not k:playing() then k:play_at_pos() end
        elseif k:playing() then
            k:stop()
        end
    end
end
function toggle_next_weather_state()
    is_manual_weather = true
    target_weather_state = STATE_SNOW
    current_weather_state = STATE_SNOW
    for name, v in pairs(get_target_particle_intensities()) do
        if v > 0 then particles[name]:play_at_pos() end
    end
end
function actor_on_update()
    process_dynamic_weather_logic()
    update_particle_interpolation()
end
"""

# INVERNO's older snowfall addon, which this mod's patch gives the season
OLDER = """
-- stand-in for the addon's file
function snowfall(weather) end
"""

# the HUD file: its step draws the reading while inverno_hud_visible, which its key flips
HUD = """
-- stand-in for INVERNO's HUD file
drawn = nil
broken = false
function update_universal_hud_metrics(trend)
    if broken then error("hud") end
    drawn = inverno_freezing_mechanic.inverno_hud_visible
end
function key()
    local m = inverno_freezing_mechanic
    m.inverno_hud_visible = not m.inverno_hud_visible
end
"""

# X-Ray gives each file its own table and exposes it under the file's name
LOADER = """
function (src, name, shared)
    local env = setmetatable({}, {__index = shared})
    local f, err = load(src, name, "t", env)
    if not f then error(name .. ": " .. tostring(err)) end
    shared[name] = env
    f()
    return env
end
"""

COLD_SNAP = {"high": -12.0, "low": -20.0, "cycle": "clear", "date": ta._pinned(1, 15),
             "place": "Chornobyl"}
FROST_DAY = {"high": 2.0, "low": -6.0, "cycle": "clear", "date": ta._pinned(1, 15),
             "place": "Chornobyl"}
MILD_DAY = {"high": 14.5, "low": 7.8, "cycle": "clear", "date": ta._pinned(9, 15),
            "place": "Chornobyl"}


# "Now" pinned to noon on the day: os.date and os.time without a time give it, and with one
# behave as always. test_api's own pin answers "*t", "%d" and "%j" with the pinned day even
# for a time it is handed, which sets every season boundary on that day.
PIN = """
local real_date, real_time = os.date, os.time
local now = real_time({year = %d, month = %d, day = %d, hour = 12})
os.date = function(fmt, t) return real_date(fmt or "%%c", t or now) end
os.time = function(t) if t == nil then return now end return real_time(t) end
"""


def world(version="update", bridge=True, inverno=True, mcm=None, units=None, month=1,
          day=15, twin=False, options=True, season=None, older=False, **kw):
    """The data layer and sotz_api as test_api builds them on the given day, MCM's saved values
    by full path, INVERNO's stand-ins and the bridge. Version "1.09.11" loads its snowfall
    file under the lowercase name the game gives every script; twin adds the second copy the
    game loads when INVERNO's freezing file asks for it as Inverno_snowfall_system. Version
    "preset" is the November 2026 update with its Season Preset; "december" is the December
    2026 build, winter only, with its weather hooks; "1.11" is the one for a game without
    Atmospherics, with its flora too. season, a Lua table, stands in for sotz_api.season();
    older adds the older snowfall addon."""
    lua, g = ta.build(units=units, **kw)
    year = int(ta._pinned(month, day)[:4])
    lua.execute(PIN % (year, month, day))
    if season is not None:
        lua.execute("sotz_api.season = function() return %s end" % season)
    vals = dict(mcm or {})
    if units is not None:
        vals["seasons_zone/main/units"] = units
    g.ui_mcm = lua.table_from({"get": lambda p: vals.get(str(p))})
    load = lua.eval(LOADER)
    if inverno:
        if options:
            load(OPTIONS, "project_inverno_mcm", g)
        freezing = {"1.09": OLD, "preset": PRESET_UPDATE, "december": DECEMBER,
                    "1.11": FULL}.get(version, UPDATE)
        load(freezing, "inverno_freezing_mechanic", g)
        if version in ("december", "1.11"):
            load(WEATHER_HOOKS, "inverno_weather_hooks", g)
        if version == "1.11":
            load(FLORA, "inverno_season_flora", g)
            load(GRADING, "inverno_season_grading", g)
        if version in ("1.09.11", "preset", "december", "1.11"):
            load(SNOWFALL_11, "inverno_snowfall_system", g)
            if twin:
                load(SNOWFALL_11, "Inverno_snowfall_system", g)
        else:
            load(SNOWFALL, "Inverno_snowfall_system", g)
        if version in ("december", "1.11"):
            g.inverno_freezing_mechanic.inverno_hud_visible = True
            load(HUD, "inverno_hud", g)
    if older:
        load(OLDER, "yawm_snowfall", g)
    if bridge:
        load(BRIDGE, "sotz_inverno", g)
        g.sotz_inverno.on_game_start()
    return g


def run(g, ticks=30):
    for _ in range(ticks):
        g.inverno_freezing_mechanic.tick()
    m = g.inverno_freezing_mechanic
    return m.current_temperature_c, m.freeze_level


def snowing(g):
    g.Inverno_snowfall_system.tick()
    return g.Inverno_snowfall_system.falling


ALL = ["drift", "fog2", "snow"]


def drawn(g, frames=3, name="inverno_snowfall_system"):
    """What 1.09.11's snowfall has playing after a few frames of its actor_on_update, in the
    file the game loads or in its second copy."""
    for _ in range(frames):
        g.inverno_snowfall_system.actor_on_update()
    parts = g[name].particles
    return sorted(k for k in ("snow", "drift", "fog2", "fog3") if parts[k].on)


def option(g, key):
    return g.project_inverno_mcm.get_config(key)


def celsius_now(g):
    """What the PDA says it is now, in Celsius at INVERNO's tenth of a degree."""
    t = g.sotz_api.temperature()
    c = t.curve[1]
    if t.unit == "F":
        c = (c - 32) * 5 / 9
    return math.floor(c * 10 + 0.5) / 10


CASES = []


def case(fn):
    CASES.append(fn)
    return fn


@case
def t_a_cold_snap_reaches_inverno():
    g = world(month=1, hour=5.0, cycle="clear", observed=COLD_SNAP)
    temp, cold = run(g)
    assert temp == celsius_now(g) == -20.0, (temp, celsius_now(g))
    assert cold > 0, cold
    c = world(bridge=False, month=1, hour=5.0, cycle="clear", observed=COLD_SNAP)
    assert run(c)[0] == -25.0, "control: INVERNO's own roll"
    return "-20 C at dawn in a cold snap, and it freezes"


@case
def t_a_july_afternoon_warms():
    g = world(month=7, hour=15.0)
    temp, cold = run(g)
    assert temp == celsius_now(g) and temp > 15, temp
    assert cold == 0, cold
    c = world(bridge=False, month=7, hour=15.0)
    assert run(c)[1] > 0, "control: INVERNO freezes in July"
    return "%.1f C in July, and no cold" % temp


@case
def t_fahrenheit_on_the_pda_still_feeds_celsius():
    g = world(month=1, hour=5.0, cycle="clear", observed=COLD_SNAP, units="fahrenheit")
    assert g.sotz_api.temperature().unit == "F", "the PDA should show Fahrenheit here"
    temp, _ = run(g)
    assert temp == -20.0, temp
    c = world(month=1, hour=5.0, cycle="clear", observed=COLD_SNAP, units="celsius")
    assert run(c)[0] == temp, "the same day in Celsius"
    return "-4 F on the PDA, -20 C to INVERNO"


@case
def t_the_update_keeps_its_mechanics_all_year():
    g = world(month=7, hour=15.0)
    assert option(g, "enable_inverno_mechanics") is not False, \
        "spring's campfires thaw what froze in winter"
    assert run(g)[0] == celsius_now(g), "the temperature should be the Zone's"
    return "on in July; the temperature keeps it harmless"


@case
def t_1_09_rests_on_a_day_without_frost():
    g = world(version="1.09", month=9, hour=5.0, observed=MILD_DAY)
    assert option(g, "enable_inverno_mechanics") is False
    assert run(g)[1] == 0
    c = world(version="1.09", bridge=False, month=9, hour=5.0, observed=MILD_DAY)
    assert run(c)[1] > 0, "control: 1.09 freezes on any day"
    return "off on a mild day"


@case
def t_1_09_runs_on_a_freezing_day_with_its_own_numbers():
    g = world(version="1.09", month=1, hour=15.0, observed=FROST_DAY)
    assert option(g, "enable_inverno_mechanics") is not False
    temp, cold = run(g)
    assert temp == -25.0, "1.09 freezes on abs(temperature): it keeps its own"
    assert cold > 0
    return "on, at its own -25 C"


@case
def t_snow_falls_in_the_winters_only():
    for version in ("update", "1.09"):
        assert snowing(world(version=version, month=1)) is True, version
        assert snowing(world(version=version, month=7)) is False, version
        assert option(world(version=version, month=7), "enable_fog") is False, version
        assert snowing(world(version=version, bridge=False, month=7)) is True, \
            "control: INVERNO snows in July"
    return "January yes, July no, for both"


@case
def t_a_winter_pinned_in_july_snows():
    g = world(month=7, mcm={"seasons_zone/main/mode": "winter"})
    assert g.sotz_api.season().snow > 0, "the pin should bring snow"
    assert snowing(g) is True
    assert snowing(world(month=7)) is False, "control: July without the pin"
    return "the pin, not the date"


@case
def t_inverno_s_own_off_stays_off():
    g = world(month=1, mcm={"project_inverno/enable_snowfall": False})
    assert snowing(g) is False
    g = world(version="1.09", month=1, hour=15.0, observed=FROST_DAY,
              mcm={"project_inverno/enable_inverno_mechanics": False})
    assert option(g, "enable_inverno_mechanics") is False
    return "an option turned off on INVERNO's page never comes back on"


@case
def t_when_seasons_can_t_say_inverno_s_own_values_stand():
    for version in ("update", "1.09"):
        g = world(version=version, month=7, hour=15.0, observed=None)
        g.sotz_api.season = g.sotz_api.temperature = lambda: None
        assert snowing(g) is True, version
        assert option(g, "enable_inverno_mechanics") is not False, version
        assert run(g)[0] == -25.0, version
    c = world(month=7)
    assert snowing(c) is False, "control: July, when it can say"
    return "no season or temperature: INVERNO as it ships"


@case
def t_either_switch_off_leaves_inverno_as_it_ships():
    for path in ("seasons_zone/main/enabled", "seasons_zone/main/inverno"):
        g = world(month=7, hour=15.0, mcm={path: False})
        assert snowing(g) is True, path
        assert run(g)[0] == -25.0, path
        g = world(version="1.09", month=9, hour=5.0, observed=MILD_DAY, mcm={path: False})
        assert option(g, "enable_inverno_mechanics") is not False, path
    return "the master switch and the INVERNO switch"


@case
def t_nothing_without_inverno():
    g = world(inverno=False, month=1)
    assert g.sotz_inverno.present() is False
    return "loads and stays out of the way"


@case
def t_1_09_11_snows_in_the_winters_only():
    assert drawn(world(version="1.09.11", month=1)) == ALL
    july = drawn(world(version="1.09.11", month=7))
    assert july == [], july
    c = drawn(world(version="1.09.11", bridge=False, month=7))
    assert c == ALL, "control: 1.09.11 snows in July: %s" % c
    return "July draws nothing, not even a clear sky's fog and drift"


@case
def t_1_09_11_holds_a_clear_sky_out_of_season():
    g = world(version="1.09.11", month=7)
    s = g.inverno_snowfall_system
    s.target_weather_state = s.current_weather_state = s.STATE_SNOW    # a winter save, in July
    drawn(g)
    assert s.target_weather_state == s.current_weather_state == s.STATE_CLEAR
    c = world(version="1.09.11", bridge=False, month=7)
    drawn(c)
    assert c.inverno_snowfall_system.target_weather_state == c.inverno_snowfall_system.STATE_SNOW, \
        "control: its roll brings snow"
    return "so a winter starts from a clear sky"


@case
def t_1_09_11_held_without_its_options_file():
    g = world(version="1.09.11", month=7, options=False)
    assert g.sotz_inverno.present() is False
    assert drawn(g) == []
    assert drawn(world(version="1.09.11", month=1, options=False)) == ALL
    c = drawn(world(version="1.09.11", bridge=False, month=7, options=False))
    assert c == ALL, "control: %s" % c
    return "a later INVERNO without project_inverno_mcm still snows in winter only"


@case
def t_1_09_11_its_own_switches_hold():
    off = drawn(world(version="1.09.11", month=1, mcm={"project_inverno/enable_snowfall": False}))
    assert off == [], off
    fog = drawn(world(version="1.09.11", month=1, mcm={"project_inverno/enable_fog": False}))
    assert fog == ["drift", "snow"], fog
    both = {"project_inverno/enable_snowfall": False, "project_inverno/enable_fog": False}
    c = drawn(world(version="1.09.11", bridge=False, month=1, mcm=both))
    assert c == ALL, "control: 1.09.11 itself ignores both: %s" % c
    return "snowfall off draws nothing; fog off, snow without fog"


@case
def t_an_option_inverno_lacks_is_asked_for_once():
    asked = []
    clock = [0]

    def played(values, frames=300):
        g = world(version="december", month=1)
        g.time_global = lambda: clock[0]

        def get(path):
            asked.append(str(path))
            return values.get(str(path))
        g.ui_mcm.get = get
        for _ in range(frames):
            clock[0] += 16
            g.inverno_snowfall_system.actor_on_update()
        return g
    played({"project_inverno/enable_snowfall": True})
    fog = asked.count("project_inverno/enable_fog")
    assert fog == 1, "%d asks for a fog option that isn't there, in 300 frames" % fog
    del asked[:]
    values = {"project_inverno/enable_snowfall": True, "project_inverno/enable_fog": True}
    g = played(values)
    fog = asked.count("project_inverno/enable_fog")
    assert 2 <= fog <= 6, "control: one that is there, once a second: %d" % fog
    assert drawn(g) == ALL, drawn(g)
    values["project_inverno/enable_fog"] = False
    clock[0] += 1100
    assert drawn(g) == ["drift", "snow"], "turned off in play: %s" % drawn(g)
    return "MCM logs each ask for a missing one; the others still hold within a second"


@case
def t_1_09_11_its_manual_key_draws_nothing_in_july():
    g = world(version="1.09.11", month=7, twin=True)
    g.inverno_snowfall_system.toggle_next_weather_state()
    assert g.inverno_snowfall_system.is_manual_weather is not True, "the key should do nothing"
    g.Inverno_snowfall_system.toggle_next_weather_state()
    assert drawn(g, frames=1) == []
    assert drawn(g, frames=1, name="Inverno_snowfall_system") == []
    c = world(version="1.09.11", bridge=False, month=7, twin=True)
    c.Inverno_snowfall_system.toggle_next_weather_state()
    assert drawn(c, frames=1, name="Inverno_snowfall_system") == ALL, \
        "control: nothing stops the second copy's particles"
    return "in both copies of its file"


@case
def t_1_09_11_a_winter_pinned_in_july_snows():
    g = world(version="1.09.11", month=7, mcm={"seasons_zone/main/mode": "winter"})
    assert drawn(g) == ALL
    return "the pin, not the date"


@case
def t_1_09_11_keeps_the_players_pick_through_a_summer():
    g = world(version="1.09.11", month=7, mcm={"seasons_zone/main/mode": "winter"})
    s = g.inverno_snowfall_system
    s.toggle_next_weather_state()
    assert s.is_manual_weather is True and drawn(g) == ALL, "the pinned winter takes the key"
    g.ui_mcm.get = lambda p: None                   # the pin comes off: July again
    g.time_global = lambda: 60000
    assert drawn(g) == [], "nothing drawn in July"
    assert s.is_manual_weather is True and s.target_weather_state == s.STATE_SNOW, \
        "the sky picked with INVERNO's key should stay picked"
    g.ui_mcm.get = lambda p: {"seasons_zone/main/mode": "winter"}.get(str(p))
    g.time_global = lambda: 120000
    assert drawn(g) == ALL, "winter again"
    return "held out of season, back as picked in winter"


@case
def t_1_09_11_as_it_ships_when_switched_off_or_unsure():
    for path in ("seasons_zone/main/enabled", "seasons_zone/main/inverno"):
        assert drawn(world(version="1.09.11", month=7, mcm={path: False})) == ALL, path
    g = world(version="1.09.11", month=7, observed=None)
    g.sotz_api.season = lambda: None
    assert drawn(g) == ALL, "no season"
    return "either switch off, or no season to go by"


# The Season Preset (INVERNO's mechanics update, November 2026). The player's own pick on
# INVERNO's page is autumn (2) throughout, so a value that isn't 2 is this mod's.
OWN_PICK = {"project_inverno/season_mode": 2}
YEAR = [((1, 15), "winter_snow", 1), ((3, 20), "late_winter", 1), ((4, 25), "spring", 3),
        ((7, 15), "summer", 4), ((10, 10), "autumn", 2), ((11, 15), "winter", 1)]


@case
def t_the_preset_follows_the_year():
    for (month, day), key, want in YEAR:
        g = world(version="preset", month=month, day=day, mcm=OWN_PICK)
        assert g.sotz_api.season().key == key, (month, day, g.sotz_api.season().key)
        assert option(g, "season_mode") == want, (key, option(g, "season_mode"), want)
    for (month, day), key, _ in YEAR:
        c = world(version="preset", bridge=False, month=month, day=day, mcm=OWN_PICK)
        assert option(c, "season_mode") == 2, "control: the player's pick, %s" % key
    return "deep and late winter 1, spring 3, summer 4, autumn 2, winter 1"


@case
def t_a_pinned_summer_in_january_sets_summer():
    mcm = dict(OWN_PICK, **{"seasons_zone/main/mode": "summer"})
    g = world(version="preset", month=1, mcm=mcm)
    assert option(g, "season_mode") == 4, option(g, "season_mode")
    assert option(world(version="preset", month=1, mcm=OWN_PICK), "season_mode") == 1, \
        "control: January without the pin"
    return "the pin, not the date"


@case
def t_the_players_preset_stands_when_let_go():
    for path in ("seasons_zone/main/enabled", "seasons_zone/main/inverno"):
        g = world(version="preset", month=7, mcm=dict(OWN_PICK, **{path: False}))
        assert option(g, "season_mode") == 2, (path, option(g, "season_mode"))
    g = world(version="preset", month=7, mcm=OWN_PICK)
    g.sotz_api.season = lambda: None
    assert option(g, "season_mode") == 2, "no season to go by"
    assert option(world(version="preset", month=7, mcm=OWN_PICK), "season_mode") == 4, \
        "control: July with both switches on"
    return "either switch off, or no season: the pick on INVERNO's page"


@case
def t_a_season_of_the_players_own():
    snowy = world(version="preset", month=7, mcm=OWN_PICK, season='{key = "frostfall", snow = 0.5}')
    assert option(snowy, "season_mode") == 1, option(snowy, "season_mode")
    mild = world(version="preset", month=7, mcm=OWN_PICK, season='{key = "monsoon", snow = 0}')
    assert option(mild, "season_mode") == 2, option(mild, "season_mode")
    c = world(version="preset", bridge=False, month=7, mcm=OWN_PICK,
              season='{key = "frostfall", snow = 0.5}')
    assert option(c, "season_mode") == 2, "control: the player's pick"
    return "with snow it's winter; without, the player's pick"


@case
def t_seasons_temperature_still_wins_over_the_preset():
    g = world(version="preset", month=9, day=15, hour=5.0, observed=MILD_DAY, mcm=OWN_PICK)
    temp, _ = run(g)
    assert temp == celsius_now(g) and temp != 3.0, (temp, celsius_now(g))
    c = world(version="preset", bridge=False, month=9, day=15, hour=5.0, observed=MILD_DAY,
              mcm=OWN_PICK)
    assert run(c)[0] == 3.0, "control: the autumn preset's own roll"
    return "%.1f C from the real weather, not the preset's 3 C" % temp


@case
def t_without_a_temperature_inverno_rolls_for_seasons_season():
    g = world(version="preset", month=7, hour=15.0, observed=None, mcm=OWN_PICK)
    g.sotz_api.temperature = lambda: None
    assert run(g)[0] == 20.0, "summer's roll"
    c = world(version="preset", bridge=False, month=7, hour=15.0, observed=None, mcm=OWN_PICK)
    assert run(c)[0] == 3.0, "control: the player's autumn"
    return "summer's own range in July"


# INVERNO's December build: every answer goes by get_effective_season(), always 4 as it ships
DECEMBER_YEAR = [((1, 15), "winter_snow", 4), ((3, 20), "late_winter", 3), ((4, 25), "spring", 5),
                 ((7, 15), "summer", 1), ((10, 10), "autumn", 2), ((11, 15), "winter", 4)]


def hooks(g):
    """What INVERNO's December weather hooks make of now: the season, the rain left after a
    weather is picked, and the day's length."""
    w = g.inverno_weather_hooks
    w.select_weather()
    season = w.get_active_season()             # the hooks keep only the first answer
    if isinstance(season, tuple):
        season = season[0]
    return season, w.rain, tuple(w.get_seasonal_daylight_bounds())


@case
def t_the_december_build_goes_by_seasons_season():
    for (month, day), key, want in DECEMBER_YEAR:
        g = world(version="december", month=month, day=day)
        assert g.sotz_api.season().key == key, (month, day, g.sotz_api.season().key)
        got = g.inverno_freezing_mechanic.get_effective_season()
        assert got == (want, 0.0, want), (key, got)
        assert hooks(g)[0] == want, (key, hooks(g))
    for (month, day), key, _ in DECEMBER_YEAR:
        c = world(version="december", bridge=False, month=month, day=day)
        assert hooks(c)[0] == 4, "control: as it ships, %s" % key
    return "summer 1, autumn 2, the thaw 3, the winters 4, spring 5"


@case
def t_the_december_build_rains_and_has_long_days_in_summer():
    g = world(version="december", month=7, hour=15.0)
    season, rain, day = hooks(g)
    assert (season, rain, day) == (1, 0.7, (5.5, 21.5)), (season, rain, day)
    w = world(version="december", month=1, hour=15.0)
    assert hooks(w)[1:] == (0.0, (8.0, 17.0)), "January: dry, short days %r" % (hooks(w),)
    c = world(version="december", bridge=False, month=7, hour=15.0)
    assert hooks(c)[1:] == (0.0, (8.0, 17.0)), "control: a winter July %r" % (hooks(c),)
    return "July rains, 05:30-21:30; January dry, 08:00-17:00"


@case
def t_the_december_build_in_the_thaw_is_cold_only_below_freezing():
    g = world(version="december", month=3, day=20, hour=15.0, observed=MILD_DAY)
    run(g)
    assert hooks(g)[:2] == (3, 0.7), "a mild thaw day rains %r" % (hooks(g),)
    f = world(version="december", month=3, day=20, hour=5.0, observed=COLD_SNAP)
    run(f)
    assert hooks(f)[:2] == (3, 0.0), "a cold snap in the thaw: snow, not rain %r" % (hooks(f),)
    return "by the temperature this mod sets"


@case
def t_a_season_of_the_players_own_on_the_december_build():
    snowy = world(version="december", month=7, season='{key = "frostfall", snow = 0.5}')
    assert snowy.inverno_freezing_mechanic.get_effective_season() == (4, 0.0, 4)
    mild = world(version="december", month=7, season='{key = "monsoon", snow = 0}')
    assert mild.inverno_freezing_mechanic.get_effective_season() == (5, 0.0, 5)
    return "with snow 4; without, 5"


# INVERNO 1.11's look in each season: (green leaves, spring's fresh ones, dry weathers)
FULL_YEAR = [((1, 15), "winter_snow", (False, False, True)),
             ((3, 20), "late_winter", (False, False, True)),
             ((4, 25), "spring", (True, True, False)),
             ((7, 15), "summer", (True, False, False)),
             ((10, 10), "autumn", (False, False, False)),
             ((11, 15), "winter", (False, False, True))]


def look(g):
    tint, _, _, winter = g.inverno_season_flora.colors()
    return tint == 0, winter < 0, g.inverno_season_flora.dry_weathers()


@case
def t_1_11_wears_seasons_season():
    for (month, day), key, want in FULL_YEAR:
        g = world(version="1.11", month=month, day=day)
        assert g.sotz_api.season().key == key, (month, day, g.sotz_api.season().key)
        assert look(g) == want, (key, look(g), want)
    for (month, day), key, _ in FULL_YEAR:
        c = world(version="1.11", bridge=False, month=month, day=day)
        assert look(c) == (False, False, True), "control: its own late autumn, %s" % key
    return "green in spring and summer, brown in autumn and the thaw, and autumn still rains"


@case
def t_1_11_sets_its_picture_when_the_season_turns():
    pin = {"seasons_zone/main/mode": "summer"}
    g = world(version="1.11", month=1)
    g.ui_mcm.get = lambda p: pin.get(str(p))
    pic = g.inverno_season_grading
    run(g)
    assert (pic.picture, pic.times) == (1, 1), (pic.picture, pic.times)
    for n, (key, want) in enumerate([("autumn", 2), ("winter_snow", 4), ("spring", 5)]):
        pin["seasons_zone/main/mode"] = key
        g.time_global = lambda n=n: 60000 * (n + 1)
        run(g)
        assert (pic.picture, pic.times) == (want, n + 2), (key, pic.picture, pic.times)
    off = world(version="1.11", month=7, mcm={"project_inverno/enable_season_grading": False})
    run(off)
    assert off.inverno_season_grading.picture is None, "off on INVERNO's page stays off"
    c = world(version="1.11", bridge=False, month=7)
    run(c)
    assert c.inverno_season_grading.picture == 3, "control: its own late autumn"
    return "once for each season, without a reload"


@case
def t_1_11_goes_by_its_own_calendar_when_let_go():
    for path in ("seasons_zone/main/enabled", "seasons_zone/main/inverno"):
        g = world(version="1.11", month=7, mcm={path: False})
        assert g.inverno_freezing_mechanic.get_effective_season() == (3, 0.25, 4), path
    assert look(world(version="1.11", month=7))[0], "control: July, both on"
    return "either switch off: 1.11's own season, and how far its change has got"


@case
def t_a_season_of_the_players_own_on_1_11():
    mild = world(version="1.11", month=1, season='{key = "monsoon", snow = 0}')
    assert look(mild) == (True, True, False), look(mild)
    snowy = world(version="1.11", month=7, season='{key = "frostfall", snow = 0.5}')
    assert look(snowy) == (False, False, True), look(snowy)
    return "with snow it's winter; without, green, and it rains"


@case
def t_the_december_build_as_it_ships_when_switched_off_or_unsure():
    for path in ("seasons_zone/main/enabled", "seasons_zone/main/inverno"):
        g = world(version="december", month=7, mcm={path: False})
        assert hooks(g)[0] == 4, (path, hooks(g))
    g = world(version="december", month=7)
    g.sotz_api.season = lambda: None
    assert hooks(g)[0] == 4, "no season to go by"
    assert hooks(world(version="december", month=7))[0] == 1, "control: July, both on"
    p = world(version="preset", month=7)
    assert p.inverno_freezing_mechanic.get_effective_season is None, \
        "a build without it gets none"
    return "either switch off, or no season: winter, as it ships; no answer added elsewhere"


@case
def t_no_sky_in_the_game_moves_what_inverno_reads():
    """-9 C out there is not cold enough for INVERNO's rule, and a storm in the game doesn't
    make it so; -10 is, under a clear sky."""
    def day(low):
        return {"high": low + 6.0, "low": low, "cycle": "clear", "date": ta._pinned(1, 15),
                "place": "Chornobyl"}
    for sky in ("clear", "rain", "storm"):
        got = run(world(version="december", hour=5.0, cycle=sky, observed=day(-9.0)))
        assert got == (-9.0, 0.0), (sky, got)
        got = run(world(version="december", hour=5.0, cycle=sky, observed=day(-10.0)))
        assert got[0] == -10.0 and got[1] > 0, "control: %s %r" % (sky, got)
    return "-9 is -9 in a storm, and nobody freezes; at -10 the cold bites"


@case
def t_one_snowfall_beside_the_older_addon():
    """With the older snowfall addon in too, INVERNO's own snow holds off; without it, or on
    1.11, whose snow settles, it falls."""
    g = world(version="december", month=1, older=True)
    assert drawn(g) == [] and option(g, "enable_snowfall") is False, drawn(g)
    g.inverno_snowfall_system.toggle_next_weather_state()
    assert drawn(g) == [], "its key: %r" % drawn(g)
    assert drawn(world(version="december", month=1)) == ALL, "control: alone"
    full = world(version="1.11", month=1, older=True)
    assert drawn(full) == ALL and option(full, "enable_snowfall") is not False, drawn(full)
    off = world(version="december", month=1, older=True, mcm={"seasons_zone/main/inverno": False})
    assert drawn(off) == ALL, "control: this mod's switch off"
    return "none beside it; INVERNO's own alone, on 1.11, and when let go"


def thermometer(g, trend="neutral"):
    g.inverno_hud.update_universal_hud_metrics(trend)
    return g.inverno_hud.drawn


@case
def t_the_thermometer_comes_and_goes_with_the_frost():
    """The winter-only build's reading: on the screen on a day that freezes and while still
    cold, gone on a mild one, back with INVERNO's key, and the player's own pick, which the
    save keeps, is never changed."""
    def visible(g):
        return g.inverno_freezing_mechanic.inverno_hud_visible
    cold = world(version="december", month=1, observed=FROST_DAY, hour=15.0)
    assert thermometer(cold) is True, "a day that freezes, at +2"
    g = world(version="december", month=9, observed=MILD_DAY)
    assert thermometer(g) is False and visible(g) is True, (g.inverno_hud.drawn, visible(g))
    g.inverno_hud.key()
    assert thermometer(g) is True and thermometer(g) is True and visible(g) is True, "the key"
    g.inverno_hud.key()
    assert thermometer(g) is False and visible(g) is True, "the key again"
    g.inverno_freezing_mechanic.freeze_level = 0.3
    assert thermometer(g) is True, "still cold on a mild day"
    # hidden by the player in the winter: it stays so, and the key there is INVERNO's own
    cold.inverno_hud.key()
    assert thermometer(cold) is False and visible(cold) is False
    # the frost comes back after a mild spell in which the player had asked for it
    w = world(version="december", month=9, observed=MILD_DAY)
    thermometer(w)
    w.inverno_hud.key()
    assert thermometer(w) is True
    real = w.sotz_api.temperature
    w.sotz_api.temperature = w.load("return {frost = true, curve = {-5.0}, unit = 'C'}")
    assert thermometer(w) is True and visible(w) is True
    w.sotz_api.temperature = real
    assert thermometer(w) is False, "asked for in the last mild spell, not in this one"
    # controls: as it ships, let go, and 1.11
    assert thermometer(world(version="december", bridge=False, month=9, observed=MILD_DAY)) is True
    assert thermometer(world(version="december", month=9, observed=MILD_DAY,
                             mcm={"seasons_zone/main/inverno": False})) is True
    assert thermometer(world(version="1.11", month=9, observed=MILD_DAY)) is True
    return "up in the frost, gone when mild, INVERNO's key either way, the save's pick kept"


@case
def t_an_error_in_inverno_s_hud_leaves_the_pick():
    g = world(version="december", month=9, observed=MILD_DAY)
    g.inverno_hud.broken = True
    try:
        thermometer(g)
        raise SystemExit("the step's error was swallowed")
    except Exception as e:
        assert "hud" in str(e), e
    assert g.inverno_freezing_mechanic.inverno_hud_visible is True
    return "INVERNO's error is passed on, and what the save keeps is put back"


def main_page(with_inverno):
    lua, g = tcal.build(2026, 7, 1)
    if with_inverno:
        g.project_inverno_mcm = g.load_in(OPTIONS, "project_inverno_mcm", g)
    g.sotz_inverno = g.load_in(BRIDGE, "sotz_inverno", g)
    op = g.load_in(MCM, "zzz_seasons_of_the_zone_mcm", g).on_mcm_load()
    main = op.gr[1].gr
    return [main[i].id for i in range(1, len(main) + 1)]


@case
def t_the_switch_shows_only_with_inverno():
    assert "inverno" in main_page(True)
    assert "inverno" not in main_page(False)
    return "on MCM's Main page when INVERNO is installed"


if __name__ == "__main__":
    bad = 0
    for fn in CASES:
        name = fn.__name__[2:].replace("_", " ")
        try:
            print("  PASS  %-48s %s" % (name, fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-48s %s" % (name, e))
        except Exception as e:
            bad += 1
            print("  ERROR %-48s %s: %s" % (name, type(e).__name__, e))
    print("\n  %d/%d passed on %s" % (len(CASES) - bad, len(CASES), ta.LUA_NAME))
    sys.exit(1 if bad else 0)
