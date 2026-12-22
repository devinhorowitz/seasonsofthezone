"""Project INVERNO set up from its archive as Seasons runs it: configure.py inverno.

Each case makes a small archive laid out as INVERNO's December 2026 build is - one top folder
holding db and gamedata - with a file of each kind, and a scratch GAMMA folder whose mods
ship some of the same files, and runs the shipped tools on them.

  python _tools/test_inverno_setup.py
"""
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import inverno_setup as inv                                     # noqa: E402
import mod_install as mi                                        # noqa: E402
import test_configure as tc                                     # noqa: E402

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


TOP = "Project INVERNO/"
# under the mod folder -> the part it belongs to; None: left out
FILES = {
    "db/addons/inverno_textures.db": inv.ALL_YEAR,
    "gamedata/scripts/project_inverno_mcm.script": inv.ALL_YEAR,
    "gamedata/scripts/inverno_snowfall_system.script": inv.ALL_YEAR,
    "gamedata/configs/mod_system_items_inverno.ltx": inv.ALL_YEAR,
    "gamedata/configs/text/eng/inverno_items.xml": inv.ALL_YEAR,
    "gamedata/anims/fade.ppe": inv.ALL_YEAR,
    "gamedata/particles/inverno/snow_light.pg": inv.ALL_YEAR,
    "gamedata/sounds/inverno/material/human/step/n_earth_1.ogg": inv.ALL_YEAR,
    "gamedata/sounds/interface/item_injector.ogg": inv.ALL_YEAR,
    "gamedata/textures/ui/ui_inverno.dds": inv.ALL_YEAR,
    "gamedata/textures/usable_items/injectors/item_tx4.dds": inv.ALL_YEAR,
    "gamedata/textures/pfx/pfx_gradient.dds": inv.ALL_YEAR,
    "gamedata/textures/fx/inverno_lens_dirt.dds": inv.ALL_YEAR,
    "gamedata/textures/ui/ui_global_map.dds": inv.WINTER,
    "gamedata/textures/trees/trees_pine.dds": inv.WINTER,
    "gamedata/levels/l01_escape/terrain/terrain_escape.dds": inv.WINTER,
    "gamedata/shaders/r3/settings_screenspace_TERRAIN.h": inv.WINTER,
    "gamedata/sounds/ambient/tuman/wind.ogg": inv.WINTER,
    "gamedata/sounds/material/actor/step/n_earth_1.ogg": inv.STEPS,
    "gamedata/sounds/material/human/step/n_ice_1.ogg": inv.STEPS,
    "gamedata/configs/environment/weathers/w_snow1.ltx": None,
    "gamedata/shaders/r3/clouds.ps": None,
    "gamedata/shaders/r3/settings_screenspace_PUDDLES.h": None,
}
# highest priority first, as modlist.txt lists them; the trees and the steps are shipped by a
# mod each, so each seasonal part has one to win over
MODS = [
    ("Footsteps", True, ["sounds/material/actor/step/n_earth_1.ogg"]),
    ("Base Trees", True, ["textures/trees/trees_pine.dds"]),
    ("Seasons of the Zone", True, ["scripts/zzz_seasons_of_the_zone.script"]),
]


def archive(path, files=FILES, top=TOP):
    import py7zr
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with py7zr.SevenZipFile(path, "w") as z:
        for rel in files:
            z.writestr(rel.encode(), top + rel)
    return path


def scratch(d):
    tc.install(d, config="", mods=MODS)
    tc.with_mod(d)
    return archive(os.path.join(d, "downloads", "Project INVERNO.7z"))


def run(d, *args, tool="configure.py"):
    return tc.run(d, *args, tool=tool)


def on_disk(folder):
    out = []
    for r, __, fs in os.walk(folder):
        for f in fs:
            out.append(os.path.relpath(os.path.join(r, f), folder).replace(os.sep, "/"))
    return sorted(out)


def modlist(d):
    return [l.strip() for l in io.open(os.path.join(d, "profiles", "Default", "modlist.txt"),
                                       encoding="utf-8")][1:]


def config(d):
    return io.open(os.path.join(d, "_tools", "seasons_config.py"), encoding="utf-8").read()


@case
def t_the_archive_splits_into_three():
    with tempfile.TemporaryDirectory() as d:
        plan = inv.Plan(archive(os.path.join(d, "Project INVERNO.7z")))
        for rel, part in FILES.items():
            where = [p for p in inv.PARTS if any(dest == rel for __, dest in plan.parts[p])]
            got = where[0] if where else None
            if part is None:
                assert not where and any(dest == rel for __, dest in plan.left), rel
            else:
                assert got == part, (rel, got, part)
        assert plan.made() == list(inv.PARTS), plan.made()
    return "%d files: each in its part; its old weathers and cloud shader left out" % len(FILES)


@case
def t_an_archive_that_isn_t_inverno_is_refused():
    with tempfile.TemporaryDirectory() as d:
        other = {k: v for k, v in FILES.items() if "inverno_snowfall_system" not in k}
        try:
            inv.Plan(archive(os.path.join(d, "Winter Pack.7z"), other))
            raise AssertionError("an archive without INVERNO's scripts was taken")
        except mi.ArchiveError as e:
            assert "isn't Project INVERNO's base module" in str(e), e
    return "no snowfall script: refused"


# INVERNO 1.11's archive: parts in folders of their own, picked by an installer
FULL_TOP = "00. Project INVERNO/"
FULL_FOMOD = """<config><moduleName>Project INVERNO</moduleName><installSteps><installStep name="1">
<optionalFileGroups><group name="Base" type="SelectExactlyOne"><plugins>
<plugin name="Project INVERNO"><description/><conditionFlags><flag name="Step 1">On</flag>
</conditionFlags><files><folder source="00. Project INVERNO\\gamedata" destination="gamedata"/>
</files><typeDescriptor><type name="Required"/></typeDescriptor></plugin></plugins></group>
</optionalFileGroups></installStep></installSteps></config>"""


def full_archive(path, files=FILES):
    import py7zr
    archive(path, files, FULL_TOP)
    with py7zr.SevenZipFile(path, "a") as z:
        z.writestr(FULL_FOMOD.encode(), "fomod/ModuleConfig.xml")
    return path


@case
def t_the_inverno_with_an_installer_is_named_for_what_it_is():
    with tempfile.TemporaryDirectory() as d:
        try:
            inv.Plan(full_archive(os.path.join(d, "Project_INVERNO_1.11.7z")))
            raise AssertionError("an archive with an installer was taken")
        except mi.ArchiveError as e:
            said = str(e)
        assert said.startswith("Project_INVERNO_1.11.7z is the INVERNO that comes with an"), said
        assert "made for Atmospherics" in said and "then add it here" not in said, said
        other = {k: v for k, v in FILES.items() if "inverno" not in k}
        try:
            inv.Plan(full_archive(os.path.join(d, "Winter Pack.7z"), other))
            raise AssertionError("control: another mod's installer was taken")
        except mi.ArchiveError as e:
            assert "then add it here" in str(e), "control: another mod's installer: %s" % e
    return "what this one is, which one this sets up, and that MO2 installs it"


@case
def t_the_newest_archive_it_can_set_up_is_the_one_taken():
    with tempfile.TemporaryDirectory() as d:
        old = scratch(d)
        new = full_archive(os.path.join(d, "downloads", "Project_INVERNO_1.11.7z"))
        os.utime(old, (1e9, 1e9))
        rc, out = run(d, "inverno")
        assert rc == 0 and "Project INVERNO.7z, set up as Seasons runs INVERNO:" in out, out
        rc, out = run(d, "inverno", new)
        assert rc != 0 and "comes with an installer" in out, out
        os.remove(old)
        rc, out = run(d, "inverno")
        assert rc != 0 and "comes with an installer" in out, out
    return "1.11 downloaded later is passed over; alone or by name, it is explained"


@case
def t_configure_shows_the_plan_then_sets_it_up():
    with tempfile.TemporaryDirectory() as d:
        scratch(d)
        rc, out = run(d, "inverno")
        assert rc == 0 and "Project INVERNO.7z, set up as Seasons runs INVERNO:" in out, out
        assert "inverno \"" in out and "--install" in out, out
        assert not any(os.path.isdir(os.path.join(d, "mods", p)) for p in inv.PARTS), \
            "the plan alone made a mod"
        rc, out = run(d, "inverno", "--install")
        assert rc == 0, out
        mods = os.path.join(d, "mods")
        for part in inv.PARTS:
            want = sorted([rel for rel, p in FILES.items() if p == part]
                          + (["meta.ini", inv.TURN_ON] if part == inv.ALL_YEAR
                             else ["meta.ini"]))
            assert on_disk(os.path.join(mods, part)) == want, (part, on_disk(
                os.path.join(mods, part)))
        cfg = config(d)
        assert ('"%s": {\n        "when": ("winter", "winter_snow", "late_winter"),\n'
                '        "above": "Base Trees",' % inv.WINTER) in cfg, cfg
        assert ('"%s": {\n        "when": ("winter_snow",),\n        "above": "Footsteps",'
                % inv.STEPS) in cfg, cfg
        assert inv.ALL_YEAR not in cfg, "the all-year half on the calendar"
        assert "goes on at the next launch, and stays on" in out, out
        rc, again = run(d, "inverno", "--install")
        assert rc == 1 and "INVERNO is set up already" in again, again
    return "the plan, then three mods, the two seasonal ones on the calendar; a second refused"


@case
def t_play_bat_turns_the_all_year_half_on_once():
    """MO2 lists a folder it finds by itself switched off. The first launch after the set up
    turns the all-year half on; a dry run doesn't; once the player turns it off, it stays off."""
    with tempfile.TemporaryDirectory() as d:
        scratch(d)
        rc, out = run(d, "inverno", "--install")
        assert rc == 0, out
        marker = os.path.join(d, "mods", inv.ALL_YEAR, inv.TURN_ON)
        rc, out = run(d, "status", "--season", "summer", tool="season.py")
        assert rc == 0 and os.path.isfile(marker), out
        assert "+" + inv.ALL_YEAR not in modlist(d), modlist(d)
        rc, out = run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and "+" + inv.ALL_YEAR in modlist(d), (out, modlist(d))
        assert not os.path.isfile(marker), "the marker is still there"
        ml = modlist(d)
        assert "-" + inv.WINTER in ml or inv.WINTER not in " ".join(ml), ml
        p = os.path.join(d, "profiles", "Default", "modlist.txt")
        text = io.open(p, encoding="utf-8", newline="").read()
        io.open(p, "w", encoding="utf-8", newline="").write(
            text.replace("+" + inv.ALL_YEAR, "-" + inv.ALL_YEAR))
        rc, out = run(d, "apply", "--season", "summer", tool="season.py")
        assert rc == 0 and "-" + inv.ALL_YEAR in modlist(d), (out, modlist(d))
    return "status: untouched; apply: on, the marker gone; turned off by hand: stays off"


@case
def t_a_failure_takes_out_what_it_made():
    class Cancel(Exception):
        pass

    with tempfile.TemporaryDirectory() as d:
        plan = inv.Plan(archive(os.path.join(d, "Project INVERNO.7z")))
        mods = os.path.join(d, "mods")
        os.makedirs(mods)
        first = plan.size(inv.ALL_YEAR)

        def progress(done, total):
            if done > first:
                raise Cancel("closed")

        try:
            inv.install(plan, progress, mods=mods)
            raise AssertionError("the cancel didn't stop it")
        except Cancel:
            pass
        assert [n for n in os.listdir(mods) if n in inv.PARTS] == [], os.listdir(mods)
    return "cancelled in the second part: the first taken out too"


if __name__ == "__main__":
    print("  setting up INVERNO from its archive")
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-52s %s" % (fn.__name__[2:], fn()))
        except AssertionError as e:
            bad += 1
            print("  FAIL  %-52s %s" % (fn.__name__[2:], str(e)[-1500:]))
        except Exception as e:
            bad += 1
            print("  ERROR %-52s %s: %s" % (fn.__name__[2:], type(e).__name__, e))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    sys.exit(1 if bad else 0)
