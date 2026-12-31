# The read API

Seasons of the Zone keeps a schedule the rest of the game does not: where the year is,
which days are marked, what the weather is about to do, and how long until the next
emission. `sotz_api.script` publishes that as a small read-only surface so other mods can
use it — on a wrist device, a HUD, a custom PDA page — without opening ours.

Everything else in the mod is internal and may be rearranged between versions. This file
is the contract.

## Calling it

X-Ray gives every `.script` file its own table and exposes it to other files under the
**file's** name. So:

```lua
local t = sotz_api.temperature()
local b = sotz_api.blowout()
```

never the bare function name. A bare `temperature()` resolves only inside `sotz_api`
itself and silently returns nil everywhere else.

## Guarantees

- **Pure reads.** Nothing here changes game state.
- **Nothing throws.** A missing manager, a missing mod, a save loaded before the world is
  up — all return `nil`, never an error. Consumers still need a nil check, not a `pcall`.
  With no level loaded (the main menu, or a level still loading) nothing reaches a manager
  or the level: `weather()` and `blowout()` are `nil`, and `temperature()` reads noon under
  no sky (`hour` 12, `cycle` nil, every number still there).
- **Cheap.** Every result is cached for 2 real seconds, so a device may call these once a
  frame.
- **No launcher needed.** Nothing here waits on `play.bat`. Started from MO2, a day it hasn't
  run for is answered from what it last left - the forecast it fetched reaches 16 days -
  and then from the place's climate, which the mod carries for Chornobyl and keeps for a
  place of the player's own. `temperature()` and `climate()` always have a number;
  `season()` always has a season.
- **`sotz_api.VERSION`** is an integer that only goes up, and only when an existing field
  changes meaning. New fields are added *without* a bump. Check `>=`, never `==`.

Current version: **1**.

---

## `temperature()`

```lua
{ low = -8, high = -2, now = -5, hour = 6.5, rising = true,
  band = "freezing", freezing = true, frost = true, thaw = false,
  curve = { … 24 hourly samples … },
  cycle = "cloudy", unit = "C", source = "observed", place = "Chornobyl" }
```

**The real world sets it.** The weather and the temperature are two systems, and the page
keeps them straight.

*Weather* — what is falling on you, how the light looks, when it turns — is Atmospherics'
alone. Nothing about Chornobyl's actual clouds touches the ribbon, the glyphs or the
barometer, because the sky the player is standing in is the game's.

*Temperature* comes from outside. Anomaly has no ambient temperature at all, so there is
nothing in game for an external reading to contradict, and `fetch_weather.py` supplies the
real day's high and low and the air at each of its hours - Chornobyl's, or those of the place
the player picked in `configure.bat` - from [Open-Meteo.com](https://open-meteo.com/) (CC BY
4.0; a mod that shows these numbers should credit it too). The game's 14:00 reads the real
14:00 of today, straight between one hour and the next, under any sky.

A day with no reading is modeled from the place's climate, which only knows the month. There
the in-game sky has its say: cloud squeezes the swing toward the mean, rain and storm drag the
whole day down. Up to 2.15.0 the sky moved a real day the same way, and the hours between its
high and low were modeled.

| field | |
|---|---|
| `low` / `high` / `now` | the day's low and high, and the air now; modeled, after the in-game sky moved them |
| `base_low` / `base_high` | the same before the sky moved them, so equal to `low` / `high` on a real day |
| `sky_shift` | the gap, in whole degrees: 0 on a real day, negative when the sky makes a modeled one colder |
| `source` | `observed` when a station reading was used, `model` when climate normals were |
| `date` | the day the reading is for, `YYYY-MM-DD`; nil when modeled |
| `fetched` | the day `play.bat` fetched it (2.0.0): `date` itself, or earlier when the day comes from the forecast it kept |
| `real_cycle` | the day's real sky, as a cycle name (`snow` among them); nil when modeled |
| `place` | where the reading is from; modeled, whose climate the model is. nil for the built-in Chornobyl normals. Since 2.0.0 it can be a place the player picked, not only Chornobyl. |

With no level loaded, `hour` is 12 and `cycle` is `nil`.

`curve` is the next 24 hours on the **game** clock, from now: today's real hours, and past
midnight the same day's again, since the game's day is shorter than the real one. A modeled
day, or a reading without its hours, has its minimum just before dawn and its maximum in
mid-afternoon, the rise compressed against the fall.

### The hooks

Temperature drives nothing in Anomaly, which is exactly what makes it useful to hang a mod
off - it is a free signal with no existing behavior to fight.

| field | meaning |
|---|---|
| `band` | `freezing` / `cold` / `mild` / `warm` / `hot`, for *now* |
| `freezing` | at or below zero at this moment |
| `frost` | the day's low is at or below zero |
| `thaw` | it froze **and** will rise above zero again |

`thaw` is the pair, not the freeze: a melt effect wants the day that goes under and comes
back, which a hard freeze never does.

The staging half publishes the day-scale ones as **periods**, so a mod can be scoped to
them exactly as it is scoped to a season - `when = ["freezing"]`, `["thaw"]`, `["heat"]`.
They overlay whatever season is running:

```
high  14.5  low   7.8  ->  ['autumn']
high  -2.0  low  -9.0  ->  ['autumn', 'freezing']
high   6.0  low  -3.0  ->  ['autumn', 'freezing', 'thaw']
high  31.0  low  19.0  ->  ['autumn', 'heat']
```

Every flag is decided in **Celsius before any unit conversion**: zero is a property of
water, not of the unit being read.

## `tomorrow()`

```lua
{ date = "2026-10-22", high = 9, low = -1, cycle = "rain", unit = "C", frost = true }
```

The real forecast for tomorrow: its date, high and low, sky, and whether the low is at or
below zero. `nil` when the fetched forecast doesn't reach it, and with MCM's calendar on the
game's clock, since the forecast is of the real date. There is no modeled tomorrow.

## `snow_depth()`

```lua
local cm = sotz_api.snow_depth()   -- 3.0
```

How deep the snow lies at the place now, in centimeters, whatever unit MCM shows (since the
version after 2.16.2). It is the real depth, from Open-Meteo like the temperature: the game's
14:00 reads the real 14:00 of today, straight between one hour and the next. For a mod that
draws lying snow, it says how much sticks. It has no say in whether it snows in the game.
Open-Meteo gives whole centimeters, so expect steps, and ease toward a new depth. The game's
day is shorter than the real one, so past midnight the same real day starts over: on a day it
snowed there, the depth falls from the evening's to the morning's with no thaw.

`0` is a reading: no snow lies there. `nil` means there is no depth to go by, so use the
season instead (`season().snow`):

- the file has none for today: no fetch yet, one from an earlier version, a forecast that has
  run out, or a day Open-Meteo doesn't have all 24 hours of;
- the season isn't the real calendar's: MCM's calendar is on the game's clock, or an MCM pin,
  the dice or a spell picked the season.

## `climate(month, day)`

```lua
{ high = -2, low = -8, unit = "C", place = nil }
```

What the climate is on any day of the year (2.0.0): the mean high and low, eased between
the months. The place's own normals when the player picked a place and they were fetched,
else Chornobyl's, which the mod carries - so it answers with no file at all, and never
needs `play.bat`. `place` is nil for Chornobyl's. nil for a day that doesn't exist.

## `season()`

```lua
{ key = "winter", label = "winter", title = "Winter", calendar = "summer",
  pinned = false, rolled = false,
  spell = { name = "Summer frost", first = "2026-07-14", last = "2026-07-15" },
  mix = { winter = 1, summer = 0, … }, snow = 0.6, date = "2026-07-14", clock = "real" }
```

The season the world runs now (2.0.0): the one the light and the weather follow. An MCM
pin's when the player pinned one, the dice's when they rolled another season at launch
(2.2.0), a spell's while it lasts, else the calendar's. `rolled` is true while the
season is the dice's; it lasts until the next launch through `play.bat`, whatever the date.
`calendar` is the calendar's own, as `calendar().season` gives it; `spell` is nil without
one, and with a pin or a roll. `mix` is the blend of the days either side of a turn,
summing to 1; `snow` how much snow the season has, 0 to 1. A cold- or heat-driven mod
keys off `key`, `mix` or `snow` rather than the calendar. `date` is the day the seasons
run on, and `clock` where it comes from: `"real"`, the real date, or `"game"`, the Zone's
own date by the game's clock when MCM puts the calendar on it (2.1.0).

## `weather()`

```lua
{ now = "storm", source = "plan",
  next = { cycle = "rain", at = "11:30", away_min = 90 },
  plan = { … up to six segments … } }
```

`source` is the weather scheduler.

**`"plan"`** is Atmospherics' day planner, which schedules 24 game hours ahead. `plan` lists
each change, so `at` is when it will happen. Repeats of the current cycle are skipped, so
`next` is always a real change. `away_min` is in game minutes.

Melancholy Weathers' plan is a `"plan"` too (2.15.0), but it is rolled a day at a time, at
04:00, so it comes with `known`, how far it reaches: the game minutes until the next one, and
the time of that. Past it nothing is planned yet, so an empty `plan` is settled weather only
until then. `away` is 0 when the plan is an old one, as it can be underground. With
Atmospherics `known` is `nil`.

```lua
known = { away = 480, at = "04:00" }
```

Under `"plan"`, `forecast` is the same day as the PDA page shows it by default: each change
as a forecaster would call it, with a rounded time, about one call in ten wrong (fewer as
the change gets close), and `chance`, the percent of such calls that come true.

```lua
forecast = { { at = "11:30", cycle = "rain", away = 90, chance = 95 },
             { at = "18:00", cycle = "cloudy", away = 480, chance = 90 }, … }
```

Use `forecast` to show the player what their PDA says. Use `plan` to act on the weather.

**`"stock"`** is the base game's scheduler, which GAMMA uses. It picks the next cycle at
random when the change happens, so `next` is `nil` and `plan` is empty. `window` gives when
the change will come, and `odds` the chance of each sky it can bring. The odds are exact:
the scheduler draws evenly from every sky but the current one, less those it has used up.

```lua
{ now = "storm", source = "stock", next = nil, plan = {},
  window = { lo = 120, hi = 240 },   -- changes in 2 to 4 game hours
  odds = { { cycle = "clear", chance = 0.25 }, { cycle = "rain", chance = 0.25 }, … } }
```

`now` is the sky the weather draws. The base game names its next cycle up to two game hours
before the sky turns to it, by way of an hour of `cloudy`. In that time `window` says when it
comes (`lo` and `hi` are the same), and `odds` holds that one cycle, with `chance = 1`.

Check `source` before treating an empty `plan` as settled weather: under `"stock"` it only
means the next cycle isn't known yet.

`nil` when there's no weather manager, or no level loaded.

Cycle names are `clear`, `partly`, `cloudy`, `foggy`, `rain`, and `storm` under both.
Melancholy Weathers' others are given as these: `cloudy_light` and `cloudy_dark` as `cloudy`,
`dream` as `clear`.

`falls` (2.7.1) is what the `rain` and `storm` cycles bring now, under both: `"rain"`,
`"snow"` while INVERNO's old snowfall addon snows in the winters, `"sleet"` (2.7.4) while it
snows and the weather still rains as well, or `"none"` when No Rain in Winter has taken
their rain out and nothing falls in its place. The cycle names don't change with it. The PDA
page reads it: a `rain` cycle shows as Snow, Sleet or Overcast, a `storm` as Snowstorm or
Sleet storm. INVERNO 1.09's own snowfall isn't tied to a cycle, so it never shows here.

`held` (2.11.0) is the sky this mod holds today, as `weather_hold()` gives it. `driver`
(2.11.0) is `"rtz"` while Real Time Zone sets the sky from the real weather, and `nil`
otherwise; on a held day it is `nil`, as RTZ stands aside.

## `weather_hold()`

(2.11.0) The sky this mod holds today, or `nil`: `"clear"` on a remembrance day and
`"storm"` on an anniversary, each while its MCM switch is on and the hold works (a storm
needs a storm cycle in the weathers). An add-on that sets the sky itself should leave it
alone while this is set. Real Time Zone does, through this mod. It reads no weather
manager, so it is cheap to call every frame.

## `[temperatures]` in `season_weather.ltx`

(Since 2.16.0) A line for each day in `[forecast]`: its date and the air at
00:00 to 23:00, in Celsius, on the place's own clock. `temperature()` reads today's. A day
Open-Meteo doesn't have all 24 hours of has no line.

```ini
[temperatures]
2026-12-24   = 3.5, 3.6, 3.5, … 24 in all
```

## `[snow_depth]` in `season_weather.ltx`

(Since the version after 2.16.2) The same for the snow lying there: a line for each day, with
its depth at 00:00 to 23:00 in centimeters. `snow_depth()` reads today's.

```ini
[snow_depth]
2027-01-10   = 1, 1, 2, … 24 in all
```

## `[hourly]` in `season_weather.ltx`

(2.11.0) `play.bat` writes the next 24 hours of the sky with the day's weather, on the PC's
clock: from the hour it fetched in, one line an hour, the hour (0-23) and the cycle
(`clear`, `partly`, `cloudy`, `foggy`, `rain`, `snow` or `storm`). Each hour is the place's
sky at that moment, so with the place in another time zone it is still the weather there
now. It is for add-ons that run the game's clock on real time, such as Real Time Zone; this
mod itself reads only the day. Read it with `ini_file("season_weather.ltx")`.

```ini
[hourly]
start        = 2026-10-21T14:00
14           = cloudy
15           = rain
```

`start` is the hour the lines begin, on the PC's clock. They cover the 24 hours from it, so
once those have passed they are a day old: read the day's `[forecast]` instead. The night
the clock goes back, its repeated hour has the first one's sky; the night it goes forward,
the hour it skips has no line. `play.bat` refetches only when the file is over 6 hours old,
and a launch without it, or without a connection, keeps the last hours.

## `blowout()`

```lua
{ tier = "coarse", standing = 240, need = 200, need_exact = 700, faction = "ecolog",
  emission = { band = "2 to 8 hours",   fraction = 0.21, alert = false },
  psi      = { band = "WITHIN 2 HOURS", fraction = 0.04, alert = true } }
```

At CLEARED, each part has `seconds` instead of `band`. With emissions or psi storms turned off
in the game's options, that part has neither, and its `alert` is false.

`nil` with no level loaded, or with the ecologist forecast turned off in MCM.

Resolution depends on the player's standing with the ecologists, or with the faction MCM
picks instead; `faction` says which: `"ecolog"`, `"csky"` or `"isg"`. See
[INTERFACE.md](INTERFACE.md#the-ecologist-forecast).

| `tier` | `seconds` | `band` | `fraction` |
|---|---|---|---|
| `locked` | nil | nil | nil |
| `coarse` | nil | `WITHIN 2 HOURS` / `2 to 8 hours` / `8 to 16 hours` / `ALL CLEAR` | bracket midpoint, 0–1 |
| `exact` | game seconds | nil | 0–1 |

The coarse brackets are **fixed hours, not a fraction of the period**. A relayed warning
is worth a window rather than a number, and "two to eight hours" has to mean two to eight
hours whatever the frequency slider says. Their `fraction` is the bracket's middle hour
over the period, as `exact`'s is its seconds over it, so it moves with the slider: "8 to
16 hours" is 0.50 of a 24-hour period and 0.25 of a 48-hour one. `ALL CLEAR` is the middle
of 16 hours to the period.

### `alert` — the one to hang a device off

Every part also carries `alert`: true when an emission is **within two hours** *and* the
player's tier is allowed to know. That is the moment the page stops forecasting and starts
warning — it is what makes the panel line strobe — and it is already gated, so a consumer
does not have to re-derive the threshold and drift out of step with the page when either
number moves.

```lua
local b = sotz_api.blowout()
if b and b.emission and b.emission.alert then
    -- get indoors. True at CLEARED under two hours, and at LIMITED when the bracket
    -- reads WITHIN 2 HOURS. Never true at CLASSIFIED, where a pulse would leak the one
    -- thing being withheld.
end
```

**Do not infer anything from a locked tier.** Showing nothing is the point; a consumer
that falls back to its own countdown defeats the gate.

**`fraction` is the field to drive a gauge, a bar or a pulse rate from.** It is 0 at the
event and 1 a full period away, needs no unit conversion, and stays correct when the player
moves the frequency slider.

## `calendar()`

```lua
{ season = "autumn", label = "autumn", today = "September 22, 2026",
  next = { label = "winter", days = 40 },
  marked = { kind = "memorial", key = "chernobyl" },
  on = { { kind = "own", name = "Hunter's moon", last = "2026-10-31" } } }
```

`today` is text to show, not to parse; since 2.0.0 it reads month first, as above.

`on` lists what is on today beside the season (2.2.0): `kind` is `own` (a season of the
player's own), `event`, `period` or `spell`, with the `name` configure.bat gave it;
`weather`, with `freezing`, `thaw` or `heat`; or `marked`, with the Zone's day's key. `last`
is its last day. It is the PDA's Now list, so a marked day whose MCM switches are all off
is not in it.

`season` is one of `spring`, `summer`, `autumn`, `winter`, `winter_snow` and
`late_winter` (new in 1.8.0); `label` is the name to show, such as "deep winter", or the
player's own name for the season (2.0.0). Treat an
unknown key as a season rather than an error, since the calendar can grow. A player's own
calendar (2.0.0) can turn seasons off and move their dates, so do not assume all six
occur, or when; `next` is nil when only one season is on. `season` is the calendar's: an
MCM pin, a spell that brings another season (2.0.0), or the dice (2.2.0) change the light
and the weather but not `season`. `season()` gives the one they follow.

`marked` is nil on ordinary days. `kind` is `memorial` or `anniversary`.

---

## Wearable Devices

The obvious consumer, and the one this API was shaped around.

### What is already free

If you run **Wearable Devices PDA Messages**, this mod's transmissions already reach the
Promin. That mod intercepts `news_manager.send_tip`, which is exactly what Seasons of the
Zone uses to send its remembrance and anniversary messages. Nothing to wire up.

### Why this mod ships no sensor

Wearable Devices gates sensors on the device tier: `wd_config.has_sensor(key)` reads
`active_tier.sensors[key]`, and `d_watch` / `d_vektor` construct their sensors directly
against their own configs. A new sensor key means editing those files, which would make
Seasons of the Zone a fork of Wearable Devices. It is not one, and a bridge that silently
did nothing would be worse than none.

So the bridge belongs in a **separate compat mod**, exactly as PDA Messages is separate.

### What a blowout sensor looks like

`wd_sensor_pulse` takes a `cfg` and returns a kernel with `update()` and `reset()`. The
pulse rate comes from `get_delay(fraction, min, max)` — a higher fraction means a faster
pulse, which is why `blowout()` publishes one.

```lua
-- in a compat mod, alongside a tier that declares sensors.blowout = true
local MIN_REPEAT, MAX_REPEAT = 120, 4000

local function sense()
    if not (sotz_api and sotz_api.VERSION and sotz_api.VERSION >= 1) then return nil end
    local b = sotz_api.blowout()
    if not (b and b.emission and b.emission.fraction) then return nil end   -- locked: silent
    -- near the event -> fraction near 0 -> we want the FASTEST pulse
    local urgency = 1.0 - b.emission.fraction
    if urgency < 0.5 then return nil end                     -- quiet: do not tick at all
    return { delay = wd_sensor_pulse.get_delay(urgency, MIN_REPEAT, MAX_REPEAT) }
end

function new(cfg)
    cfg.sense = sense
    return wd_sensor_pulse.new(cfg)
end
```

The device ticks slowly when an emission is a way off, faster as it closes, and says
nothing at all to a stalker the ecologists have not taken into their confidence.

`temperature()` and `weather()` need no sensor at all; they are values a page or a readout
can print directly.
