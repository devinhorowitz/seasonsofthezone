"""The guided setup configure.bat opens to, and the summary it opens to once there is one.

Each case drives the window in a scratch install, as a player would click through it,
and checks the file it saves the way the game reads it: season.py has to accept it.

  python _tools/test_guide.py
"""
import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import config_edit as ce                                        # noqa: E402
import guide                                                    # noqa: E402
import test_configure as tc                                     # noqa: E402

OFFLINE = dict(os.environ, SEASONS_OFFLINE="1")
CASES = []


def case(fn):
    CASES.append(fn)
    return fn


# The GAMMA example, for the scratch install: two mods it has installed, one it hasn't
EXAMPLE = {"seasons_of_the_zone_preset": 1, "shipped": True,
           "about": "The setup these tools were made on.",
           "mods": {"Winter Pack": {"when": ["winter", "winter_snow"],
                                    "above": "Grass Compat"},
                    "Map Pack": {"when": ["summer"], "above": "Lonely Mod"},
                    "Not Here": {"when": ["autumn"], "above": "Base Grass"}},
           "events": {}, "periods": {}}
CALENDARS = ("Polesia", "Meteorological", "Two seasons", "Southern hemisphere")
ENTRIES = "[customExecutables]\n1\\title=Anomaly (DX11-AVX)\n2\\title=Anomaly (DX11)\n"


def sandbox(d, config=None, example=True, play=True, mods=None):
    tc.install(d, config=config, mods=mods or tc.MODS)
    tc.with_mod(d)
    presets = os.path.join(d, "_tools", "presets")
    os.makedirs(presets)
    for name in CALENDARS:
        shutil.copy2(os.path.join(HERE, "presets", name + ".json"), presets)
    if example:
        io.open(os.path.join(presets, "GAMMA example.json"), "w",
                encoding="utf-8").write(json.dumps(example if isinstance(example, dict)
                                                   else EXAMPLE))
    if play:
        shutil.copy2(os.path.join(os.path.dirname(HERE), "play.bat"), d)
        io.open(os.path.join(d, "ModOrganizer.ini"), "a", encoding="utf-8").write(ENTRIES)


DRIVER = r"""
import sys, time
sys.path.insert(0, sys.argv[1])
sys.dont_write_bytecode = True
import tkinter as tk
from tkinter import messagebox
said = []
for f in ("showerror", "showinfo", "showwarning"):
    setattr(messagebox, f, lambda *a, _f=f, **k: said.append((_f, a[1] if len(a) > 1 else "")))
messagebox.askyesno = lambda *a, **k: True
messagebox.askyesnocancel = lambda *a, **k: False
import config_edit as ce
import configure as cf
import guide
root = tk.Tk()
root.withdraw()

def settle(n=10):
    for _ in range(n):
        root.update()
        time.sleep(0.01)

def widgets(w):
    for c in w.winfo_children():
        yield c
        yield from widgets(c)

def texts(w):
    out = []
    for c in widgets(w):
        try:
            out.append(str(c.cget("text")))
        except tk.TclError:
            pass
    return out

g = guide.Guide(root, ce.Calendar(), ce.Install())
settle()
"""


def drive(d, script):
    p = os.path.join(d, "drive.py")
    io.open(p, "w", encoding="utf-8").write(DRIVER + script + "\nroot.destroy()\n")
    r = subprocess.run([sys.executable, "-B", p, os.path.join(d, "_tools")], cwd=d,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=OFFLINE, timeout=180)
    return r.returncode, r.stdout + r.stderr


def table(d):
    ns = {}
    exec(tc.config(d) or "", ns)
    return ns


@case
def t_a_first_run_goes_through_the_steps():
    """No setup yet: the steps, starting from the GAMMA example with the mods it knows
    that are installed, then a calendar, the weather, a review, and a save the game
    accepts."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
print("MODE", g.mode, g.current())
opts = g.start_options()
print("OPTIONS", [k for k, _, _ in opts], g.default_start())
print("ABOUT", [a for k, _, a in opts if k == "default"][0])
g.next()
print("MODS", g.current(), sorted(g.cal.toggle))
print("WINTER", g.cal.toggle["Winter Pack"]["when"], g.cal.toggle["Winter Pack"]["above"])
g.next()
print("SEASONS", g.current(), g.cal_var.get())
g.cal_var.set("Two seasons")
g.pick_calendar()
g.next()
print("WEATHER", g.current(), g.where.get(), g.cal.place)
g.next()
print("REVIEW", g.current(), [r[0] for r in g.review_rows()])
print("TODAY", [t for t in texts(g.body) if t.startswith("Today is")])
g.next()
print("DONE", g.current(), bool(g.saved_lines), said)
print("PLAY", g.shortcut_status.cget("text"))
""")
        assert rc == 0, out
        assert "MODE steps start" in out, out
        assert "OPTIONS ['default', 'clean'] default" in out, out
        assert "set up for the 2 of 3 you have installed" in out, out
        assert "MODS mods ['Map Pack', 'Winter Pack']" in out, out
        assert "WINTER ['winter', 'winter_snow'] Grass Compat" in out, out
        assert "SEASONS seasons Polesia" in out and "WEATHER weather chornobyl None" in out, out
        assert "REVIEW review ['Seasonal mods', 'Seasons', 'Weather from']" in out, out
        assert "TODAY ['Today is" in out, out
        assert "DONE done True []" in out, out
        assert "PLAY ✓ MO2 has this entry" in out, out
        t = table(d)
        assert set(t["TOGGLE_MODS"]) == {"Winter Pack", "Map Pack"}, t["TOGGLE_MODS"]
        assert t["CALENDAR"] == {"summer": (5, 1), "winter_snow": (11, 15)}, t["CALENDAR"]
        tc.accepted(d)
    return ("the GAMMA example's 2 installed mods of 3, Two seasons, Chornobyl, reviewed and "
            "saved; season.py accepts it")


@case
def t_the_review_says_what_play_bat_does_with_mcm_s_choices():
    """The Review step's line for today read the calendar alone: an MCM pin, the texture
    switch off and a mod unchecked for the season were left out, and with every mod on it
    said "the other 0 off"."""
    import datetime
    sys.path.insert(0, HERE)
    import season
    here = season.season_for(datetime.date.today())
    other = "winter" if here != "winter" else "summer"
    two = ('TOGGLE_MODS = {"Map Pack": {"when": (%r,), "above": "Lonely Mod"},\n'
           '               "Winter Maps": {"when": (%r,), "above": "Map Pack"}}\n'
           % (here, other))
    one = 'TOGGLE_MODS = {"Map Pack": {"when": (%r,), "above": "Lonely Mod"}}\n' % here
    said = {}
    for label, config, mcm in (
            ("plain", two, ""), ("all", one, ""),
            ("pinned", two, "seasons_zone/main/mode = %s\n" % other),
            ("off", two, "seasons_zone/main/stage_textures = false\n"),
            ("held", two, "seasons_zone/%s/mod_map_pack = false\n" % here)):
        with tempfile.TemporaryDirectory() as d:
            sandbox(d, config=config)
            if mcm:
                ow = os.path.join(d, "overwrite", "gamedata", "configs")
                os.makedirs(ow)
                io.open(os.path.join(ow, "axr_options.ltx"), "w").write("[mcm]\n" + mcm)
            rc, out = drive(d, 'g.edit("review")\nsettle()\nprint("SAYS", [t for t in '
                               'texts(g.body) if t.startswith(("Today is", "Texture"))])\n')
            assert rc == 0, out
            said[label] = out.split("SAYS ", 1)[1].splitlines()[0]
    h, o = season.default_label(here), season.default_label(other)
    want = {
        "plain": "Today is %s. With this setup, play.bat has Map Pack on, and the other 1 off "
                 "until their seasons." % h,
        "all": "Today is %s. With this setup, play.bat has Map Pack on." % h,
        "pinned": "Today is %s, pinned in MCM. With this setup, play.bat has Winter Maps on, "
                  "and the other 1 off until their seasons." % o,
        "off": "Texture swapping is off in MCM, so play.bat keeps the 2 seasonal mods off. "
               "The seasonal atmosphere runs all the same.",
        "held": "Today is %s. With this setup, play.bat has the seasonal mod off until its "
                "season. Map Pack is unchecked in MCM for this season, so it stays off." % h}
    for k, text in want.items():
        assert said[k] == repr([text]), (k, said[k])
    return "a pin, the switch off, an uncheck and all on, each said as play.bat does it"


@case
def t_what_the_steps_change_survives_back_and_next():
    """Going back to Start and on again keeps what the later steps changed; a new choice
    there starts over from it."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
g.next()
g.check_mod("Map Pack", False)
print("DROPPED", sorted(g.cal.toggle))
g.back()
g.next()
print("KEPT", sorted(g.cal.toggle))
g.check_mod("Map Pack", True)
print("BACK", sorted(g.cal.toggle), g.cal.toggle["Map Pack"]["when"])
g.back()
g.start_choice = "clean"
g.next()
print("CLEAN", sorted(g.cal.toggle))
""")
        assert rc == 0, out
        assert "DROPPED ['Winter Pack']" in out and "KEPT ['Winter Pack']" in out, out
        assert "BACK ['Map Pack', 'Winter Pack'] ['summer']" in out, out
        assert "CLEAN []" in out, out
        assert tc.config(d) is None, "the steps wrote the file before Review"
    return "an unchecked mod stays unchecked through Back; a new start choice starts over"


@case
def t_a_mod_is_added_and_changed_from_its_dialog():
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
g.start_choice = "clean"
g.next()
dlg = guide.ModDialog(g)
dlg.query.set("lonely")
settle()
print("LISTED", dlg.shown)
dlg.list.selection_set(0)
dlg.vars["spring"].set(True)
dlg.vars["freezing"].set(True)
dlg.ok()
print("ADDED", g.cal.toggle["Lonely Mod"]["when"], repr(g.cal.toggle["Lonely Mod"]["above"]))
dlg = guide.ModDialog(g, "Lonely Mod")
for s in dlg.vars:
    dlg.vars[s].set(False)
dlg.ok()
print("EMPTY", said[-1])
dlg.win.destroy()
""")
        assert rc == 0, out
        assert "LISTED ['Lonely Mod']" in out, out
        assert "ADDED ['spring', 'freezing'] 'Base Grass'" in out, out
        assert "Check at least one season" in out, out
    return "found by a search, on in spring and on freezing days, placed for you"


@case
def t_the_seasons_step_holds_a_bad_calendar():
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
g.start_choice = "clean"
g.next(); g.next()
g.cal_var.set("own")
g.pick_calendar()
on, mon, day, runs = g.own_rows["winter"]
day.set("22")
g.own_edited()
print("BAD", g.seasons_bad, g.dial.text.cget("text") if g.dial.bsd else "no dial")
g.next()
print("STAYED", g.current(), said[-1][1][:40])
day.set("1")
g.own_edited()
g.name_vars["winter_snow"].set("The Long Cold")
g.names_on.set(True)
g.show_names()
g.names_edited()
print("NAMED", g.cal.names, g.seasons_bad, g.names_bad)
g.next()
print("ON", g.current())
""")
        assert rc == 0, out
        assert "BAD ['Winter would last 9 days" in out, out
        assert "STAYED seasons Fix the seasons first" in out, out
        assert "NAMED {'winter_snow': 'The Long Cold'} [] []" in out and "ON weather" in out, out
    return "a 9-day winter keeps the step, and the dial blank; fixed, and a name given, it goes on"


@case
def t_a_setup_of_the_look_or_of_mcm_alone_opens_to_the_summary():
    """A config with only MCM settings, LUTs, accents or KEEP_ORDER in it opened to the first
    run's steps, and Save at their end wrote it anew without them."""
    alone = {"mcm": 'MCM_SETTINGS = {"cold_system/winter": {"winter": True, "else": False}}',
             "luts": 'SEASON_LUTS = {"winter": ("Some LUT", "Warm", 40)}',
             "accents": "SEASON_ACCENTS = True", "keep_order": "KEEP_ORDER = True"}
    with tempfile.TemporaryDirectory() as d:
        for part, line in sorted(alone.items()):
            p = os.path.join(d, part + ".py")
            io.open(p, "w", encoding="utf-8").write("TOGGLE_MODS = {}\n" + line + "\n")
            cal = ce.Calendar(p)
            assert not cal.error and not cal.problems, (part, cal.error, cal.problems)
            assert guide.is_set_up(cal), "%s alone opens to the first run's steps" % part
        io.open(p, "w", encoding="utf-8").write("TOGGLE_MODS = {}\n")
        assert not guide.is_set_up(ce.Calendar(p)), "an empty config reads as set up"
    return "%s: each opens to the summary" % ", ".join(sorted(alone))


@case
def t_a_period_of_ones_own_is_what_runs_today():
    """PERIODS splits the year as the seasons do, and play.bat stages the period. The summary
    named the season instead, and the mods of the season play.bat had switched off."""
    today = datetime.date.today()
    start = today - datetime.timedelta(days=1)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "seasons_config.py")
        io.open(p, "w", encoding="utf-8").write(
            'PERIODS = {"mud_week": (%d, %d)}\nTOGGLE_MODS = {"Mud Pack": '
            '{"when": ("mud_week",), "above": "Grass Compat"}}\n' % (start.month, start.day))
        cal = ce.Calendar(p)
        prefs = {"mode": "auto", "off": {}, "stage_textures": True}
        kept, clock = guide.left_as_is, guide.season.clock_today
        guide.left_as_is, guide.season.clock_today = (lambda c: []), (lambda p: (today, None))
        try:
            now, on, held, why = guide.on_today(cal, prefs)
        finally:
            guide.left_as_is, guide.season.clock_today = kept, clock
    assert (now, on) == ("mud_week", ["Mud Pack"]), (now, on, held, why)
    return "the period, with its mod on"


@case
def t_the_summary_saves_one_part_at_a_time():
    """With a setup, the window opens to the summary; Change opens one step, and Save
    there writes only that."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        rc, out = drive(d, r"""
print("MODE", g.mode)
print("ROWS", [t for t in texts(g.body) if t.startswith(("1:", "Polesia", "Chornobyl"))])
g.edit("seasons")
g.cal_var.set("Meteorological")
g.pick_calendar()
g.save_edit()
print("BACK", g.mode, said[-1][0])
g.edit("mods")
g.check_mod("Winter Pack", False)
g.summary()
print("CANCELLED", sorted(g.cal.toggle))
""")
        assert rc == 0, out
        assert "MODE summary" in out, out
        assert "1: Winter Pack" in out, out
        assert "BACK summary showinfo" in out, out
        assert "CANCELLED ['Winter Pack']" in out, out
        t = table(d)
        assert t["CALENDAR"]["spring"] == (4, 1) and set(t["TOGGLE_MODS"]) == {"Winter Pack"}, t
        tc.accepted(d)
    return "opened to the summary; the calendar saved from its own step; a cancel kept nothing"


@case
def t_play_bat_s_entry_is_checked_and_set():
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        rc, out = drive(d, r"""
import installer
print("NOW", g.shortcut_combo.get(), "|", g.shortcut_status.cget("text"))
g.shortcut_combo.set("Anomaly (DX11)")
g.shortcut_combo.event_generate("<<ComboboxSelected>>")
settle()
print("SET", installer.read_shortcut(sys.argv[1] + "/../play.bat"), "|",
      g.shortcut_status.cget("text"))
""")
        assert rc == 0, out
        assert "NOW Anomaly (DX11-AVX) | ✓ MO2 has this entry" in out, out
        assert "SET Anomaly (DX11) | ✓ MO2 has this entry" in out, out
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, play=False)
        rc, out = drive(d, r"""
g.shortcut_row(g.body)
print("MISSING", g.shortcut_status.cget("text"))
""")
        assert rc == 0 and "MISSING play.bat isn't in your GAMMA folder" in out, out
    return "MO2's entry confirmed, another picked and written to play.bat; a missing play.bat said"


@case
def t_the_advanced_editor_is_a_button_away():
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        rc, out = drive(d, r"""
def close_it():
    tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
    print("EDITOR", [t.title() for t in tops], root.state())
    for t in tops:
        t.destroy()
root.after(600, close_it)
g.advanced()
print("AFTER", g.mode, root.state())
""")
        assert rc == 0, out
        assert "EDITOR ['Seasons of the Zone setup'] withdrawn" in out, out
        assert "AFTER summary normal" in out, out
    return "the tabbed editor opens in its own window, and the summary comes back after it"


@case
def t_luts_and_accents_open_the_editor_at_the_look_of_each_season():
    """The steps set no LUTs or accents: the seasons step says so, and its button opens the
    advanced editor on the Seasons tab, scrolled to them. Without Pillow the dial's note says
    when Save offers it: only for a calendar or names of your own."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
import builtins
import tkinter.ttk as ttk
apps, real_app = [], cf.App

def text_of(w):
    try:
        return str(w.cget("text"))
    except tk.TclError:
        return ""
def keep(*a, **k):
    apps.append(real_app(*a, **k))
    return apps[-1]
cf.App = keep
g.start_choice = "clean"
g.next(); g.next()
print("STEP", g.current())
button = [w for w in widgets(root) if text_of(w) == "LUTs and accents..."]
def check():
    app = apps[0]
    root.update()
    total = float(app.season_scroll.inner.winfo_reqheight())
    top, bottom = app.season_scroll.canvas.yview()
    print("EDITOR tab", app.tabs.index("current"),
          "seen", top <= app.look_box.winfo_y() / total <= bottom)
    for t in [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]:
        t.destroy()
root.after(800, check)
button[0].invoke()
print("AFTER", g.mode)
real_import = builtins.__import__
def no_pil(name, *a, **k):
    if name == "PIL" or name.startswith("PIL."):
        raise ImportError("blocked")
    return real_import(name, *a, **k)
builtins.__import__ = no_pil
view = guide.DialView(tk.Frame(root), tk, ttk)
builtins.__import__ = real_import
print("NOTE", view.text.cget("text"))
""")
        assert rc == 0, out
        assert "STEP seasons" in out and "EDITOR tab 1 seen True" in out, out
        assert "NOTE Showing the dial here needs Pillow, a Python package. Save offers to " \
            "install it once your calendar or names differ from the usual." in out, out
    return "one button to the editor's LUTs and accents, in view; the dial's note says when"


@case
def t_a_file_broken_meanwhile_is_said_not_summed_up():
    """seasons_config.py broken by hand while the window is open: the summary says so,
    rather than showing an empty setup as if it were the saved one."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        rc, out = drive(d, r"""
import io
io.open(ce.CONFIG, "w", encoding="utf-8").write("TOGGLE_MODS = {\n")
g.summary()
print("SAYS", [t for t in texts(g.body) if "can't be read now" in t][:1])
print("ROWS", [t for t in texts(g.body) if t == "Change..."])
""")
        assert rc == 0, out
        assert "SAYS [\"seasons_config.py can't be read now:" in out, out
        assert "ROWS []" in out, out
    return "the summary names the file and the line, and offers nothing to change"


@case
def t_the_weather_step_takes_a_place_found_or_given():
    """A place from the search, or by its coordinates; a bad latitude said and not taken;
    Next held until a place is picked; the credits beside what came from Open-Meteo."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        rc, out = drive(d, r"""
import fetch_weather
fetch_weather.search = lambda text, count=8: [
    {"name": "Kyiv", "lat": 50.4547, "lon": 30.5238, "where": "Kyiv City, Ukraine"}]
g.start_choice = "clean"
g.next(); g.next(); g.next()
g.where.set("elsewhere")
g.pick_where()
g.next()
print("HELD", g.current(), said[-1][1][:30])
print("CREDITS", "Places from Open-Meteo.com," in texts(g.page),
      any("Copernicus" in x for x in texts(g.page)))
g.query.set("Kyiv")
g.find_place()
for _ in range(100):
    settle(1)
    if g.found.size():
        break
g.use_found()
print("FOUND", g.cal.place)
g.lat.set("95"); g.lon.set("30"); g.named.set("Home")
g.use_coords()
print("BAD", g.found_msg.cget("text")[:40], g.cal.place["name"])
g.lat.set("48,85"); g.lon.set("2.35")
g.use_coords()
print("GIVEN", g.cal.place)
g.next()
print("ON", g.current())
""")
        assert rc == 0, out
        assert "HELD weather Pick a place from the search" in out, out
        assert "CREDITS True True" in out, out
        assert "FOUND {'name': 'Kyiv', 'lat': 50.4547, 'lon': 30.5238}" in out, out
        assert "BAD Lat must be the latitude in degrees, -90 Kyiv" in out, out
        assert "GIVEN {'name': 'Home', 'lat': 48.85, 'lon': 2.35}" in out, out
        assert "ON review" in out, out
    return "found by name, given by coordinates (a comma for the point too), 95 refused"


@case
def t_an_overlap_in_a_season_is_asked_not_picked():
    """A mod made seasonal where another seasonal mod on at the same time ships some of the
    same files: the player says whose the game uses, and that decides which one wins over
    the other."""
    got = {}
    for answer in (True, False):
        with tempfile.TemporaryDirectory() as d:
            sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                              '"above": "Grass Compat"}}\n')
            rc, out = drive(d, r"""
asked = []
def fake(g, name, other, n, seasons, parent=None):
    asked.append((name, other, n, seasons))
    return %s
guide.ask_winner = fake
g.edit("mods")
dlg = guide.ModDialog(g)
dlg.query.set("overlay")
settle()
dlg.list.selection_set(0)
dlg.vars["winter"].set(True)
dlg.ok()
print("ASKED", asked)
print("ABOVE", g.cal.toggle["Winter Overlay"]["above"], "|", g.cal.toggle["Winter Pack"]["above"])
""" % answer)
            assert rc == 0, out
            assert "ASKED [('Winter Overlay', 'Winter Pack', 1, 'winter')]" in out, out
            got[answer] = [l for l in out.splitlines() if l.startswith("ABOVE")][0]
    assert got[True] == "ABOVE Winter Pack | Grass Compat", got
    assert got[False].endswith("| Winter Overlay"), got
    return "asked whose files; Winter Overlay's puts it over Winter Pack, Winter Pack's the other way"


@case
def t_backing_out_of_the_overlap_questions_changes_nothing():
    """Two seasonal mods share files with the one being added. The first question answered
    the other mod's way, the second backed out of: nothing may have moved, in memory or in
    the file a save then writes."""
    config = ('TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), "above": "Grass Compat"},\n'
              '               "Base Grass": {"when": ("winter",), "above": "Lonely Mod"}}\n')
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=config)
        before = tc.config(d)
        rc, out = drive(d, r"""
answers = [False, None]
asked = []
def fake(g, name, other, n, seasons, parent=None):
    asked.append(other)
    return answers[len(asked) - 1]
guide.ask_winner = fake
g.edit("mods")
dlg = guide.ModDialog(g)
dlg.query.set("overlay")
settle()
dlg.list.selection_set(0)
dlg.vars["winter"].set(True)
dlg.ok()
dlg.win.destroy()
print("ASKED", asked)
print("TOGGLE", sorted((n, c["above"]) for n, c in g.cal.toggle.items()))
g.save_edit()
""")
        assert rc == 0, out
        assert "ASKED ['Winter Pack', 'Base Grass']" in out or \
            "ASKED ['Base Grass', 'Winter Pack']" in out, out
        assert "TOGGLE [('Base Grass', 'Lonely Mod'), ('Winter Pack', 'Grass Compat')]" in out, \
            out
        assert tc.config(d) == before, "a save after backing out changed the file"
    return "answered once, backed out of the second: nothing moved, and the file unchanged"


@case
def t_a_seasonal_mod_installs_from_its_archive():
    """The case this was made for: an archive in the GAMMA folder whose name says winter,
    an installer of two parts, and a fix file from its author. Found on the step, installed
    with one part and the fix, made seasonal in winter, set to win over the seasonal mod it
    recolors - then saved, and placed by season.py."""
    import test_mod_install as tm
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        top = "Winter Recolor 1.2"
        xml = tm.fomod_xml([("Parts", [tm.group_xml("Parts", "SelectAtLeastOne", [
            tm.plugin_xml("Grass", [("folder", "gamedata\\textures\\grass",
                                     "gamedata\\textures\\grass")]),
            tm.plugin_xml("Ground", [("folder", "gamedata\\textures\\terrain",
                                      "gamedata\\textures\\terrain")])])])])
        tm.make(os.path.join(d, "Winter Recolor 1.2.7z"), {
            top + "/fomod/ModuleConfig.xml": xml.encode("utf-8"),
            top + "/gamedata/textures/grass/a.dds": b"recolor a",
            top + "/gamedata/textures/grass/b.dds": b"recolor b",
            top + "/gamedata/textures/terrain/t.dds": b"recolor t"})
        io.open(os.path.join(d, "b.dds"), "wb").write(b"the author's fix")
        rc, out = drive(d, r"""
import os
from tkinter import filedialog
gamma = os.path.dirname(sys.argv[1])
filedialog.askopenfilename = lambda **k: os.path.join(gamma, "b.dds")
asked = []
guide.ask_winner = lambda g, name, other, n, seasons, parent=None: (
    asked.append((name, other, n, seasons)) or True)
g.edit("mods")
print("FOUND", [x for x in texts(g.page) if x.startswith("Winter Recolor")])
dlg = guide.InstallDialog(g, os.path.join(gamma, "Winter Recolor 1.2.7z"))
for _ in range(300):
    settle(1)
    if dlg.win is not None:
        break
print("GUESS", sorted(s for s, v in dlg.seasons.items() if v.get()))
dlg.name.set("Winter Recolor")
names = {p["id"]: p["name"] for p in dlg.pkg.fomod.plugins()}
for pid, (var, value) in dlg.chosen.items():
    if names[pid] == "Ground":
        var.set(False)
dlg.add_extra()
print("EXTRA", [(os.path.basename(a), b) for a, b in dlg.extra])
dlg.go()
for _ in range(600):
    settle(1)
    if "Winter Recolor" in g.cal.toggle:
        break
c = g.cal.toggle["Winter Recolor"]
print("SEASONAL", c["when"], c["above"], asked)
print("ROW", [x for x in texts(g.page) if x.startswith("new: ")])
g.save_edit()
print("SAVED", said[-1][0])
""")
        assert rc == 0, out
        assert "FOUND ['Winter Recolor 1.2.7z']" in out, out
        assert "GUESS ['late_winter', 'winter', 'winter_snow']" in out, out
        assert "EXTRA [('b.dds', 'gamedata/textures/grass/b.dds')]" in out, out
        assert ("SEASONAL ['winter', 'winter_snow', 'late_winter'] Winter Pack "
                "[('Winter Recolor', 'Winter Pack', 2, 'winter')]") in out, out
        assert "ROW [\"new: play.bat adds it to MO2's mod list\"]" in out, out
        assert "SAVED showinfo" in out, out
        mod = os.path.join(d, "mods", "Winter Recolor")
        grass = os.path.join(mod, "gamedata", "textures", "grass")
        assert open(os.path.join(grass, "b.dds"), "rb").read() == b"the author's fix"
        assert open(os.path.join(grass, "a.dds"), "rb").read() == b"recolor a"
        assert not os.path.exists(os.path.join(mod, "gamedata", "textures", "terrain"))
        assert os.path.isfile(os.path.join(mod, "meta.ini"))
        assert table(d)["TOGGLE_MODS"]["Winter Recolor"]["above"] == "Winter Pack"
        tc.accepted(d)
        rc, out = tc.run(d, "apply", "--dry-run", "--season", "winter", tool="season.py")
        assert rc == 0 and "Winter Recolor" in out, out
    return ("found, one part of two and the fix installed, winter guessed from its name, set "
            "over the mod it recolors; saved and placed")


@case
def t_inverno_is_set_up_from_its_archive():
    """The Seasonal mods step's button: INVERNO's archive in MO2's downloads folder is the
    one picked to start with; the dialog shows its three parts; Set up unpacks them, puts
    the two seasonal ones on the calendar, and a save writes them."""
    import test_inverno_setup as tis
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        tis.archive(os.path.join(d, "downloads", "Project INVERNO.7z"))
        rc, out = drive(d, r"""
import os
from tkinter import filedialog
gamma = os.path.dirname(sys.argv[1])
seen = {}
def pick(**k):
    seen.update(k)
    return os.path.join(k["initialdir"], k["initialfile"])
filedialog.askopenfilename = pick
guide.ask_winner = lambda *a, **k: True
made = []
real = guide.InvernoDialog
class Watched(real):
    def __init__(self, g, archive):
        made.append(self)
        real.__init__(self, g, archive)
guide.InvernoDialog = Watched
g.edit("mods")
print("BUTTON", "Set up INVERNO..." in texts(g.page))
g.pick_inverno()
print("PICKED", seen.get("initialfile"))
dlg = made[0]
for _ in range(300):
    settle(1)
    if dlg.win is not None:
        break
print("PARTS", [x for x in texts(dlg.win) if x.startswith("INVERNO ")])
dlg.go()
for _ in range(600):
    settle(1)
    if "INVERNO Snow Steps (seasonal)" in g.cal.toggle:
        break
print("SEASONAL", g.cal.toggle["INVERNO Winter (seasonal)"]["when"],
      g.cal.toggle["INVERNO Snow Steps (seasonal)"]["when"],
      "INVERNO (all year)" in g.cal.toggle)
g.save_edit()
print("SAVED", said[-1][0])
""")
        assert rc == 0, out
        assert "BUTTON True" in out and "PICKED Project INVERNO.7z" in out, out
        assert ("PARTS ['INVERNO (all year)', 'INVERNO Winter (seasonal)', "
                "'INVERNO Snow Steps (seasonal)']") in out, out
        assert ("SEASONAL ['winter', 'winter_snow', 'late_winter'] ['winter_snow'] False"
                in out), out
        assert "SAVED showinfo" in out, out
        for part in tis.inv.PARTS:
            assert os.path.isdir(os.path.join(d, "mods", part)), part
        t = table(d)["TOGGLE_MODS"]
        assert tis.inv.WINTER in t and tis.inv.STEPS in t and tis.inv.ALL_YEAR not in t, t
    return "picked from downloads, three parts shown, unpacked, the seasonal two saved"


def grass_fomod(d):
    """GRIP's and Homestead's shape: a pick-one group whose recommended option, "None",
    installs no files, beside a page that only says what the mod is, a pick-at-most-one
    group of two options that both install files, and the main files."""
    import test_mod_install as tm
    top = "Winter Grass 1.0"
    xml = tm.fomod_xml([("Options", [
        tm.group_xml("Intro", "SelectAny", [tm.plugin_xml("Read me", [])]),
        tm.group_xml("LOD", "SelectExactlyOne", [
            tm.plugin_xml("None", [], kind="Recommended"),
            tm.plugin_xml("Grass LOD", [("folder", "gamedata\\textures\\lod",
                                         "gamedata\\textures\\lod")])]),
        tm.group_xml("Extras", "SelectAtMostOne", [
            tm.plugin_xml("Bushes", [("file", "gamedata\\textures\\wg\\bush.dds", None)]),
            tm.plugin_xml("Rocks", [("file", "gamedata\\textures\\wg\\rock.dds", None)])]),
        tm.group_xml("Main", "SelectAll", [
            tm.plugin_xml("Grass", [("file", "gamedata\\textures\\wg\\grass.dds", None)])])])])
    return tm.make(os.path.join(d, top + ".7z"), {
        top + "/fomod/ModuleConfig.xml": xml.encode("utf-8"),
        top + "/gamedata/textures/lod/a.dds": b"lod a",
        top + "/gamedata/textures/wg/bush.dds": b"bush",
        top + "/gamedata/textures/wg/rock.dds": b"rock",
        top + "/gamedata/textures/wg/grass.dds": b"grass"})


OPEN_INSTALL = r"""
import os
gamma = os.path.dirname(sys.argv[1])
guide.ask_winner = lambda *a, **k: True
g.edit("mods")
dlg = guide.InstallDialog(g, os.path.join(gamma, "Winter Grass 1.0.7z"))
for _ in range(300):
    settle(1)
    if dlg.win is not None:
        break
dlg.name.set("Winter Grass")
names = {p["id"]: p["name"] for p in dlg.pkg.fomod.plugins()}
"""


@case
def t_an_option_that_installs_nothing_is_offered():
    """A pick-one group's "None" installs no files: it is shown, and checked as the
    installer recommends, so Install goes ahead. A pick-at-most-one group whose options all
    install files gets a none of its own. A group that installs nothing is left out."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        grass_fomod(d)
        rc, out = drive(d, OPEN_INSTALL + r"""
from tkinter import ttk
radios = [w for w in widgets(dlg.win) if isinstance(w, ttk.Radiobutton)]
print("RADIOS", [str(w.cget("text")) for w in radios])
print("INTRO", "Intro" in texts(dlg.win) or "Read me" in texts(dlg.win))
print("CHOICE", sorted(names[p] for p in dlg.choice()))
print("PROBLEMS", dlg.pkg.fomod.problems(dlg.choice()))
for pid, (var, value) in dlg.chosen.items():
    if names[pid] == "Rocks":
        var.set(value)
print("PICKED", sorted(names[p] for p in dlg.choice()))
radios[-1].invoke()
print("NONE AGAIN", sorted(names[p] for p in dlg.choice()))
dlg.go()
for _ in range(600):
    settle(1)
    if "Winter Grass" in g.cal.toggle:
        break
print("SAID", said)
print("SEASONAL", "Winter Grass" in g.cal.toggle)
""")
        assert rc == 0, out
        assert "RADIOS ['None', 'Grass LOD', 'Bushes', 'Rocks', 'None of these']" in out, out
        assert "INTRO False" in out, out
        assert "CHOICE ['Grass', 'None']" in out and "PROBLEMS []" in out, out
        assert "PICKED ['Grass', 'None', 'Rocks']" in out, out
        assert "NONE AGAIN ['Grass', 'None']" in out, out
        assert "SAID []" in out and "SEASONAL True" in out, out
        import test_mod_install as tm
        got = tm.on_disk(os.path.join(d, "mods", "Winter Grass"))
        assert got == ["gamedata/textures/wg/grass.dds", "meta.ini"], got
    return "GRIP's None shown and checked, installed as is; a none for at most one; no intro"


# install() held partway, until gate is set: it is running once going is
HOLD_INSTALL = r"""
import threading
import mod_install
going, gate, calls = threading.Event(), threading.Event(), []
real = mod_install.install

def held(pkg, name, chosen, extra, progress):
    calls.append(name)

    def wait(done, total):
        progress(done, total)
        if done:
            going.set()
            gate.wait(60)
    return real(pkg, name, chosen, extra, wait)

mod_install.install = held

def until(test, n=600):
    for _ in range(n):
        settle(1)
        if test():
            break

def alive(w):
    try:
        return bool(w.winfo_exists())
    except tk.TclError:
        return False

def press(w, key):
    # what `key` does in `w`: its binding, called as Tk calls it. The windows here are
    # hidden, and a hidden window gets no keys.
    script = w.bind(key)
    if script:
        w.tk.call(script.split("[", 1)[1].split()[0], "0", *["??"] * 18)
"""


@case
def t_closing_while_a_mod_installs_is_refused():
    """Closing the window, or the install dialog by Escape or its X, would cut the install
    off partway: each says why it can't yet and stays open, and the files on their way are
    not in mods\\ meanwhile. Once the mod is in, the window closes."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        grass_fomod(d)
        rc, out = drive(d, HOLD_INSTALL + OPEN_INSTALL + r"""
closed = []
root.destroy = lambda: closed.append("window")
dlg.go()
until(going.is_set)
g.close()
if alive(dlg.win):
    press(dlg.win, "<Escape>")
    settle()
if alive(dlg.win):
    x = dlg.win.protocol("WM_DELETE_WINDOW")     # the window's X: destroy, unless set
    root.tk.call(x) if x else dlg.win.destroy()
    settle()
print("CLOSED", closed, alive(dlg.win))
print("SAID", said)
print("MODS", [n for n in os.listdir(os.path.join(gamma, "mods")) if "Winter Grass" in n])
gate.set()
until(lambda: "Winter Grass" in g.cal.toggle)
g.close()
print("THEN", closed)
del root.destroy
""")
        assert rc == 0, out
        assert "CLOSED [] True" in out, out
        why = "A mod is still being installed. Close the window once it's done."
        assert "SAID [('showinfo', %r), ('showinfo', %r), ('showinfo', %r)]" % (
            why, why, why) in out, out
        assert "MODS []" in out and "THEN ['window']" in out, out
        assert not os.path.exists(os.path.join(d, "_seasons_installing")), os.listdir(d)
    return "the window, Escape and the dialog's X: each said why and stayed; closed once in"


@case
def t_enter_while_a_mod_installs_starts_no_second_one():
    """Enter presses Install: pressed again while the mod installs, it starts nothing, and
    nothing goes wrong when the install is done - nor when one ends refused with its dialog
    gone."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d)
        grass_fomod(d)
        rc, out = drive(d, HOLD_INSTALL + OPEN_INSTALL + r"""
dlg.go()
until(going.is_set)
press(dlg.win, "<Return>")
dlg.go()
settle()
gate.set()
until(lambda: "Winter Grass" in g.cal.toggle)
settle(100)
print("CALLS", calls, "SAID", said)
# another, whose name is taken by the time it is done, and its dialog destroyed meanwhile
dlg = guide.InstallDialog(g, os.path.join(gamma, "Winter Grass 1.0.7z"))
until(lambda: dlg.win is not None)
dlg.name.set("Winter Grass 2")
going.clear()
gate.clear()
dlg.go()
until(going.is_set)
os.makedirs(os.path.join(gamma, "mods", "Winter Grass 2"))
dlg.win.destroy()
gate.set()
until(lambda: g.installing is None)
settle(50)
print("GONE", calls[1:], "Winter Grass 2" in g.cal.toggle)
""")
        assert rc == 0, out
        assert "CALLS ['Winter Grass'] SAID []" in out, out
        assert "GONE ['Winter Grass 2'] False" in out, out
        assert "Error" not in out and "Traceback" not in out, out
    return "one install, no second; nothing said or raised once in, or once refused unseen"


@case
def t_making_a_mod_seasonal_says_what_is_at_stake():
    """Switching a mod off by season is safe for looks and sounds, and can leave a save
    needing a mod that adds locations, quest lines or items: said on the Seasonal mods step,
    in the dialog for a mod joining the rotation (not one already in it), in the advanced
    editor, and by configure.py add for a new seasonal mod only."""
    import configure as cf
    caution = cf.SWITCH_CAUTION
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n')
        rc, out = drive(d, r"""
caution = cf.SWITCH_CAUTION
g.edit("mods")
settle()
print("STEP", caution in texts(g.page))
new = guide.ModDialog(g)
settle()
print("NEW", caution in texts(new.win))
new.win.destroy()
old = guide.ModDialog(g, "Winter Pack")
settle()
print("OLD", caution in texts(old.win))
old.win.destroy()
app = cf.App(tk.Toplevel(root), g.cal, g.inst)
settle()
print("EDITOR", caution in texts(app.root))
""")
        assert rc == 0 and "STEP True" in out and "NEW True" in out and "OLD False" in out \
            and "EDITOR True" in out, out
        rc, out = tc.run(d, "add", "Lonely Mod", "--when", "winter")
        assert rc == 0 and "careful" in out and "quest lines or items" in out, out
        rc, out = tc.run(d, "add", "Lonely Mod", "--when", "summer")
        assert rc == 0 and "careful" not in out, out
    assert "textures, shaders, grass, weather" in caution and "locations" in caution
    return "on the step, for a new mod in the dialog and not an old one, in the editor, on add"


@case
def t_a_texture_set_s_missing_package_is_offered():
    """A texture set swapped from a .rar, on a machine without rarfile or a tool to unpack it:
    the step says which, offers the package, and is drawn again once it is in."""
    cfg = ('LAYOUT = {"Base Grass": {"archive": "Grass Sets.rar", "options": '
           '{"summer": ["Summer"], "winter": ["Winter"]}}}\n')
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=cfg)
        os.makedirs(os.path.join(d, "downloads"))
        io.open(os.path.join(d, "downloads", "Grass Sets.rar"), "wb").write(b"not read")
        rc, out = drive(d, r"""
import mod_install as mi
from tkinter import ttk
state = {"in": False}
mi.lacks = lambda path: (None, False) if state["in"] else ("rarfile", True)
asked = []
def pip(p):
    asked.append(p)
    state["in"] = True
    return True, "Successfully installed " + p
mi.pip_install = pip
g.edit("mods")
settle()
print("BEFORE", [t for t in texts(g.body) if "rarfile" in t or "7-Zip" in t])
[b for b in widgets(g.body) if isinstance(b, ttk.Button)
 and str(b.cget("text")) == "Install rarfile"][0].invoke()
settle(60)
print("ASKED", asked)
print("AFTER", [t for t in texts(g.body) if "rarfile" in t or "7-Zip" in t])
""")
        assert rc == 0, out
        assert ("BEFORE ['Swapping it needs rarfile, a Python package.', 'Install rarfile', "
                "'Swapping it also needs WinRAR or 7-Zip installed.']") in out, out
        assert "ASKED ['rarfile']" in out and "AFTER []" in out, out
    return "rarfile and the tool named; the package installed from its button; redrawn clean"


P = "configs/environment/ambients/presets/"
# ambient sound mods, highest in MO2 first: the generated soundscape, a pack over the source,
# a disabled pack and the source; then the usual scratch mods
SOUND_MODS = [
    ("Seasonal Soundscape", True, [P + "environment_field.ltx"]),
    ("Pack On Top", True, [P + "environment_field.ltx", P + "environment_forest.ltx",
                           P + "environment_new.ltx"]),
    ("Off Pack", False, [P + "environment_swamp.ltx"]),
    ("Old Ambience", True, [P + "environment_field.ltx", P + "environment_forest.ltx",
                            P + "environment_swamp.ltx"]),
] + tc.MODS
SHADOW = ('"Pack On Top" is above "Old Ambience" and wins 2 of its 3 ambient sound files, so '
          "the seasons don't reach those places.")
PICK_IT = "Pick it in the list to take the soundscape from it instead."
SOUND_DRIVER = r"""
from tkinter import ttk
g.edit("mods")
settle()
combo = g.sound_box
check = [c for c in widgets(g.body) if isinstance(c, ttk.Checkbutton)
         and str(c.cget("text")).startswith("Ambient sound follows")][0]
def note():
    return [t for t in texts(g.sound_note) if t]
def pick(name):
    combo.set(name)
    combo.event_generate("<<ComboboxSelected>>")
    settle()
print("SHOWN", list(combo.cget("values")), combo.get(), check.instate(["selected"]))
print("NOTE", note())
"""


@case
def t_the_soundscape_s_source_is_picked_in_the_window():
    """The ambient sound line lists the enabled mods with ambient sound files, highest in
    MO2 first (not a disabled one, nor the generated soundscape), on the source; a pack
    above it is named with what to do; picking that pack makes it the source. The box turns
    the soundscape off, with no note whatever is picked, and on again on the pick. Saved,
    season.py takes it."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='SOUND_SRC = "Old Ambience"\n', mods=SOUND_MODS)
        rc, out = drive(d, SOUND_DRIVER + r"""
pick("Pack On Top")
print("PICKED", g.cal.sound_src, note())
check.invoke()
settle()
pick("Old Ambience")
print("OFF", g.cal.sound_src, note())
check.invoke()
settle()
print("ON", g.cal.sound_src, note())
pick("Pack On Top")
print("FINAL", g.cal.sound_src)
g.save_edit()
print("SAVED", said[-1][0] if said else None)
""")
        assert rc == 0, out
        assert "SHOWN ['Pack On Top', 'Old Ambience'] Old Ambience True" in out, out
        assert "NOTE %r" % [SHADOW, PICK_IT] in out, out
        assert "PICKED Pack On Top []" in out, out
        assert "OFF None []" in out, out
        assert "ON Old Ambience %r" % [SHADOW, PICK_IT] in out, out
        assert "FINAL Pack On Top" in out, out
        assert "SAVED showinfo" in out, out
        assert table(d)["SOUND_SRC"] == "Pack On Top", table(d)
        tc.accepted(d)
    return ("two mods offered, highest first; the pack above named, then picked; off with no "
            "note, on again on the pick; saved and accepted")


@case
def t_with_no_source_the_highest_pack_is_offered():
    """No source in the setup or the example: the line still shows, off, on the highest
    enabled mod with ambient sound files; ticking it takes the soundscape from that one."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                          '"above": "Grass Compat"}}\n', mods=SOUND_MODS)
        rc, out = drive(d, SOUND_DRIVER + r"""
check.invoke()
settle()
print("TICKED", g.cal.sound_src, note())
""")
        assert rc == 0, out
        assert "SHOWN ['Pack On Top', 'Old Ambience'] Pack On Top False" in out, out
        assert "NOTE []" in out and "TICKED Pack On Top []" in out, out
    return "shown off on the pack on top; ticked, the soundscape comes from it"


@case
def t_a_source_that_can_t_be_one_says_so():
    """A source that is no enabled mod with ambient sound files, a disabled one here, stays
    in the list where the setup has it, said in red; picking one that can be clears that,
    and then what wins over the new pick is said."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config='SOUND_SRC = "Off Pack"\n', mods=SOUND_MODS)
        rc, out = drive(d, SOUND_DRIVER + r"""
pick("Old Ambience")
print("PICKED", g.cal.sound_src, note())
""")
        assert rc == 0, out
        assert "SHOWN ['Pack On Top', 'Old Ambience', 'Off Pack'] Off Pack True" in out, out
        assert "NOTE ['\"Off Pack\" is not an enabled mod with ambient sound files.']" in out, out
        assert "PICKED Old Ambience %r" % [SHADOW, PICK_IT] in out, out
    return "kept and said in red; a good pick clears it, then the pack above is named"


@case
def t_the_example_s_source_is_offered_only_when_it_can_be():
    """With no source in the setup, the GAMMA example's is the one offered, off, when it is
    an enabled mod with ambient sound files; when it isn't (disabled here), the highest one
    is offered instead of a pick that can't be one."""
    shown = {}
    for label, src in (("enabled", "Old Ambience"), ("disabled", "Off Pack")):
        with tempfile.TemporaryDirectory() as d:
            sandbox(d, config='TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), '
                              '"above": "Grass Compat"}}\n', mods=SOUND_MODS,
                    example=dict(EXAMPLE, sound_src=src))
            rc, out = drive(d, SOUND_DRIVER)
            assert rc == 0, out
            shown[label] = out.split("SHOWN ", 1)[1].splitlines()[0]
    assert shown["enabled"] == "['Pack On Top', 'Old Ambience'] Old Ambience False", shown
    assert shown["disabled"] == "['Pack On Top', 'Old Ambience'] Pack On Top False", shown
    return "the example's own when it can be one; the pack on top when it is disabled"


NO_RAIN = "No Rain in Winter (seasonal)"
WINTER_PACK = 'TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}}\n'
RAIN_SET_UP = ('TOGGLE_MODS = {"Winter Pack": {"when": ("winter",), "above": "Grass Compat"}, '
               '"%s": {"when": ("winter", "winter_snow"), "above": "Some Weathers"}}\n'
               % NO_RAIN)
W = "configs/environment/weathers/"
# a mod with two weathers, one that rains, at the top of MO2's list; then the usual mods
RAIN_MODS = [("Some Weathers", True, [W + "w_rain1.ltx", W + "w_clear1.ltx"])] + tc.MODS
RAIN1 = ("[00:00:00]\r\n        rain_density                     = 0.8\r\n\r\n"
         "[12:00:00]\r\n        rain_density                     = 0.5 ; heaviest\r\n")
CLEAR1 = "[00:00:00]\r\n        rain_density                     = 0\r\n"
ON_IN = "No Rain in Winter takes the rain out of the weathers in winter, deep winter."
RAIN_DRIVER = r"""
import os
import season
from tkinter import ttk
busy = []
season.running = lambda: list(busy)
def page():
    g.edit("mods")
    settle()
def box():
    found = [c for c in widgets(g.body) if isinstance(c, ttk.Checkbutton)
             and str(c.cget("text")).startswith("Snow, not rain")]
    return found[0] if found else None
def note():
    return [t for t in texts(g.rain_note) if t]
def listed():
    return [str(c.cget("text")) for c in widgets(g.body) if isinstance(c, ttk.Checkbutton)]
def built():
    p = os.path.join(season.MODS, "No Rain in Winter (seasonal)", "gamedata", "configs",
                     "environment", "weathers")
    return sorted(os.listdir(p)) if os.path.isdir(p) else None
page()
"""


def rainy(d, where=("mods", "Some Weathers")):
    """The scratch weathers: w_rain1 rains at both hours, w_clear1 doesn't."""
    w = os.path.join(d, *where + ("gamedata",) + tuple(W.strip("/").split("/")))
    os.makedirs(w, exist_ok=True)
    for f, text in (("w_rain1.ltx", RAIN1), ("w_clear1.ltx", CLEAR1)):
        io.open(os.path.join(w, f), "w", encoding="latin-1", newline="").write(text)


def made_in_mo2(d, then_on=()):
    """No Rain in Winter made, as configure.py rain --build makes it, and enabled at the top
    of MO2's list, as play.bat has it in a winter; `then_on`, mods off now that were on then."""
    sys.path.insert(0, HERE)
    import winter_rain
    p = os.path.join(d, "profiles", "Default", "modlist.txt")
    raw = io.open(p, encoding="utf-8", newline="").read()
    order = [(l[1:], l[0] == "+" or l[1:] in then_on)
             for l in raw.split("\r\n")[1:] if l[:1] in "+-" and l]
    winter_rain.build(os.path.join(d, "mods"), order)
    head, rest = raw.split("\r\n", 1)
    io.open(p, "w", encoding="utf-8", newline="").write(
        head + "\r\n+" + NO_RAIN + "\r\n" + rest)


def melancholy(d):
    """Melancholy Weathers' folder: a weather that rains, and the script that names it."""
    top = os.path.join(d, "mods", "Melancholy", "gamedata")
    for rel, text in ((W + "w_storm1.ltx", RAIN1),
                      ("scripts/level_weathers.script", "-- Melancholy Weathers scheduler\n")):
        p = os.path.join(top, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="latin-1", newline="").write(text)


def modlist_line(d):
    raw = io.open(os.path.join(d, "profiles", "Default", "modlist.txt"), encoding="utf-8").read()
    return [l for l in raw.splitlines() if l[1:] == NO_RAIN]


@case
def t_the_rain_box_says_melancholy_s_rain_stays():
    """Beside another rainy weather: said under the box while it is checked, and not copied.
    With only Melancholy's left, saving takes the old copies out and says so."""
    says = ("Melancholy Weathers' license allows no changed copies, so its 1 weather that rains "
            "is left as it is, and rains in the winters all the same.")
    theirs = ("Melancholy", True, [W + "w_storm1.ltx", "scripts/level_weathers.script"])
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=WINTER_PACK, mods=[theirs] + RAIN_MODS)
        rainy(d)
        melancholy(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
print("OFF", note())
box().invoke()
settle()
print("ON", note())
g.save_edit()
settle()
print("BUILT", built())
""")
        assert rc == 0 and "OFF []" in out, out
        assert "ON %r" % ["Saving makes it from the 1 weather that rains here.", says] in out, out
        assert "BUILT ['w_rain1.ltx']" in out, out
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=RAIN_SET_UP, mods=[theirs, ("Some Weathers", False, RAIN_MODS[0][2])]
                + tc.MODS)
        rainy(d)
        os.makedirs(os.path.join(d, "mods", NO_RAIN), exist_ok=True)
        made_in_mo2(d, ("Some Weathers",))
        melancholy(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
print("BEFORE", built())
g.save_edit()
settle()
print("SAVED", [l for l in g.saved_lines if "Melancholy" in l or "rain out" in l])
print("BUILT", built())
""")
        assert rc == 0 and "BEFORE ['w_rain1.ltx']" in out, out
        assert "SAVED %r" % [says] in out and "BUILT []" in out, out
    return "said while the box is checked, not copied; the last old copy out, and said"


@case
def t_the_rain_box_makes_no_rain_in_winter():
    """A weather that rains here: the Seasonal mods page has the rain box, unchecked.
    Checked, No Rain in Winter goes on the calendar for winter and deep winter, above the
    mod the weather comes from, out of the mods list and their count, with its own review
    row, and the note says saving makes it. Saved with MO2 closed: the copy has no rain, the
    dry weather has none, season.py takes the file, and the summary and the page say it is
    on."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=WINTER_PACK, mods=RAIN_MODS)
        rainy(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
print("BOX", box() is not None, box().instate(["selected"]), note())
box().invoke()
settle()
print("ENTRY", g.cal.toggle.get("No Rain in Winter (seasonal)"))
print("NOTE", note())
print("LISTED", "No Rain in Winter (seasonal)" in listed(), g.mods_count.cget("text"))
print("REVIEW", [r for r in g.review_rows() if r[0] in ("Seasonal mods", "Rain in the winters")])
g.save_edit()
settle()
print("SAVED", said[-1][0] if said else None, [l for l in g.saved_lines if "rain" in l])
print("BUILT", built())
print("SUMMARY", [t for t in texts(g.body) if t.startswith("No Rain in Winter")])
page()
print("AGAIN", box().instate(["selected"]), note())
""")
        assert rc == 0, out
        assert "BOX True False []" in out, out
        assert ("ENTRY {'when': ['winter', 'winter_snow'], 'above': 'Some Weathers', "
                "'extra': []}") in out, out
        assert "NOTE ['Saving makes it from the 1 weather that rains here.']" in out, out
        assert "LISTED False 1 seasonal mod checked." in out, out
        assert ("REVIEW [('Seasonal mods', '1: Winter Pack'), ('Rain in the winters', %r)]"
                % ON_IN) in out, out
        assert ("SAVED showinfo ['took the rain out of 1 weather (2 lines), in \"%s\"']"
                % NO_RAIN) in out, out
        assert "BUILT ['w_rain1.ltx']" in out, out
        assert "SUMMARY [%r]" % ON_IN in out, out
        assert "AGAIN True [%r]" % ON_IN in out, out
        copy = io.open(os.path.join(d, "mods", NO_RAIN, "gamedata", *W.strip("/").split("/"),
                                    "w_rain1.ltx"), encoding="latin-1").read()
        assert "rain_density                     = 0\n" in copy, copy
        assert "rain_density                     = 0 ; heaviest" in copy, copy
        assert "sotz_rain_density                = 0.8" in copy, copy
        entry = table(d)["TOGGLE_MODS"][NO_RAIN]
        assert list(entry["when"]) == ["winter", "winter_snow"], entry
        assert entry["above"] == "Some Weathers", entry
        tc.accepted(d)
    return ("checked: on the calendar, out of the list, its own row; saved, the copy is made, "
            "dry, and accepted; then shown on")


@case
def t_the_rain_box_takes_it_off_and_disables_it():
    """Set up and on in MO2: the box is checked, with when it is on, and the mods list
    leaves it out. Unchecked, the note says saving takes it off the calendar and disables
    it in MO2; saved with MO2 closed, it is off the calendar and off in MO2."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=RAIN_SET_UP, mods=RAIN_MODS)
        rainy(d)
        made_in_mo2(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
print("BOX", box().instate(["selected"]), note())
print("LISTED", "No Rain in Winter (seasonal)" in listed(), g.mods_count.cget("text"))
box().invoke()
settle()
print("OFF", "No Rain in Winter (seasonal)" in g.cal.toggle, note())
g.save_edit()
settle()
print("SAVED", said[-1][0] if said else None, [l for l in g.saved_lines if "Rain" in l])
""")
        assert rc == 0, out
        assert "BOX True [%r]" % ON_IN in out, out
        assert "LISTED False 1 seasonal mod checked." in out, out
        assert ("OFF False ['Saving takes it off the calendar and disables it in MO2.']"
                in out), out
        assert "SAVED showinfo ['No Rain in Winter is disabled in MO2.']" in out, out
        assert modlist_line(d) == ["-" + NO_RAIN], modlist_line(d)
        assert NO_RAIN not in table(d)["TOGGLE_MODS"], table(d)
        tc.accepted(d)
    return "checked as set up; unchecked and saved, off the calendar and disabled in MO2"


@case
def t_with_mo2_open_play_bat_makes_it_and_mo2_s_list_is_left():
    """With MO2 open, saving puts it on the calendar but makes no copy, and says play.bat
    makes it at the next launch; taken off then, while on in MO2, MO2's list is left as it
    is, and play.bat turns it off at the next launch, as it says. Off in MO2 already,
    nothing is said."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=WINTER_PACK, mods=RAIN_MODS)
        rainy(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
busy.append("modorganizer.exe")
box().invoke()
settle()
g.save_edit()
settle()
print("SAVED", [l for l in g.saved_lines if "Rain" in l], built())
page()
box().invoke()
settle()
g.save_edit()
settle()
print("UNADDED", [l for l in g.saved_lines if "Rain" in l])
""")
        assert rc == 0, out
        assert ("SAVED ['No Rain in Winter is made at the next launch with modorganizer.exe "
                "closed.'] None") in out, out
        assert "UNADDED []" in out, out
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=RAIN_SET_UP, mods=RAIN_MODS)
        rainy(d)
        made_in_mo2(d)
        rc, out = drive(d, RAIN_DRIVER + r"""
busy.append("modorganizer.exe")
box().invoke()
settle()
g.save_edit()
settle()
print("OFF", [l for l in g.saved_lines if "Rain" in l])
""")
        assert rc == 0, out
        assert ("OFF ['No Rain in Winter is still on in MO2; play.bat turns it off at the next "
                "launch with modorganizer.exe closed.']") in out, out
        assert modlist_line(d) == ["+" + NO_RAIN], modlist_line(d)
        assert NO_RAIN not in table(d)["TOGGLE_MODS"], table(d)
        # the next launch, MO2 closed: off the calendar, it goes off, or no season has rain
        rc, out = tc.run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and modlist_line(d) == ["-" + NO_RAIN], (modlist_line(d), out)
    return "made at the next launch; on in MO2, turned off by the next launch; not added, " \
        "nothing said"


@case
def t_no_rain_to_take_out_no_box():
    """With no weather that rains, the page has no rain box; with every rainy weather in
    MO2's overwrite folder, checking it is refused, the box is unchecked again and nothing
    goes on the calendar."""
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=WINTER_PACK)
        rc, out = drive(d, RAIN_DRIVER + r"""
print("BOX", box() is None, "Rain in the winters" in texts(g.body))
""")
        assert rc == 0, out
        assert "BOX True False" in out, out
    with tempfile.TemporaryDirectory() as d:
        sandbox(d, config=WINTER_PACK)
        rainy(d, where=("overwrite",))
        rc, out = drive(d, RAIN_DRIVER + r"""
box().invoke()
settle()
print("REFUSED", [f for f, t in said if "overwrite folder" in t], box().instate(["selected"]),
      "No Rain in Winter (seasonal)" in g.cal.toggle)
""")
        assert rc == 0, out
        assert "REFUSED ['showerror'] False False" in out, out
    return "no rain, no box; only the overwrite folder's, refused and unchecked"


if __name__ == "__main__":
    print("  the guided setup")
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-46s %s" % (fn.__name__[2:], fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-46s %s" % (fn.__name__[2:], e))
        except Exception as e:
            bad += 1
            print("  ERROR %-46s %s: %s" % (fn.__name__[2:], type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
