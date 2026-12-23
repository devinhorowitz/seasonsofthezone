"""Listing the presets in appdata/ must not cost the engine its saves or its shaders.

The engine keeps a register of every file it knows, and FS.exist() asks the register, not
the disk. file_list_open_ex reads a folder again and skips its subfolders, so every file in
them leaves the register. On appdata/ that first broke loading a save, and then had the game
compile its shaders again at every start. file_list_open only reads the register.

Here the shipped scripts run over a model of that register, written from xray-monolith's
LocatorAPI.cpp and fs_registrator_script.cpp. The old listing runs over it too, and must
lose the shaders, so the model can tell the two apart.

  python _tools/test_file_listings.py
"""
import contextlib
import io
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import build_release                                            # noqa: E402
import test_strings as ts                                       # noqa: E402

GRADE = "r__saturation 0.9\nr__gamma 1.1\n"
SHADER = "shaders_cache\\r4\\deffer_base.ps\\a1"
SAVE = "savedgames\\windwalker - quicksave_3.scop"
DISK = {"user.ltx": GRADE, "Atmos_Cold.ltx": GRADE, "my_own.LTX": GRADE,
        "zz_last.ltx": GRADE,
        "keys_only.ltx": "bind forward kW\n", "notes.txt": GRADE,
        "logs\\in_a_folder.ltx": GRADE, SHADER: "x", SAVE: "x"}

NEW = "fs:file_list_open("
OLD_LISTING = ('fs:file_list_open_ex("$app_data_root$", '
               'bit_or(FS.FS_ListFiles, FS.FS_RootOnly), "*.ltx")')
SCRIPT = "zzz_seasons_of_the_zone.script"
CASES = []


def case(fn):
    CASES.append(fn)
    return fn


class Engine(object):
    """appdata/ on disk, and the engine's register of it: lowercase names, as it keeps them."""

    def __init__(self, lua, d, disk=DISK):
        self.lua, self.d, self.calls, self.freed = lua, d, [], 0
        for name, text in disk.items():
            p = os.path.join(d, *name.split("\\"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with io.open(p, "w") as f:
                f.write(text)
        self.known = {n.lower() for n in disk}          # the walk at the game's start
        self.fs = lua.table_from({
            "exist": lambda s, alias, name=None: False,
            "update_path": self.update_path,
            "file_list_open": self.file_list_open,
            "file_list_open_ex": self.file_list_open_ex})

    def update_path(self, _, alias, name):
        if alias == "$app_data_root$":
            return os.path.join(self.d, *str(name).split("\\"))
        if alias == "$game_config$":
            return os.path.join(ts.GD, "configs", *str(name).split("\\"))
        return str(name)

    def under(self, alias):
        return {"$app_data_root$": "", "$game_saves$": "savedgames\\"}[alias]

    def root_files(self, base):
        """The files straight in `base` that the register holds."""
        return sorted(n[len(base):] for n in self.known
                      if n.startswith(base) and "\\" not in n[len(base):])

    def file_list_open(self, _, alias, flags):
        self.calls.append(("open", alias))
        names = self.root_files(self.under(alias))

        def free(_):
            self.freed += 1
        return self.lua.table_from({"Size": lambda s: len(names), "Free": free,
                                    "GetAt": lambda s, i: names[int(i)]})

    def rescan(self, alias):
        """rescan_path() with flNeedCheck set: ignore_path() can't open a folder, so the walk
        takes the files straight in it and no subfolder."""
        base = self.under(alias)
        self.known = {n for n in self.known if not n.startswith(base)}
        here = os.path.join(self.d, *base.split("\\"))
        for n in os.listdir(here):
            if os.path.isfile(os.path.join(here, n)):
                self.known.add(base + n.lower())

    def file_list_open_ex(self, _, alias, flags, mask):
        self.calls.append(("ex", alias))
        self.rescan(alias)
        names = [n for n in self.root_files(self.under(alias)) if n.endswith(mask[1:])]
        return self.lua.table_from({"Size": lambda s: len(names), "GetAt": lambda s, i:
                                    self.lua.table_from({"NameFull": lambda s: names[int(i)]})})


@contextlib.contextmanager
def game(scripts=None, mcm=None, disk=DISK):
    """The mod's scripts, loaded over an appdata/ of its own: (world, engine)"""
    keep = ts.SCRIPTS
    with tempfile.TemporaryDirectory(prefix="sotz_listing_") as d:
        try:
            ts.SCRIPTS = scripts or keep
            w = ts.world(mcm=mcm)
        finally:
            ts.SCRIPTS = keep
        e = Engine(w.lua, d, disk)
        w.g.getFS = lambda: e.fs
        yield w, e


def offered(w):
    c = w.g.zzz_seasons_of_the_zone.preset_choices()
    return [c[i][1] for i in range(1, len(c) + 1)]


def source():
    with open(os.path.join(ts.SCRIPTS, SCRIPT), "rb") as f:
        return f.read().decode("latin-1").replace("\r\n", "\n")


@contextlib.contextmanager
def changed(*pairs):
    """A copy of the scripts with each old text in the main one replaced by the new."""
    text = source()
    for old, new in pairs:
        assert text.count(old) == 1, "%d of %r" % (text.count(old), old)
        text = text.replace(old, new)
    with tempfile.TemporaryDirectory(prefix="sotz_listing_") as d:
        there = os.path.join(d, "gamedata", "scripts")
        shutil.copytree(ts.SCRIPTS, there)
        with open(os.path.join(there, SCRIPT), "wb") as f:
            f.write(text.encode("latin-1"))
        yield there


def old_listing():
    """The listing as 2.14.0 had it."""
    text = source()
    a = text.index("local flist = " + NEW)
    b = text.index("\n", text.index("local name = flist:GetAt(i)", a))
    return changed((text[a:b], "local flist = " + OLD_LISTING + "\n"
                    "        for i = 0, flist:Size() - 1 do\n"
                    "            local name = flist:GetAt(i):NameFull()"),
                   ("        if flist then flist:Free() end\n", ""))


@case
def t_the_presets_in_appdata_are_offered():
    with game() as (w, e):
        got = offered(w)
        assert not [x for x in w.log if "could not list" in x], w.log
        assert got[0] == "builtin" and got[-3:] == ["atmos_cold", "my_own", "zz_last"], got
        assert not {"user", "keys_only", "notes", "in_a_folder"} & set(got), got
        assert len(got) == 11, got                      # built in, the mod's seven, these three
        assert e.freed == 1, "the list was freed %d times" % e.freed
    return "three from appdata/, seven of the mod's; user.ltx, folders and other files aren't"


@case
def t_the_engine_keeps_its_saves_and_shaders():
    with game() as (w, e):
        before = set(e.known)
        offered(w)
        assert e.known == before, "forgotten: %s" % sorted(before - e.known)
        assert ("ex", "$app_data_root$") not in e.calls, e.calls
    return "%d files known before and after" % len(before)


@case
def t_a_chosen_preset_is_read_without_a_loss():
    """The other way in: the season table, with a preset chosen for a season."""
    with game(mcm={"seasons_zone/winter_snow/preset": "atmos_cold"}) as (w, e):
        before = set(e.known)
        rows = w.g.zzz_seasons_of_the_zone.season_readout("winter_snow")
        assert len(rows) and e.calls, "nothing was listed"
        assert e.known == before, "forgotten: %s" % sorted(before - e.known)
    return "the season's page read it, and nothing was forgotten"


@case
def t_the_old_listing_fails_here():
    """The control: 2.14.0's listing offers the same presets and loses the shaders."""
    with old_listing() as scripts, game(scripts) as (w, e):
        got = offered(w)
        assert got[-3:] == ["atmos_cold", "my_own", "zz_last"], (got, w.log)
        assert SHADER not in e.known, "the model kept the shaders"
        assert SAVE in e.known, "2.14.0 did put the saves back"
    return "same presets, and the shaders were forgotten"


@case
def t_another_mods_listing_does_not_cost_the_saves():
    with game() as (w, e):
        e.file_list_open_ex(None, "$app_data_root$", 3, "*.ltx")
        assert SAVE not in e.known, "the model kept the saves"
        offered(w)
        assert SAVE in e.known, "the saves weren't put back"
    return "forgotten by the other listing, put back by this one"


@case
def t_no_list_still_offers_the_mods_own():
    with game() as (w, e):
        e.fs["file_list_open"] = lambda *a: None
        got = offered(w)
        assert not [x for x in w.log if "could not list" in x], w.log
        assert len(got) == 8 and "seasons_winter" in got, got
    return "the mod's seven"


def packaged(there):
    """build_release's check over a gamedata/: what it refused with, or None."""
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            build_release.check_file_listings(there)
    except SystemExit as e:
        return str(e)
    assert "saves only" in said.getvalue(), said.getvalue()
    return None


@case
def t_a_release_refuses_the_ex_listing():
    said = packaged(ts.GD)
    assert said is None, said
    with old_listing() as scripts:
        said = packaged(os.path.dirname(scripts))
        assert said and "zzz_seasons_of_the_zone.script" in said, said
    ok = ['getFS():file_list_open_ex("$game_saves$", 3, "*.scop")',
          "getFS():file_list_open_ex(\n    '$game_saves$', 3, '*.scop')",
          'getFS():file_list_open("$app_data_root$", 3)',
          '-- not file_list_open_ex("$app_data_root$")',
          'local x = "a -- b"  -- file_list_open_ex, never']
    bad = ['getFS():file_list_open_ex("$app_data_root$", 3, "*.ltx")',
           "getFS():file_list_open_ex( '$app_data_root$', 3, '*.ltx')",
           'getFS():file_list_open_ex(\n    "$app_data_root$", 3, "*.ltx")',
           'getFS():file_list_open_ex("$logs$", 3, "*.log")',
           'getFS():file_list_open_ex(where, 3, "*.ltx")',
           'local list = getFS().file_list_open_ex\nlist(getFS(), "$app_data_root$", 3, "")',
           'local x = "a -- b" getFS():file_list_open_ex("$app_data_root$", 3, "")',
           # repaired straight after, as 2.14.0 was: the shaders are still gone
           'getFS():file_list_open_ex("$app_data_root$", 3, "*.ltx")\n'
           'getFS():file_list_open_ex("$game_saves$", 3, "*.scop")']
    for wants, lines in ((None, ok), ("refusing", bad)):
        for line in lines:
            with tempfile.TemporaryDirectory(prefix="sotz_listing_") as d:
                with io.open(os.path.join(d, "a.script"), "w", newline="\r\n") as f:
                    f.write("-- one\n-- two\n" + line + "\n")
                said = packaged(d)
                assert (said is None) if wants is None else (said and wants in said), \
                    "%r: %r" % (line, said)
                if wants:
                    assert "line 3" in said, (line, said)
    return "the shipped scripts pass, 2.14.0's don't; %d fine, %d refused" % (len(ok), len(bad))


def main():
    print("  over a model of the engine's file register, under %s" % ts.LUA_NAME)
    bad = 0
    for fn in CASES:
        try:
            print("  PASS  %-48s %s" % (fn.__name__[2:], fn()))
        except Exception as e:
            bad += 1
            print("  FAIL  %-48s %s" % (fn.__name__[2:], (str(e) if isinstance(e, AssertionError)
                                                          else repr(e))[:1500]))
    print("\n  %d/%d passed" % (len(CASES) - bad, len(CASES)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
