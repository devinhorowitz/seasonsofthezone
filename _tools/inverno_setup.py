"""Project INVERNO set up the way Seasons of the Zone runs it, from INVERNO's own archive.

INVERNO's base module is one mod with two halves. Its survival system - the scripts, the
items with their text and trade, the particles its snowfall makes and the textures they draw
with - puts items into saves, so it has to stay on all year. Its look and sound - the snowy
textures, the level terrain, the terrain shader header, the winter ambience, the snow steps -
belong to the winters. This unpacks the archive into three mods:

  INVERNO (all year)              the survival system; on all year
  INVERNO Winter (seasonal)       the look and the ambience; on in the three winters
  INVERNO Snow Steps (seasonal)   the snow underfoot; on in deep winter

Files are unpacked as they are; nothing of INVERNO's is changed. A few that older builds
carried are left out: their own weathers, the sky and terrain shaders that take the place of
your weather and shader mods' all winter, and a puddle header that crashes the winter loads
under Glossy Puddles Overhaul, which the README's INVERNO section says to take out by hand.

That is the INVERNO made for Atmospherics, an archive of plain files. The one on ModDB comes with
an installer and, from 1.11, seasons, weather and shaders of its own; MO2 installs that one.
"""
import os

import mod_install as mi
import season
from lang import _, N_

ALL_YEAR = season.INVERNO_ALL_YEAR
WINTER = "INVERNO Winter (seasonal)"
STEPS = "INVERNO Snow Steps (seasonal)"
PARTS = (ALL_YEAR, WINTER, STEPS)
# when each seasonal part is on
WHEN = {WINTER: ("winter", "winter_snow", "late_winter"), STEPS: ("winter_snow",)}
# In the all-year mod's folder: play.bat turns that mod on at its next launch, once, and
# deletes this. MO2 lists a folder it finds by itself switched off.
TURN_ON = season.INVERNO_TURN_ON

# What each file is, by its path under the mod folder in lower case: the first match wins;
# None leaves it out.
RULES = [
    ("gamedata/configs/environment/", None),
    ("gamedata/shaders/r3/clouds.ps", None),
    ("gamedata/shaders/r3/deffer_impl_flat.ps", None),
    # written for stock SSS: above Glossy Puddles Overhaul, every winter load crashes
    ("gamedata/shaders/r3/settings_screenspace_puddles.h", None),
    ("gamedata/scripts/level_weathers.script", None),
    ("db/", ALL_YEAR),
    ("gamedata/scripts/", ALL_YEAR),
    ("gamedata/configs/", ALL_YEAR),
    ("gamedata/anims/", ALL_YEAR),
    ("gamedata/particles/", ALL_YEAR),
    ("gamedata/sounds/inverno/", ALL_YEAR),
    ("gamedata/sounds/interface/", ALL_YEAR),
    ("gamedata/textures/ui/ui_inverno", ALL_YEAR),
    ("gamedata/textures/ui/ui_icon_heating_pad", ALL_YEAR),
    ("gamedata/textures/usable_items/", ALL_YEAR),
    ("gamedata/textures/pfx/", ALL_YEAR),
    ("gamedata/textures/fx/inverno_", ALL_YEAR),
    ("gamedata/sounds/material/", STEPS),
    ("gamedata/", WINTER),
]
# an archive is INVERNO's when it carries both
KNOWS = ("gamedata/scripts/project_inverno_mcm.script",
         "gamedata/scripts/inverno_snowfall_system.script")
# translators: "Install a new mod from archive" is an item of MO2's menu
OTHER = N_("%s is the INVERNO that comes with an installer. This sets up the one made for "
           "Atmospherics, \"Project INVERNO.7z\" on INVERNO's Google Drive. MO2 installs the "
           "other: Install a new mod from archive. INVERNO 1.11 needs Atmospherics off; the "
           "README's INVERNO section says how to run it with Seasons.")


def part_of(dest):
    """The part a file goes into, by its path under the mod folder; None when it's left out."""
    low = dest.replace("\\", "/").casefold()
    for start, part in RULES:
        if low.startswith(start):
            return part
    return None


def has_scripts(pkg):
    """Whether the archive carries INVERNO's scripts, in whatever folder of it."""
    names = ["/" + m.replace("\\", "/").casefold() for m, __ in pkg.members]
    return all(any(n.endswith("/" + k) for n in names) for k in KNOWS)


class Plan(object):
    """INVERNO's archive split into the three parts. .pkg  the archive as mod_install reads
    it; .parts  {part: [(member, dest)]}; .left  [(member, dest)] left out. Raises
    mod_install.ArchiveError when the archive can't be read or isn't INVERNO's, and
    MissingPackage when reading it needs a package."""

    def __init__(self, archive):
        pkg = mi.Package(archive)
        if pkg.problem and has_scripts(pkg):
            raise mi.ArchiveError(_(OTHER) % os.path.basename(archive))
        if pkg.problem:
            raise mi.ArchiveError(pkg.problem)
        files = pkg.files()
        low = {d.replace("\\", "/").casefold() for __, d in files}
        if not all(k in low for k in KNOWS):
            raise mi.ArchiveError(_("%s isn't Project INVERNO's base module: it has no "
                                    "INVERNO scripts.") % os.path.basename(archive))
        self.pkg = pkg
        self.parts = {p: [] for p in PARTS}
        self.left = []
        for m, d in files:
            part = part_of(d)
            (self.parts[part] if part else self.left).append((m, d))

    def size(self, part):
        return sum(self.pkg.sizes.get(m, 0) for m, __ in self.parts[part])

    def made(self):
        """The parts with files, in order."""
        return [p for p in PARTS if self.parts[p]]


class _Part(object):
    """One part, as mod_install.install takes a package: a plain archive of its files."""

    def __init__(self, plan, part):
        pkg = plan.pkg
        self.archive, self.members, self.sizes = pkg.archive, pkg.members, pkg.sizes
        self.name, self.version, self.about = part, pkg.version, pkg.about
        self.fomod, self.problem = None, None
        self.chosen = list(plan.parts[part])

    def files(self, chosen=None):
        return list(self.chosen)

    def size(self, chosen=None):
        return sum(self.sizes.get(m, 0) for m, __ in self.chosen)


def taken(plan, mods=None):
    """The parts with files that a folder in mods\\ already has the name of."""
    mods = mods or season.MODS
    return [p for p in plan.made() if os.path.lexists(os.path.join(mods, p))]


def install(plan, progress=None, mods=None):
    """Install each part with files as a mod of its own; returns their names. progress(done,
    total) in bytes, over all of them. Refuses, with ArchiveError, when a folder of one's
    name is there already: INVERNO set up before. A failure, or a cancel from progress,
    takes out the parts already made, so nothing half-made stays."""
    mods = os.path.abspath(mods or season.MODS)
    there = taken(plan, mods)
    if there:
        raise mi.ArchiveError(_("INVERNO is set up already: %s. To set it up again, from a "
                                "newer archive, remove those mods in MO2 first.")
                              % ", ".join("\"%s\"" % p for p in there))
    parts = plan.made()
    total = sum(plan.size(p) for p in parts)
    made, base = [], [0]

    def tick(done, __):
        if progress:
            progress(base[0] + done, total)

    try:
        for p in parts:
            mi.install(_Part(plan, p), p, progress=tick if progress else None, mods=mods)
            made.append(p)
            base[0] += plan.size(p)
        with open(os.path.join(mods, ALL_YEAR, TURN_ON), "w") as f:
            f.write("Seasons of the Zone's play.bat turns this mod on at its next launch, "
                    "once, and deletes this file.\n")
    except BaseException:
        for p in made:
            mi._remove(os.path.join(mods, p))
        raise
    return made
