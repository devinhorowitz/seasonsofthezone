"""LUT packs that stack several LUTs in one atlas, as Amateur Hour LUTs' All in One does: each
LUT is listed on its own, by the name the pack gives it or by its number, a season can take
one, and Seasonal LUT is built from that one.

  python _tools/test_lut_stacks.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import season                                                   # noqa: E402
import test_configure as tc                                     # noqa: E402
import test_seasonal_lut as sl                                  # noqa: E402

CASES = []
NAMES = ("Less Green", "Manot", "Chrome", "Sullen (Dark)")
ATLAS = "gamedata/textures/shaders/lut_atlas.dds"
SCRIPT = "gamedata/scripts/ssfx_lut.script"
TUNER = "gamedata/configs/rtlt_luts/pack.ltx"


def case(fn):
    CASES.append(fn)
    return fn


def tint(i):
    """What LUT number i of a stack does to a color: told apart from every other's."""
    return lambda t: ((t + 40 * i) % 256, (t // 7 + 11 * i) % 256, (t // 13 + 90 * i) % 256)


def stack(n=4, bits=32):
    """An atlas of n LUTs, number i tint(i)."""
    whole = sl.dds(n, bits=bits)
    size = 4096 * 64 * bits // 8
    return whole[:128] + b"".join(sl.dds(1, bits=bits, fill=tint(i))[128:128 + size]
                                  for i in range(n))


def script(names=NAMES):
    """An ssfx_lut.script as such a pack ships it: the names in comments over the levels."""
    return ("local ssfx_lut_default = { group = 1, intensity = 1.0 }\r\n"
            + "".join("-- group %d <- %s\r\n" % (i, n) for i, n in enumerate(names))
            + "-- group = 9, intensity = 1.0\r\n"
            "local ssfx_maps = {\r\n\t[\"jupiter\"] = { group = 0, intensity = 1.0 },\r\n}\r\n"
            ).encode("utf-8")


def tuner(names=NAMES, size=None):
    return ("; made by rtlt_make_lut_info.ps1\r\n[one]\r\nname = Alone\r\n"
            "fingerprint = 1048704:00ff\r\n\r\n[all]\r\nname = AIO\r\nfingerprint = %d:16ff\r\n"
            "looks       = %s\r\n" % (len(stack(len(names))) if size is None else size,
                                      ", ".join(names))).encode("utf-8")


def aio(d, name="Hour.zip", **more):
    """A pack in downloads with only its all-in-one, its names in the script beside it."""
    files = {"LUT - AIO/" + ATLAS: stack(), "LUT - AIO/" + SCRIPT: script()}
    files.update(more.pop("files", {}))
    sl.downloads(d, name, files)


def listed(d):
    rc, out = tc.run(d, "lut", tool="configure.py")
    assert rc == 0 and "Traceback" not in out, out
    return [l.strip() for l in out.splitlines() if ".zip" in l or "(" in l], out


def table(d):
    ns = {}
    exec(tc.config(d), ns)
    return ns.get("SEASON_LUTS")


def atlas(d):
    return season.lut_atlas(open(sl.built(d, "textures", "shaders", "lut_atlas.dds"),
                                 "rb").read())


def want(i, share):
    return season.lut_mix(sl.lut(sl.dds(1)), sl.lut(sl.dds(1, fill=tint(i))), share)


@case
def t_names_come_from_the_script_or_the_tuner_s_file():
    size, text = len(stack()), lambda b: b.decode("utf-8")
    assert season._stack_names(4, size, text(script()), []) == list(NAMES)
    assert season._stack_names(4, size, "", [text(tuner())]) == list(NAMES)
    none = [None] * 4
    assert season._stack_names(4, size, "", [text(tuner(size=size + 1))]) == none, \
        "a tuner section for another atlas"
    assert season._stack_names(4, size, "", [text(tuner(NAMES[:3], size))]) == none, \
        "a tuner section with too few names"
    assert season._stack_names(4, size, text(script(NAMES[:2])), []) == \
        list(NAMES[:2]) + [None, None], "a script that names two of four"
    assert season._stack_names(2, size, text(script()), []) == list(NAMES[:2]), \
        "a name past the atlas"
    assert season._stack_names(3, size, text(script(("Dusk", "Noon", "dusk"))), []) == \
        ["Dusk #0", "Noon", "dusk #2"], "a name given twice"
    got = season._stack_names(2, size, "--group 0: Red; \"old\" // [x]=1\t \r\n"
                                       "-- Group 1 = %s\r\n" % ("long " * 30), [])
    assert got[0] == "Red old x 1" and len(got[1]) <= 48 and got[1].startswith("long long"), got
    return "both sources; another atlas's, too few, past the end, twice, unfit marks"


@case
def t_each_lut_of_a_stack_is_listed_by_name_or_number():
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, "", mods=[("Installed Hour", False, {
            "textures/shaders/lut_atlas.dds": stack(3),
            "configs/rtlt_luts/pack.ltx": tuner(NAMES[:3])})])
        aio(d)
        sl.downloads(d, "Plain.zip", {"All/" + ATLAS: stack(2)})
        rows, out = listed(d)
        for row in ("Sullen (Dark)  (Hour.zip: LUT - AIO #3)", "Less Green  (Hour.zip: LUT - AIO #0)",
                    "All #0  (Plain.zip: All #0)", "All #1  (Plain.zip: All #1)",
                    "Chrome  (Installed Hour #2)", "Atmospherics  (Atmospherics)"):
            assert row in rows, (row, out)
        assert len(rows) == 4 + 2 + 3 + 1, out
    return "four by name in an archive, three in a mod, two by number"


@case
def t_a_pack_with_both_lists_each_lut_once():
    """Amateur Hour has each LUT on its own beside the All in One: the one on its own is
    listed, and only what the stack alone has is listed from it."""
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, "")
        aio(d, files={"LUT - Manot/" + ATLAS: sl.dds(1, fill=tint(1)),
                      "LUT - Chrome/" + ATLAS: sl.dds(1, fill=tint(2))})
        rows, out = listed(d)
        assert "Manot  (Hour.zip: LUT - Manot)" in rows and "Chrome  (Hour.zip: LUT - Chrome)" \
            in rows, out
        assert "Manot  (Hour.zip: LUT - AIO #1)" not in rows, out
        assert "Sullen (Dark)  (Hour.zip: LUT - AIO #3)" in rows and len(rows) == 5, out
        # one the list leaves out can still be in the setup, and isn't said to be missing
        io.open(os.path.join(d, "_tools", "seasons_config.py"), "w", encoding="utf-8").write(
            'SEASON_LUTS = {\n    "winter": ("Hour.zip", "LUT - AIO", 60, 1),\n'
            '    "summer": ("Hour.zip", "LUT - AIO", 60, 7),\n'
            '    "spring": ("Hour.zip", "LUT - AIO", 60),\n'
            '    "autumn": ("Hour.zip", "Gone", 60, 1),\n}\n')
        rows, out = listed(d)
        lines = out.splitlines()
        row = {s: next(i for i, l in enumerate(lines) if l.strip().startswith(s))
               for s in ("spring", "summer", "autumn", "winter")}
        assert "Manot" in lines[row["winter"]] and "!" not in lines[row["winter"]] \
            and "!" not in lines[row["winter"] + 1], out
        assert "AIO #7" in lines[row["summer"]] and "not found" not in lines[row["summer"]] \
            and "has no LUT number 7" in lines[row["summer"] + 1], out
        assert "holds 4 LUTs in one file" in lines[row["spring"] + 1], out
        assert "not found" in lines[row["autumn"]], out
    return "two from their own folders, two from the stack; an entry's fault said in the list"


@case
def t_the_game_s_own_stack_is_not_a_pack_unless_it_has_names():
    """G.A.M.M.A.'s Atmospherics has 17 LUTs for its levels, with no names: not in the list.
    A pack's all-in-one, on in MO2, is the game's LUT too, and its names are what to pick."""
    for names, n in ((None, 0), (NAMES, 4)):
        files = {"textures/shaders/lut_atlas.dds": stack()}
        if names:
            files["scripts/ssfx_lut.script"] = script(names)
        with tempfile.TemporaryDirectory() as d:
            sl.scratch(d, "", atmos=files)
            rows, out = listed(d)
            assert len([r for r in rows if "(Atmospherics #" in r]) == n, (n, out)
            assert ("No LUT packs found" in out) == (not names), out
    return "17 unnamed left out, four named listed"


@case
def t_a_season_s_lut_is_built_from_its_number():
    """Winter takes number 3 of the archive's, autumn number 1 of a mod's, spring number 3 of
    a 24-bit atlas whose size could be 3 LUTs at 32 bits. The label is the LUT's name."""
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, 'SEASON_LUTS = {\n    "spring": ("Thin.zip", "All", 100, 3),\n'
                      '    "autumn": ("Installed Hour", None, 30, 1),\n'
                      '    "winter": ("Hour.zip", "LUT - AIO", 60, 3),\n}\n',
                   mods=[("Installed Hour", False, {
                       "textures/shaders/lut_atlas.dds": stack(),
                       "scripts/ssfx_lut.script": script()})])
        aio(d)
        sl.downloads(d, "Thin.zip", {"All/" + ATLAS: stack(bits=24)})
        rc, out = tc.run(d, "apply", tool="season.py")
        assert rc == 0 and "built: 3 seasons on Atmospherics's LUT" in out, out
        got = atlas(d)
        assert len(got) == 4, len(got)
        assert got[1] == want(3, 1.0), "spring is not number 3"
        assert got[2] == want(1, 0.3), "autumn is not number 1 at 30%"
        assert got[3] == want(3, 0.6), "winter is not number 3 at 60%"
        info = sl.ltx(d)
        for line in ("spring = All_#3_100%", "autumn = Manot_30%", "winter = Sullen_(Dark)_60%"):
            assert line in info, (line, info)
        assert "winter Sullen (Dark) 60%" in out, out
    return "three seasons from an archive, a mod and a 24-bit atlas, named in the ltx"


@case
def t_a_number_missing_or_past_the_end_is_said_and_nothing_is_built():
    for entry, words in (('("Hour.zip", "LUT - AIO", 60)',
                          "AIO holds 4 LUTs in one file. Pick one in configure.bat, or give its "
                          "number, 0 to 3"),
                         ('("Hour.zip", "LUT - AIO", 60, 4)',
                          "AIO has no LUT number 4. Its numbers run from 0 to 3."),
                         ('("Hour.zip", "Solo", 60, 1)',
                          "Solo has no LUT number 1. Its numbers run from 0 to 0.")):
        with tempfile.TemporaryDirectory() as d:
            sl.scratch(d, 'SEASON_LUTS = {\n    "winter": %s,\n}\n' % entry)
            aio(d, files={"Solo/" + ATLAS: sl.dds(1)})
            rc, out = tc.run(d, "apply", tool="season.py")
            assert words in " ".join(out.split()), (words, out)
            assert not os.path.isdir(os.path.join(d, "mods", season.LUT_MOD)), entry
    with tempfile.TemporaryDirectory() as d:        # number 0 of a pack with one LUT is it
        sl.scratch(d, 'SEASON_LUTS = {\n    "winter": ("Hour.zip", "Solo", 60, 0),\n}\n')
        aio(d, files={"Solo/" + ATLAS: sl.dds(1, fill=tint(2))})
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 1 season" in out and atlas(d)[1] == want(2, 0.6), out
        rows, out = listed(d)
        assert "not found" not in out, out
    got = season.lut_problems({"winter": ("a.zip", None, 50, -1), "summer": ("a.zip", None, 50, 0),
                               "autumn": ("a.zip", None, 50, True), "spring": ("a.zip", None, 50, 1, 2)})
    assert len(got) == 3 and not any("'summer'" in g for g in got), got
    assert [k for k in ("'winter'", "'autumn'") if not any(k in g and "number is a whole" in g
                                                          for g in got)] == [], got
    return "none, past the end, a pack of one; 0 of one is that one; -1, True and five values refused"


@case
def t_another_number_rebuilds_and_a_pack_moved_away_keeps_its_own():
    entry = 'SEASON_LUTS = {\n    "winter": ("Hour.zip", "LUT - AIO", 60, %d),\n}\n'
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, entry % 3)
        aio(d)
        cfg = os.path.join(d, "_tools", "seasons_config.py")
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 1 season" in out, out
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 1 season" not in out and "to be built" not in out, out
        io.open(cfg, "w", encoding="utf-8").write(entry % 2)
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 1 season" in out and atlas(d)[1] == want(2, 0.6), out
        os.rename(os.path.join(d, "downloads", "Hour.zip"), os.path.join(d, "Hour.zip"))
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "keeps the build it has" in out and "+" + season.LUT_MOD in sl.modlist(d), out
        io.open(cfg, "w", encoding="utf-8").write(entry % 1)
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "not in MO2's downloads folder" in out, out
        assert "-" + season.LUT_MOD in sl.modlist(d), "built from number 2, asked for number 1"
    return "kept, rebuilt for another number, kept with the pack away, off for another"


@case
def t_a_build_made_before_numbers_stands():
    """An entry with no number is recorded as it was before numbers, so an update doesn't
    build a player's LUTs again."""
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, sl.LUTS)
        sl.packs(d)
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 2 seasons" in out, out
        rec = json.loads(io.open(os.path.join(d, "mods", season.LUT_MOD, season.LUT_RECORD),
                                 encoding="utf-8").read())
        assert rec["version"] == 4 and [len(v) for v in rec["seasons"].values()] == [5, 5], rec
    return "version 4, five values an entry"


@case
def t_configure_sets_one_lut_of_a_stack():
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, "", mods=[("Installed Hour", False, {
            "textures/shaders/lut_atlas.dds": stack(), "scripts/ssfx_lut.script": script()})])
        aio(d, files={"Old/" + ATLAS: stack(), "Old/" + SCRIPT: script()})
        sl.downloads(d, "Plain.zip", {"All/" + ATLAS: stack(2)})
        run = lambda *a: tc.run(d, "lut", *a, tool="configure.py")      # noqa: E731
        rc, out = run("winter", "all #1", "70")
        assert rc == 0 and table(d) == {"winter": ("Plain.zip", "All", 70, 1)}, (out, table(d))
        tc.accepted(d)
        rc, out = run("winter", "sullen (dark)")
        assert rc != 0 and "Add --from with the pack" in out and "Old #3" in out, out
        rc, out = run("winter", "sullen (dark)", "--from", "Installed Hour")
        assert rc == 0 and "winter's LUT is Sullen (Dark) at 50%" in out, out
        assert table(d) == {"winter": ("Installed Hour", None, 50, 3)}, table(d)
        rc, out = run("summer", "chrome", "40", "--from", "LUT - AIO")
        assert rc == 0 and table(d)["summer"] == ("Hour.zip", "LUT - AIO", 40, 2), (out, table(d))
        rc, out = run("autumn", "plain.zip")
        assert rc != 0 and "holds more than one LUT. Name one of them:" in out \
            and "All #0" in out, out
        tc.accepted(d)
        text = tc.config(d)
        rc, out = run("summer", "--off")
        assert 'winter": ("Installed Hour", None, 50, 3),' in tc.config(d), (text, tc.config(d))
    return "by name, by number, from a mod or an option; a pack's name alone is refused"


WINDOW = r'''
import sys
sys.path.insert(0, sys.argv[1])
import tkinter as tk
import config_edit as ce
import configure, season
root = tk.Tk()
root.withdraw()
app = configure.App(root, ce.Calendar(), ce.Install())
root.update()
print("clean", app.cal.luts_changed(), app.cal.luts)
print("shown", app.lut_rows["winter"][0].get(), "/", app.lut_rows["summer"][0].get())
print("note", app.lut_note.cget("text"))
values = list(app.lut_rows["autumn"][1].cget("values"))
print("values", values)
app.luts_edited()
print("touched", app.cal.luts_changed())
cb = app.lut_rows["autumn"][1]
cb.current(values.index("Chrome  (Hour.zip)"))
cb.event_generate("<<ComboboxSelected>>")
root.update()
look = season.lut_preview(app.cal.luts, False, False, None)
print("problems", look["problems"])
import test_lut_stacks as me, test_seasonal_lut as sl
one = lambda i: sl.lut(sl.dds(1, fill=me.tint(i)))
print("preview", look["seasons"]["autumn"]["label"], look["seasons"]["autumn"]["pack"] == one(2),
      look["seasons"]["winter"]["label"], look["seasons"]["winter"]["pack"] == one(3))
print("saved", app.save(quiet=True))
root.destroy()
'''


@case
def t_the_window_picks_and_previews_one_lut_of_a_stack():
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, 'SEASON_LUTS = {\n    "summer": ("Gone.zip", None, 50, 2),\n'
                      '    "winter": ("Hour.zip", "LUT - AIO", 60, 3),\n}\n')
        aio(d)
        p = os.path.join(d, "drive.py")
        io.open(p, "w", encoding="utf-8").write(WINDOW)
        env = dict(os.environ, PYTHONPATH=HERE)
        r = subprocess.run([sys.executable, p, os.path.join(d, "_tools")], cwd=d, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        assert r.returncode == 0 and "Traceback" not in out, out
        for line in ("clean False", "shown Sullen (Dark)  (Hour.zip) / Gone #2  (not found: Gone.zip)",
                     "note 5 LUTs found.", "touched False",
                     "preview Chrome 50% True Sullen (Dark) 60% True", "saved True"):
            assert line in out, (line, out)
        assert "Gone.zip is not in MO2's downloads folder" in out, out
        assert table(d) == {"summer": ("Gone.zip", None, 50, 2),
                            "autumn": ("Hour.zip", "LUT - AIO", 50, 2),
                            "winter": ("Hour.zip", "LUT - AIO", 60, 3)}, table(d)
        tc.accepted(d)
    return "winter shown by name, autumn picked, previewed and saved; a missing pack kept"


@case
def t_the_archive_list_is_cached_and_an_older_version_s_is_not_read():
    """The list kept from before names has no names: the archive is looked in again, and the
    older version, put back, doesn't find a list it can't read under its own key."""
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, "")
        aio(d)
        p = os.path.join(d, "downloads", "Hour.zip")
        st = os.stat(p)
        old = "Hour.zip|%d|%d" % (st.st_size, int(st.st_mtime))
        cache = os.path.join(d, "_baseline", "season-lut-sources.json")
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        io.open(cache, "w", encoding="utf-8").write(json.dumps({old: [["LUT - AIO", 4]]}))
        rows, out = listed(d)
        assert "Chrome  (Hour.zip: LUT - AIO #2)" in rows, out
        kept = json.loads(io.open(cache, encoding="utf-8").read())
        assert list(kept) == [old + "|names"], list(kept)
        # the list is what is shown while the archive stays as it is
        kept[old + "|names"][0][2][2] = "From the cache"
        io.open(cache, "w", encoding="utf-8").write(json.dumps(kept))
        rows, out = listed(d)
        assert "From the cache  (Hour.zip: LUT - AIO #2)" in rows, out
    # a setup written by hand: play.bat looks in the pack once, and keeps what it found
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, 'SEASON_LUTS = {\n    "winter": ("Hour.zip", "LUT - AIO", 60, 3),\n}\n')
        aio(d)
        rc, out = tc.run(d, "apply", tool="season.py")
        assert "built: 1 season" in out, out
        kept = json.loads(io.open(os.path.join(d, "_baseline", "season-lut-sources.json"),
                                  encoding="utf-8").read())
        assert [v[0][2][3] for v in kept.values()] == ["Sullen (Dark)"], kept
    return "an old list looked up again under a new key, and then kept; play.bat keeps one too"


@case
def t_a_7z_pack_s_stack_is_read_with_and_without_py7zr():
    try:
        import py7zr
    except ImportError:
        return "no py7zr here to make the pack - skipped"
    with tempfile.TemporaryDirectory() as d:
        sl.scratch(d, 'SEASON_LUTS = {\n    "winter": ("Hour.7z", "LUT - AIO", 60, 3),\n}\n')
        os.makedirs(os.path.join(d, "downloads"))
        with py7zr.SevenZipFile(os.path.join(d, "downloads", "Hour.7z"), "w") as z:
            z.writestr(stack(), "LUT - AIO/" + ATLAS)
            z.writestr(tuner(), "General/" + TUNER)
        rc, out = tc.run(d, "lut", tool="configure.py")
        assert rc == 0 and "Sullen (Dark)  (Hour.7z: LUT - AIO #3)" in out, out
        if not tc.with_gamma_7zip(d):
            return "with py7zr; no 7-Zip here to copy, so the rest is skipped"
        os.remove(os.path.join(d, "_baseline", "season-lut-sources.json"))
        env = tc.no_py7zr_env(d)
        rc, out = tc.run(d, "lut", tool="configure.py", env=env)
        assert rc == 0 and "Sullen (Dark)  (Hour.7z: LUT - AIO #3)" in out, out
        rc, out = tc.run(d, "apply", tool="season.py", env=env)
        assert "built: 1 season" in out and atlas(d)[1] == want(3, 0.6), out
    return "named by the tuner's file in another folder, and built, both ways"


def main():
    bad = 0
    for fn in CASES:
        try:
            said = fn()
            print("  PASS  %-62s %s" % (fn.__name__[2:], said))
        except Exception as e:
            bad += 1
            print("  FAIL  %-62s %s" % (fn.__name__[2:], (str(e) if isinstance(e, AssertionError)
                                                          else repr(e))[:1500]))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
