#!/usr/bin/env python3
r"""Set up Seasons of the Zone without editing seasons_config.py by hand.

configure.bat opens the window. The same changes can be made with commands, run in the
GAMMA folder (use python in place of py if that is how your Python starts):

  py _tools\configure.py list                    the seasonal mods, events and calendar
  py _tools\configure.py add "<mod>" --when winter "deep winter" [--above "<mod>"]
  py _tools\configure.py remove "<mod>"
  py _tools\configure.py event <name> <MM-DD> [<MM-DD>]
  py _tools\configure.py event <name> --weekdays sat sun
  py _tools\configure.py event <name> --days 1 15 last [--months dec jan]
  py _tools\configure.py event <name> --weekdays mon --weeks first [--between 12-01 02-28]
  py _tools\configure.py event <name> --remove
  py _tools\configure.py season                  your own seasons
  py _tools\configure.py season "<name>" <MM-DD> <MM-DD>    add or change one, a week or
                                                longer; it runs on top of the season it
                                                falls in
  py _tools\configure.py season "<name>" --rename "<new>" | --remove
  py _tools\configure.py spell                   your spells
  py _tools\configure.py spell "<name>" --in summer --chance 3 [--days 1 2] [--as winter]
                                                a short stretch, 1 to 6 days, that starts by
                                                chance; --as is the season it brings
  py _tools\configure.py spell "<name>" --rename "<new>" | --remove
  py _tools\configure.py mcm                     other mods' MCM options that follow the
                                                season
  py _tools\configure.py mcm --find <words>      MCM's options with those words in their
                                                names, and their values now
  py _tools\configure.py mcm <page/option> --in winter "deep winter" --to true --else false
  py _tools\configure.py mcm <page/option> --set "deep winter=2" winter=1.5 --else 1
  py _tools\configure.py mcm <page/option> --remove
  py _tools\configure.py calendar                when each season starts
  py _tools\configure.py calendar summer=5-1 "deep winter=11-15" [--only]
  py _tools\configure.py calendar --off "late winter" | --on "late winter"
  py _tools\configure.py calendar --dates met | --reset
  py _tools\configure.py dice                    MCM's dice, which can roll another season
                                                at each launch: on or off, and the chance
  py _tools\configure.py dice on --chance 40 | dice off
  py _tools\configure.py name                    what the seasons are called
  py _tools\configure.py name "deep winter" "The Long Cold" | name "deep winter" --reset
  py _tools\configure.py place                   where the real weather comes from
  py _tools\configure.py place "Kyiv" [--pick 2]  look a place up, and take the weather there
  py _tools\configure.py place --at 50.45 30.52 [--name "Home"] | place --reset
  py _tools\configure.py sound                   the ambient sound mod the soundscape is
                                                taken from, and the others there are
  py _tools\configure.py sound "<mod>" | sound --off  take it from that mod, or none
  py _tools\configure.py lut                     each season's LUT, and the LUT packs found
  py _tools\configure.py lut winter Iris 60 | lut winter --off  give a season a LUT, or none
  py _tools\configure.py accents                 the seasons' accents, built into their LUTs
  py _tools\configure.py accents on | accents off  Seasons' own accents, or none
  py _tools\configure.py accents --packs | --no-packs  on seasons with a LUT pack too, or not
  py _tools\configure.py rain                    the weathers that rain, and whether the
                                                winters take their rain out
  py _tools\configure.py rain --build | rain --off  take it out in the winters, or stop
  py _tools\configure.py inverno                 what setting up Project INVERNO from its
                                                archive would make; --install makes it
  py _tools\configure.py order                   whether play.bat moves seasonal mods in
                                                MO2's list
  py _tools\configure.py order keep | order move  keep your load order as it is, or not
  py _tools\configure.py --advanced              the tabbed editor, not the guided setup
  py mods\<the mod>\_tools\configure.py install  put the tools in the GAMMA folder, or
                                                update them there (configure.bat does it
                                                when opened from the mod's folder)
  py _tools\configure.py preset                  the presets there are
  py _tools\configure.py preset save "<name>" [--about "..."] [--parts calendar mods]
  py _tools\configure.py preset load "<name>" [--parts calendar events mods textures]
  py _tools\configure.py preset show "<name>"

Mod names are as MO2's mod list shows them; a name with a space goes in quotes. --above
is the mod a seasonal mod wins over, worked out from the files they share when left out.
Every change is checked with season.py's rules before it is written, and the previous
file is kept as seasons_config.py.bak, the last twenty in seasons_config-backups.
"""
import argparse
import datetime
import math
import os
import re
import subprocess
import sys

import config_edit as ce
import lang
import season
import winter_rain
from lang import _, N_, ngettext, pgettext

EVENT_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
DAY_BOX = re.compile(r"^\s*\d{1,2}\s*$", re.ASCII)


def label(p, cal=None):
    """A season or period as the player sees it: their own name for a season, if any."""
    return season.season_label(p, cal.names if cal else None)


def title(p, cal=None):
    """label() for the start of a line: a usual name capitalized, the player's as given."""
    if cal is not None and p in cal.names:
        return cal.names[p]
    v = label(p)
    return v[:1].upper() + v[1:]


def comma_list(words):
    """Words in a list, a comma between each, as the player's language writes one."""
    return pgettext("between words in a list", ", ").join(words)


def when_text(when, cal=None):
    return comma_list(label(p, cal) for p in when) or "-"


def days_text(n):
    """"1 day", "31 days"."""
    return ngettext("%d day", "%d days", n) % n


def fail(*lines):
    for l in lines:
        print("  " + l)
    raise SystemExit(1)


def saves_note(name, cal):
    """(what to say, the files, allowed) for a mod whose files put things into saves, as the
    commands and the windows say it; None for a mod with none. `allowed` is whether its
    entry lets play.bat switch it all the same."""
    found = season.mod_save_content(name)
    if not found:
        return None
    extra = dict((cal.toggle.get(name) or {}).get("extra") or [])
    allowed = extra.get(season.SAVE_CONTENT) is True
    return (_(SAVES_ALLOWED) if allowed else _(SAVES_HELD),
            season.save_content_lines(found), allowed)


def stopped_lines(gone):
    """What a removal says of the mods it took off the calendar, on in nothing else."""
    if not gone:
        return []
    return [ngettext("stopped switching %s, on in nothing else; play.bat leaves it as it is "
                     "in MO2",
                     "stopped switching %s, on in nothing else; play.bat leaves them as they "
                     "are in MO2", len(gone)) % ce.few(gone, 6)]


def decimal(text):
    """A number as typed, with a decimal point or a decimal comma, "0,5" as 0.5; anything
    but a finite number is a ValueError."""
    v = float(text.strip().replace(",", "."))
    if not math.isfinite(v):
        raise ValueError(text)
    return v


def loaded():
    season._check_install()
    cal = ce.Calendar()
    if cal.error:
        fail(*([_("seasons_config.py can't be edited here, so nothing was changed:")]
               + ["  " + l for l in cal.error]
               + [_("Fix %s by hand, or open configure.bat and let it start a new, empty one "
                    "(the old file is kept next to it with the date in its name).")
                  % "_tools\\seasons_config.py"]))
    return cal


def have_pillow():
    """Whether Pillow imports, which a broken install does not."""
    try:
        import PIL                                  # noqa: F401
        return True
    except ImportError:
        return False


def draw_dial():
    """season.py dial: hands the saved calendar and names to the game and draws a dial for
    them. Returns (ok, lines). A process of its own, so it reads the file just saved."""
    r = subprocess.run([sys.executable, os.path.join(ce.HERE, "season.py"), "dial"],
                       capture_output=True, text=True, cwd=season.ROOT, encoding="utf-8",
                       errors="replace")
    return r.returncode == 0, [l.strip() for l in (r.stdout + r.stderr).splitlines()
                               if l.strip()]


def dial_sentence(cal):
    """What the game has, once `season.py dial` has run for a saved calendar."""
    if not (cal.custom() or cal.names):
        return [_("The game now uses Polesia's dates and the usual names, on the dial it "
                  "ships with.")]
    if have_pillow():
        return [_("The game now has your dates and names, and the year dial was drawn for "
                  "them.")]
    return [_("The game now has your dates and names. The year dial stays hidden until "
              "Pillow is installed.")]


def fetch_now():
    """fetch_weather.py --force: the weather at a new place, for the game now rather than
    at the next launch. Its lines, credit included; it never fails. It writes them in
    UTF-8, whatever language they are in: a pipe is otherwise in Windows' code page."""
    try:
        r = subprocess.run([sys.executable, os.path.join(ce.HERE, "fetch_weather.py"),
                            "--force"], capture_output=True, text=True, cwd=season.ROOT,
                           encoding="utf-8", errors="replace", timeout=120,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    except subprocess.TimeoutExpired:
        return [_("The weather there comes at the next launch.")]
    return [l.strip() for l in (r.stdout + r.stderr).splitlines() if l.strip()]


def calendar_moved(cal):
    """Would saving change what the game is told: the dates, the names, or a repair that
    changes which CALENDAR or NAMES is in force?"""
    return (cal.dates_changed() or cal.names_changed()
            or bool(cal.fixed_tables & {"CALENDAR", "NAMES"}))


def save(cal, summary=()):
    """Save from a command. Written: the `summary` of what changed, the save's own lines,
    and a changed calendar handed to the game; True. Refused: why, and exit 1, with no word
    of a change that was not made. Nothing to write: False."""
    moved, yours = calendar_moved(cal), cal.yours_changed()
    saved, lines = cal.save()
    if not saved:
        for l in lines:
            print("  " + l)
        raise SystemExit(1)
    if not cal.wrote:
        print("  " + _("Nothing changed: it is already set that way."))
        return False
    for l in list(summary) + lines:
        print("  " + l)
    if moved:
        ok, out = draw_dial()
        for l in out:
            print("  " + l)
    elif yours:
        draw_dial()             # the PDA's and MCM's list of them; the dial is as it was
    return True


def calendar_lines(dates, cal=None):
    """One line per season that is on, and one for those that are off."""
    wins = ce.season_windows(dates)
    days = season.season_lengths(dates)
    out = ["%-14s %-17s %s" % (title(s, cal), wins[s],
                               ngettext("%3d day", "%3d days", days[s]) % days[s])
           for s in season.SEASONS if s in dates]
    off = [label(s, cal) for s in season.SEASONS if s not in dates]
    if off:
        out.append(_("off: %s") % comma_list(off))
    return out


def stranded(cal, dates):
    """Mods on the calendar only in seasons that `dates` has off."""
    return [n for n, c in cal.toggle.items() if c["when"] and all(
        p in season.SEASONS and p not in dates for p in c["when"])]


# --- commands -------------------------------------------------------------------------

def cmd_list(a):
    cal = loaded()
    inst = ce.Install()
    # translators: the word a line of a command's output starts with; the lines are lined up
    print("  %-9s %s" % (pgettext("start of a line", "calendar"), ce.calendar_words(cal)))
    print()
    if not cal.toggle:
        print("  " + _("No seasonal mods yet."))
    width = max([len(n) for n in cal.toggle] + [10])
    gone = "   " + _("<-- not in MO2's mod list")
    for name, c in cal.toggle.items():
        mark = "" if name in inst.names else gone
        print("  %-*s  %s%s" % (width, name, _("on in %s") % when_text(c["when"], cal), mark))
        note = saves_note(name, cal)
        if note and not note[2]:
            print("  %-*s  %s" % (width, "", _("left as it is: its files put things into saves "
                                               "(%s says which)")
                                  % season.command("season.py", "status")))
        if not c["above"]:
            print("  %-*s  %s" % (width, "", _("wins over (none set)")))
        else:
            now = None if inst.listed(c["above"]) else inst.renamed(c["above"], skip=(name,))
            mark = ("" if inst.listed(c["above"])
                    else "   " + _("<-- not in MO2's mod list; play.bat uses %s") % now if now
                    else gone)
            print("  %-*s  %s%s" % (width, "", _("wins over %s") % c["above"], mark))
    cant = _("can't be used; see below")
    if cal.own or cal._bad_own:
        print()
        for name in cal.own_order():
            print("  %-6s %-24s %s  (%s)" % (pgettext("start of a line", "season"), name,
                                             ce.window_text(cal.own[name]),
                                             days_text(season.own_days(cal.own[name]))))
        for name in cal._bad_own:
            print("  %-6s %-24s %s" % (pgettext("start of a line", "season"), name, cant))
    if cal.spells or cal._bad_spells:
        print()
        for name in sorted(cal.spells, key=str.casefold):
            print("  %-6s %-24s %s" % (pgettext("start of a line", "spell"), name,
                                       spell_words(cal, cal.spells[name])))
        for name in cal._bad_spells:
            print("  %-6s %-24s %s" % (pgettext("start of a line", "spell"), name, cant))
    if cal.events or cal.periods or cal._bad_events:
        print()
        for name, md in cal.periods.items():
            print("  %-6s %-17s %s" % (pgettext("start of a line", "period"), name,
                                       _("from %s") % ce.day_text(md)))
        for name, spec in cal.events.items():
            print("  %-6s %-17s %s" % (pgettext("start of a line", "event"), name,
                                       ce.window_text(spec)))
        for name in cal._bad_events:
            print("  %-6s %-17s %s" % (pgettext("start of a line", "event"), name, cant))
    if cal.mcm or cal._bad_mcm:
        print()
        for key, spec in cal.mcm.items():
            print("  %-6s %-24s %s" % (pgettext("start of a line", "MCM"), key,
                                       mcm_words(cal, spec)))
        for key in cal._bad_mcm:
            print("  %-6s %-24s %s" % (pgettext("start of a line", "MCM"), key, cant))
    if cal.layout or cal.sound_src:
        print()
        for name in cal.layout:
            print("  %-14s %s" % (pgettext("start of a line", "texture set"), name))
        print("  %-14s %s" % (pgettext("start of a line", "ambient sound"),
                              cal.sound_src or _("off")))
    if cal.problems:
        print()
        print("  " + _("play.bat can't switch anything until these are fixed:"))
        for p in cal.problems:
            print("  ! " + p)
    if cal.fixes:
        print()
        print("  " + _("Saving from configure.bat also fixes:"))
        for f in cal.fixes:
            print("  - " + f)


def pick_when(words, cal):
    """What --when names, as the config spells it; fails on a word that is none of them."""
    known = cal.known()
    when = []
    for w in words:
        p = ce.resolve(w, known, cal.names)
        if not p:
            fail(_("\"%(name)s\" is not a season, an event or a kind of weather. These are: "
                   "%(known)s") % {"name": w,
                                   "known": comma_list(typed_name(k, cal) for k in known)},
                 _("A name with a space goes in quotes, like %s.")
                 % "--when winter \"deep winter\"")
        when.append(p)
    return when


def typed_name(p, cal=None):
    """A season as a command takes it: the player's own name for it, else its usual name in
    English, whatever language the tools are in. Anything else as it is."""
    return season.custom_names(cal.names if cal else None).get(p) or season.default_label(p)


def typed(p, cal=None):
    """A season or event as it would be typed in a command: in quotes if it has a space."""
    v = typed_name(p, cal)
    return '"%s"' % v if " " in v else v


def cmd_add(a):
    cal = loaded()
    inst = ce.Install()
    name, close = inst.match(a.mod)
    if not name:
        fail(_("No mod named \"%s\" in MO2's mod list.") % a.mod,
             *([_("Did you mean one of these?")] + ["  " + c for c in close] if close else
               [_("Copy the name exactly as MO2's mod list shows it, in quotes.")]))
    if name in season._own_folders():
        fail(_("That is Seasons of the Zone itself. It stays on all year, so it can't be a "
               "seasonal mod."))
    when = pick_when(a.when, cal)
    rivals = ce.anchor_for(inst, name, when, cal.toggle, cal)[2]
    if a.above:
        above, close = inst.match(a.above)
        if not above and a.above in inst.separators:
            above = a.above
        if not above:
            fail(_("No mod named \"%s\" in MO2's mod list for it to win over.") % a.above,
                 *([_("Did you mean one of these?")] + ["  " + c for c in close] if close else
                   [_("Copy the name exactly as MO2's mod list shows it, in quotes.")]))
        if above == name:
            fail(_("A mod can't win over itself. To find the mod it has to win over, run:"),
                 "  " + season.command("season.py", "whowins <a file it ships> --for \"%s\""
                                       % name))
        chain = ce.loops(cal.toggle, name, above)
        if chain:
            fail(_("%(mod)s already wins over this mod, so this one can't win over it as well "
                   "(%(chain)s).") % {"mod": above, "chain": " -> ".join(chain)})
        why = _("as you asked")
    elif name in cal.toggle and inst.listed(cal.toggle[name]["above"]):
        above, why = cal.toggle[name]["above"], _("as it was")
    else:
        above, why = ce.anchor_for(inst, name, when, cal.toggle)[:2]
        if not above:
            fail(_("Can't place it: %(why)s. Name the mod it wins over with %(option)s.")
                 % {"why": why, "option": "--above \"<mod>\""})
    was = cal.toggle.get(name)
    cal.put(name, when, above)
    summary = ["%-9s %s" % (pgettext("start of a line", "changed") if was
                            else pgettext("start of a line", "added"), name)]
    if was:
        summary.append("%-9s %s" % (pgettext("start of a line", "was on in"),
                                    when_text(was["when"], cal)))
    summary += ["%-9s %s" % (pgettext("start of a line", "on in"),
                             when_text(cal.toggle[name]["when"], cal)),
                "%-9s %s  (%s)" % (pgettext("start of a line", "wins over"), above, why)]
    if not save(cal, summary):
        return
    for other, n, both in rivals:
        if other != above:
            print("  %-9s %s" % (pgettext("start of a line", "note"), ngettext(
                "%(mod)s is also on in %(when)s and ships %(n)d of the same files. To make "
                "this mod win them, run the command again with %(option)s.",
                "%(mod)s is also on in %(when)s and ships %(n)d of the same files. To make "
                "this mod win them, run the command again with %(option)s.", n) % {
                    "mod": other, "when": when_text(both, cal), "n": n,
                    "option": "--above \"%s\"" % other}))
    off = [p for p in when if p in season.SEASONS and p not in cal.dates]
    if off:
        on = season.command("configure.py", "calendar --on " + " ".join(typed(s) for s in off))
        print("  %-9s %s" % (pgettext("start of a line", "note"), (
            _("%(seasons)s is off in your calendar, so the mod does not switch on then. To "
              "turn it back on: %(command)s") if len(off) == 1 else
            _("%(seasons)s are off in your calendar, so the mod does not switch on then. To "
              "turn them back on: %(command)s")) % {"seasons": season.seasons_text(off),
                                                    "command": on}))
    if not was:
        print("  %-9s %s" % (pgettext("start of a line", "careful"), _(SWITCH_CAUTION)))
    note = saves_note(name, cal)
    if note:
        text, files, allowed = note
        print("  %-9s %s" % (pgettext("start of a line", "note") if allowed
                             else pgettext("start of a line", "careful"), text))
        for line in files:
            print("  %-9s   %s" % ("", line))
        if not allowed:
            return
    print("  " + _("play.bat switches it from the next launch."))


def cmd_remove(a):
    cal = loaded()
    names = list(cal.toggle)
    hit = next((n for n in names if n == a.mod), None) or next(
        (n for n in names if n.lower() == a.mod.lower()), None)
    if not hit:
        import difflib
        close = difflib.get_close_matches(a.mod, names, n=5, cutoff=0.5)
        fail(_("\"%s\" is not a seasonal mod.") % a.mod,
             *([_("Did you mean one of these?")] + ["  " + c for c in close] if close else
               [_("%s shows them.") % season.command("configure.py", "list")]))
    cal.take(hit)
    save(cal, [_("stopped switching %s; play.bat leaves it as it is in MO2") % hit])


def event_rule(a):
    """The rule the options give, {} for none; fails on a part that does not read."""
    rule = {}
    # the words to type go in as they are: the options take them in English
    if a.weekdays:
        rule["weekdays"] = ce.parse_weekdays(a.weekdays) or fail(
            _("--weekdays takes days of the week, like %(days)s, or %(weekends)s or "
              "%(workdays)s.") % {"days": "sat sun", "weekends": "weekends",
                                  "workdays": "workdays"})
    if a.days:
        rule["days"] = ce.parse_month_days(a.days) or fail(
            _("--days takes days of the month, 1 to 31, or %(last)s, like %(example)s.")
            % {"last": "last", "example": "1 15 last"})
    if a.weeks:
        rule["weeks"] = ce.parse_weeks(a.weeks) or fail(
            _("--weeks takes %s.") % lang.or_list(("first", "second", "third", "fourth",
                                                   "fifth", "last")))
    if a.months:
        rule["months"] = ce.parse_months(a.months) or fail(
            _("--months takes months, like %s, or 12 1 2.") % "dec jan feb")
    if a.between:
        s, e = ce.parse_day(a.between[0]), ce.parse_day(a.between[1])
        if not s or not e:
            fail(_("--between takes two dates, month-day, like 12-01 02-28."))
        rule["within"] = (s, e)
    return rule


def cmd_event(a):
    cal = loaded()
    name = a.name.strip().lower()
    have = next((n for n in list(cal.events) + list(cal._bad_events) if n.lower() == name),
                None)
    if a.remove:
        if not have:
            fail(_("There is no event called \"%(name)s\". %(command)s shows the events.")
                 % {"name": a.name.strip(), "command": season.command("configure.py", "list")})
        users = cal.users_of(have)
        if users:
            # translators: Delete event is the button in the window
            fail(_("These seasonal mods still use %s. Uncheck it for them first (the Delete "
                   "event button in configure.bat does both), then remove it:") % have,
                 *["  " + u for u in users])
        follows = cal.mcm_users(have)
        if follows:
            fail(_("These MCM settings still follow %s. Change them first, with %s, then "
                   "remove it:") % (have, season.command("configure.py", "mcm")),
                 *["  " + k for k in follows])
        cal.events.pop(have, None)
        cal._bad_events.pop(have, None)
        save(cal, [_("removed event %s") % have])
        return
    if not EVENT_NAME.match(name):
        # translators: English letters, a to z: an event's name takes no others
        fail(_("An event name is lowercase letters, digits and underscores, like %(one)s or "
               "%(other)s.") % {"one": "christmas", "other": "new_year"})
    if (name in season.SEASONS or name in cal.periods or name in season.WEATHER_NAMES
            or ce.resolve(name, season.SEASONS, cal.names)):
        fail(_("\"%s\" is already taken by a season, a period or a kind of weather. Pick "
               "another name.") % name)
    if any(n.casefold() == name for n in list(cal.own) + list(cal.spells)):
        fail(_("\"%s\" is already the name of a season of your own or a spell. Pick another "
               "name.") % name)
    rule = event_rule(a)
    if rule:
        if a.start:
            fail(_("A rule can't also take a first and last day. Give dates with --between, "
                   "like --between 12-01 02-28."))
        spec = rule
    else:
        if not a.start:
            fail(_("Give the first day, like 12-24, and the last day if it runs more than one "
                   "day. Or give a rule, like %s.") % "--weekdays sat sun")
        start = ce.parse_day(a.start)
        end = ce.parse_day(a.end) if a.end else start
        if not start or not end:
            fail(_("Dates are month-day, like 12-24."))
        spec = (start, end)
    problems = season.event_problems(name, spec)
    if problems:
        fail(*([_("Not saved:")] + problems))
    key = have or name
    cal.events[key] = ce.norm_event(spec)
    cal._bad_events.pop(key, None)
    if not save(cal, [_("event %(name)s  %(when)s") % {"name": key,
                                                       "when": ce.window_text(spec)}]):
        return
    if isinstance(spec, tuple) and spec[0] > spec[1]:
        print("  %-7s %s" % (pgettext("start of a line", "note"),
                             _("it runs across the new year")))
    if (2, 29) in (spec if isinstance(spec, tuple) else ()):
        print("  %-7s %s" % (pgettext("start of a line", "note"),
                             _("February 29 comes only in leap years")))


def cmd_season(a):
    """A season of the player's own: shown, added, changed, renamed or removed."""
    cal = loaded()
    if not a.name:
        if not cal.own:
            print("  " + _("No seasons of your own yet. To add one:"))
            print("  " + season.command("configure.py",
                                        "season \"Wormhole season\" 08-01 08-31"))
        for n in cal.own_order():
            print("  %-24s %s  (%s)" % (n, ce.window_text(cal.own[n]),
                                        days_text(season.own_days(cal.own[n]))))
        return
    name = a.name.strip()
    have = next((n for n in list(cal.own) + list(cal._bad_own)
                 if n.casefold() == name.casefold()), None)
    if (a.remove or a.rename) and not have:
        fail(_("You have no season called \"%(name)s\". %(command)s shows yours.")
             % {"name": name, "command": season.command("configure.py", "season")})
    if a.remove:
        spells = cal.spells_only_in(have)
        gone = cal.take_own(have)
        save(cal, [_("removed season %s") % have]
             + [_("removed spell %s, which could start only in it") % s for s in spells]
             + stopped_lines(gone) + dropped_lines(cal.mcm_dropped))
        return
    if a.rename:
        new = a.rename.strip()
        if have not in cal.own:
            fail(_("%s can't be used as it is. Give it dates first, then rename it:") % have,
                 "  " + season.command("configure.py", "season \"%s\" 08-01 08-31" % have))
        # one play.bat can't use has its name too: renaming onto it would throw it away
        if any(n.casefold() == new.casefold() and n != have
               for n in list(cal.own) + list(cal._bad_own)):
            fail(_("You have a season called \"%s\" already.") % new)
        cal.put_own(new, cal.own[have], was=have)
        save(cal, [_("renamed season %(old)s to %(new)s") % {"old": have, "new": new}])
        return
    if not a.start or not a.end:
        fail(_("Give the first and the last day, month-day, like:"),
             "  " + season.command("configure.py", "season \"%s\" 08-01 08-31" % name))
    start, end = ce.parse_day(a.start), ce.parse_day(a.end)
    if not start or not end:
        fail(_("Dates are month-day, like 08-01."))
    if (2, 29) in (start, end):
        # its days can't be counted for the summary below; the refusal is play.bat's
        fail(*([_("Not saved, because play.bat would refuse the result:")]
               + season.own_problems({have or name: (start, end)})))
    if any(n.casefold() == name.casefold() for n in cal.spells):
        fail(_("You have a spell called \"%s\" already.") % name)
    if not have and len(cal.own) >= season.OWN_MOST:
        fail(ngettext("You have %d season of your own, as many as the year has room for. "
                      "Remove one first.",
                      "You have %d seasons of your own, as many as the year has room for. "
                      "Remove one first.", len(cal.own)) % len(cal.own))
    key = have or name
    was = cal.own.get(key)
    cal.put_own(key, (start, end))
    said = {"name": key, "when": ce.window_text((start, end)),
            "days": days_text(season.own_days((start, end)))}
    if not save(cal, [(_("changed season %(name)s  %(when)s  (%(days)s)") if was else
                       _("added season %(name)s  %(when)s  (%(days)s)")) % said]):
        return
    if not cal.users_of(key):
        print("  " + _("To have a mod on in it: %s") % season.command(
            "configure.py", "add \"<mod>\" --when \"%s\"" % key))


def spell_words(cal, spec):
    """A spell in words: where it starts, how likely, how long, what it brings, how often."""
    lo, hi = spec["days"]
    often = season.spells_a_year(spec, cal.where)
    # translators: a spell in short: where, the chance, how long, what it brings, how often
    return _("in %(seasons)s, %(chance)s%% a day, %(days)s; %(brings)s; %(often)s") % {
        "seasons": lang.and_list(label(p, cal) for p in spec["in"]),
        "chance": "%g" % spec["chance"],
        # English says days here, even for a range that ends at one
        "days": days_text(lo) if lo == hi else ngettext(
            "%(lo)d to %(hi)d days", "%(lo)d to %(hi)d days", hi) % {"lo": lo, "hi": hi},
        "brings": (_("brings %s") % label(spec["as"], cal) if spec["as"]
                   else _("the season stays")),
        "often": often_words(often)}


def often_words(n):
    """How often something happens, from the times a year on average."""
    if n >= 1.5:
        return ngettext("about %d time a year", "about %d times a year", round(n)) % round(n)
    if n >= 0.75:
        return _("about once a year")
    if n > 0:
        every = max(2, round(1 / n))
        return ngettext("about once every %d year", "about once every %d years",
                        every) % every
    return _("never")


def cmd_spell(a):
    """A spell: shown, added, changed, renamed or removed."""
    cal = loaded()
    if not a.name:
        if not cal.spells:
            print("  " + _("No spells yet. To add one:"))
            print("  " + season.command("configure.py", "spell \"Summer frost\" --in summer "
                                        "--chance 3 --days 1 2 --as winter"))
        for n in sorted(cal.spells, key=str.casefold):
            print("  %-24s %s" % (n, spell_words(cal, cal.spells[n])))
        return
    name = a.name.strip()
    have = next((n for n in list(cal.spells) + list(cal._bad_spells)
                 if n.casefold() == name.casefold()), None)
    if (a.remove or a.rename) and not have:
        fail(_("You have no spell called \"%(name)s\". %(command)s shows yours.")
             % {"name": name, "command": season.command("configure.py", "spell")})
    if a.remove:
        gone = cal.take_spell(have)
        save(cal, [_("removed spell %s") % have] + stopped_lines(gone)
             + dropped_lines(cal.mcm_dropped))
        return
    if a.rename:
        new = a.rename.strip()
        if have not in cal.spells:
            fail(_("%s can't be used as it is. Fix it first with --in, --chance or --days.")
                 % have)
        if any(n.casefold() == new.casefold() and n != have
               for n in list(cal.spells) + list(cal._bad_spells)):
            fail(_("You have a spell called \"%s\" already.") % new)
        cal.put_spell(new, cal.spells[have], was=have)
        save(cal, [_("renamed spell %(old)s to %(new)s") % {"old": have, "new": new}])
        return
    old = dict(cal.spells.get(have, {}))
    if not old and not (a.start and a.chance is not None):
        fail(_("A new spell needs --in and --chance, like:"),
             "  " + season.command("configure.py", "spell \"%s\" --in summer --chance 3 "
                                   "--days 1 2 --as winter" % name))
    spec = dict(old)
    if a.start:
        spec["in"] = tuple(pick_when(a.start, cal))
    if a.chance is not None:
        spec["chance"] = (int(a.chance) if math.isfinite(a.chance) and a.chance == int(a.chance)
                          else a.chance)
    if a.days:
        if len(a.days) > 2:
            fail(_("--days takes one number, or the fewest and the most, like --days 1 2."))
        spec["days"] = (a.days[0], a.days[-1])
    spec.setdefault("days", (1, 1))
    if a.brings is not None:
        spec["as"] = None if a.brings.lower() in ("none", "") else (
            pick_when([a.brings], cal)[0])
    spec.setdefault("as", None)
    key = have or name
    cal.put_spell(key, spec)
    said = {"name": key, "words": spell_words(cal, cal.spells[key])}
    if not save(cal, [(_("changed spell %(name)s  %(words)s") if old else
                       _("added spell %(name)s  %(words)s")) % said]):
        return
    if not cal.users_of(key):
        print("  " + _("To have a mod on during it: %s") % season.command(
            "configure.py", "add \"<mod>\" --when \"%s\"" % key))


def cmd_mcm(a):
    """Another mod's MCM option that follows the season: shown, found, added, changed or
    removed."""
    cal = loaded()
    saved = season.mcm_saved()
    if a.find is not None:
        words = a.find.lower().split()
        hits = [k for k in sorted(saved) if all(w in k.lower() for w in words)]
        for k in hits[:60]:
            print("  %-56s %s" % (k, saved[k]))
        if len(hits) > 60:
            print("  " + _("... and %d more. Add a word to narrow it down.") % (len(hits) - 60))
        if not hits:
            print("  " + (_("MCM's file has no option with \"%s\" in its name.") % a.find
                          if saved else
                          _("MCM's file isn't there yet. Start the game once and open MCM, "
                            "then look again.")))
        return
    if not a.option:
        if not cal.mcm and not cal._bad_mcm:
            print("  " + _("No MCM settings follow the season yet. To add one:"))
            print("  " + season.command("configure.py", "mcm cold_system/winter --in winter "
                                        "\"deep winter\" --to true --else false"))
            print("  " + _("To find an option's name: %s")
                  % season.command("configure.py", "mcm --find winter"))
        for k, s in cal.mcm.items():
            print("  %-40s %s" % (k, mcm_words(cal, s)))
        for k in cal._bad_mcm:
            print("  %-40s %s" % (k, _("can't be used: %s") % " ".join(
                bad_reasons(cal, "mcm", k))))
        return
    key = a.option.strip()
    have = key if (key in cal.mcm or key in cal._bad_mcm) else None
    if a.remove:
        if not have:
            fail(_("No MCM setting follows the season for %(option)s. %(command)s shows yours.")
                 % {"option": key, "command": season.command("configure.py", "mcm")})
        cal.take_mcm(key)
        save(cal, [_("removed the MCM setting for %s; MCM keeps the value it has now")
                   % key])
        return
    kind = mcm_kind(saved.get(key))
    spec = dict(cal.mcm.get(key, {}))
    if (a.start is None) != (a.to is None):
        fail(_("--in and --to go together: the names, and the value in them, like:"),
             "  " + season.command("configure.py", "mcm %s --in winter --to true --else false"
                                   % key))
    pairs = [(n, a.to) for n in a.start or []]
    for item in a.set or []:
        n, eq, v = item.partition("=")
        if not eq:
            fail(_("Give each as name=value, like %s.") % "\"deep winter=2\"")
        pairs.append((n, v))
    for n, v in pairs:
        name = pick_when([n.strip()], cal)[0]
        value, why = mcm_value(v, kind)
        if why:
            fail(why)
        spec.pop(name, None)
        spec[name] = value
    if a.otherwise is not None:
        value, why = mcm_value(a.otherwise, kind)
        if why:
            fail(why)
        spec[season.MCM_ELSE] = value
    elif season.MCM_ELSE not in spec:
        value, why = mcm_value(saved.get(key) or "", kind)
        if why:
            fail(_("A new MCM setting needs --else, its value the rest of the year, like:"),
                 "  " + season.command("configure.py", "mcm %s --in winter --to true --else "
                                       "false" % key))
        spec[season.MCM_ELSE] = value
    if not [n for n in spec if n != season.MCM_ELSE]:
        fail(_("Give the seasons, events, spells or weather it follows, with --in and --to, "
               "or --set."))
    cal.put_mcm(key, spec)
    said = {"option": key, "words": mcm_words(cal, cal.mcm[key])}
    if not save(cal, [(_("changed the MCM setting for %(option)s: %(words)s") if have else
                       _("added an MCM setting for %(option)s: %(words)s")) % said]):
        return
    if key not in saved:
        print("  %-7s %s" % (pgettext("start of a line", "note"), _(
            "MCM's file has no %(option)s yet, so play.bat adds it. Check the name with "
            "%(command)s.") % {"option": key, "command": season.command(
                "configure.py", "mcm --find %s" % key.rsplit("/", 1)[-1])}))


DICE_KEY = "seasons_zone/main/dice"
DICE_CHANCE_KEY = "seasons_zone/main/dice_chance"


def write_dice(on, chance):
    """Set MCM's dice in MCM's own file, where the game's MCM page and play.bat both read
    them: (lines to show, whether they were saved). Not while the game runs, which would
    save its own over them."""
    game = [p for p in season.running() if p.startswith("anomaly")]
    if game:
        return [_("Not saved: %s is running, and would save its own MCM settings over the "
                  "dice. Set them on the mod's MCM page instead, or close the game and save "
                  "again.") % season._and(game)], False
    values = {DICE_KEY: bool(on), DICE_CHANCE_KEY: int(chance)}
    if season.mcm_changes(values) and season.mcm_read_only():
        return [_("Not saved: axr_options.ltx, where MCM keeps its settings, is read-only. "
                  "Take that off in its Properties, and save again.")], False
    season.write_mcm(values)
    return [_("The dice: %s.") % season.dice_setting(on, chance),
            _("play.bat rolls them at each launch from the next one.") if on else
            _("play.bat runs the calendar's season from the next launch.")], True


class Dice(object):
    """MCM's dice as a window holds them until Save: the switch and the chance per launch,
    against what MCM's file has. The advanced editor and the guided setup both show them."""

    def __init__(self, tk):
        prefs = season.read_prefs()
        self.kept = (prefs["dice"], prefs["dice_chance"])
        self.on = tk.BooleanVar(value=prefs["dice"])
        self.chance = tk.StringVar(value=str(prefs["dice_chance"]))
        self.box = self.note = self.edited = None

    def now(self):
        """(on, chance), the chance None while what is typed isn't a whole number from 1
        to 100."""
        text = self.chance.get().strip()
        n = int(text) if text.isdigit() else None
        if n is not None and not 1 <= n <= 100:
            n = None
        return bool(self.on.get()), n

    def dirty(self):
        return self.now() != self.kept

    def build(self, parent, ttk, edited=None, wrap=500):
        """The switch, the chance and a line saying what they come to, in `parent`.
        `edited` runs after each change the player makes."""
        self.edited = edited
        row = ttk.Frame(parent)
        row.pack(anchor="w", fill="x", pady=(6, 0))
        ttk.Checkbutton(row, text=_("Roll the season at launch"), variable=self.on,
                        command=self.changed).pack(side="left")
        ttk.Label(row, text=_("Chance per launch:")).pack(side="left", padx=(18, 4))
        self.box = ttk.Spinbox(row, from_=1, to=100, increment=1, width=5,
                               textvariable=self.chance, command=self.changed)
        self.box.pack(side="left")
        self.box.bind("<KeyRelease>", lambda e: self.changed())
        ttk.Label(row, text="%").pack(side="left", padx=(2, 0))
        self.note = ttk.Label(parent, text="", foreground=GREY, wraplength=wrap,
                              justify="left")
        self.note.pack(anchor="w", pady=(4, 0))
        self.show()

    def changed(self):
        """A click or a key in either box. Switched off, a chance that isn't 1 to 100 goes
        back to the saved one, since its box can't be typed in then."""
        on, n = self.now()
        if not on and n is None:
            self.chance.set(str(self.kept[1]))
        self.show()
        if self.edited:
            self.edited()

    def show(self):
        on, n = self.now()
        self.box.configure(state="normal" if on else "disabled")
        if n is None:
            self.note.configure(text=_("The chance is a whole number from 1 to 100."),
                                foreground=RED)
        else:
            self.note.configure(text=season.cap_first(season.dice_setting(on, n)) + ".",
                                foreground=GREY)

    def save(self):
        """Write the dice to MCM's file: (lines to show, whether they were saved)."""
        on, n = self.now()
        lines, saved = write_dice(on, n)
        if saved:
            self.kept = (on, n)
        return lines, saved


def cmd_dice(a):
    """MCM's dice: shown, switched on or off, or given another chance."""
    prefs = season.read_prefs()
    on, chance = prefs["dice"], prefs["dice_chance"]
    if a.state is None and a.chance is None:
        print("  " + _("The dice: %s.") % season.dice_setting(on, chance))
        if not on:
            print("  " + _("To roll them: %s") % season.command("configure.py",
                                                               "dice on --chance 25"))
        return
    if a.chance is not None and not 1 <= a.chance <= 100:
        fail(_("The chance is a whole number from 1 to 100; at 100 every launch rolls."))
    lines, saved = write_dice(on if a.state is None else a.state == "on",
                              chance if a.chance is None else a.chance)
    if not saved:
        fail(*lines)
    for line in lines:
        print("  " + line)


def cmd_calendar(a):
    cal = loaded()
    # argparse files "summer=5-1" after --off or --on under that option
    for opt in (a.off, a.on):
        for x in list(opt or []):
            if "=" in x:
                opt.remove(x)
                a.starts.append(x)
    if a.reset and a.dates:
        fail(_("--reset and --dates each set the whole calendar; give one."))
    if a.dates and a.only:
        fail(_("--dates turns every season on and --only turns some off; give one."))

    def name(n):
        s = ce.resolve(n, season.SEASONS, cal.names)
        if not s:
            fail(_("\"%(name)s\" is not a season. These are: %(seasons)s") % {
                "name": n, "seasons": comma_list(typed_name(s, cal) for s in season.SEASONS)},
                _("A name with a space goes in quotes, like %s.") % "--off \"late winter\"")
        return s

    moves = {}
    for arg in a.starts:
        n, eq, day = arg.partition("=")
        if not eq:
            fail(_("Give each season as name=month-day, like %s.") % "summer=5-20")
        md = ce.parse_day(day)
        if not md:
            fail(_("\"%s\" is not a date. Dates are month-day, like 5-20.") % day)
        s = name(n)
        if s in moves:
            fail(_("%s is given twice.") % title(s, cal))
        moves[s] = md
    on = [name(n) for n in a.on or []]
    off = [name(n) for n in a.off or []]
    for s in set(on) & set(off):
        fail(_("%s is both turned on and turned off.") % title(s, cal))
    for s in set(moves) & set(off):
        fail(_("%s is both moved and turned off.") % title(s, cal))
    if a.only and not moves:
        fail(_("--only needs the seasons to keep, like %s.")
             % "summer=5-20 \"deep winter=12-1\"")

    if not (a.reset or a.dates or moves or on or off):
        print("  %s" % (_("Your own dates:") if cal.custom()
                        else _("Polesia's dates, the default:")))
        for l in calendar_lines(cal.dates, cal):
            print("  " + l)
        for p in cal.calendar_bad + cal.names_bad:
            print("  ! " + p)
        return
    dates = dict(cal.dates)
    if a.reset:
        dates = ce.polesia()
    elif a.dates:
        dates = ce.meteorological() if a.dates == "met" else ce.polesia()
    if a.only:
        dates = {}
    for s in on:
        dates.setdefault(s, ce.polesia()[s])
    for s in off:
        dates.pop(s, None)
    dates.update(moves)
    problems = season.calendar_problems(dates)
    if problems:
        fail(*([_("Not saved:")] + problems))
    # a spell can't bring a season that is off: said with the way out, rather than as the
    # rule it breaks
    brought = sorted(n for n, s in cal.spells.items() if s.get("as") and s["as"] not in dates)
    if brought:
        fail(*([_("Not saved: these spells bring a season that would be off:")]
               + ["  %s  (%s)" % (n, label(cal.spells[n]["as"], cal)) for n in brought]
               + [_("Change what each brings first, or take it off, like:"),
                  "  " + season.command("configure.py", "spell \"%s\" --as none"
                                        % brought[0]),
                  "  " + season.command("configure.py", "spell \"%s\" --remove"
                                        % brought[0])]))
    cal.set_dates(dates)
    if not save(cal, calendar_lines(dates, cal)):
        return
    for n in stranded(cal, dates):
        print("  %-7s %s" % (pgettext("start of a line", "note"), _(
            "%s is on only in seasons that are off, so it never switches on. Give it other "
            "seasons, or turn one of them back on.") % n))


def cmd_name(a):
    cal = loaded()
    if not a.season:
        # the seasons as the command takes them, and their names
        for s in season.SEASONS:
            print("  %-12s %s" % (season.default_label(s), cal.names[s] if s in cal.names
                                  else _("(its usual name)")))
        for p in cal.names_bad:
            print("  ! " + p)
        return
    s = ce.resolve(a.season, season.SEASONS, cal.names)
    if not s:
        fail(_("\"%(name)s\" is not a season. These are: %(seasons)s") % {
            "name": a.season,
            "seasons": comma_list(season.default_label(s) for s in season.SEASONS)})
    names = dict(cal.names)
    if a.reset:
        names.pop(s, None)
    elif not a.name or not a.name.strip():
        fail(_("Give the name in quotes, like: %s")
             % season.command("configure.py", "name \"deep winter\" \"The Long Cold\""))
    else:
        names[s] = a.name.strip()
    problems = season.names_problems(names)
    if problems:
        fail(*([_("Not saved:")] + problems))
    cal.set_names(names)
    usual = season.cap_first(season.usual_name(s))
    save(cal, [_("%(season)s is now called \"%(name)s\"") % {"season": usual,
                                                             "name": cal.names[s]}
               if s in cal.names else _("%s has its usual name again") % usual])


def cmd_place(a):
    import fetch_weather as fw
    cal = loaded()
    if not (a.text or a.at or a.reset):
        print("  " + (_("The weather comes from %s.") if cal.place else
                      _("The weather comes from %s, the default.")) % ce.place_text(cal.place))
        for p in cal.place_bad:
            print("  ! " + p)
        return
    if a.reset and (a.text or a.at):
        fail(_("--reset brings Chornobyl back; give it on its own."))
    if a.text and a.at:
        fail(_("Give a place to look up, or --at and its coordinates, not both."))
    if a.reset:
        place = None
    elif a.at:
        lat, lon = a.at
        place = {"name": (a.name or "%.2f, %.2f" % (lat, lon)).strip(), "lat": lat, "lon": lon}
    else:
        try:
            found = fw.search(a.text)
        except Exception as e:
            fail(_("Couldn't reach open-meteo.com to look it up (%(error)s). Give its "
                   "coordinates instead, like %(example)s.")
                 % {"error": type(e).__name__, "example": "--at 50.45 30.52 --name Kyiv"})
        print("  " + fw.places_credit())
        if not found:
            fail(_("No place called \"%s\" was found. Try another spelling, or give its "
                   "coordinates with --at.") % a.text)
        if a.pick and not 1 <= a.pick <= len(found):
            fail(_("--pick takes 1 to %d.") % len(found))
        if not a.pick and len(found) > 1:
            print("  " + _("Several places are called that:"))
            for i, f in enumerate(found, 1):
                print("  %2d  %s" % (i, found_text(f)))
            fail(_("Run the command again with --pick and the number, like %s.") % "--pick 1")
        f = found[(a.pick or 1) - 1]
        place = {"name": f["name"][:season.PLACE_CHARS].strip(), "lat": f["lat"],
                 "lon": f["lon"]}
    if place:
        problems = season.place_problems(place)
        if problems:
            fail(*([_("Not saved:")] + problems))
    cal.set_place(place)
    if save(cal, [_("the weather comes from %s") % ce.place_text(cal.place)]):
        for l in fetch_now():
            print("  " + l)


def cmd_sound(a):
    cal = loaded()
    found = season.sound_sources()
    if not (a.mod or a.off):
        print("  " + (_("The soundscape is taken from \"%s\".") % cal.sound_src if cal.sound_src
                      else _("No ambient sound mod is set, so the soundscape is off.")))
        if cal.sound_src and cal.sound_src not in dict(found):
            print("  ! " + _("\"%s\" is not an enabled mod with ambient sound files.")
                  % cal.sound_src)
        for line in season.sound_shadow_lines(cal.sound_src):
            season._print_lines("  ! ", line)
        if found:
            print("  " + _("Enabled mods with ambient sound files, highest in MO2 first:"))
            for name, files in found:
                print("    %-58s %s" % (name, ngettext("%d file", "%d files", len(files))
                                        % len(files)))
        return
    if a.mod and a.off:
        fail(_("Give a mod or --off, not both."))
    src = None if a.off else a.mod.strip()
    if src and src not in dict(found):
        if not ce.Install().listed(src):
            fail(_("No mod named \"%s\" in MO2's mod list. Use the name exactly as MO2 shows "
                   "it.") % src)
        fail(_("\"%s\" is not an enabled mod with ambient sound files.") % src,
             _("These are: %s") % comma_list(name for name, files in found) if found
             else _("No enabled mod has any."))
    cal.sound_src = src
    save(cal, [_("the soundscape is taken from \"%s\"; play.bat stages it at the next "
                 "launch") % src if src else _("the seasonal soundscape is off")])


def lut_label(source, option, number=None):
    """A LUT as the commands list it: its name, and the pack it comes from, with its number
    there when the pack's file holds several."""
    return "%s  (%s%s%s)" % (season.lut_name(source, option, number), source,
                            ": " + option if option else "",
                            " #%d" % number if number is not None else "")


def lut_row(found, source, option, number):
    """The row of lut_choices' list an entry names, or None. A pack with one LUT is listed
    with no number, and 0 is that LUT too."""
    rows = {r[:3]: r for r in found}
    return rows.get((source, option, number)) or (
        rows.get((source, option, None)) if number == 0 else None)


def lut_need_lines():
    """The archives in MO2's downloads folder the LUT list can't look in, and what for."""
    out = []
    for package, n in season.lut_needs():
        if package:
            # translators: %(ext)s is .7z or .rar; %(package)s is py7zr or rarfile
            out.append(ngettext(
                "%(n)d %(ext)s archive in MO2's downloads folder can't be searched for LUTs "
                "without %(package)s, a Python package. To install it, type this in Command "
                "Prompt: %(cmd)s",
                "%(n)d %(ext)s archives in MO2's downloads folder can't be searched for LUTs "
                "without %(package)s, a Python package. To install it, type this in Command "
                "Prompt: %(cmd)s", n)
                % {"n": n, "ext": ".7z" if package == "py7zr" else ".rar", "package": package,
                   "cmd": season._python() + " -m pip install " + package})
        else:
            out.append(ngettext(
                "%d .rar archive in MO2's downloads folder can't be searched for LUTs without "
                "WinRAR or 7-Zip installed.",
                "%d .rar archives in MO2's downloads folder can't be searched for LUTs without "
                "WinRAR or 7-Zip installed.", n) % n)
    return out


def cmd_lut(a):
    cal = loaded()
    found = season.lut_choices()
    if not (a.season or a.off):
        if cal.luts or cal._bad_luts:
            print("  " + _("Each season's LUT, moved from the game's LUT toward it:"))
            for s in season.SEASONS:
                if s in cal.luts:
                    source, option, percent, number = season.lut_spec(cal.luts[s])
                    # one not listed can still be there: the pack has it on its own too, or
                    # holds several and the entry has no number, or one past the end
                    n = (1 if lut_row(found, source, option, number)
                         else season.lut_stack(source, option)[0])
                    print("    %-14s %3d%%  %s%s" % (
                        typed_name(s, cal), percent, lut_label(source, option, number),
                        "" if n else "   ! " + _("not found")))
                    fault = season.lut_fault(s, source, option, number, n) if n > 1 else None
                    if fault:
                        print("      ! " + fault)
            # as written by hand: giving the season a LUT, or none, replaces it
            for s, spec in cal._bad_luts.items():
                print("    %-14s %s" % (typed_name(s, cal), _("can't be used: %s") % " ".join(
                    reason(p) for p in season.lut_problems({s: spec}))))
        else:
            print("  " + _("No season has a LUT."))
        if found:
            print("  " + _("The LUTs in MO2's downloads folder and its mods:"))
            for source, option, number, name in found:
                print("    " + lut_label(source, option, number))
        else:
            print("  " + _("No LUT packs found in MO2's downloads folder or in its mods."))
        for line in lut_need_lines():
            print("  ! " + line)
        return
    if a.off and not a.season:
        for s in list(cal.luts) + list(cal._bad_luts):
            cal.set_lut(s, None)
        save(cal, [_("no season has a LUT; play.bat turns Seasonal LUT off at the next "
                     "launch")])
        return
    s = ce.resolve(a.season, list(season.SEASONS), cal.names)
    if not s:
        fail(_("\"%(name)s\" is not one of the six seasons: %(known)s")
             % {"name": a.season, "known": comma_list(typed_name(k, cal)
                                                     for k in season.SEASONS)})
    if a.off:
        cal.set_lut(s, None)
        save(cal, [_("%s has no LUT") % typed_name(s, cal)])
        return
    if not a.lut:
        fail(_("Name the LUT, as the list shows it: %s") % season.command("configure.py", "lut"))
    # --from is the pack, or the option folder in it, for a pack with the name in two
    pack = (a.source or "").strip().casefold()
    hits = [r for r in found if r[3].casefold() == a.lut.strip().casefold()
            and (not pack or pack in (r[0].casefold(), (r[1] or "").casefold()))]
    if not hits:
        hits = [r for r in found if r[0].casefold() == a.lut.strip().casefold()]
    if not hits:
        fail(_("No LUT named \"%s\" in MO2's downloads folder or its mods.") % a.lut,
             _("These are: %s") % comma_list(r[3] for r in found)
             if found else _("No LUT packs found there."), *lut_need_lines())
    if len(hits) > 1 and len({r[3].casefold() for r in hits}) > 1:
        # translators: %s is a pack's file name; the pack's LUTs follow, one a line
        fail(_("%s holds more than one LUT. Name one of them:") % a.lut,
             *["    " + lut_label(*r[:3]) for r in hits])
    if len(hits) > 1:
        fail(_("More than one pack has a LUT named \"%s\". Add --from with the pack:") % a.lut,
             *["    " + lut_label(*r[:3]) for r in hits])
    percent = 50 if a.percent is None else a.percent
    if not 1 <= percent <= 100:
        fail(_("The percent is a whole number from 1 to 100."))
    source, option, number, name = hits[0]
    cal.set_lut(s, season.lut_entry(source, option, percent, number))
    save(cal, [_("%(season)s's LUT is %(lut)s at %(percent)d%%; play.bat builds Seasonal LUT "
                 "at the next launch") % {"season": typed_name(s, cal),
                                          "lut": name, "percent": percent}])


def have_numpy():
    """Whether numpy imports, which building the seasons' accents needs. It looks again
    for a package pip put in since the last look."""
    import importlib
    importlib.invalidate_caches()
    return season._numpy() is not None


def numpy_line():
    return _("Building the accents needs numpy, a Python package. To install it, type this in "
             "Command Prompt: %s") % (season._python() + " -m pip install numpy")


def accent_words(accent):
    """A season's accents as the config writes them: "vibrance 0.5, tint (1.0, 1.0, 1.1)"."""
    return ", ".join("%s %s" % (k, ce.literal(v)) for k, v in accent.items())


def accent_lines(cal):
    """What the accents do in a setup, beyond the list of them: on packs or not, and a word
    when they reach no season at all."""
    if not cal.accents_on():
        return []
    if cal.accents_on_packs is True:
        out = [_("They go on seasons with a LUT pack too. To keep a pack as its author made "
                 "it: %s") % season.command("configure.py", "accents --no-packs")]
    else:
        out = [_("A season with a LUT pack shows the pack as its author made it, mixed by your "
                 "percent. To put the accents on it too: %s")
               % season.command("configure.py", "accents --packs")]
    if not cal.accented_seasons():
        out.append("! " + _("Each season with accents has a LUT pack, so none gets them."))
    return out


def cmd_accents(a):
    cal = loaded()
    if a.state is None and a.packs is None:
        if cal.accents_on():
            print("  " + (_("Seasons' own accents are on, built into each season's LUT:")
                          if cal.accents is True else
                          _("Accents of your own are on, from seasons_config.py:")))
            built = cal.accented_seasons()
            for s, accent in season.accents_wanted(cal.accents).items():
                print("    %-14s %s%s" % (typed_name(s, cal), accent_words(accent),
                                          "" if s in built else
                                          "   (" + _("left out: it has a LUT pack") + ")"))
            for line in accent_lines(cal):
                print("  " + line)
        else:
            print("  " + _("The seasons' accents are off."))
            print("  " + _("To turn Seasons' own on: %s") % season.command("configure.py",
                                                                          "accents on"))
        for p in season.accent_problems(cal.accents) if cal.accents is not None else []:
            print("  ! " + p)
        if cal.accents_on() and not have_numpy():
            print("  ! " + numpy_line())
        return
    said = []
    if a.state is not None:
        cal.set_accents(a.state == "on")
        if cal.accents_on():
            said.append(_("Seasons' own accents are on; play.bat builds them into Seasonal LUT "
                          "at the next launch") if cal.accents is True else
                        _("your own accents stay on; play.bat builds them into Seasonal LUT"))
        elif cal.luts:
            said.append(_("the seasons' accents are off; play.bat builds Seasonal LUT without "
                          "them at the next launch"))
        else:
            said.append(_("the seasons' accents are off; with no season LUT either, play.bat "
                          "turns Seasonal LUT off at the next launch"))
    if a.packs is not None:
        cal.set_accents_on_packs(a.packs)
        said.append(_("the accents go on seasons with a LUT pack too") if a.packs else
                    _("a season with a LUT pack shows the pack as its author made it, and the "
                      "accents color the seasons without one"))
    save(cal, said)
    if cal.accents_on() and not cal.accented_seasons():
        print("  ! " + _("Each season with accents has a LUT pack, so none gets them."))
    if cal.accents_on() and not have_numpy():
        print("  ! " + numpy_line())


def cmd_order(a):
    cal = loaded()
    if a.state is None:
        if cal.keep_order is True:
            print("  " + _("play.bat keeps MO2's load order as it is: it only turns mods on and "
                           "off, and says when one sits above the mod it wins over in MO2's "
                           "left pane."))
            print("  " + _("To let it move them: %s") % season.command("configure.py",
                                                                      "order move"))
        else:
            print("  " + _("play.bat keeps each seasonal mod just below the mod it wins over in "
                           "MO2's left pane, and moves one there when it isn't."))
            print("  " + _("To keep your load order as it is: %s")
                  % season.command("configure.py", "order keep"))
        return
    cal.set_keep_order(a.state == "keep")
    save(cal, [_("play.bat keeps MO2's load order as it is from the next launch")
               if a.state == "keep" else
               _("play.bat moves each seasonal mod just below the mod it wins over from the next "
                 "launch")])


def rain_lines(want, inst):
    """The weathers that rain, counted by the mod MO2 takes each from, highest first, and
    after them what is left out."""
    by = {}
    left = ["- " + line for line in season.rain_reserved(inst.order)]
    for mod, path, digest in want.values():
        by.setdefault(mod, []).append(path)
    if not by:
        return left or [_("No enabled mod has a weather that rains.")]
    rank = {n: i for i, (n, on) in enumerate(inst.order)}
    out = [_("Weathers that rain, by the mod MO2 takes them from, highest first:")]
    for mod in sorted(by, key=lambda m: rank.get(m, -1)):
        n = len(by[mod])
        out.append("  %-58s %s" % (mod[:58], ngettext("%d weather", "%d weathers", n) % n))
    if winter_rain.OVERWRITE in by:
        out.append("! " + _("MO2's overwrite folder wins over every mod, so the weathers in it "
                            "rain in the winters all the same. Move them into a mod of their "
                            "own in MO2."))
    return out + left


def inverno_archives():
    """INVERNO's archives in MO2's downloads folder, the newest first: the ones with INVERNO
    in their names."""
    import mod_install
    d = mod_install.downloads_folder(season.ROOT)
    try:
        names = os.listdir(d)
    except OSError:
        return []
    found = [os.path.join(d, n) for n in names
             if "inverno" in n.casefold() and mod_install.kind(n)]
    return sorted(found, key=lambda p: -os.path.getmtime(p))


def inverno_part_says(part, cal=None):
    """What one part of INVERNO's set up holds, and when it is on."""
    import inverno_setup as inv
    if part == inv.ALL_YEAR:
        return _("on all year: its survival system, which puts items into saves")
    if part == inv.WINTER:
        return (_("on in %s: its textures, terrain and winter ambience")
                % when_text(inv.WHEN[inv.WINTER], cal))
    return _("on in %s: its snow steps") % when_text(inv.WHEN[inv.STEPS], cal)


def inverno_files_text(plan, part):
    n = len(plan.parts[part])
    return "%s, %s" % (ngettext("%d file", "%d files", n) % n, guide_size(plan.size(part)))


def inverno_plan_lines(plan):
    """What a set up from `plan` makes, a line each."""
    out = []
    for part in plan.made():
        out.append("  %-31s %s" % (part, inverno_files_text(plan, part)))
        out.append("  %-31s %s" % ("", inverno_part_says(part)))
    if plan.left:
        n = len(plan.left)
        out.append("  " + ngettext("Left out: %(n)d file, %(files)s, which would take the place "
                                   "of your weather or shader mods' all winter.",
                                   "Left out: %(n)d files, %(files)s and the like, which would "
                                   "take the place of your weather or shader mods' all winter.",
                                   n) % {"n": n, "files": plan.left[0][1]})
    return out


def guide_size(n):
    return (_("%.1f GB") % (n / 2 ** 30) if n >= 2 ** 30 / 10
            else _("%d MB") % max(1, round(n / 2 ** 20)))


def cmd_inverno(a):
    import inverno_setup as inv
    import mod_install
    cal = loaded()
    found = [a.archive]
    if not a.archive:
        found = inverno_archives()
        if not found:
            fail(_("No archive with INVERNO in its name is in MO2's downloads folder. Name "
                   "INVERNO's archive in quotes:"),
                 "  " + season.command("configure.py", "inverno \"<archive>\""))
    elif not os.path.isfile(a.archive):
        fail(_("%s isn't there.") % a.archive)
    # the newest that can be set up: the INVERNO with an installer may be the newer download
    plan, why = None, None
    for archive in found:
        try:
            plan = inv.Plan(archive)
            break
        except mod_install.ArchiveError as e:
            why = why or str(e)
    if plan is None:
        fail(why)
    print("  " + _("%s, set up as Seasons runs INVERNO:") % os.path.basename(archive))
    for line in inverno_plan_lines(plan):
        print(line)
    there = inv.taken(plan)
    if there:
        fail(_("INVERNO is set up already: %s. To set it up again, from a newer archive, "
               "remove those mods in MO2 first.") % ", ".join("\"%s\"" % p for p in there))
    if not a.install:
        print()
        print("  " + _("To set it up:"))
        print("    " + season.command("configure.py", "inverno \"%s\" --install" % archive))
        return
    shown = [-1]

    def progress(done, total):
        pct = int(100 * done / (total or 1))
        if pct // 10 != shown[0] // 10:
            shown[0] = pct
            print("  " + _("unpacking... %d%%") % pct, flush=True)

    try:
        made = inv.install(plan, progress)
    except mod_install.ArchiveError as e:
        fail(str(e))
    inst = ce.Install()
    for part in (inv.WINTER, inv.STEPS):
        if part in made:
            when = list(inv.WHEN[part])
            above = (ce.anchor_for(inst, part, when, cal.toggle, cal)[0]
                     or season.SOTZ)
            cal.put(part, when, above)
    summary = ["%-9s %s" % (pgettext("start of a line", "added"), p) for p in made
               if p in inv.WHEN]
    save(cal, summary)
    print("  " + _("\"%s\" goes on at the next launch, and stays on. Turn off any other INVERNO "
                   "mod in MO2, and take it out of the calendar.") % inv.ALL_YEAR)
    others = [n for n in inst.names if n not in inv.PARTS
              and "inverno" in n.casefold().replace(".", "").replace(" ", "")
              and inv_is(inst, n)]
    for n in others:
        print("  ! " + _("\"%s\" in MO2's list is INVERNO too.") % n
              + (" " + season.command("configure.py", "remove \"%s\"" % n)
                 if n in cal.toggle else ""))


def inv_is(inst, name):
    """Whether the mod `name` carries INVERNO's scripts."""
    import inverno_setup as inv
    files = {f.replace("\\", "/").casefold() for f in inst.files(name)}
    return all(k[len("gamedata/"):] in files or k in files for k in inv.KNOWS)


def cmd_rain(a):
    cal = loaded()
    inst = ce.Install()
    want = winter_rain.wanted(season.MODS, inst.order)
    have = cal.toggle.get(winter_rain.MOD)
    if a.build and a.off:
        fail(_("Give --build or --off, not both."))
    if not (a.build or a.off):
        if have:
            print("  " + _("No Rain in Winter takes the rain out of the weathers in %s.")
                  % when_text(have["when"], cal))
            n = sum(len(x) for x in winter_rain.stale(season.MODS, inst.order))
            # none of its copies there (its folder gone): it is made, not made again
            if n and not winter_rain.made(season.MODS):
                print("  - " + ngettext(
                    "No Rain in Winter isn't made yet: play.bat makes it from %d weather.",
                    "No Rain in Winter isn't made yet: play.bat makes it from %d weathers.", n)
                      % n)
            elif n:
                print("  - " + ngettext(
                    "%d weather changed since it was made; play.bat makes it again at the next "
                    "launch.",
                    "%d weathers changed since it was made; play.bat makes it again at the next "
                    "launch.", n) % n)
        elif want or not season.rain_reserved(inst.order):
            print("  " + _("The weathers rain in the winters as at any other time. To take the "
                           "rain out of them then, run %s")
                  % season.command("configure.py", "rain --build"))
        for line in rain_lines(want, inst):
            print("  " + line)
        return
    # MO2 maps a mod's files when it starts, and writes its list over an edit when it closes
    busy = season.running()
    if busy:
        fail(_("Close %s first. Nothing was changed.") % season._and(busy))
    if a.off:
        if not have:
            fail(_("No Rain in Winter is not set up, so there is nothing to stop."))
        cal.take(winter_rain.MOD)
        if save(cal, [_("stopped taking the rain out of the weathers in the winters")]):
            if season.disable_mod(winter_rain.MOD):
                print("  " + _("No Rain in Winter is disabled in MO2."))
        return
    if not want:
        fail(" ".join(season.rain_reserved(inst.order)) or
             _("No enabled mod has a weather that rains, so there is no rain to take out."))
    above = winter_rain.anchor(season.MODS, inst.order, list(want))
    if not above:
        fail(_("Every weather that rains is in MO2's overwrite folder, which wins over every "
               "mod. Move them into a mod of their own in MO2 first."))
    sources, lines = winter_rain.build(season.MODS, inst.order)
    n = sum(len(f) for f in sources.values())
    when = have["when"] if have else list(winter_rain.WHEN)
    summary = [ngettext("took the rain out of %(n)d weather (%(lines)d lines), in \"%(mod)s\"",
                        "took the rain out of %(n)d weathers (%(lines)d lines), in \"%(mod)s\"",
                        n) % {"n": n, "lines": lines, "mod": winter_rain.MOD},
               "%-9s %s" % (pgettext("start of a line", "on in"), when_text(when, cal)),
               "%-9s %s" % (pgettext("start of a line", "wins over"), above)]
    if have and have["above"] == above:
        for line in summary:                # the calendar has it so already
            print("  " + line)
    else:
        cal.put(winter_rain.MOD, when, above)
        save(cal, summary)
    for line in rain_lines(want, inst)[1:]:
        print("  " + line)
    print("  " + _("play.bat switches it from the next launch, and makes it again when one of "
                   "those weathers changes."))


def found_text(f):
    """A place the search found, as the lists show it."""
    return "%s%s   %s" % (f["name"], " - " + f["where"] if f["where"] else "",
                          ce.place_text(dict(f, name=""))[1:].strip("() "))


def parts_text(parts):
    """A preset's parts in words: "calendar and season names; seasonal mods"."""
    return "; ".join(_(ce.PART_TEXT[x]) for x in parts)


def cmd_preset(a):
    files = ce.preset_files()
    if not a.action or a.action == "list":
        if not files:
            print("  " + _("No presets yet. Save one with: %s")
                  % season.command("configure.py", "preset save \"<name>\""))
            return
        for name, path in files.items():
            p, problems = ce.read_preset(path)
            parts = ce.preset_parts(p) if p else []
            print("  %-26s %s%s" % (name, parts_text(parts) or "-",
                                    "   " + _("(can't be used; %s says why)") % "preset show"
                                    if problems else ""))
            if p and p["about"]:
                print("  %-26s %s" % ("", ce.preset_about(p)))
        return
    if not a.name:
        fail(_("Name the preset, in quotes if it has spaces."))
    if a.action == "save":
        name = a.name.strip()
        if not ce.PRESET_NAME.match(name):
            # translators: English letters, A to Z: a preset's name takes no others
            fail(_("A preset name is up to 40 letters, digits, spaces and - _ . , ' ( )."))
        same = next((n for n in files if n.lower() == name.lower()), None)
        if same:
            old = ce.read_preset(files[same])[0]
            if old and old["shipped"]:
                fail(_("\"%s\" comes with the tool; save yours under another name.") % same)
            if not a.force:
                fail(_("There is already a preset called \"%s\". Add --force to replace it.")
                     % same)
            name = same
        cal = loaded()
        if cal.problems:
            fail(*([_("Not saved as a preset. Fix these in seasons_config.py first:")]
                   + cal.problems))
        parts = a.parts or ce.parts_with_content(cal)
        path = ce.write_preset(name, a.about, ce.preset_from(cal, parts))
        print("  " + _("Saved preset %(name)s (%(parts)s) as:") % {"name": name,
                                                                  "parts": parts_text(parts)})
        print("  %s" % path)
        return
    name = next((n for n in files if n.lower() == a.name.strip().lower()), None)
    if not name:
        fail(_("There is no preset called \"%s\".") % a.name.strip(),
             *([_("These are: %s") % comma_list(files)] if files else []))
    p, problems = ce.read_preset(files[name])
    if problems:
        fail(*([_("\"%s\" can't be used:") % name] + problems))
    have = ce.preset_parts(p)
    if a.action == "show":
        if p["about"]:
            print("  " + ce.preset_about(p))
        print("  " + _("holds: %s") % parts_text(have))
        if "calendar" in have:
            for l in calendar_lines(p["calendar"] or ce.polesia()):
                print("    " + l)
            for s, n in (p.get("names") or {}).items():
                print("    " + _("%(season)s is called \"%(name)s\"") % {
                    "season": season.cap_first(season.usual_name(s)), "name": n})
        if "events" in have or p.get("needs"):
            tables = p if "events" in have else p["needs"]
            # translators: the words each line of a preset's parts starts with, lined up
            for word, key in ((pgettext("start of a line", "season"), "own_seasons"),
                              (pgettext("start of a line", "spell"), "spells"),
                              (pgettext("start of a line", "event"), "events"),
                              (pgettext("start of a line", "period"), "periods")):
                for n, spec in (tables.get(key) or {}).items():
                    what = (ce.window_text(spec) if key in ("own_seasons", "events") else
                            _("starts in %s") % comma_list(spec["in"]) if key == "spells"
                            else season._md(*spec))
                    print("    %-6s %-18s %s" % (word, n, what))
        if "mods" in have:
            for n, c in p["mods"].items():
                print("    %s  (%s)" % (n, _("on in %s") % when_text(c["when"])))
        if "textures" in have:
            for n in p.get("layout") or {}:
                print("    %s %s" % (pgettext("start of a line", "texture set"), n))
            print("    " + _("ambient sound: %s") % (p.get("sound_src") or _("off")))
        return
    parts = [x for x in (a.parts or have) if x in have]
    if not parts:
        fail(_("\"%(name)s\" holds none of those parts; it holds %(parts)s.")
             % {"name": name, "parts": parts_text(have)})
    cal = loaded()
    inst = ce.Install()
    lines, losses = ce.preset_effect(cal, inst, p, parts)
    # a load play.bat would refuse is refused as it is, --force or not
    refused = ce.preset_refusals(cal, inst, p, parts)
    if refused:
        fail(*([_("Nothing was changed: with %s loaded, play.bat would refuse the setup:")
                % name] + ["  " + l for l in refused]))
    if losses and not a.force:
        fail(*([_("Nothing was changed. Loading %s would do this:") % name]
               + ["  " + l for l in lines]
               + [_("It takes the place of %s. Run the command again with --force to load it "
                    "anyway; the old file is kept as seasons_config.py.bak.")
                  % season._and_each(losses)]))
    said = ce.apply_preset(cal, inst, p, parts)
    save(cal, [_("loaded %s") % name] + said)


# --- the window -----------------------------------------------------------------------

# words shown in the window, marked here and translated where they are shown
WEATHER_TEXT = {"freezing": N_("the low is 0°C or below"),
                "thaw": N_("it freezes overnight and climbs above 0°C by afternoon"),
                "heat": N_("the high reaches 28°C")}
GREY, RED, AMBER = "#666666", "#b03020", "#9a5b00"
# what to know before making a mod seasonal. season.py finds the files that put things
# into saves; locations and quest lines it can't see, so the player decides, knowing what
# is at stake
SWITCH_CAUTION = N_("Switching a mod off is safe for one that changes how the Zone looks and "
                    "sounds: textures, shaders, grass, weather. A mod that adds locations, "
                    "quest lines or items leaves them in your saves. Once play.bat turns it "
                    "off, a save made while it was on loses that mod's items, and won't load "
                    "at all if one is on a quick-use slot. play.bat leaves a mod whose files "
                    "add items, trader stock, spawns or objects as it is, unless its entry "
                    "allows it; what it can't see is yours to judge.")
# a mod whose files put things into saves (season.save_content), its entry allowing it or not
SAVES_HELD = N_("Its files put things into saves, so play.bat leaves it as it is in MO2 until "
                "its entry in seasons_config.py says \"save_content\": True. A save made while "
                "it is on can lose those things, or not load, once it is off.")
SAVES_ALLOWED = N_("Its files put things into saves. Its entry in seasons_config.py says "
                   "\"save_content\": True, so play.bat switches it all the same.")
TITLE = N_("Seasons of the Zone setup")
SEP = "|sep|"               # a list row that is a separator; no mod folder holds a |


# Open-Meteo's data is CC BY 4.0: credited, with links, wherever the window shows it or
# asks for it. Each credit is (text, link) pieces; credit() puts the site's name in.
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
SITE = {"site": "Open-Meteo.com"}
WEATHER_CREDIT = [
    # translators: a credit in pieces, each a link: "Weather data by Open-Meteo.com (CC BY 4.0)"
    (N_("Weather data by %(site)s"), "https://open-meteo.com/"),
    # translators: the license's name
    (N_("(CC BY 4.0)"), LICENSE)]
PLACES_CREDIT = [
    # translators: a credit in pieces, each a link: "Places from Open-Meteo.com, based on GeoNames"
    (N_("Places from %(site)s,"), "https://open-meteo.com/"),
    (N_("based on GeoNames"), "https://www.geonames.org/"), (N_("(CC BY 4.0)"), LICENSE)]
CLIMATE_CREDIT = [
    (N_("Climate from %(site)s"), "https://open-meteo.com/"),
    # translators: the words Copernicus asks for, with its data: keep their meaning exactly
    (N_("(CC BY 4.0); contains modified Copernicus Climate Change Service information"),
     "https://climate.copernicus.eu/")]
# translators: the sky today, after "Today in Kyiv: high 5°C (41°F), low -2°C (28°F),"
SKY = {"clear": N_("clear"), "partly": N_("partly cloudy"), "cloudy": N_("overcast"),
       # translators: the sky today, after "Today in Kyiv: high 5°C (41°F), low -2°C (28°F),"
       "foggy": N_("fog"), "rain": N_("rain"), "snow": N_("snow"), "storm": N_("storms")}


def credit(parent, pieces):
    """A line of credit, each piece a link that opens in the browser. Returned unpacked."""
    import webbrowser
    from tkinter import ttk
    line = ttk.Frame(parent)
    for i, (text, url) in enumerate(pieces):
        # only a piece with the site in it is filled in: a % in another is a percent sign
        said = _(text) % SITE if "%(" in text else _(text)
        lab = ttk.Label(line, text=said, foreground="#1f5f99", cursor="hand2")
        lab.pack(side="left", padx=(0 if i == 0 else 4, 0))
        lab.bind("<Button-1>", lambda e, u=url: webbrowser.open(u))
    return line


def sky_words(cycle):
    """The sky fetch_weather.py reports, in words: "partly cloudy"."""
    return _(SKY[cycle]) if cycle in SKY else cycle


def plain(problem):
    """A refusal from season.py, in the window's words rather than the file's. The
    TABLE['name'] it starts with is the same in every language."""
    def name(m):
        return m.group(2)
    p = re.sub(r"^TOGGLE_MODS\[(['\"])(.*?)\1\]:? ?", lambda m: name(m) + ": ", problem)
    # translators: the start of a problem with an event; season.py's sentence follows
    p = re.sub(r"^EVENTS\[(['\"])(.*?)\1\]:? ?", lambda m: _("Event %s: ") % name(m), p)
    p = re.sub(r"^PERIODS\[(['\"])(.*?)\1\]:? ?", lambda m: _("Period %s: ") % name(m), p)
    p = re.sub(r"^OWN_SEASONS\[(['\"])(.*?)\1\](:? ?)",
               lambda m: name(m) + (": " if m.group(3).startswith(":") else " "), p)
    # translators: a spell by name, starting a problem; ": " and a sentence, or a verb, follow
    p = re.sub(r"^SPELLS\[(['\"])(.*?)\1\](:? ?)", lambda m: _("Spell %s") % name(m) + (
        ": " if m.group(3).startswith(":") else " "), p)
    p = re.sub(r"^LAYOUT\[(['\"])(.*?)\1\]:? ?",
               lambda m: _("Texture set %s: ") % name(m), p)
    # translators: an MCM option by name, starting a problem; a sentence follows
    p = re.sub(r"^MCM_SETTINGS\[(['\"])(.*?)\1\](:? ?)",
               lambda m: _("MCM setting %s") % name(m) + (
                   ": " if m.group(3).startswith(":") else " "), p)
    p = re.sub(r"^NAMES\[(['\"])(.*?)\1\]:? ?",
               lambda m: _("The name for %s: ") % season.usual_name(name(m)), p)
    p = re.sub(r"^CALENDAR\[(['\"])(.*?)\1\]:? ?",
               lambda m: season.cap_first(season.usual_name(name(m))) + ": ", p)
    p = re.sub(r"^(CALENDAR|NAMES|OWN_SEASONS): ", "", p)
    return p[:1].upper() + p[1:]


def reason(problem):
    """A refusal without the table and name it starts with, for a line that names them."""
    p = re.sub(r"^[A-Z_]+(\[(['\"]).*?\2\])?:? ?", "", problem)
    return p[:1].upper() + p[1:]


def bad_reasons(cal, kind, name):
    """Why play.bat can't use the season of one's own ("own") or spell ("spell") `name`
    that `cal` keeps as written, judged with the rest of the setup, as season.py says it."""
    if kind == "own":
        table = dict(cal.own)
        table[name] = cal._bad_own[name]
        got = season.own_problems(table, cal.periods, cal.events, cal.names)
        mine = "OWN_SEASONS[%r]" % (name,)
    elif kind == "mcm":
        table = dict(cal.mcm)
        table[name] = cal._bad_mcm[name]
        got = season.mcm_problems(table, cal.known())
        mine = "MCM_SETTINGS[%r]" % (name,)
    else:
        table = dict(cal.spells)
        table[name] = cal._bad_spells[name]
        got = season.spell_problems(table, list(cal.dates), cal.own, cal.periods, cal.events,
                                    cal.names)
        mine = "SPELLS[%r]" % (name,)
    return [reason(p) for p in got if p.startswith(mine)] or [reason(p) for p in got]


def mcm_kind(text):
    """What kind of option MCM saved `text` for: "check" (true or false), "number", or
    "text"; None when it saved nothing."""
    if text is None:
        return None
    if text.lower() in ("true", "false"):
        return "check"
    try:
        float(text)
        return "number"
    except ValueError:
        return "text"


def mcm_value(text, kind=None):
    """(value, None) for an MCM value as typed - true, false, a number, or text - or (None,
    why not) when it isn't the `kind` MCM keeps the option as."""
    t = text.strip()
    low = t.lower()
    if kind == "text":
        v = t                       # as typed: "off" is a word here, not false
    elif low in ("true", "on", "yes"):
        v = True
    elif low in ("false", "off", "no"):
        v = False
    else:
        try:
            v = int(t)
        except ValueError:
            try:
                v = decimal(t)
            except ValueError:
                v = t
    if kind == "check" and not isinstance(v, bool):
        return None, _("\"%s\" isn't true or false, and this option is a checkbox.") % t
    if kind == "number" and (isinstance(v, bool) or not isinstance(v, (int, float))):
        return None, _("\"%s\" isn't a number, and this option is one.") % t
    if not t:
        return None, _("Give a value.")
    return v, None


def mcm_words(cal, spec):
    """An MCM setting in words: each value and when, then the rest of the year's."""
    groups = {}
    for n, v in spec.items():
        if n != season.MCM_ELSE:
            groups.setdefault(season.mcm_text(v), []).append(n)
    parts = [_("%(value)s in %(names)s") % {"value": v, "names": lang.and_list(
        label(n, cal) for n in names)} for v, names in groups.items()]
    parts.append(_("%s the rest of the year") % season.mcm_text(spec.get(season.MCM_ELSE)))
    return "; ".join(parts)


def dropped_lines(keys):
    """What a removal says of the MCM settings it took off, following nothing else."""
    if not keys:
        return []
    return [ngettext("stopped setting %s, which followed nothing else; MCM keeps the value it "
                     "has now",
                     "stopped setting %s, which followed nothing else; MCM keeps the values "
                     "they have now", len(keys)) % ce.few(keys, 6)]


def center(win, root):
    """Put a dialog over the middle of the window it belongs to, or of the screen while
    that window is not up yet."""
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    if root.winfo_viewable():
        x = root.winfo_rootx() + max((root.winfo_width() - w) // 2, 0)
        y = root.winfo_rooty() + max((root.winfo_height() - h) // 3, 0)
    else:
        x = max((win.winfo_screenwidth() - w) // 2, 0)
        y = max((win.winfo_screenheight() - h) // 3, 0)
    win.geometry("+%d+%d" % (x, y))


def dialog(root, title, transient=True):
    """A dialog: (window, frame to fill). Shown with present(), which puts it over the
    main window and holds the input until it closes; Escape closes it. One shown before the
    main window is up must not be `transient`: Windows hides a transient window with the
    window it belongs to, and the main window is still withdrawn."""
    import tkinter as tk
    from tkinter import ttk
    win = tk.Toplevel(root)
    win.withdraw()
    win.title(title)
    if transient:
        win.transient(root)
    win.bind("<Escape>", lambda e: win.destroy())
    f = ttk.Frame(win, padding=14)
    f.pack(fill="both", expand=True)
    return win, f


def present(win, root, focus=None):
    center(win, root)
    win.deiconify()
    win.grab_set()
    (focus or win).focus_set()


def button_row(parent, *specs):
    """Buttons at the right in reading and Tab order, the first the default. `specs` are
    (text, command)."""
    from tkinter import ttk
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=(14, 0))
    inner = ttk.Frame(row)
    inner.pack(side="right")
    made = []
    for i, (text, cmd) in enumerate(specs):
        b = ttk.Button(inner, text=text, command=cmd, default="active" if i == 0 else "normal")
        b.pack(side="left", padx=(0 if i == 0 else 6, 0))
        made.append(b)
    return made


def wheel_to_panel(e):
    """The wheel over a dropdown or a spin box: it scrolls the panel the box sits in and never
    steps the box's value. Tk's own binding steps it, so a turn meant for the page picked
    another month, day or LUT."""
    w = e.widget
    while w is not None:
        for panel in Scrolled.panels:
            if w is panel.inner:
                panel.wheel(e)
                return "break"
        w = getattr(w, "master", None)
    return "break"


class Scrolled(object):
    """A panel that scrolls when what it holds is taller than the room it has."""
    panels = []             # every one made, for wheel_to_panel

    def __init__(self, parent, tk, ttk, width=440):
        Scrolled.panels.append(self)
        for cls in ("TCombobox", "TSpinbox"):
            parent.bind_class(cls, "<MouseWheel>", wheel_to_panel)
        bg = ttk.Style().lookup("TFrame", "background")
        self.canvas = tk.Canvas(parent, highlightthickness=0, borderwidth=0, width=width,
                                background=bg)
        self.bar = ttk.Scrollbar(parent, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, padding=(12, 0, 8, 10))
        self.item = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self.item, width=e.width))
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self.wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def wheel(self, e):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-e.delta / 120), "units")

    def width(self):
        w = self.canvas.winfo_width()
        return w if w > 50 else int(self.canvas.cget("width"))

    def top(self):
        self.canvas.yview_moveto(0)


class App(object):
    """The setup in a window. Mods: MO2's mods on the left, as MO2 lists them; the chosen
    one's seasons, events and what it wins over on the right. Seasons: when each starts,
    which are on, what each is called, the dial the game draws for them, the player's own
    and the look of each season. Weather: the place it comes from. Changes are held until
    Save."""

    def __init__(self, root, cal, inst):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.root, self.cal, self.inst = root, cal, inst
        self.current = None
        self.windows = ce.season_windows(cal.dates)
        self.bad_dates, self._filling = [], False
        self._anchors = {}          # what a mod taken off beat, in case it goes back on
        self._focus = None          # the checkbox to focus again after the panel is redrawn
        self._wrap = 380
        self._names_job, self._bad_rows = None, set()
        self.own = season._own_folders()
        # MCM's dice live in MCM's own file, not seasons_config.py; held here until Save
        self.dice = Dice(tk)
        style = ttk.Style(root)
        style.configure("Bad.TCheckbutton", foreground=RED)
        style.configure("Head.TLabel", font=("TkDefaultFont", 11, "bold"))
        root.title(_(TITLE))
        root.geometry("1180x720")
        root.minsize(900, 560)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda e: self.save())

        # the bar first, so nothing above it can push it off the window
        bottom = ttk.Frame(root, padding=(10, 8))
        bottom.pack(side="bottom", fill="x")
        # the buttons before the words beside them: a long line in another language is cut
        # short, rather than pushing Save and Close off the window
        bar = ttk.Frame(bottom)
        bar.pack(side="right")
        self.status = ttk.Label(bottom, text="")
        self.status.pack(side="left")
        self.unsaved = ttk.Label(bottom, text="", foreground=AMBER)
        self.unsaved.pack(side="left", padx=(10, 0))
        for text, cmd, pad in ((_("Load preset..."), self.load_preset, 0),
                               (_("Save preset..."), self.save_preset, 6),
                               (_("Preview the next launch..."), self.preview, 18),
                               (_("Save"), self.save, 6), (_("Close"), self.close, 6)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=(pad, 0))
        # what season.py would refuse in this setup, while there is any
        self.banner = ttk.Frame(root)
        self.banner.pack(side="top", fill="x", padx=10)

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(8, 0))
        mods = ttk.Frame(self.tabs)
        self.tabs.add(mods, text=_("Mods"))
        seasons = ttk.Frame(self.tabs)
        self.tabs.add(seasons, text=_("Seasons"))
        weather = ttk.Frame(self.tabs)
        self.tabs.add(weather, text=_("Weather"))

        top = ttk.Frame(mods, padding=(0, 8))
        top.pack(fill="x")
        ttk.Label(top, text=_("Find a mod:")).pack(side="left")
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *a: self.fill())
        ttk.Entry(top, textvariable=self.search, width=40).pack(side="left", padx=6)
        self.only_ours = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text=_("Only seasonal mods"), variable=self.only_ours,
                        command=self.fill).pack(side="left", padx=10)
        self.keep = tk.BooleanVar(value=cal.keep_order is True)
        ttk.Checkbutton(top, text=_("Keep my load order"), variable=self.keep,
                        command=self.keep_edited).pack(side="left", padx=10)
        ttk.Label(mods, text=_(SWITCH_CAUTION), foreground=AMBER, wraplength=1100,
                  justify="left").pack(anchor="w", pady=(0, 6))

        panes = ttk.PanedWindow(mods, orient="horizontal")
        panes.pack(fill="both", expand=True)
        left = ttk.Frame(panes)
        self.tree = ttk.Treeview(left, columns=("when",), show="tree headings",
                                 selectmode="browse")
        self.tree.heading("#0", text=_("Mods, as MO2 lists them"), anchor="w")
        self.tree.heading("when", text=_("On in"), anchor="w")
        self.tree.column("#0", width=400)
        self.tree.column("when", width=230)
        self.tree.tag_configure("off", foreground="#888888")
        self.tree.tag_configure("ours", foreground="#1f5f99")
        self.tree.tag_configure("gone", foreground=RED)
        self.tree.tag_configure("self", foreground="#888888")
        self.tree.tag_configure("sep", foreground="#888888",
                                font=("TkDefaultFont", 9, "italic"))
        bar = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.pick())
        panes.add(left, weight=3)
        side = ttk.Frame(panes)
        panes.add(side, weight=2)
        self.scroll = Scrolled(side, tk, ttk)
        self.side = self.scroll.inner
        self._side_width = 0
        self.scroll.canvas.bind("<Configure>", self.side_resized, add="+")

        self.seasons_tab(seasons)
        self.weather_tab(weather)
        self.fill()
        self.show()
        self.update_status()

    # the list

    def fill(self):
        q = self.search.get().strip().lower()
        ours_only = self.only_ours.get()
        never = set(stranded(self.cal, self.cal.dates))
        self.tree.delete(*self.tree.get_children())
        shown = 0
        for name, on, sep in self.inst.pane_order():
            if sep:
                if not q and not ours_only:
                    self.tree.insert("", "end", iid=SEP + name,
                                     text=ce.separator_label(name), tags=("sep",))
                continue
            ours = name in self.cal.toggle
            if (ours_only and not ours) or (q and q not in name.lower()):
                continue
            if name in self.own:
                when, tag = _("always on (this mod)"), "self"
            elif ours:
                when = when_text(self.cal.toggle[name]["when"], self.cal)
                if name in never:
                    when = _("%s  (never: its seasons are off)") % when
                tag = "ours"
            else:
                when, tag = "", ("" if on else "off")
            self.tree.insert("", "end", iid=name, text=name, values=(when,), tags=(tag,))
            shown += 1
        # seasonal but not in MO2's mod list - renamed by an update, say - so they can still
        # be picked and let go
        for name, c in self.cal.toggle.items():
            if name not in self.inst.names and (not q or q in name.lower()):
                self.tree.insert("", "end", iid=name,
                                 text=_("%s   (not in MO2's mod list)") % name,
                                 values=(when_text(c["when"], self.cal),), tags=("gone",))
                shown += 1
        if not shown:
            self.tree.insert("", "end", iid=SEP + "none", tags=("sep",), text=(
                _("No mod's name has \"%s\" in it.") % q if q else
                _("No seasonal mods yet.")))
        if self.current and self.tree.exists(self.current):
            self.tree.selection_set(self.current)
            self.tree.see(self.current)

    def pick(self):
        sel = self.tree.selection()
        if not sel:
            return
        if sel[0].startswith(SEP):
            self.tree.selection_remove(sel[0])
            return
        if sel[0] != self.current:
            self.current = sel[0]
            self.show()
            self.scroll.top()

    def select(self, name):
        """Show `name` on the right, as clicking it in the list does."""
        self.current = name
        if self.tree.exists(name):
            self.tree.selection_set(name)
            self.tree.see(name)
        self.show()

    def side_resized(self, e):
        # the panel's text wraps to its width, so a new width redraws it
        if abs(e.width - self._side_width) > 24:
            self._side_width = e.width
            self.root.after_idle(self.show)

    # the chosen mod

    def label(self, text, color=None, pad=(0, 0), indent=0, parent=None, **kw):
        return self.ttk.Label(parent or self.side, text=text, justify="left",
                              wraplength=max(self._wrap - indent, 200),
                              foreground=color, **kw)

    def show(self):
        tk, ttk = self.tk, self.ttk
        for w in self.side.winfo_children():
            w.destroy()
        self._wrap = max(self.scroll.width() - 44, 260)
        name = self.current
        if not name:
            self.welcome()
            return
        self.label(name, style="Head.TLabel").pack(anchor="w", pady=(4, 0))
        if name in self.own:
            self.label(_("This is Seasons of the Zone itself. It has to stay on all year, so "
                         "it isn't something to put on the calendar.")).pack(anchor="w",
                                                                             pady=(6, 0))
            return
        entry = self.cal.toggle.get(name)
        when = entry["when"] if entry else []
        if name in self.inst.names:
            n = len(self.inst.files(name))
            self.label((ngettext("Enabled in MO2 now; it has %d file.",
                                 "Enabled in MO2 now; it has %d files.", n)
                        if name in self.inst.enabled else
                        ngettext("Disabled in MO2 now; it has %d file.",
                                 "Disabled in MO2 now; it has %d files.", n)) % n,
                       GREY).pack(anchor="w", pady=(0, 8))
        else:
            self.label(_("Not in MO2's mod list, so play.bat can't switch it. Stop switching it "
                         "below, or put the mod back in MO2."), RED).pack(anchor="w",
                                                                            pady=(0, 8))
        note = saves_note(name, self.cal)
        if note:
            text, files, allowed = note
            self.label("\n".join([text] + ["  " + l for l in files[:3]]),
                       GREY if allowed else RED).pack(anchor="w", pady=(0, 8))
        self.vars, self.checks = {}, {}

        box = ttk.LabelFrame(self.side, text=_("On in these seasons"), padding=8)
        box.pack(fill="x")
        for i, s in enumerate(season.SEASONS):
            v = tk.BooleanVar(value=s in when)
            self.vars[s] = v
            c = ttk.Checkbutton(box, text=title(s, self.cal), variable=v,
                                command=lambda p=s: self.ticked(p))
            c.grid(row=i, column=0, sticky="w")
            self.checks[s] = c
            ttk.Label(box, text=self.windows.get(s) or _("off (see the Seasons tab)"),
                      foreground=GREY).grid(row=i, column=1, sticky="w", padx=(12, 0))
        for i, p in enumerate(self.cal.own_order(), start=len(season.SEASONS)):
            v = tk.BooleanVar(value=p in when)
            self.vars[p] = v
            c = ttk.Checkbutton(box, text=p, variable=v, command=lambda p=p: self.ticked(p))
            c.grid(row=i, column=0, sticky="w")
            self.checks[p] = c
            ttk.Label(box, text=ce.window_text(self.cal.own[p]), foreground=GREY).grid(
                row=i, column=1, sticky="w", padx=(12, 0))
        ttk.Button(box, text=_("New season of your own..."), command=self.new_own).grid(
            row=len(season.SEASONS) + len(self.cal.own), column=0, columnspan=2, sticky="w",
            pady=(6, 0))

        box = ttk.LabelFrame(self.side, text=_("And on these events"), padding=8)
        box.pack(fill="x", pady=(8, 0))
        for p in sorted(self.cal.periods) + sorted(self.cal.events):
            spec = self.cal.events.get(p)
            v = tk.BooleanVar(value=p in when)
            self.vars[p] = v
            line = ttk.Frame(box)
            line.pack(fill="x")
            c = ttk.Checkbutton(line, text=p, variable=v, command=lambda p=p: self.ticked(p))
            c.pack(side="left")
            self.checks[p] = c
            if spec is not None:
                ttk.Button(line, text=_("Delete event"),
                           command=lambda e=p: self.delete_event(e)).pack(side="right")
                ttk.Button(line, text=_("Edit..."), command=lambda e=p: self.new_event(e)
                           ).pack(side="right", padx=(0, 4))
            self.label(ce.window_text(spec) if spec is not None
                       else _("a period of your own, set in seasons_config.py"), GREY,
                       indent=48, parent=box).pack(anchor="w", padx=(22, 0))
        for p, spec in self.cal._bad_events.items():
            line = ttk.Frame(box)
            line.pack(fill="x")
            ttk.Label(line, text=p, foreground=RED).pack(side="left", padx=(22, 0))
            ttk.Button(line, text=_("Delete event"), command=lambda e=p: self.delete_event(e)
                       ).pack(side="right")
            self.label(_("Can't be used. %s") % " ".join(
                reason(x) for x in season.event_problems(p, spec)), RED, indent=48,
                parent=box).pack(anchor="w", padx=(22, 0))
        if not (self.cal.events or self.cal.periods or self.cal._bad_events):
            ttk.Label(box, text=_("No events of your own yet."), foreground=GREY).pack(
                anchor="w")
        ttk.Button(box, text=_("New event..."), command=self.new_event).pack(anchor="w",
                                                                            pady=(6, 0))

        box = ttk.LabelFrame(self.side, text=_("And during these spells"), padding=8)
        box.pack(fill="x", pady=(8, 0))
        for p in sorted(self.cal.spells, key=str.casefold):
            v = tk.BooleanVar(value=p in when)
            self.vars[p] = v
            c = ttk.Checkbutton(box, text=p, variable=v, command=lambda p=p: self.ticked(p))
            c.pack(anchor="w")
            self.checks[p] = c
            self.label(spell_words(self.cal, self.cal.spells[p]), GREY, indent=48,
                       parent=box).pack(anchor="w", padx=(22, 0))
        if not self.cal.spells:
            ttk.Label(box, text=_("No spells yet."), foreground=GREY).pack(anchor="w")
        ttk.Button(box, text=_("New spell..."), command=self.new_spell).pack(anchor="w",
                                                                          pady=(6, 0))

        box = ttk.LabelFrame(self.side, text=_("And on these kinds of weather at %s")
                             % season.place_name(self.cal.place),
                             padding=8)
        box.pack(fill="x", pady=(8, 0))
        # the kinds of weather go by the names the config gives them, which are typed
        for i, p in enumerate(season.WEATHER_NAMES):
            v = tk.BooleanVar(value=p in when)
            self.vars[p] = v
            c = ttk.Checkbutton(box, text=p, variable=v, command=lambda p=p: self.ticked(p))
            c.grid(row=i, column=0, sticky="nw")
            self.checks[p] = c
            self.label(_(WEATHER_TEXT[p]), GREY, indent=110, parent=box).grid(
                row=i, column=1, sticky="w", padx=(8, 0))
        self.label(_("play.bat checks the real weather at each launch. Offline, it goes by the "
                     "last forecast it fetched, 16 days of it."), GREY, indent=20,
                   parent=box).grid(row=len(season.WEATHER_NAMES), column=0, columnspan=2,
                                    sticky="w", pady=(4, 0))

        for p in [p for p in when if p not in self.cal.known()]:
            line = ttk.Frame(self.side)
            line.pack(fill="x", pady=(8, 0))
            self.label(_("seasons_config.py also has it on for \"%s\", which is not a season, "
                         "event or kind of weather.") % p, RED, parent=line,
                       indent=120).pack(side="left")
            ttk.Button(line, text=_("Drop it"), command=lambda p=p: self.set_when(
                name, [x for x in self.cal.toggle[name]["when"] if x != p])).pack(side="right")

        if entry:
            self.anchor_box(name, entry)
            ttk.Button(self.side, text=_("Stop switching this mod"),
                       command=lambda: self.remove(name)).pack(anchor="w", pady=(10, 0))
            self.label(_("play.bat then leaves it as it is in MO2."), GREY).pack(anchor="w",
                                                                              pady=(2, 0))
        if self._focus in self.checks:
            self.checks[self._focus].focus_set()
        self._focus = None

    def welcome(self):
        ttk = self.ttk
        self.label(_("Start here"), style="Head.TLabel").pack(anchor="w", pady=(4, 6))
        for n, line in enumerate((
                _("Pick a mod on the left: one that changes textures, sounds or anything "
                  "else for a season."),
                _("Check the seasons it belongs to. play.bat switches it on in those "
                  "seasons, and off the rest of the year."),
                _("Save, then start the game with play.bat. It switches the mods each time it "
                  "starts the game.")), 1):
            self.label("%d. %s" % (n, line)).pack(anchor="w", pady=(0, 6))
        self.label(_("Or start from a preset. The GAMMA example sets up the seasonal mods "
                     "these tools were made with, where you have them installed.")).pack(
                       anchor="w", pady=(10, 4))
        ttk.Button(self.side, text=_("Load preset..."), command=self.load_preset).pack(
            anchor="w")
        self.label(_("The list runs as MO2's does. Blue mods are seasonal, grey ones are "
                     "disabled in MO2, and red ones are seasonal but gone from MO2. The Seasons "
                     "tab sets when each season starts, and the Weather tab where the real "
                     "weather comes from."), GREY).pack(anchor="w", pady=(16, 0))

    def anchor_box(self, name, entry):
        ttk = self.ttk
        box = ttk.LabelFrame(self.side, text=_("Wins over"), padding=8)
        box.pack(fill="x", pady=(8, 0))
        auto, why, rivals = ce.anchor_for(self.inst, name, entry["when"], self.cal.toggle,
                                          self.cal)
        choices = [(auto, _("%s  (picked for you)") % auto)] if auto else []
        for other, n in ce.overlaps(self.inst, name):
            if other != auto:
                if other in self.cal.toggle:
                    text = ngettext("%(mod)s  (%(n)d shared file; seasonal)",
                                    "%(mod)s  (%(n)d shared files; seasonal)", n)
                elif other not in self.inst.enabled:
                    text = ngettext("%(mod)s  (%(n)d shared file; disabled in MO2)",
                                    "%(mod)s  (%(n)d shared files; disabled in MO2)", n)
                else:
                    text = ngettext("%(mod)s  (%(n)d shared file)",
                                    "%(mod)s  (%(n)d shared files)", n)
                choices.append((other, text % {"mod": other, "n": n}))
        if entry["above"] and entry["above"] not in [c[0] for c in choices]:
            choices.append((entry["above"], entry["above"]))
        now = (self.inst.renamed(entry["above"], skip=(name,))
               if entry["above"] and not self.inst.listed(entry["above"]) else None)
        if now and now not in [c[0] for c in choices]:
            choices.append((now, now))
        combo = ttk.Combobox(box, state="readonly", values=[c[1] for c in choices])
        cur = [i for i, c in enumerate(choices) if c[0] == entry["above"]]
        if cur:
            combo.current(cur[0])
        combo.bind("<<ComboboxSelected>>",
                   lambda e: self.set_anchor(name, choices[combo.current()][0]))
        combo.pack(fill="x")
        above = entry["above"]
        if not self.inst.listed(above) and now:
            self.label(_("\"%(was)s\" is not in MO2's mod list, so play.bat uses \"%(now)s\", "
                         "which looks like the same mod renamed by an update. Pick it in the box "
                         "above to keep it.") % {"was": above, "now": now}, RED, indent=24,
                       parent=box).pack(anchor="w", pady=(6, 0))
        elif not self.inst.listed(above):
            self.label(_("\"%s\" is not in MO2's mod list, so play.bat would skip this mod. "
                         "Pick another in the box above.") % above, RED, indent=24,
                       parent=box).pack(
                           anchor="w", pady=(6, 0))
        # MO2's list as play.bat will leave it, with the load order kept or not
        keep = self.cal.keep_order is True
        pos = ce.placed(self.inst, self.cal.toggle, keep)
        if self.inst.listed(above):
            if not keep:
                self.label(_("play.bat keeps it just below %s in MO2's mod list, so where the "
                             "two have the same file, this one's is used.") % above, indent=24,
                           parent=box).pack(anchor="w", pady=(6, 0))
            elif pos.get(name, -1) < pos.get(above, 1e9):
                self.label(_("It is below %s in MO2's mod list, so where the two have the same "
                             "file, this one's is used. Your load order is kept as it is.")
                           % above, indent=24, parent=box).pack(anchor="w", pady=(6, 0))
            else:
                self.label(_("It is above %(mod)s in MO2's mod list, and your load order is "
                             "kept as it is, so where the two have the same file, that one's is "
                             "used. Move it below %(mod)s in MO2, or pick another in the box "
                             "above.") % {"mod": above}, RED, indent=24,
                           parent=box).pack(anchor="w", pady=(6, 0))
            self.label((_("Picked for you: %s.") % why) if above == auto
                       else _("Picked by you."),
                       GREY, indent=24, parent=box).pack(anchor="w", pady=(2, 0))
        # rivals that would still win once play.bat has placed everything
        for other, n, both in rivals:
            if other == above or pos.get(other, 1e9) > pos.get(name, -1):
                continue
            self.label(ngettext(
                "%(mod)s is on in %(when)s too, and would still win %(n)d file over this one.",
                "%(mod)s is on in %(when)s too, and would still win %(n)d files over this one.",
                n) % {"mod": other, "when": when_text(both, self.cal), "n": n},
                indent=24, parent=box).pack(anchor="w", pady=(8, 0))
            ttk.Button(box, text=_("Make this one win over it"),
                       command=lambda o=other: self.set_anchor(name, o)).pack(anchor="w",
                                                                             pady=(2, 0))

    # changes

    def changed(self):
        self.fill()
        self.show()
        self.refresh_seasons()
        if getattr(self, "own_frame", None) is not None and self.own_frame.winfo_exists():
            self.own_list()

    def ticked(self, key=None):
        self._focus = key
        name = self.current
        when = [p for p, v in self.vars.items() if v.get()]
        self.set_when(name, when)

    def set_when(self, name, when):
        """Make `name` seasonal, on in `when`, or stop switching it when `when` is empty. A
        mod let go and made seasonal again this session wins over what it did before."""
        if not when:
            if name in self.cal.toggle:
                self._anchors[name] = self.cal.toggle[name]["above"]
            self.cal.take(name)
        elif name in self.cal.toggle:
            self.cal.put(name, when, self.cal.toggle[name]["above"])
        else:
            above = self._anchors.get(name)
            if above and not self.inst.listed(above):
                above = self.inst.renamed(above, skip=(name,)) or above
            if not above or not self.inst.listed(above) or ce.loops(self.cal.toggle, name, above):
                above = ce.anchor_for(self.inst, name, when, self.cal.toggle)[0] or ""
            self.cal.put(name, when, above)
        self.changed()

    def set_anchor(self, name, above):
        from tkinter import messagebox
        if ce.loops(self.cal.toggle, name, above):
            messagebox.showerror(_("Wins over"), _(
                "%(mod)s already wins over this mod, so this one can't win over it as well. "
                "Pick another, or change what %(mod)s wins over first.") % {"mod": above},
                parent=self.root)
            self.show()
            return
        self.cal.put(name, self.cal.toggle[name]["when"], above)
        self.changed()

    def remove(self, name):
        if name in self.cal.toggle:
            self._anchors[name] = self.cal.toggle[name]["above"]
        self.cal.take(name)
        self.changed()

    def new_event(self, editing=None):
        """A window of dates, or a rule: days of the week, of the month, which week, which
        months, between which dates, every part of it holding at once. With `editing`, that
        event, to change."""
        tk, ttk = self.tk, self.ttk
        from tkinter import messagebox
        mod = self.current                  # the mod it was opened for, whatever is picked
        old = self.cal.events.get(editing) if editing else None
        win, f = dialog(self.root, _("Change event %s") % editing if editing
                        else _("New event"))
        name = tk.StringVar(value=editing or "")
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text=_("Name")).pack(side="left")
        name_box = ttk.Entry(row, textvariable=name, width=24)
        name_box.pack(side="left", padx=(8, 0))
        if editing:
            name_box.configure(state="disabled")
        else:
            # event names are typed in lowercase English letters, so the examples stay so
            ttk.Label(row, text=_("like %(one)s or %(other)s") % {
                "one": "christmas", "other": "weekend"}, foreground=GREY).pack(side="left",
                                                                               padx=8)

        kind = tk.StringVar(value="rule" if isinstance(old, dict) else "dates")
        box = ttk.LabelFrame(f, text=_("When"), padding=10)
        box.pack(fill="x", pady=(10, 0))
        ttk.Radiobutton(box, text=_("On dates, every year"), variable=kind,
                        value="dates").grid(row=0, column=0, columnspan=8, sticky="w")
        start, end = tk.StringVar(), tk.StringVar()
        if isinstance(old, tuple):
            start.set("%d-%d" % old[0])
            end.set("%d-%d" % old[1] if old[1] != old[0] else "")
        ttk.Label(box, text=_("First day")).grid(row=1, column=0, sticky="w", padx=(22, 6))
        ttk.Entry(box, textvariable=start, width=8).grid(row=1, column=1, sticky="w")
        ttk.Label(box, text=_("Last day")).grid(row=1, column=2, sticky="w", padx=(14, 6))
        ttk.Entry(box, textvariable=end, width=8).grid(row=1, column=3, sticky="w")
        ttk.Label(box, text=_("Month-day, like 12-24. Leave the last day empty for one day."),
                  foreground=GREY).grid(row=2, column=0, columnspan=8, sticky="w",
                                        padx=(22, 0))
        ttk.Radiobutton(box, text=_("By rule - a day must match every part you fill in"),
                        variable=kind, value="rule").grid(row=3, column=0, columnspan=8,
                                                          sticky="w", pady=(12, 0))
        rf = ttk.Frame(box)
        rf.grid(row=4, column=0, columnspan=8, sticky="w", padx=(22, 0))
        rule = lambda *a: kind.set("rule")                      # noqa: E731
        spec_old = old if isinstance(old, dict) else {}
        wd = {d: tk.BooleanVar(value=d in spec_old.get("weekdays", ())) for d in season.WEEKDAYS}
        ttk.Label(rf, text=_("Days of the week")).grid(row=0, column=0, sticky="w", pady=2)
        for i, d in enumerate(season.WEEKDAYS):
            ttk.Checkbutton(rf, text=season._weekday(d), variable=wd[d],
                            command=rule).grid(row=0, column=1 + i, sticky="w")
        # which of the days checked in the month, as the rule counts it; read back by its
        # place in the list, whatever the language
        weeks = [(None, pgettext("which of those weekdays in the month", "every one"))] + [
            ((n,), season._which_week(n)) for n in (1, 2, 3, 4, 5, -1)]
        now = tuple(spec_old.get("weeks") or ()) or None
        if now not in [k for k, w in weeks]:
            # written by hand, (1, 3) or (-2,): a choice of its own, so Save keeps it
            weeks.append((now, season._and(season._which_week(n) for n in now)))
        ttk.Label(rf, text=_("Which of them")).grid(row=1, column=0, sticky="w", pady=2)
        weeks_box = ttk.Combobox(rf, state="readonly", values=[w for k, w in weeks],
                                 width=max([10] + [len(w) for k, w in weeks]))
        weeks_box.current(next((i for i, (k, w) in enumerate(weeks) if k == now), 0))
        weeks_box.grid(row=1, column=1, columnspan=3, sticky="w")
        weeks_box.bind("<<ComboboxSelected>>", rule)
        # translators: after the box beside "Which of them": [first] in the month
        ttk.Label(rf, text=_("in the month"), foreground=GREY).grid(row=1, column=4,
                                                                    columnspan=3, sticky="w")
        mdays = tk.StringVar(value=", ".join("last" if x == -1 else str(x)
                                             for x in spec_old.get("days", ())))
        mdays.trace_add("write", rule)
        ttk.Label(rf, text=_("Days of the month")).grid(row=2, column=0, sticky="w", pady=2)
        ttk.Entry(rf, textvariable=mdays, width=14).grid(row=2, column=1, columnspan=3,
                                                         sticky="w")
        # the box takes "last" in English, so the example stays so
        ttk.Label(rf, text=_("like %s") % "1, 15, last", foreground=GREY).grid(
            row=2, column=4, columnspan=4, sticky="w")
        months = {m: tk.BooleanVar(value=m in spec_old.get("months", ())) for m in range(1, 13)}
        ttk.Label(rf, text=_("Only in")).grid(row=3, column=0, sticky="nw", pady=2)
        mf = ttk.Frame(rf)
        mf.grid(row=3, column=1, columnspan=7, sticky="w")
        for i in range(12):
            ttk.Checkbutton(mf, text=lang.month(i + 1), variable=months[i + 1],
                            command=rule).grid(row=i // 6, column=i % 6, sticky="w")
        within = spec_old.get("within")
        b1 = tk.StringVar(value="%d-%d" % within[0] if within else "")
        b2 = tk.StringVar(value="%d-%d" % within[1] if within else "")
        b1.trace_add("write", rule)
        b2.trace_add("write", rule)
        ttk.Label(rf, text=_("Only between")).grid(row=4, column=0, sticky="w", pady=2)
        ttk.Entry(rf, textvariable=b1, width=8).grid(row=4, column=1, columnspan=2, sticky="w")
        ttk.Label(rf, text=pgettext("Only between [12-01] and [02-28]", "and")).grid(
            row=4, column=3, sticky="w")
        ttk.Entry(rf, textvariable=b2, width=8).grid(row=4, column=4, columnspan=2, sticky="w")
        start.trace_add("write", lambda *a: kind.set("dates"))
        end.trace_add("write", lambda *a: kind.set("dates"))

        def spec():
            if kind.get() == "dates":
                s = ce.parse_day(start.get())
                e = ce.parse_day(end.get()) if end.get().strip() else s
                return (((s, e), None) if s and e
                        else (None, _("Dates are month-day, like 12-24.")))
            out = {}
            days = tuple(d for d in season.WEEKDAYS if wd[d].get())
            if days:
                out["weekdays"] = days
            if weeks_box.current() > 0:
                if not days:
                    return None, _("Check a day of the week for \"Which of them\" to count.")
                out["weeks"] = weeks[weeks_box.current()][0]
            if mdays.get().strip():
                md = ce.parse_month_days(re.split(r"[,\s]+", mdays.get().strip()))
                if not md:
                    return None, (_("Days of the month are 1 to 31, or %(last)s, like "
                                    "%(example)s.") % {"last": "last", "example": "1, 15, last"})
                out["days"] = md
            ms = tuple(m for m in range(1, 13) if months[m].get())
            if ms:
                out["months"] = ms
            if b1.get().strip() or b2.get().strip():
                s, e = ce.parse_day(b1.get()), ce.parse_day(b2.get())
                if not s or not e:
                    return None, _("\"Only between\" takes two dates, like 12-01 and 02-28.")
                out["within"] = (s, e)
            if not out:
                return None, _("Give the rule at least one part.")
            return out, None

        def ok():
            n = editing or re.sub(r"\s+", "_", name.get().strip().lower())
            if not editing:
                err = None
                if not n:
                    err = _("Give the event a name.")
                elif not EVENT_NAME.match(n):
                    # translators: English letters, a to z: an event's name takes no others
                    err = (_("A name is letters, digits and underscores, like %s.")
                           % "christmas_eve")
                elif n in season.SEASONS or ce.resolve(n, season.SEASONS):
                    err = _("\"%s\" is a season's name. Pick another.") % n
                elif n in season.WEATHER_NAMES:
                    err = _("\"%s\" is a kind of weather. Pick another name.") % n
                elif any(o.casefold() == n
                         for o in list(self.cal.own) + list(self.cal.spells)):
                    err = _("\"%s\" is already the name of a season of your own or a spell. "
                            "Pick another name.") % n
                elif n in self.cal.known():
                    # translators: Edit... is the button beside each event
                    err = _("There is already an event called %s. Change it with its Edit "
                            "button instead.") % n
                if err:
                    messagebox.showerror(win.title(), err, parent=win)
                    return
            sp, err = spec()
            problems = [err] if err else [plain(x) for x in season.event_problems(n, sp)]
            if problems:
                messagebox.showerror(win.title(), "\n".join(problems), parent=win)
                return
            win.destroy()
            if editing:
                self.cal.events[n] = ce.norm_event(sp)
                self.changed()
            else:
                self.add_event(n, spec=sp, mod=mod)

        button_row(f, (_("Save") if editing else _("Add"), ok), (_("Cancel"), win.destroy))
        win.bind("<Return>", lambda e: ok())
        present(win, self.root, name_box if not editing else None)

    def new_own(self, editing=None):
        """A season of the player's own, new or changed. A new one opened from a mod's page
        is checked for that mod."""
        mod = self.current

        def done(name):
            if editing is None and mod and mod not in self.own:
                when = self.cal.toggle[mod]["when"] if mod in self.cal.toggle else []
                self.set_when(mod, when + [name])
            else:
                self.changed()
        own_season_dialog(self.root, self.cal, editing=editing, done=done)

    def delete_own(self, name):
        if remove_own_season(self.root, self.cal, name):
            self.changed()

    def new_spell(self, editing=None):
        """A spell, new or changed. A new one opened from a mod's page is checked for that
        mod."""
        mod = self.current

        def done(name):
            if editing is None and mod and mod not in self.own:
                when = self.cal.toggle[mod]["when"] if mod in self.cal.toggle else []
                self.set_when(mod, when + [name])
            else:
                self.changed()
        spell_dialog(self.root, self.cal, editing=editing, done=done)

    def delete_spell(self, name):
        if remove_spell(self.root, self.cal, name):
            self.changed()

    def new_mcm(self, editing=None):
        mcm_dialog(self.root, self.cal, editing=editing, done=lambda key: self.changed())

    def delete_mcm(self, key):
        if remove_mcm(self.root, self.cal, key):
            self.changed()

    def mcm_list(self):
        """The Seasons tab's list of MCM settings."""
        ttk = self.ttk
        if getattr(self, "mcm_frame", None) is None or not self.mcm_frame.winfo_exists():
            return
        for w in self.mcm_frame.winfo_children():
            w.destroy()
        if not (self.cal.mcm or self.cal._bad_mcm):
            ttk.Label(self.mcm_frame, text=_("None yet."), foreground=GREY).pack(anchor="w")
        for k, s in self.cal.mcm.items():
            line = ttk.Frame(self.mcm_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=k, width=34).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda k=k: self.delete_mcm(k)).pack(
                side="right")
            ttk.Button(line, text=_("Edit..."), command=lambda k=k: self.new_mcm(k)).pack(
                side="right", padx=(0, 4))
            ttk.Label(line, text=mcm_words(self.cal, s), foreground=GREY, wraplength=300,
                      justify="left").pack(side="left")
        for k in self.cal._bad_mcm:
            line = ttk.Frame(self.mcm_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=str(k), foreground=RED, width=34).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda k=k: self.delete_mcm(k)).pack(
                side="right")
            ttk.Label(line, text=_("Can't be used. %s") % " ".join(
                bad_reasons(self.cal, "mcm", k)), foreground=RED, wraplength=300,
                justify="left").pack(side="left")

    def own_list(self):
        """The Seasons tab's lists: the player's own seasons, spells and MCM settings."""
        self.mcm_list()
        ttk = self.ttk
        for w in self.own_frame.winfo_children():
            w.destroy()
        if not (self.cal.own or self.cal._bad_own):
            ttk.Label(self.own_frame, text=_("None yet."), foreground=GREY).pack(anchor="w")
        for n in self.cal.own_order():
            line = ttk.Frame(self.own_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=n, width=26).pack(side="left")
            days = season.own_days(self.cal.own[n])
            ttk.Label(line, text=ngettext("%(when)s, %(days)d day", "%(when)s, %(days)d days",
                                          days) % {"when": ce.window_text(self.cal.own[n]),
                                                   "days": days},
                      foreground=GREY).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda n=n: self.delete_own(n)).pack(
                side="right")
            ttk.Button(line, text=_("Edit..."), command=lambda n=n: self.new_own(n)).pack(
                side="right", padx=(0, 4))
        for n, raw in self.cal._bad_own.items():
            line = ttk.Frame(self.own_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=n, foreground=RED, width=26).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda n=n: self.delete_own(n)).pack(
                side="right")
            ttk.Label(line, text=_("Can't be used. %s") % " ".join(
                bad_reasons(self.cal, "own", n)), foreground=RED,
                wraplength=300, justify="left").pack(side="left")
        for w in self.spell_frame.winfo_children():
            w.destroy()
        if not (self.cal.spells or self.cal._bad_spells):
            ttk.Label(self.spell_frame, text=_("None yet."), foreground=GREY).pack(anchor="w")
        for n in sorted(self.cal.spells, key=str.casefold):
            line = ttk.Frame(self.spell_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=n, width=26).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda n=n: self.delete_spell(n)).pack(
                side="right")
            ttk.Button(line, text=_("Edit..."), command=lambda n=n: self.new_spell(n)).pack(
                side="right", padx=(0, 4))
            ttk.Label(line, text=spell_words(self.cal, self.cal.spells[n]), foreground=GREY,
                      wraplength=330, justify="left").pack(side="left")
        for n, raw in self.cal._bad_spells.items():
            line = ttk.Frame(self.spell_frame)
            line.pack(fill="x", pady=1)
            ttk.Label(line, text=n, foreground=RED, width=26).pack(side="left")
            ttk.Button(line, text=_("Delete"), command=lambda n=n: self.delete_spell(n)).pack(
                side="right")
            ttk.Label(line, text=_("Can't be used. %s") % " ".join(
                bad_reasons(self.cal, "spell", n)),
                foreground=RED, wraplength=300, justify="left").pack(side="left")

    def add_event(self, name, start=None, end=None, spec=None, mod="current"):
        """Add an event, a window from `start` to `end` or a rule `spec`, and check it for
        `mod`: the mod on show when the dialog was opened. A broken event of its name, kept as
        written, is replaced, as the command does it."""
        self.cal.events[name] = ce.norm_event(spec if spec is not None else (start, end))
        self.cal._bad_events.pop(name, None)
        mod = self.current if mod == "current" else mod
        if mod and mod not in self.own:
            when = self.cal.toggle[mod]["when"] if mod in self.cal.toggle else []
            self.set_when(mod, when + [name])
        else:
            self.changed()

    def delete_event(self, name, ask=True):
        """Delete an event and uncheck it everywhere. A mod with nothing else checked stops
        being seasonal, since a mod on for nothing would never be switched on."""
        from tkinter import messagebox
        users = self.cal.users_of(name)
        lost = mcm_lost(self.cal, {name})
        text = (_("Delete the event %(event)s?\n\nIt is checked for:\n\n%(mods)s\n\nIt is "
                  "unchecked for each of them, and a mod with nothing else checked stops "
                  "being seasonal.") % {"event": name, "mods": "\n".join(users)} if users
                else _("Delete the event %s?") % name)
        if lost:
            text += "\n\n" + lost_words(lost)
        if ask and not messagebox.askyesno(_("Delete event"), text, parent=self.root):
            return
        for u in users:
            rest = [p for p in self.cal.toggle[u]["when"] if p != name]
            if rest:
                self.cal.put(u, rest, self.cal.toggle[u]["above"])
            else:
                self._anchors[u] = self.cal.toggle[u]["above"]
                self.cal.take(u)
        self.cal.events.pop(name, None)
        self.cal._bad_events.pop(name, None)
        self.cal.drop_from_mcm(name)
        self.changed()

    # the Seasons tab

    def seasons_tab(self, parent):
        tk, ttk = self.tk, self.ttk
        outer = ttk.Frame(parent, padding=(4, 12))
        outer.pack(fill="both", expand=True)
        right = ttk.Frame(outer)
        right.pack(side="right", fill="y", padx=(12, 0))
        # it scrolls: at the window's own size the tab is twice as tall as the room it has,
        # and the look of each season, last, was cut off
        self.season_scroll = Scrolled(outer, tk, ttk, width=560)
        f = self.season_scroll.inner
        self.dial_panel(right)
        ttk.Label(f, wraplength=520, justify="left", text=_(
            "When each season starts, and what it is called. A season runs until the next "
            "one that is on, so a season turned off gives its days to the one before it. "
            "The default is Polesia's own year: the days the land around Chornobyl "
            "changes, not the equinoxes.")).pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=(10, 8))
        ttk.Label(row, text=_("Start from:")).pack(side="left")
        ttk.Button(row, text=_("Polesia (the default)"),
                   command=lambda: self.use_dates(ce.polesia())).pack(side="left", padx=6)
        ttk.Button(row, text=_("Meteorological (month starts)"),
                   command=lambda: self.use_dates(ce.meteorological())).pack(side="left")

        grid = ttk.Frame(f)
        grid.pack(anchor="w")
        for col, text in ((1, pgettext("the Seasons tab, a column", "Starts")),
                          (3, pgettext("the Seasons tab, a column", "Runs")),
                          (4, pgettext("the Seasons tab, a column", "Length")),
                          (5, pgettext("the Seasons tab, a column", "Called"))):
            ttk.Label(grid, text=text, foreground=GREY).grid(row=0, column=col, sticky="w",
                                                            padx=(0, 4))
        # what is typed is held to the limit, not what is deleted: a name written by hand
        # past it can still be shortened
        fits = root_register = self.root.register(
            lambda action, text: action != "1" or len(text) <= season.NAME_CHARS)
        self.srows = {}
        for i, s in enumerate(season.SEASONS, start=1):
            m, d = self.cal.dates.get(s, ce.polesia()[s])
            on = tk.BooleanVar(value=s in self.cal.dates)
            mon, day = tk.StringVar(value=lang.month(m)), tk.StringVar(value=str(d))
            called = tk.StringVar(value=self.cal.names.get(s) or title(s))
            box = ttk.Checkbutton(grid, text=title(s), variable=on, width=13,
                                  command=self.dates_edited)
            box.grid(row=i, column=0, sticky="w", pady=3)
            # the month is read back by its place in the list, whatever the language
            cb = ttk.Combobox(grid, textvariable=mon, values=lang.months(), state="readonly",
                              width=5)
            cb.grid(row=i, column=1, sticky="w")
            cb.bind("<<ComboboxSelected>>", lambda e: self.dates_edited())
            sp = ttk.Spinbox(grid, from_=1, to=31, textvariable=day, width=4,
                             command=self.dates_edited)
            sp.grid(row=i, column=2, sticky="w", padx=(4, 0))
            sp.bind("<KeyRelease>", lambda e: self.dates_edited())
            runs = ttk.Label(grid, text="", width=20)
            runs.grid(row=i, column=3, sticky="w", padx=(14, 0))
            days = ttk.Label(grid, text="", width=9, foreground=GREY)
            days.grid(row=i, column=4, sticky="w")
            name = ttk.Entry(grid, textvariable=called, width=22, validate="key",
                             validatecommand=(fits, "%d", "%P"))
            name.grid(row=i, column=5, sticky="w")
            name.bind("<KeyRelease>", lambda e: self.names_edited())
            self.srows[s] = (on, mon, day, cb, sp, runs, days, called, name, box)
        del root_register
        ttk.Label(f, text=ngettext("A name can be up to %d letter.",
                                   "A name can be up to %d letters.", season.NAME_CHARS)
                  % season.NAME_CHARS, foreground=GREY).pack(anchor="w", pady=(4, 0))
        self.cal_msg = ttk.Label(f, text="", foreground=RED, wraplength=520, justify="left")
        self.cal_msg.pack(anchor="w", pady=(10, 0))
        self.cal_note = ttk.Label(f, text="", foreground=GREY, wraplength=520,
                                  justify="left")
        self.cal_note.pack(anchor="w", pady=(6, 0))
        box = ttk.LabelFrame(f, text=_("Seasons of your own"), padding=8)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=ngettext(
            "Stretches of the year with names of your own, each a week or longer, that run on "
            "top of the season they fall in. Up to %d.",
            "Stretches of the year with names of your own, each a week or longer, that run on "
            "top of the season they fall in. Up to %d.", season.OWN_MOST)
            % season.OWN_MOST).pack(anchor="w")
        self.own_frame = ttk.Frame(box)
        self.own_frame.pack(fill="x", pady=(6, 0))
        ttk.Button(box, text=_("New season of your own..."),
                   command=lambda: self.new_own()).pack(anchor="w", pady=(6, 0))
        box = ttk.LabelFrame(f, text=_("Spells"), padding=8)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=ngettext(
            "Short stretches, 1 to %d day, that start by chance in the seasons you pick, and "
            "can bring another season with them.",
            "Short stretches, 1 to %d days, that start by chance in the seasons you pick, and "
            "can bring another season with them.", season.SPELL_MOST_DAYS)
            % season.SPELL_MOST_DAYS).pack(anchor="w")
        self.spell_frame = ttk.Frame(box)
        self.spell_frame.pack(fill="x", pady=(6, 0))
        ttk.Button(box, text=_("New spell..."), command=lambda: self.new_spell()).pack(
            anchor="w", pady=(6, 0))
        box = ttk.LabelFrame(f, text=_("The dice"), padding=8)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=_(
            "At each launch, play.bat can roll the dice: on a hit, the game runs another of "
            "the seasons that are on, picked at random, until the next launch. A season "
            "pinned in MCM is never rolled over. Kept in MCM's own settings, so its page in "
            "the game shows the same.")).pack(anchor="w")
        self.dice.build(box, ttk, edited=self.update_status)
        box = ttk.LabelFrame(f, text=_("MCM settings"), padding=8)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=_(
            "Other mods' options in MCM that follow the season: play.bat sets each before "
            "the game starts.")).pack(anchor="w")
        self.mcm_frame = ttk.Frame(box)
        self.mcm_frame.pack(fill="x", pady=(6, 0))
        ttk.Button(box, text=_("New MCM setting..."), command=lambda: self.new_mcm()).pack(
            anchor="w", pady=(6, 0))
        box = self.look_box = ttk.LabelFrame(f, text=_("The look of each season"), padding=8)
        box.pack(fill="x", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=_(
            "The mod sets each season's color, light, fog, wind and wetness in the game. To take "
            "a season's color grade from a cfg_load preset instead, such as Atmospherics' "
            "Atmos_* files or one of your own, pick it under Color grade preset on that "
            "season's page in MCM.")).pack(anchor="w")
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=_(
            "A season can also grade the frame with a LUT from a LUT pack you downloaded, such "
            "as Kumo's or Forester's, moved from the game's LUT toward it by the percent. "
            "play.bat builds the mod Seasonal LUT from them. The packs are read from MO2's "
            "downloads folder and from the mods in MO2.")).pack(anchor="w", pady=(8, 0))
        grid = ttk.Frame(box)
        grid.pack(anchor="w", pady=(6, 0))
        self.lut_rows, self.lut_found, self._filling_luts = {}, {}, False
        for i, s in enumerate(season.SEASONS):
            ttk.Label(grid, text=title(s), width=13).grid(row=i, column=0, sticky="w", pady=2)
            pick = tk.StringVar()
            cb = ttk.Combobox(grid, textvariable=pick, state="readonly", width=42)
            cb.grid(row=i, column=1, sticky="w")
            cb.bind("<<ComboboxSelected>>", lambda e, s=s: self.luts_edited(picked=s))
            share = tk.StringVar(value="50")
            sp = ttk.Spinbox(grid, from_=5, to=100, increment=5, textvariable=share, width=5,
                             command=self.luts_edited)
            sp.grid(row=i, column=2, sticky="w", padx=(8, 0))
            sp.bind("<KeyRelease>", lambda e: self.luts_edited())
            ttk.Label(grid, text="%").grid(row=i, column=3, sticky="w", padx=(2, 0))
            self.lut_rows[s] = (pick, cb, share, sp)
        row = ttk.Frame(box)
        row.pack(anchor="w", pady=(6, 0))
        ttk.Button(row, text=_("Look for LUT packs again"), command=self.lut_fill).pack(
            side="left")
        ttk.Button(row, text=_("Preview the looks..."), command=self.preview_look).pack(
            side="left", padx=(6, 0))
        self.lut_note = ttk.Label(box, text="", foreground=GREY, wraplength=500,
                                  justify="left")
        self.lut_note.pack(anchor="w", pady=(4, 0))
        self.lut_fill()
        self.accents_on = tk.BooleanVar()
        ttk.Checkbutton(box, text=_("Seasons' own accents"), variable=self.accents_on,
                        command=self.accents_edited).pack(anchor="w", pady=(12, 0))
        ttk.Label(box, wraplength=500, justify="left", foreground=GREY, text=_(
            "A touch of each season's own color, built into its LUT: young greens in spring, "
            "high sun in summer, reds and golds in autumn, a gray cold in winter, crisp snow "
            "in deep winter and an earthy thaw in late winter.")).pack(anchor="w")
        self.accents_packs = tk.BooleanVar()
        self.accents_packs_box = ttk.Checkbutton(
            box, text=_("Also on seasons with a LUT pack"), variable=self.accents_packs,
            command=self.accents_packs_edited)
        self.accents_packs_box.pack(anchor="w", padx=(20, 0), pady=(6, 0))
        ttk.Label(box, wraplength=480, justify="left", foreground=GREY, text=_(
            "Off, a season with a LUT pack shows the pack as its author made it, mixed by your "
            "percent: accents on top of an authored grade can spoil it.")).pack(
            anchor="w", padx=(20, 0))
        self.accent_note = ttk.Label(box, text="", foreground=GREY, wraplength=500,
                                     justify="left")
        self.accent_note.pack(anchor="w", pady=(4, 0))
        self.accent_fill()
        self.own_list()
        self.dates_edited(user=False)

    def show_look(self):
        """The Seasons tab, scrolled to the look of each season: the LUTs and the accents."""
        self.tabs.select(1)
        self.root.update_idletasks()
        total = max(self.season_scroll.inner.winfo_reqheight(), 1)
        self.season_scroll.canvas.yview_moveto(self.look_box.winfo_y() / float(total))

    # the seasons' LUTs: a pick and a percent per season, from the packs season.py finds

    def lut_fill(self):
        """The LUT boxes, from the packs found now and the config's SEASON_LUTS."""
        self._filling_luts = True
        import importlib
        importlib.invalidate_caches()               # a package pip put in since the last look
        try:
            found = season.lut_choices()
            need = lut_need_lines()
        except Exception:
            found, need = [], []
        none = _("none")
        self.lut_found = {}
        for source, option, number, name in found:
            label = "%s  (%s)" % (name, source)
            if label in self.lut_found:             # the name in two of the pack's options
                label = lut_label(source, option, number)
            self.lut_found[label] = (source, option, number)
        for s, (pick, cb, share, sp) in self.lut_rows.items():
            spec = self.cal.luts.get(s)
            label = none
            if spec:
                source, option, percent, number = season.lut_spec(spec)
                row = lut_row(found, source, option, number)
                label = next((l for l, v in self.lut_found.items() if row and v == row[:3]),
                             None)
                if label is None:
                    # one the list leaves out, as the pack has it on its own too, is there
                    there = (number or 0) < season.lut_stack(source, option)[0]
                    label = (lut_label(source, option, number) if there else
                             "%s  (%s)" % (season.lut_name(source, option, number),
                                           _("not found: %s") % source))
                    self.lut_found[label] = (source, option, number)
                share.set(str(percent))
            pick.set(label)
        for s, (pick, cb, share, sp) in self.lut_rows.items():
            cb.configure(values=[none] + sorted(self.lut_found, key=str.lower))
        n = len(found)
        words = [ngettext("%d LUT found.", "%d LUTs found.", n) % n if n
                 else _("No LUT packs found in MO2's downloads folder or in its mods.")]
        if need:
            words += need + [_("Then click Look for LUT packs again.")]
        self.lut_note.configure(text="\n".join(words))
        self._filling_luts = False

    def luts_edited(self, picked=None):
        """Put the LUT boxes into the setup. `picked` is the season whose row was just picked
        from: only then does an entry for it that play.bat can't use, shown as none, go."""
        if self._filling_luts:
            return
        none, new = _("none"), {}
        for s, (pick, cb, share, sp) in self.lut_rows.items():
            label = pick.get()
            if label and label != none and label in self.lut_found:
                try:
                    p = int(round(float(share.get())))
                except ValueError:
                    p = 50
                source, option, number = self.lut_found[label]
                new[s] = season.lut_entry(source, option, max(1, min(100, p)), number)
        for s in self.lut_rows:
            if s in new or s == picked or s not in self.cal._bad_luts:
                self.cal.set_lut(s, new.get(s))
        self.accent_fill()                  # which seasons the accents leave out follows the packs
        self.update_status()

    # the seasons' accents: Seasons' own on or off, and on seasons with a LUT pack or not; a
    # table of the player's own is kept

    def accent_fill(self):
        """The accents box, from the config's SEASON_ACCENTS and SEASON_ACCENTS_ON_PACKS, and
        what building them needs."""
        if not hasattr(self, "accent_note"):
            return
        on = self.cal.accents_on()
        self.accents_on.set(on)
        self.accents_packs.set(self.cal.accents_on_packs is True)
        self.accents_packs_box.configure(state="normal" if on else "disabled")
        words = []
        if self.cal.own_accents(self.cal.accents):
            words.append(_("On with accents of your own, from seasons_config.py, for %s.")
                         % lang.and_list(label(s, self.cal)
                                         for s in season.accents_wanted(self.cal.accents)))
        if on and self.cal.accents_on_packs is not True:
            left = [s for s in season.accents_wanted(self.cal.accents) if s in self.cal.luts]
            if left and not self.cal.accented_seasons():
                words.append(_("Each season with accents has a LUT pack, so none gets them."))
            elif left:
                words.append(_("Left out, as they have a LUT pack: %s.")
                             % lang.and_list(label(s, self.cal) for s in left))
        if on and not have_numpy():
            words.append(_("Building them needs numpy, a Python package, which isn't "
                           "installed. Save offers to install it."))
        self.accent_note.configure(text="\n".join(words))

    def accents_edited(self):
        self.cal.set_accents(self.accents_on.get())
        self.accent_fill()
        self.update_status()

    def accents_packs_edited(self):
        self.cal.set_accents_on_packs(self.accents_packs.get())
        self.accent_fill()
        self.update_status()

    def keep_edited(self):
        self.cal.set_keep_order(self.keep.get())
        self.show()
        self.update_status()

    def preview_look(self):
        """Each season's LUT on a sample, beside the game's and the pack's as its author
        made it: the setup as it is in the window, saved or not."""
        look_preview(self.root, self.cal, self.tk, self.ttk)

    # the dial, drawn as the game will draw it, whenever the calendar or a name changes

    DIAL_PX = 300
    PANEL = (17, 30, 19, 255)               # roughly MCM's panel, which the dial sits on

    def dial_panel(self, parent):
        tk, ttk = self.tk, self.ttk
        box = ttk.LabelFrame(parent, text=_("The year dial in MCM and on the PDA"), padding=10)
        box.pack(anchor="n")
        self._blank = tk.PhotoImage(width=self.DIAL_PX, height=self.DIAL_PX)
        self.dial_view = tk.Label(box, image=self._blank,
                                  background="#%02x%02x%02x" % self.PANEL[:3])
        self.dial_view.pack()
        self.dial_day = tk.IntVar(value=self.today_in_dial_year())
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(8, 0))
        # the button first, at the width its word needs; the slider takes the rest
        ttk.Button(row, text=_("Today"), command=self.dial_today).pack(side="right",
                                                                       padx=(8, 0))
        ttk.Scale(row, from_=1, to=365, orient="horizontal", variable=self.dial_day,
                  length=100, command=lambda v: self.dial_later()).pack(
            side="left", fill="x", expand=True)
        self.dial_text = ttk.Label(box, text="", justify="center", wraplength=self.DIAL_PX)
        self.dial_text.pack(pady=(6, 0))
        ttk.Label(box, text=_("Drag to see another day."), foreground=GREY).pack()
        self._dial_job, self._dial_photo, self._bsd = None, None, None
        self._dial_lang = season.dial_language()    # the game's, as the game will show it
        try:
            import build_season_dial
            from PIL import Image, ImageTk
            self._cols = build_season_dial.season_colors(os.path.join(
                season.MODS, season.SOTZ, "gamedata", "configs", "seasons_of_the_zone.ltx"))
            self._bsd, self._Image, self._ImageTk = build_season_dial, Image, ImageTk
        except ImportError:
            self.dial_text.configure(text=_("Showing the dial here needs Pillow, a Python "
                                            "package. Save offers to install it once your "
                                            "calendar or names differ from the usual."))
        except OSError:
            self.dial_text.configure(text=_("The mod's configs folder is missing, so the dial "
                                            "can't be drawn here."))

    @staticmethod
    def today_in_dial_year():
        today = datetime.date.today()
        return datetime.date(2026, today.month, min(today.day, 28 if today.month == 2
                                                    else today.day)).timetuple().tm_yday

    def dial_today(self):
        self.dial_day.set(self.today_in_dial_year())
        self.dial_later()

    def dial_later(self):
        """Draw the dial once the typing stops, not at every key."""
        if self._dial_job:
            self.root.after_cancel(self._dial_job)
        self._dial_job = self.root.after(120, self.draw_dial_preview)

    def draw_dial_preview(self):
        self._dial_job = None
        if self._bsd is None:
            return
        dates = self.cal.dates
        day = datetime.date(2026, 1, 1) + datetime.timedelta(
            days=int(round(float(self.dial_day.get()))) - 1)
        when = pgettext("a day of the year, under the dial: 16 Dec",
                        "%(day)d %(month)s") % {"day": day.day, "month": lang.month(day.month)}
        lines = self.season_problems()[0]
        if lines:
            self.dial_view.configure(image=self._blank)
            self.dial_text.configure(text=_("%s\nThe dial comes back when the lines in red "
                                            "are fixed.") % when)
            return
        bounds = sorted((m, d, s) for s, (m, d) in dates.items())
        at = self._bsd.shown(day, bounds)[1]
        with lang.speaking(self._dial_lang):
            im = self._bsd.render(at, self._cols, bounds, dict(self.cal.names))
        im = self._Image.alpha_composite(self._Image.new("RGBA", im.size, self.PANEL), im)
        self._dial_photo = self._ImageTk.PhotoImage(
            im.resize((self.DIAL_PX, self.DIAL_PX), self._Image.LANCZOS))
        self.dial_view.configure(image=self._dial_photo, width=self.DIAL_PX,
                                 height=self.DIAL_PX)
        self.dial_text.configure(text=pgettext("the day under the dial, and its season",
                                               "%(day)s: %(season)s") % {
            "day": when, "season": title(self._bsd.season_on(day, bounds), self.cal)})

    def use_dates(self, dates):
        """Every season on, at `dates`."""
        self._filling = True
        for s, row in self.srows.items():
            on, mon, day = row[:3]
            m, d = dates[s]
            on.set(True)
            mon.set(lang.month(m))
            day.set(str(d))
        self._filling = False
        self.dates_edited()

    def set_dates(self, dates):
        """The Seasons tab showing `dates`: the seasons in it on, at those days, the rest
        off where they were. As typing them in would."""
        self._filling = True
        for s, row in self.srows.items():
            on, mon, day = row[:3]
            on.set(s in dates)
            if s in dates:
                mon.set(lang.month(dates[s][0]))
                day.set(str(dates[s][1]))
        self._filling = False
        self.dates_edited()

    def reload_seasons(self):
        """The Seasons tab showing the setup as it now is, after a preset or a save."""
        self._filling = True
        for s, row in self.srows.items():
            on, mon, day, called = row[0], row[1], row[2], row[7]
            on.set(s in self.cal.dates)
            if s in self.cal.dates:
                mon.set(lang.month(self.cal.dates[s][0]))
                day.set(str(self.cal.dates[s][1]))
            called.set(self.cal.names.get(s) or title(s))
        self._filling = False
        self.own_list()
        self.dates_edited(user=False)

    def dates_edited(self, user=True):
        if self._filling:
            return
        dates, bad = {}, []
        for s, row in self.srows.items():
            on, mon, day, cb, sp = row[:5]
            m = cb.current() + 1
            d = int(day.get()) if DAY_BOX.match(day.get()) else 0
            last = 28 if m == 2 else ce.DAYS[m - 1]
            if d > last:
                d = last
                self._filling = True
                day.set(str(d))
                self._filling = False
            cb.configure(state="readonly" if on.get() else "disabled")
            sp.configure(state="normal" if on.get() else "disabled")
            if on.get():
                if d < 1:
                    bad.append(s)
                else:
                    dates[s] = (m, d)
        self.bad_dates = [title(s, self.cal) for s in bad]
        self._bad_rows = set(bad)
        if not bad and user:
            self.cal.set_dates(dates)
        self.refresh_seasons()

    def names_edited(self):
        if self._filling:
            return
        # a box showing the usual name, which may be in another language than the English
        # set_names() knows it by, is no name of the player's own
        self.cal.set_names({s: "" if row[7].get().strip().casefold()
                            == season.usual_name(s).casefold() else row[7].get()
                            for s, row in self.srows.items()})
        self.refresh_seasons()
        # the mod list shows the names too: redrawn once the typing stops
        if self._names_job:
            self.root.after_cancel(self._names_job)
        self._names_job = self.root.after(400, self.names_settled)

    def names_settled(self):
        self._names_job = None
        self.fill()
        self.show()

    def season_problems(self):
        """What is wrong on the Seasons tab, in its own words: (lines, the seasons at fault,
        whether the dates are what is wrong)."""
        out, rows = [], set(getattr(self, "_bad_rows", ()))
        if self.bad_dates:
            out.append(_("Give %s a start day.") % season._and_each(self.bad_dates))
        dates = self.cal.dates
        if not dates:
            out.append(_("Check at least one season."))
        elif not out:
            seen = {}
            for s, md in sorted(dates.items(), key=lambda kv: season.SEASONS.index(kv[0])):
                if md in seen:
                    out.append(_("%(first)s and %(second)s both start on %(day)s.") % {
                        "first": title(seen[md], self.cal), "second": title(s, self.cal),
                        "day": ce.day_text(md)})
                    rows |= {s, seen[md]}
                seen.setdefault(md, s)
            if not out and len(dates) > 1:
                for s, n in season.season_lengths(dates).items():
                    if n < season.MIN_SEASON_DAYS:
                        out.append(ngettext(
                            "%(season)s would last %(days)d day; each season needs at least "
                            "%(least)d.",
                            "%(season)s would last %(days)d days; each season needs at least "
                            "%(least)d.", n) % {"season": title(s, self.cal), "days": n,
                                                "least": season.MIN_SEASON_DAYS})
                        rows.add(s)
            if not out and self.cal.calendar_bad:
                out.append(_("The calendar in seasons_config.py can't be used as it is. Set "
                             "the dates here to replace it."))
        dated = bool(out)
        shown = {}
        for s, n in self.cal.names.items():
            usual = season.cap_first(season.usual_name(s))
            if any(ord(c) < 32 for c in n) or any(c in n for c in ";[]"):
                out.append(_("%s's name can't hold ; [ or ].") % usual)
                rows.add(s)
            elif season._odd_quote(n):
                out.append(_("%s's name has a \" without its pair.") % usual)
                rows.add(s)
            else:
                try:
                    n.encode("cp1251")
                except UnicodeEncodeError:
                    out.append(_("%s's name has letters the game can't show. It takes English "
                                 "and Cyrillic letters.") % usual)
                    rows.add(s)
        for s in season.SEASONS:
            key = season.season_label(s, self.cal.names).casefold()
            if key in shown:
                out.append(_("%(first)s and %(second)s would both be called \"%(name)s\".") % {
                    "first": season.cap_first(season.usual_name(shown[key])),
                    "second": season.cap_first(season.usual_name(s)),
                    "name": season.season_label(s, self.cal.names)})
                rows |= {s, shown[key]}
            shown.setdefault(key, s)
        if not out and dates:
            # anything else season.py's own rules refuse, in their words
            out += [plain(p) for p in season.calendar_problems(dates)
                    + season.names_problems(self.cal.names)]
        return out, rows, dated

    def refresh_seasons(self):
        dates = self.cal.dates
        lines, rows, dated = self.season_problems()
        wins = ce.season_windows(dates) if dates and not dated else {}
        days = season.season_lengths(dates) if dates and not dated else {}
        for s, row in self.srows.items():
            runs, dl, box = row[5], row[6], row[9]
            runs.configure(text=wins.get(s, "") if s in dates else _("off"),
                           foreground="#000000" if s in dates else "#888888")
            dl.configure(text=days_text(days[s]) if s in days else "")
            box.configure(style="Bad.TCheckbutton" if s in rows else "TCheckbutton")
        self.cal_msg.configure(text="\n".join(lines))
        notes = []
        mine = self.cal.custom() or self.cal.names
        if not mine:
            notes.append(_("These are Polesia's dates, with the usual names."))
        elif have_pillow():
            notes.append(_("Saving sends these dates and names to the game and redraws the "
                           "year dial in MCM and on the PDA."))
        else:
            notes.append(_("Saving sends these dates and names to the game. The year dial in "
                           "MCM and on the PDA stays hidden until Pillow is installed; Save "
                           "offers to install it."))
        lost = stranded(self.cal, dates)
        if lost:
            notes.append(_("These seasonal mods are on only in seasons that are off, so they "
                           "never switch on: %s") % comma_list(lost))
        self.cal_note.configure(text="\n\n".join(notes))
        if not dated and wins != self.windows:
            self.windows = wins
            self.fill()
            self.show()
        self.dial_later()
        self.update_status()

    # the Weather tab: where the real weather comes from

    def weather_tab(self, parent):
        tk, ttk = self.tk, self.ttk
        try:
            import fetch_weather as fw
        except ImportError:
            fw = None           # an old _tools: the rest of the window works without it
        self._fw, self._found = fw, []
        f = ttk.Frame(parent, padding=(4, 12))
        f.pack(fill="both", expand=True)
        ttk.Label(f, wraplength=760, justify="left", text=_(
            "The PDA's temperature, its Forecast page and the freezing, thaw and heat days "
            "all follow the real weather at one place. play.bat asks open-meteo.com for that "
            "place's day at each launch, sending its coordinates and nothing else. The "
            "seasons don't move with it: set those on the Seasons tab.")).pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(14, 0))
        ttk.Label(row, text=_("Weather from:")).pack(side="left")
        self.place_now = ttk.Label(row, text="", style="Head.TLabel")
        self.place_now.pack(side="left", padx=(8, 0))
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(8, 0))
        ttk.Button(row, text=_("Today's weather there"), command=self.check_place).pack(
            side="left")
        self.place_back = ttk.Button(row, text=_("Back to Chornobyl"),
                                     command=lambda: self.use_place(None))
        self.place_back.pack(side="left", padx=(6, 0))
        self.place_check = ttk.Label(f, text="", justify="left")
        self.place_check.pack(anchor="w", pady=(8, 0))
        self.place_check_credit = credit(f, WEATHER_CREDIT)

        box = ttk.LabelFrame(f, text=_("Find a place"), padding=10)
        box.pack(fill="x", pady=(16, 0))
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.place_query = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.place_query, width=34)
        entry.pack(side="left")
        entry.bind("<Return>", lambda e: self.find_place())
        ttk.Button(row, text=_("Search"), command=self.find_place).pack(side="left",
                                                                         padx=(6, 0))
        ttk.Label(row, text=_("a town or city, like Kyiv or New York"), foreground=GREY).pack(
            side="left", padx=(10, 0))
        self.place_found = tk.Listbox(box, height=6, width=80, exportselection=False,
                                      activestyle="dotbox")
        self.place_found.pack(anchor="w", pady=(8, 0))
        self.place_found.bind("<Double-Button-1>", lambda e: self.use_found())
        self.place_found.bind("<Return>", lambda e: self.use_found())
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        ttk.Button(row, text=_("Use this place"), command=self.use_found).pack(side="left")
        self.place_msg = ttk.Label(row, text="", foreground=GREY)
        self.place_msg.pack(side="left", padx=(10, 0))
        credit(box, PLACES_CREDIT).pack(anchor="w", pady=(6, 0))

        box = ttk.LabelFrame(f, text=_("Or give its coordinates"), padding=10)
        box.pack(fill="x", pady=(10, 0))
        row = ttk.Frame(box)
        row.pack(fill="x")
        self.place_lat, self.place_lon, self.place_name = (tk.StringVar(), tk.StringVar(),
                                                           tk.StringVar())
        for i, (text, var, width) in enumerate(((_("Latitude"), self.place_lat, 9),
                                                (_("Longitude"), self.place_lon, 9),
                                                (_("Name"), self.place_name, 26))):
            ttk.Label(row, text=text).pack(side="left", padx=(0 if i == 0 else 12, 6))
            ttk.Entry(row, textvariable=var, width=width).pack(side="left")
        ttk.Button(row, text=_("Use these"), command=self.use_coords).pack(side="left",
                                                                            padx=(12, 0))
        ttk.Label(box, text=_("In degrees, north and east positive: 51.28 and 30.22 is "
                              "Chornobyl."), foreground=GREY).pack(anchor="w", pady=(6, 0))

        ttk.Label(f, wraplength=760, justify="left", foreground=GREY, text=_(
            "For a place of your own, saving also looks up its climate once - its last ten "
            "years of highs and lows - so the game can model a day there without a "
            "connection.")).pack(anchor="w", pady=(14, 0))
        credit(f, CLIMATE_CREDIT).pack(anchor="w", pady=(4, 0))
        self.show_place()

    def show_place(self):
        """The Weather tab showing the place as it now is, saved or not."""
        self.place_now.configure(text=ce.place_text(self.cal.place) if self.cal.place
                                 else _("%s, the default") % ce.place_text(None))
        self.place_back.configure(state="normal" if self.cal.place else "disabled")
        self.place_check.configure(text="")
        self.place_check_credit.pack_forget()

    def use_place(self, place):
        self.cal.set_place(place)
        self.show_place()
        self.changed()

    def in_background(self, work, done):
        """Run `work` off the window's thread - a web request, say - and `done(result,
        error)` on it once it is back, so the window keeps answering meanwhile."""
        import queue
        import threading
        q = queue.Queue()

        def run():
            try:
                q.put((work(), None))
            except Exception as e:
                q.put((None, e))

        def poll():
            try:
                result, error = q.get_nowait()
            except queue.Empty:
                self.root.after(80, poll)
                return
            done(result, error)

        threading.Thread(target=run, daemon=True).start()
        self.root.after(80, poll)

    def missing_fetcher(self, label):
        """Say so when _tools has no fetch_weather.py, which looks places up."""
        if self._fw is None:
            label.configure(text=_("%s is missing. Copy _tools from the mod's folder again.")
                            % "_tools\\fetch_weather.py", foreground=RED)
        return self._fw is None

    def find_place(self):
        if self.missing_fetcher(self.place_msg):
            return
        text = self.place_query.get().strip()
        if not text:
            self.place_msg.configure(text=_("Type a place to look for."), foreground=RED)
            return
        self.place_msg.configure(text=_("Looking it up..."), foreground=GREY)
        self.place_found.delete(0, "end")
        self._found = []

        def done(found, error):
            if error is not None:
                self.place_msg.configure(text=_("Couldn't reach open-meteo.com (%s). Give the "
                                                "coordinates below instead.")
                                         % type(error).__name__, foreground=RED)
                return
            self._found = found
            for p in found:
                self.place_found.insert("end", found_text(p))
            if found:
                self.place_found.selection_set(0)
                self.place_found.focus_set()
            # translators: Use this place is the button under the list
            self.place_msg.configure(text=ngettext(
                "%d found. Pick one and press Use this place.",
                "%d found. Pick one and press Use this place.", len(found)) % len(found)
                if found else _("Nothing by that name. Try another spelling."),
                foreground=GREY if found else RED)

        self.in_background(lambda: self._fw.search(text), done)

    def use_found(self):
        sel = self.place_found.curselection()
        if not sel or sel[0] >= len(self._found):
            self.place_msg.configure(text=_("Pick a place in the list first."), foreground=RED)
            return
        f = self._found[sel[0]]
        self.use_place({"name": f["name"][:season.PLACE_CHARS].strip(), "lat": f["lat"],
                        "lon": f["lon"]})
        self.place_msg.configure(text=_("Now %s - not saved yet.") % f["name"],
                                 foreground=GREY)

    def use_coords(self):
        from tkinter import messagebox

        def number(v):
            try:
                return float(v.strip().replace(",", "."))
            except ValueError:
                return None

        lat, lon = number(self.place_lat.get()), number(self.place_lon.get())
        if lat is None or lon is None:
            messagebox.showerror(_("Weather"), _("Give the latitude and longitude as numbers, "
                                                 "like 50.45 and 30.52."), parent=self.root)
            return
        place = {"name": self.place_name.get().strip() or "%.2f, %.2f" % (lat, lon),
                 "lat": lat, "lon": lon}
        problems = season.place_problems(place)
        if problems:
            messagebox.showerror(_("Weather"), "\n".join(plain(p) for p in problems),
                                 parent=self.root)
            return
        self.use_place(place)

    def check_place(self):
        if self.missing_fetcher(self.place_check):
            return
        place = self.cal.place or ce.DEFAULT_PLACE
        self.place_check.configure(text=_("Asking open-meteo.com..."), foreground=GREY)
        self.place_check_credit.pack_forget()

        def today():
            # the answer starts a day back (past_days=1): today is the row of the place's date
            payload = self._fw.fetch(place)
            rows = self._fw.to_rows(payload)
            return next((r for r in rows if r["date"] == self._fw.place_today(payload)),
                        rows[0])

        def done(t, error):
            if error is not None or not t:
                self.place_check.configure(text=_("Couldn't reach open-meteo.com (%s).")
                                           % type(error).__name__, foreground=RED)
                return
            self.place_check.configure(foreground="#000000", text=_(
                "Today in %(place)s: high %(high).0f\u00b0C (%(high_f).0f\u00b0F), low "
                "%(low).0f\u00b0C (%(low_f).0f\u00b0F), %(sky)s.") % {
                    "place": season.place_name(place), "high": t["high"],
                    "high_f": t["high"] * 9 / 5 + 32,
                    "low": t["low"], "low_f": t["low"] * 9 / 5 + 32,
                    "sky": sky_words(t["cycle"])})
            self.place_check_credit.pack(anchor="w", after=self.place_check)

        self.in_background(today, done)

    # saving

    def refused(self):
        return refused_lines(self.cal)

    def update_status(self):
        # the setup in a few words, each a part of its own
        n = len(self.cal.toggle)
        said = [ngettext("%d seasonal mod", "%d seasonal mods", n) % n]
        if self.cal.custom():
            on = len(self.cal.dates)
            said.append(ngettext("own dates (%d season on)", "own dates (%d seasons on)",
                                 on) % on)
        if self.cal.names:
            said.append(ngettext("%d renamed", "%d renamed", len(self.cal.names))
                        % len(self.cal.names))
        if self.cal.place:
            said.append(_("weather from %s") % self.cal.place["name"])
        on, chance = self.dice.now()
        if on and chance is not None:
            said.append(_("the dice at %d%%") % chance)
        if self.cal.luts:
            said.append(ngettext("%d season LUT", "%d season LUTs", len(self.cal.luts))
                        % len(self.cal.luts))
        if self.cal.accented_seasons():
            said.append(_("season accents"))
        if self.cal.keep_order is True:
            said.append(_("load order kept"))
        self.status.configure(text=comma_list(said))
        dirty = self.cal.dirty() or bool(self.bad_dates) or self.dice.dirty()
        self.unsaved.configure(text=_("Unsaved changes") if dirty else "")
        self.root.title(("* " if dirty else "") + _(TITLE))
        self.show_banner()

    def show_banner(self):
        """What holds Save back, each with a way to it: a mod's problem shows the mod, an
        event that can't be used can be deleted from here."""
        ttk = self.ttk
        for w in self.banner.winfo_children():
            w.destroy()
        raw = [] if self.cal.error else self.cal.check(self.cal.render()[0])
        if not raw:
            return
        box = ttk.LabelFrame(self.banner, text=_("Save is held back until these are fixed"),
                             padding=8)
        box.pack(fill="x", pady=(8, 0))
        for p in raw[:4]:
            line = ttk.Frame(box)
            line.pack(fill="x")
            m = re.match(r"^([A-Z_]+)(?:\[(['\"])(.*?)\2\])?", p)
            table, key = (m.group(1), m.group(3)) if m else (None, None)
            if table == "EVENTS" and key in self.cal._bad_events:
                ttk.Button(line, text=_("Delete event"),
                           command=lambda k=key: self.delete_event(k)).pack(side="right")
            elif table == "TOGGLE_MODS" and key in self.cal.toggle:
                ttk.Button(line, text=_("Show the mod"),
                           command=lambda k=key: self.show_mod(k)).pack(side="right")
            elif table in ("CALENDAR", "NAMES"):
                ttk.Button(line, text=_("Show the seasons"),
                           command=lambda: self.tabs.select(1)).pack(side="right")
            ttk.Label(line, text="- " + plain(p), foreground=RED, wraplength=900,
                      justify="left").pack(side="left", anchor="w")
        if len(raw) > 4:
            more = len(raw) - 4
            ttk.Label(box, text=ngettext("and %d more", "and %d more", more) % more,
                      foreground=RED).pack(anchor="w")

    def show_mod(self, name):
        """The Mods tab, with `name` picked, whatever the list was filtered to."""
        self.tabs.select(0)
        if not self.tree.exists(name):
            self.search.set("")
            self.only_ours.set(False)
            self.fill()
        self.select(name)

    def save(self, quiet=False):
        from tkinter import messagebox
        if self.bad_dates:
            if not quiet:
                messagebox.showerror(pgettext("window title", "Save"), _(
                    "Give %s a start day first, on the Seasons tab.")
                    % season._and_each(self.bad_dates), parent=self.root)
            return False
        dice = self.dice.dirty()
        if dice and self.dice.now()[1] is None:
            if not quiet:
                messagebox.showerror(pgettext("window title", "Save"), _(
                    "Give the dice's chance as a whole number from 1 to 100 first, on the "
                    "Seasons tab."), parent=self.root)
            return False
        moved, yours = calendar_moved(self.cal), self.cal.yours_changed()
        placed = self.cal.place_changed()
        accented = self.cal.accents_changed() and self.cal.accents_on()
        saved, lines = self.cal.save()
        if saved and self.cal.wrote:
            self.root.configure(cursor="watch")
            self.root.update()
            if moved:
                ok, out = draw_dial()
                lines = lines + [""] + (dial_sentence(self.cal) if ok else out)
            elif yours:
                draw_dial()     # the PDA's and MCM's list of them; the dial is as it was
            if placed:
                lines = lines + ["", _("The weather now comes from %s:")
                                 % ce.place_text(self.cal.place)] + fetch_now()
            self.root.configure(cursor="")
            lines = lines + ["", _("play.bat applies it the next time it starts the game.")]
        if saved and dice:
            # MCM's dice go to MCM's own file; with nothing else to save, only their lines
            said, saved = self.dice.save()
            lines = (lines + [""] if self.cal.wrote else []) + said
        if not saved:
            lines = [plain(l) for l in lines]
        if not quiet:
            if saved and moved and self._dial_photo is not None:
                self.saved_with_dial(lines)
            else:
                (messagebox.showinfo if saved else messagebox.showerror)(
                    pgettext("window title", "Save"), "\n".join(lines), parent=self.root)
            if saved and moved and (self.cal.custom() or self.cal.names) and not have_pillow():
                self.offer_pillow()
            if saved and accented and not have_numpy():
                offer_numpy(self.root)
        self.reload_seasons()
        self.accent_fill()
        self.show_place()
        self.fill()
        self.show()
        self.update_status()
        return saved

    def saved_with_dial(self, lines):
        """The save message with the dial the game now has: the calendar or a name changed."""
        tk, ttk = self.tk, self.ttk
        win, f = dialog(self.root, _("Saved"))
        tk.Label(f, image=self._dial_photo, background="#%02x%02x%02x" % self.PANEL[:3]).pack()
        ttk.Label(f, text=_("The dial the game shows from its next start."),
                  foreground=GREY).pack(pady=(6, 0))
        ttk.Label(f, text="\n".join(lines), justify="left", wraplength=420).pack(
            anchor="w", pady=(10, 0))
        ok, = button_row(f, (_("OK"), win.destroy))
        win.bind("<Return>", lambda e: win.destroy())
        present(win, self.root, ok)
        self.root.wait_window(win)

    def offer_pillow(self):
        offer_pillow(self.root)
        self.refresh_seasons()

    # presets

    def load_preset(self):
        tk, ttk = self.tk, self.ttk
        from tkinter import messagebox
        files = ce.preset_files()
        if not files:
            messagebox.showinfo(_("Load preset"), _("There are no presets yet. Save one, or "
                                                    "put a preset file in %s.")
                                % "_tools\\presets", parent=self.root)
            return
        win, f = dialog(self.root, _("Load preset"))
        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        box = tk.Listbox(body, height=12, width=28, exportselection=False,
                         activestyle="dotbox")
        box.grid(row=0, column=0, rowspan=4, sticky="ns")
        names = list(files)
        for n in names:
            box.insert("end", ce.preset_title(n))
        about = ttk.Label(body, text="", wraplength=400, justify="left")
        about.grid(row=0, column=1, sticky="nw", padx=(14, 0))
        pick = {p: tk.BooleanVar(value=True) for p in ce.PARTS}
        checks = ttk.Frame(body)
        checks.grid(row=1, column=1, sticky="nw", padx=(14, 0), pady=(10, 0))
        ttk.Label(checks, text=_("Load these parts. Each replaces the same part of your "
                                 "setup:"), wraplength=400, justify="left").pack(anchor="w")
        boxes = {p: ttk.Checkbutton(checks, text=parts_text([p]), variable=pick[p],
                                    command=lambda: show())
                 for p in ce.PARTS}
        for b in boxes.values():
            b.pack(anchor="w")
        what = ttk.Label(body, text="", wraplength=400, justify="left", foreground=GREY)
        what.grid(row=2, column=1, sticky="nw", padx=(14, 0), pady=(10, 0))
        lose = ttk.Label(body, text="", wraplength=400, justify="left", foreground=AMBER)
        lose.grid(row=4, column=1, sticky="nw", padx=(14, 0), pady=(8, 0))
        note = ttk.Label(body, text="", foreground=RED, wraplength=400, justify="left")
        note.grid(row=3, column=1, sticky="nw", padx=(14, 0), pady=(8, 0))
        held = {}

        def show(e=None):
            sel = box.curselection()
            if not sel:
                return
            name = names[sel[0]]
            if held.get("name") != name:
                p, problems = ce.read_preset(files[name])
                held.update(name=name, preset=p, problems=problems)
                have = ce.preset_parts(p) if p else []
                for part, b in boxes.items():
                    b.configure(state="normal" if part in have else "disabled")
                    pick[part].set(part in have)
            p, problems = held["preset"], held["problems"]
            about.configure(text=ce.preset_about(p) or ce.preset_title(name))
            parts = [x for x in ce.PARTS if pick[x].get() and p and x in ce.preset_parts(p)]
            lines, losses = (ce.preset_effect(self.cal, self.inst, p, parts)
                             if p and not problems and parts else ([], []))
            what.configure(text="\n".join(lines))
            lose.configure(text=_("It takes the place of %s.") % season._and_each(losses)
                           if losses else "")
            note.configure(text="\n".join([_("This preset can't be used:")]
                                          + [plain(x) for x in problems]) if problems else "")

        box.bind("<<ListboxSelect>>", show)

        def load():
            p = held.get("preset")
            if not p or held.get("problems"):
                return
            parts = [x for x in ce.PARTS if pick[x].get() and x in ce.preset_parts(p)]
            if not parts:
                messagebox.showerror(_("Load preset"), _("Check at least one part to load."),
                                     parent=win)
                return
            said = ce.apply_preset(self.cal, self.inst, p, parts)
            win.destroy()
            self.reload_seasons()
            self.changed()
            messagebox.showinfo(_("Load preset"), "\n".join(
                [_("Loaded %s. It is not saved yet.") % ce.preset_title(held["name"]), ""]
                + said
                # translators: Save is the button at the bottom of the window
                + ["", _("Click Save to keep it, or close without saving to leave your setup "
                         "as it was.")]), parent=self.root)

        box.bind("<Double-Button-1>", lambda e: load())
        button_row(f, (_("Load"), load), (_("Cancel"), win.destroy))
        win.bind("<Return>", lambda e: load())
        box.selection_set(0)
        show()
        present(win, self.root, box)

    def save_preset(self):
        from tkinter import messagebox
        if self.bad_dates:
            messagebox.showerror(_("Save preset"), _(
                "Give %s a start day first, on the Seasons tab.")
                % season._and_each(self.bad_dates), parent=self.root)
            return
        save_preset_dialog(self.root, self.cal)

    def preview(self):
        show_preview(self.root, self.cal)

    def close(self):
        from tkinter import messagebox
        if self.cal.dirty() or self.bad_dates or self.dice.dirty():
            ans = messagebox.askyesnocancel(pgettext("window title", "Close"),
                                            _("Save your changes?"), parent=self.root)
            if ans is None:
                return
            if ans and not self.save():
                return
        self.root.destroy()


def refused_lines(cal):
    """What season.py would refuse in the setup `cal` holds, in the window's words."""
    if cal.error:
        return []
    return [plain(p) for p in cal.check(cal.render()[0])]


def offer_pillow(root):
    """Offer to install Pillow, which drawing a dial of your own needs, and draw it."""
    from tkinter import messagebox
    if not messagebox.askyesno(_("The year dial"), _(
            "The dial in MCM and on the PDA shows Polesia's dates and names, so it is "
            "hidden while your own are in use. Drawing one for them needs Pillow, a "
            "Python package.\n\nInstall it now? This runs:\n\n    %s")
            % "py -m pip install pillow", parent=root):
        return
    root.configure(cursor="watch")
    root.update()
    r = subprocess.run([sys.executable, "-m", "pip", "install", "pillow"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    root.configure(cursor="")
    if r.returncode != 0:
        messagebox.showerror(_("The year dial"), _(
            "pip could not install Pillow. The dial stays hidden; everything else is saved. "
            "pip said:\n\n%s") % "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:]),
            parent=root)
        return
    ok, out = draw_dial()
    (messagebox.showinfo if ok else messagebox.showerror)(
        _("The year dial"), "\n".join([_("Pillow is installed."), ""] + out
                                      + ["", _("Close and open configure.bat again to see "
                                               "the dial here too.")]), parent=root)


def offer_numpy(root):
    """Offer to install numpy, which building the seasons' accents needs."""
    from tkinter import messagebox
    head = _("The seasons' accents")
    if not messagebox.askyesno(head, _(
            "Building the seasons' accents into Seasonal LUT needs numpy, a Python package. "
            "Until it is installed, play.bat leaves them out.\n\nInstall it now? This "
            "runs:\n\n    %s") % (season._python() + " -m pip install numpy"), parent=root):
        return
    root.configure(cursor="watch")
    root.update()
    r = subprocess.run([sys.executable, "-m", "pip", "install", "numpy"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    root.configure(cursor="")
    if r.returncode != 0:
        messagebox.showerror(head, _(
            "pip could not install numpy. The accents wait for it; everything else is saved. "
            "pip said:\n\n%s") % "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:]),
            parent=root)
        return
    messagebox.showinfo(head, _("numpy is installed. play.bat builds the accents into "
                                "Seasonal LUT the next time it starts the game."), parent=root)


# --- the look of each season, previewed --------------------------------------------------

PREVIEW_W = 300                 # each picture's width


def preview_chart(np, w=PREVIEW_W, band=12):
    """A chart of everyday colors, a band each, dark to light from left to right: sky, haze,
    foliage, dry grass and gold, earth and brick, skin, snow, gray from black to white, and
    every hue. Its colors are the frame before any LUT, so the preview of it is exact."""
    x = np.linspace(0.0, 1.0, w)[:, None]

    def ramp(a, b):
        return (1.0 - x) * np.array(a, np.float64) + x * np.array(b, np.float64)

    hue = (x[:, 0] * 6.0) % 6.0

    def channel(n):                     # HSV to RGB at saturation 0.65 and value 0.85
        k = (n + hue) % 6.0
        return 0.85 - 0.85 * 0.65 * np.clip(np.minimum(k, 4.0 - k), 0.0, 1.0)
    bands = [ramp((0.36, 0.52, 0.72), (0.80, 0.86, 0.93)),     # sky
             ramp((0.45, 0.47, 0.50), (0.78, 0.80, 0.82)),     # haze and overcast
             ramp((0.06, 0.12, 0.04), (0.42, 0.58, 0.22)),     # foliage
             ramp((0.30, 0.26, 0.10), (0.82, 0.62, 0.22)),     # dry grass and gold
             ramp((0.16, 0.11, 0.08), (0.56, 0.32, 0.22)),     # earth, rust and brick
             ramp((0.34, 0.22, 0.17), (0.86, 0.66, 0.56)),     # skin
             ramp((0.62, 0.68, 0.78), (0.97, 0.98, 1.00)),     # snow and ice
             ramp((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),           # gray
             np.stack([channel(5.0), channel(3.0), channel(1.0)], axis=1)]
    return np.concatenate([np.repeat(b[None], band, axis=0) for b in bands], axis=0)


def preview_picture(path, np, w=PREVIEW_W):
    """A picture of the player's, a screenshot say, scaled to `w` across, colors from 0 to 1.
    It needs Pillow: ImportError without it."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im = im.resize((w, max(1, round(im.height * w / float(im.width)))), Image.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


def png_data(np, rgb):
    """An (h, w, 3) picture, colors from 0 to 1, as a PNG file in base64, which Tk shows
    without Pillow."""
    import base64
    import struct
    import zlib
    px = np.clip(np.floor(rgb * 255.0 + 0.5), 0, 255).astype(np.uint8)
    h, w = px.shape[:2]
    raw = b"".join(b"\x00" + px[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    return base64.b64encode(png).decode("ascii")


def look_preview(root, cal, tk, ttk):
    """The preview window: for each season, a sample through the game's LUT, through the
    season's pack as its author made it, and through the season's own LUT as play.bat would
    build it from the setup in the window. Returns the window, or None."""
    from tkinter import filedialog, messagebox
    np = season._numpy()
    head = _("The look of each season")
    if np is None:
        messagebox.showinfo(head, _("The preview needs numpy, a Python package. To install it, "
                                    "type this in Command Prompt: %s")
                            % (season._python() + " -m pip install numpy"), parent=root)
        return None
    root.configure(cursor="watch")
    root.update()
    try:
        look = season.lut_preview(cal.luts, cal.accents if cal.accents is not None else False,
                                  cal.accents_on_packs is True, np)
    finally:
        root.configure(cursor="")
    if look["game"] is None:
        messagebox.showerror(head, "\n".join(look["problems"]), parent=root)
        return None
    win, f = dialog(root, head)
    win.geometry("%dx%d" % (3 * PREVIEW_W + 110, 760))
    ttk.Label(f, wraplength=3 * PREVIEW_W + 60, justify="left", foreground=GREY, text=_(
        "Each season's LUT on a sample. Left, the game's LUT, from %s; in the middle, the "
        "season's LUT pack as its author made it; right, what the season gets: the game's "
        "LUT moved toward the pack by your percent, with the accents where they apply. The "
        "sample is a chart of everyday colors, or a screenshot of yours, which already carries "
        "a grade: judge it by the differences.") % look["base"]).pack(anchor="w")
    if look["problems"]:
        ttk.Label(f, wraplength=3 * PREVIEW_W + 60, justify="left", foreground=RED,
                  text="\n".join(look["problems"])).pack(anchor="w", pady=(6, 0))
    bar = ttk.Frame(f)
    bar.pack(side="bottom", fill="x", pady=(10, 0))
    body = ttk.Frame(f)
    body.pack(fill="both", expand=True, pady=(8, 0))
    scroll = Scrolled(body, tk, ttk, width=3 * PREVIEW_W + 40)
    win.look, win.photos = look, []

    def show(sample):
        for w in scroll.inner.winfo_children():
            w.destroy()
        win.photos = []
        flat, shape = sample.reshape(-1, 3), sample.shape
        blank = tk.PhotoImage(width=PREVIEW_W, height=shape[0])
        win.photos.append(blank)
        grid = ttk.Frame(scroll.inner)
        grid.pack(anchor="w")
        for col, text in enumerate((_("The game's LUT"), _("The pack as made"),
                                    _("This season"))):
            ttk.Label(grid, text=text, foreground=GREY).grid(row=0, column=col, sticky="w",
                                                            padx=(0 if col == 0 else 8, 0))
        for i, s in enumerate(season.SEASONS):
            row = look["seasons"][s]
            words = row["label"] or _("no LUT pack")
            if row["accents"]:
                words = (_("%s + accents") % row["label"]) if row["label"] else _("accents")
            ttk.Label(grid, text="%s: %s" % (title(s, cal), words)).grid(
                row=2 * i + 1, column=0, columnspan=3, sticky="w", pady=(10, 2))
            for col, table in enumerate((look["game"], row["pack"], row["made"])):
                if table is None:
                    tk.Label(grid, image=blank, text=_("no LUT pack"), compound="center",
                             borderwidth=0).grid(row=2 * i + 2, column=col,
                                                 padx=(0 if col == 0 else 8, 0))
                    continue
                img = tk.PhotoImage(data=png_data(np, season.lut_apply(np, table, flat)
                                                  .reshape(shape)))
                win.photos.append(img)
                tk.Label(grid, image=img, borderwidth=0).grid(
                    row=2 * i + 2, column=col, padx=(0 if col == 0 else 8, 0))
        scroll.top()

    def use_screenshot():
        start = os.path.join(season.APPDATA, "screenshots")
        path = filedialog.askopenfilename(
            parent=win, title=_("A screenshot to preview"),
            initialdir=start if os.path.isdir(start) else None,
            filetypes=[(_("Pictures"), "*.png *.jpg *.jpeg *.bmp"), (_("All files"), "*.*")])
        if not path:
            return
        try:
            sample = preview_picture(path, np)
        except ImportError:
            messagebox.showinfo(head, _("Showing a screenshot needs Pillow, a Python package. "
                                        "To install it, type this in Command Prompt: %s")
                                % (season._python() + " -m pip install pillow"), parent=win)
            return
        except (OSError, ValueError) as e:
            messagebox.showerror(head, _("That picture can't be read: %s") % e, parent=win)
            return
        win.configure(cursor="watch")
        win.update()
        try:
            show(sample)
        finally:
            win.configure(cursor="")

    win.show = show
    ttk.Button(bar, text=_("Close"), command=win.destroy).pack(side="right")
    ttk.Button(bar, text=_("Use the chart"), command=lambda: show(preview_chart(np))).pack(
        side="right", padx=(0, 6))
    ttk.Button(bar, text=_("Use a screenshot..."), command=use_screenshot).pack(
        side="right", padx=(0, 6))
    show(preview_chart(np))
    present(win, root)
    return win


def own_window_words(cal, win):
    """A season of the player's own in words: how long it runs, and on top of what."""
    year = [datetime.date(2026, 1, 1) + datetime.timedelta(days=i) for i in range(365)]
    days = [d for d in year if season._in_window(d, *win)]
    under = [s for s in season.SEASONS if s in cal.dates and cal.days(s) & set(days)]
    said = {"days": len(days), "when": ce.window_text(win),
            "seasons": lang.and_list(label(s, cal) for s in under)}
    # English says days even for one, which only a window not filled in yet can be
    if not under:
        return ngettext("Runs %(days)d days, %(when)s, on top of no season.",
                        "Runs %(days)d days, %(when)s, on top of no season.", len(days)) % said
    return ngettext("Runs %(days)d days, %(when)s, on top of %(seasons)s.",
                    "Runs %(days)d days, %(when)s, on top of %(seasons)s.", len(days)) % said


def own_season_dialog(root, cal, editing=None, done=None):
    """Add a season of the player's own to `cal`, or change the one called `editing`: its
    name and its first and last day, checked as they are typed. `done(name)` runs once it
    is in `cal`; nothing is saved here."""
    import tkinter as tk
    from tkinter import messagebox, ttk
    if editing is None and len(cal.own) >= season.OWN_MOST:
        messagebox.showinfo(_(TITLE), ngettext(
            "You have %d season of your own, as many as the year has room for, a week each. "
            "Remove one to add another.",
            "You have %d seasons of your own, as many as the year has room for, a week each. "
            "Remove one to add another.", len(cal.own)) % len(cal.own), parent=root)
        return
    old = cal.own.get(editing) if editing else None
    if old is None:
        # the whole of next month, to start from
        t = datetime.date.today()
        m = t.month % 12 + 1
        old = ((m, 1), (m, 28 if m == 2 else ce.DAYS[m - 1]))
    win, f = dialog(root, _("Change %s") % editing if editing else _("A season of your own"))
    ttk.Label(f, wraplength=470, justify="left", text=_(
        "A stretch of the year with a name of your own, a week or longer. It runs on top of "
        "the season it falls in: the mods you put on in it come on for those days, and the "
        "season's own mods stay on.")).pack(anchor="w")
    grid = ttk.Frame(f)
    grid.pack(anchor="w", pady=(12, 0))
    # what is typed is held to the limit, not what is deleted: a name written by hand past
    # it, which play.bat refuses and Change... opens here, can still be shortened
    fits = root.register(
        lambda action, text: action != "1" or len(text) <= season.OWN_NAME_CHARS)
    name = tk.StringVar(value=editing or "")
    ttk.Label(grid, text=_("Name")).grid(row=0, column=0, sticky="w", pady=3)
    box = ttk.Entry(grid, textvariable=name, width=28, validate="key",
                    validatecommand=(fits, "%d", "%P"))
    box.grid(row=0, column=1, columnspan=3, sticky="w", padx=(10, 0))
    ttk.Label(grid, text=_("like Wormhole season"), foreground=GREY).grid(
        row=0, column=4, sticky="w", padx=(10, 0))
    ends = []
    for r, (text, md) in enumerate(((_("First day"), old[0]), (_("Last day"), old[1])),
                                   start=1):
        mon, day = tk.StringVar(value=lang.month(md[0])), tk.StringVar(value=str(md[1]))
        ttk.Label(grid, text=text).grid(row=r, column=0, sticky="w", pady=3)
        # the month is read back by its place in the list, whatever the language
        cb = ttk.Combobox(grid, textvariable=mon, values=lang.months(), state="readonly",
                          width=5)
        cb.grid(row=r, column=1, sticky="w", padx=(10, 0))
        sp = ttk.Spinbox(grid, from_=1, to=31, textvariable=day, width=4)
        sp.grid(row=r, column=2, sticky="w", padx=(4, 0))
        ends.append((mon, day, cb, sp))
    words = ttk.Label(f, text="", wraplength=470, justify="left")
    words.pack(anchor="w", pady=(12, 0))

    def read():
        """(name, window, problems) as the dialog stands."""
        n = name.get().strip()
        md = []
        for mon, day, cb, sp in ends:
            m = cb.current() + 1
            d = int(day.get()) if DAY_BOX.match(day.get()) else 0
            md.append((m, min(d, 28 if m == 2 else ce.DAYS[m - 1])))
        w = (md[0], md[1])
        if not n:
            return n, w, [_("Give it a name.")]
        if not all(d for m, d in md):
            return n, w, [_("Give it a first and a last day.")]
        # one play.bat can't use: a new one of its name replaces it, and a rename onto it
        # would throw it away
        taken = list(cal.own) + (list(cal._bad_own) if editing else [])
        if any(o.casefold() == n.casefold() and o != editing for o in taken):
            return n, w, [_("You have a season called %s already.") % n]
        if any(o.casefold() == n.casefold() for o in cal.spells):
            return n, w, [_("You have a spell called %s already.") % n]
        trial = {o: x for o, x in cal.own.items() if o != editing}
        trial[n] = w
        return n, w, [plain(p) for p in season.own_problems(trial, cal.periods, cal.events,
                                                             cal.names)]

    def show(*a):
        n, w, problems = read()
        # an empty name box is a dialog not filled in yet: what it has so far is shown
        if problems and name.get():
            words.configure(text="\n".join(problems), foreground=RED)
        else:
            words.configure(text=own_window_words(cal, w), foreground=GREY)

    def ok():
        n, w, problems = read()
        if problems:
            messagebox.showerror(win.title(), "\n".join(problems), parent=win)
            return
        cal.put_own(n, w, was=editing)
        win.destroy()
        if done:
            done(n)

    name.trace_add("write", show)
    for mon, day, cb, sp in ends:
        mon.trace_add("write", show)
        day.trace_add("write", show)
    show()
    button_row(f, (_("Save") if editing else _("Add"), ok), (_("Cancel"), win.destroy))
    win.bind("<Return>", lambda e: ok())
    present(win, root, box)
    return win


def spell_dialog(root, cal, editing=None, done=None):
    """Add a spell to `cal`, or change the one called `editing`: where it can start, the
    chance each day, how long it runs and the season it brings, checked as they are set.
    `done(name)` runs once it is in `cal`; nothing is saved here."""
    import tkinter as tk
    from tkinter import messagebox, ttk
    old = cal.spells.get(editing) if editing else None
    old = old or {"in": ("summer",) if "summer" in cal.dates else (sorted(cal.dates)[:1]),
                  "chance": 3, "days": (1, 2),
                  "as": "winter" if "winter" in cal.dates else None}
    win, f = dialog(root, _("Change %s") % editing if editing else _("A spell"))
    ttk.Label(f, wraplength=500, justify="left", text=_(
        "A short stretch that starts by chance. On each day of the seasons you check, there "
        "is a chance it starts; then it runs a day or a few. It can bring another season with "
        "it - winter for a day or two in summer - or leave the season as it is and switch on "
        "only the mods you put on during it. The date decides, so every launch that day "
        "agrees.")).pack(anchor="w")
    grid = ttk.Frame(f)
    grid.pack(anchor="w", pady=(12, 0))
    # what is typed is held to the limit, not what is deleted: a name written by hand past
    # it, which play.bat refuses and Change... opens here, can still be shortened
    fits = root.register(
        lambda action, text: action != "1" or len(text) <= season.OWN_NAME_CHARS)
    name = tk.StringVar(value=editing or "")
    ttk.Label(grid, text=_("Name")).grid(row=0, column=0, sticky="w", pady=3)
    box = ttk.Entry(grid, textvariable=name, width=28, validate="key",
                    validatecommand=(fits, "%d", "%P"))
    box.grid(row=0, column=1, columnspan=5, sticky="w", padx=(10, 0))
    ttk.Label(grid, text=_("Can start in")).grid(row=1, column=0, sticky="nw", pady=3)
    starts = ttk.Frame(grid)
    starts.grid(row=1, column=1, columnspan=5, sticky="w", padx=(10, 0))
    places = [s for s in season.SEASONS if s in cal.dates] + cal.own_order()
    start_vars = {}
    for i, p in enumerate(places):
        v = tk.BooleanVar(value=p in old["in"])
        start_vars[p] = v
        ttk.Checkbutton(starts, text=title(p, cal) if p in season.SEASONS else p,
                        variable=v).grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 12))
    chance = tk.StringVar(value="%g" % old["chance"])
    ttk.Label(grid, text=_("Chance each day")).grid(row=2, column=0, sticky="w", pady=3)
    odds = ttk.Frame(grid)
    odds.grid(row=2, column=1, columnspan=5, sticky="w", padx=(10, 0))
    ttk.Spinbox(odds, from_=0.5, to=100, increment=0.5, textvariable=chance, width=6).pack(
        side="left")
    ttk.Label(odds, text="%").pack(side="left", padx=(4, 0))
    lo, hi = tk.StringVar(value=str(old["days"][0])), tk.StringVar(value=str(old["days"][1]))
    # the words around the two boxes for how long a spell runs: Runs [1] to [2] days
    ttk.Label(grid, text=pgettext("Runs [1] to [2] days", "Runs")).grid(
        row=3, column=0, sticky="w", pady=3)
    lasts = ttk.Frame(grid)
    lasts.grid(row=3, column=1, columnspan=5, sticky="w", padx=(10, 0))
    ttk.Spinbox(lasts, from_=1, to=season.SPELL_MOST_DAYS, textvariable=lo, width=4).pack(
        side="left")
    ttk.Label(lasts, text=pgettext("Runs [1] to [2] days", "to")).pack(side="left", padx=6)
    ttk.Spinbox(lasts, from_=1, to=season.SPELL_MOST_DAYS, textvariable=hi, width=4).pack(
        side="left")
    ttk.Label(lasts, text=pgettext("Runs [1] to [2] days", "days")).pack(side="left",
                                                                         padx=(6, 0))
    # the choices are read back by their place in the list
    stays = _("no other season")
    choices = [stays] + [title(s, cal) for s in season.SEASONS if s in cal.dates]
    keys = [None] + [s for s in season.SEASONS if s in cal.dates]
    brings = tk.StringVar(value=choices[keys.index(old["as"])] if old["as"] in keys
                          else stays)
    ttk.Label(grid, text=_("Brings")).grid(row=4, column=0, sticky="w", pady=3)
    ttk.Combobox(grid, textvariable=brings, values=choices, state="readonly", width=16).grid(
        row=4, column=1, columnspan=4, sticky="w", padx=(10, 0))
    words = ttk.Label(f, text="", wraplength=500, justify="left")
    words.pack(anchor="w", pady=(12, 0))

    def number(text, whole=False):
        try:
            v = decimal(text.strip().rstrip("%"))
        except ValueError:
            return None
        return int(v) if v == int(v) else (None if whole else v)

    # seasons off in the calendar have no box, and stay where the spell had them
    hidden = tuple(p for p in old["in"] if p not in places)

    def read():
        """(name, spec, problems) as the dialog stands."""
        n = name.get().strip()
        spec = {"in": tuple(p for p in places if start_vars[p].get()) + hidden,
                "chance": number(chance.get()),
                "days": (number(lo.get(), True), number(hi.get(), True)),
                "as": keys[choices.index(brings.get())]}
        if not n:
            return n, spec, [_("Give it a name.")]
        if not spec["in"]:
            return n, spec, [_("Check a season it can start in.")]
        if spec["chance"] is None or None in spec["days"]:
            return n, spec, [_("The chance and the days are numbers.")]
        taken = list(cal.spells) + (list(cal._bad_spells) if editing else [])
        if any(o.casefold() == n.casefold() and o != editing for o in taken):
            return n, spec, [_("You have a spell called %s already.") % n]
        trial = {o: x for o, x in cal.spells.items() if o != editing}
        trial[n] = spec
        return n, spec, [plain(p) for p in season.spell_problems(
            trial, list(cal.dates), cal.own, cal.periods, cal.events, cal.names)]

    def show(*a):
        n, spec, problems = read()
        # an empty name box is a dialog not filled in yet: what it has so far is shown
        if problems and name.get():
            words.configure(text="\n".join(problems), foreground=RED)
            return
        if not spec["in"] or spec["chance"] is None or None in spec["days"]:
            words.configure(text="")
            return
        text = spell_words(cal, ce.norm_spell(spec))
        words.configure(text=text[:1].upper() + text[1:] + ".", foreground=GREY)

    def ok():
        n, spec, problems = read()
        if problems:
            messagebox.showerror(win.title(), "\n".join(problems), parent=win)
            return
        cal.put_spell(n, spec, was=editing)
        win.destroy()
        if done:
            done(n)

    name.trace_add("write", show)
    for v in list(start_vars.values()) + [chance, lo, hi, brings]:
        v.trace_add("write", show)
    show()
    button_row(f, (_("Save") if editing else _("Add"), ok), (_("Cancel"), win.destroy))
    win.bind("<Return>", lambda e: ok())
    present(win, root, box)
    return win


def mcm_dialog(root, cal, editing=None, done=None):
    """Add an MCM setting to `cal`, or change the one for the option `editing`: the option,
    its value in each season, event, spell or weather it follows, and the rest of the
    year's, checked as they are set. `done(option)` runs once it is in `cal`; nothing is
    saved here."""
    import tkinter as tk
    from tkinter import messagebox, ttk
    saved = season.mcm_saved()
    old = (cal.mcm.get(editing) or {}) if editing else {}
    win, f = dialog(root, _("Change %s") % editing if editing else _("An MCM setting"))
    ttk.Label(f, wraplength=540, justify="left", text=_(
        "play.bat sets another mod's option in MCM before the game starts: to its value for "
        "the season, event, spell or weather on that day, or else to the rest of the year's. "
        "When more than one is on, the most specific wins: weather, then a spell, an event, "
        "a season of your own, the season. A change made in MCM lasts until the next "
        "launch.")).pack(anchor="w")
    ttk.Label(f, text=_("The option, as MCM saves it. Type a word of its name:")).pack(
        anchor="w", pady=(12, 2))
    key = tk.StringVar(value=editing or "")
    box = ttk.Entry(f, textvariable=key, width=66)
    box.pack(anchor="w")
    found = tk.Listbox(f, height=6, width=76, exportselection=False)
    found.pack(anchor="w", pady=(4, 0))
    now = ttk.Label(f, text="", foreground=GREY)
    now.pack(anchor="w", pady=(2, 0))
    grid = ttk.Frame(f)
    grid.pack(anchor="w", pady=(10, 0))
    names = cal.known()
    shown = [label(n, cal) for n in names]
    by_shown = dict(zip(shown, names))
    rows = []
    ttk.Label(grid, text=_("When")).grid(row=0, column=0, sticky="w")
    ttk.Label(grid, text=_("Value")).grid(row=0, column=1, sticky="w", padx=(10, 0))

    def add_row(n=None, v=""):
        name_var, value_var = tk.StringVar(value=label(n, cal) if n else ""), tk.StringVar(
            value=v)
        pick = ttk.Combobox(grid, textvariable=name_var, values=shown, state="readonly",
                            width=22)
        entry = ttk.Entry(grid, textvariable=value_var, width=14)
        row = [name_var, value_var, pick, entry, None]
        drop = ttk.Button(grid, text=_("Remove"), command=lambda r=row: take_row(r))
        row[4] = drop
        rows.append(row)
        # show() comes further down: looked up when a row changes, not now
        name_var.trace_add("write", lambda *a: show())
        value_var.trace_add("write", lambda *a: show())
        lay_out()

    def take_row(row):
        rows.remove(row)
        for w in row[2:]:
            w.destroy()
        lay_out()
        show()

    def lay_out():
        for i, (_n, _v, pick, entry, drop) in enumerate(rows, 1):
            pick.grid(row=i, column=0, sticky="w", pady=2)
            entry.grid(row=i, column=1, sticky="w", padx=(10, 0))
            drop.grid(row=i, column=2, sticky="w", padx=(10, 0))

    for n, v in old.items():
        if n != season.MCM_ELSE:
            add_row(n, season.mcm_text(v))
    if not rows:
        add_row()
    more = ttk.Frame(f)
    more.pack(anchor="w", pady=(4, 0))
    ttk.Button(more, text=_("Add a row"), command=lambda: add_row()).pack(side="left")
    rest_line = ttk.Frame(f)
    rest_line.pack(anchor="w", pady=(10, 0))
    ttk.Label(rest_line, text=_("The rest of the year")).pack(side="left")
    rest = tk.StringVar(value=season.mcm_text(old[season.MCM_ELSE])
                        if season.MCM_ELSE in old else saved.get(editing or "", ""))
    ttk.Entry(rest_line, textvariable=rest, width=14).pack(side="left", padx=(10, 0))
    words = ttk.Label(f, text="", wraplength=540, justify="left")
    words.pack(anchor="w", pady=(12, 0))

    def matches(*a):
        q = key.get().strip().lower().split()
        found.delete(0, "end")
        if key.get().strip() in saved:
            if not rest.get().strip():
                rest.set(saved[key.get().strip()])
            return
        if not q:
            return
        for k in [k for k in sorted(saved) if all(w in k.lower() for w in q)][:300]:
            found.insert("end", "%s  =  %s" % (k, saved[k]))

    def picked(e=None):
        sel = found.curselection()
        if sel:
            k = found.get(sel[0]).split("  =  ")[0]
            key.set(k)
            if not rest.get().strip():
                rest.set(saved.get(k, ""))

    found.bind("<<ListboxSelect>>", picked)

    def read():
        """(option, spec, problems) as the dialog stands."""
        k = key.get().strip()
        kind = mcm_kind(saved.get(k))
        spec = {}
        for name_var, value_var, _p, _e, _d in rows:
            if not name_var.get():
                continue
            v, why = mcm_value(value_var.get(), kind)
            if why:
                return k, spec, [why]
            spec[by_shown[name_var.get()]] = v
        if not k:
            return k, spec, [_("Pick the option.")]
        if not spec:
            return k, spec, [_("Pick when it takes another value.")]
        v, why = mcm_value(rest.get(), kind)
        if why:
            return k, spec, [_("The rest of the year: %s") % why]
        spec[season.MCM_ELSE] = v
        if k != editing and k in cal.mcm:
            return k, spec, [_("There is an MCM setting for %s already.") % k]
        return k, spec, [plain(p) for p in season.mcm_problems({k: spec}, cal.known())]

    def show(*a):
        k = key.get().strip()
        kind = mcm_kind(saved.get(k))
        now.configure(text=(_("MCM's file doesn't have this option yet.") if k and k not in saved
                            else "" if not k else
                            _("Now %s in MCM. A checkbox: true or false.") % saved[k]
                            if kind == "check" else
                            _("Now %s in MCM. A number.") % saved[k] if kind == "number"
                            else _("Now %s in MCM.") % saved[k]))
        k, spec, problems = read()
        if problems and k and any(r[0].get() for r in rows):
            words.configure(text="\n".join(problems), foreground=RED)
        elif not problems:
            text = mcm_words(cal, spec)
            words.configure(text=text[:1].upper() + text[1:] + ".", foreground=GREY)
        else:
            words.configure(text="")

    def ok():
        k, spec, problems = read()
        if problems:
            messagebox.showerror(win.title(), "\n".join(problems), parent=win)
            return
        cal.put_mcm(k, spec, was=editing)
        win.destroy()
        if done:
            done(k)

    key.trace_add("write", matches)
    key.trace_add("write", show)
    rest.trace_add("write", show)
    matches()
    show()
    button_row(f, (_("Save") if editing else _("Add"), ok), (_("Cancel"), win.destroy))
    win.bind("<Return>", lambda e: ok())
    present(win, root, box)
    return win


def remove_mcm(root, cal, key):
    """Take an MCM setting off `cal`, once the player says so. True when it was taken off;
    nothing is saved here."""
    from tkinter import messagebox
    if not messagebox.askyesno(_("Remove %s") % key, _(
            "Stop setting %s by season? MCM keeps the value it has then.") % key,
            parent=root):
        return False
    cal.take_mcm(key)
    return True


def remove_spell(root, cal, name):
    """Take a spell off `cal` and off the mods on during it, once the player says so when
    there are any. True when it was taken off; nothing is saved here."""
    from tkinter import messagebox
    users = cal.users_of(name)
    lost = mcm_lost(cal, {name})
    if users or lost:
        only = [u for u in users if all(p == name for p in cal.toggle[u]["when"])]
        text = (_("Remove %(spell)s? These mods are on during it:\n\n%(mods)s\n\nIt comes off "
                  "each of them.") % {"spell": name, "mods": "\n".join(users)} if users
                else _("Remove %s?") % name)
        if only:
            text += " " + only_words(only)
        if lost:
            text += "\n\n" + lost_words(lost)
        if not messagebox.askyesno(_("Remove %s") % name, text, parent=root):
            return False
    cal.take_spell(name)
    return True


def mcm_lost(cal, going):
    """The MCM settings that follow nothing but the names in `going`: a removal of those
    takes them off too."""
    return [k for k, s in cal.mcm.items()
            if [n for n in s if n != season.MCM_ELSE]
            and all(n in going for n in s if n != season.MCM_ELSE)]


def lost_words(keys):
    """What a removal in the window says of the MCM settings it takes off."""
    return (_("The MCM setting for %s follows nothing else, so play.bat stops setting it; MCM "
              "keeps the value it has then.") if len(keys) == 1 else
            _("The MCM settings for %s follow nothing else, so play.bat stops setting them; "
              "MCM keeps the values they have then.")) % ce.few(keys, 6)


def only_words(only):
    """What a removal in the window says of the mods it takes off the calendar."""
    return (_("%s is on in nothing else, so play.bat stops switching it and leaves it as it "
              "is in MO2.") if len(only) == 1 else
            _("%s are on in nothing else, so play.bat stops switching them and leaves them as "
              "they are in MO2.")) % ce.few(only, 6)


def remove_own_season(root, cal, name):
    """Take a season of the player's own off `cal` and off the mods on in it, once the
    player says so when there are any. A mod on in nothing else comes off the calendar.
    True when it was taken off; nothing is saved here."""
    from tkinter import messagebox
    users = cal.users_of(name)
    spells = cal.spells_only_in(name)
    # the mods that go: on in it, or during a spell that goes with it, and nothing else
    going = set([name] + spells)
    only = [u for u, c in cal.toggle.items()
            if c["when"] and all(p in going for p in c["when"])]
    lost = mcm_lost(cal, going)
    if users or spells or lost:
        if users:
            text = (_("Remove %(season)s? These mods are on in it:\n\n%(mods)s\n\nIt comes off "
                      "each of them.") % {"season": name, "mods": "\n".join(users)})
        else:
            text = _("Remove %s?") % name
        if spells:
            text += "\n\n" + (_("%s can start only in it, so it goes too.") if len(spells) == 1
                              else _("%s can start only in it, so they go too.")
                              ) % ce.few(spells, 6)
        if only:
            text += " " + only_words(only)
        if lost:
            text += "\n\n" + lost_words(lost)
        if not messagebox.askyesno(_("Remove %s") % name, text, parent=root):
            return False
    cal.take_own(name)
    return True


def save_preset_dialog(root, cal):
    """Keep parts of the setup `cal` holds as a preset of the player's own."""
    import tkinter as tk
    from tkinter import messagebox, ttk
    problems = refused_lines(cal)
    if problems:
        messagebox.showerror(_("Save preset"), "\n".join(
            [_("Fix these before saving a preset:")] + problems), parent=root)
        return
    win, f = dialog(root, _("Save preset"))
    name, about = tk.StringVar(), tk.StringVar()
    grid = ttk.Frame(f)
    grid.pack(fill="x")
    ttk.Label(grid, text=_("Name")).grid(row=0, column=0, sticky="w")
    name_box = ttk.Entry(grid, textvariable=name, width=32)
    name_box.grid(row=0, column=1, sticky="w", padx=8)
    ttk.Label(grid, text=_("About it")).grid(row=1, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(grid, textvariable=about, width=50).grid(row=1, column=1, sticky="w", padx=8,
                                                       pady=(6, 0))
    full = ce.parts_with_content(cal)
    pick = {p: tk.BooleanVar(value=p in full) for p in ce.PARTS}
    checks = ttk.Frame(f)
    checks.pack(fill="x", pady=(12, 0))
    ttk.Label(checks, text=_("Keep these parts of your setup in it:")).pack(anchor="w")
    for p in ce.PARTS:
        ttk.Checkbutton(checks, text=parts_text([p]), variable=pick[p]).pack(anchor="w")
    ttk.Label(f, text=_("It goes in %s, as a file you can share. Where your weather comes "
                        "from is never in it.") % "_tools\\presets",
              foreground=GREY).pack(anchor="w", pady=(10, 0))

    def ok():
        n = name.get().strip()
        if not ce.PRESET_NAME.match(n):
            messagebox.showerror(_("Save preset"), _("A preset name is up to 40 letters, "
                                                     "digits, spaces and - _ . , ' ( )."),
                                 parent=win)
            return
        parts = [p for p in ce.PARTS if pick[p].get()]
        if not parts:
            messagebox.showerror(_("Save preset"), _("Check at least one part to keep."),
                                 parent=win)
            return
        files = ce.preset_files()
        same = next((x for x in files if x.lower() == n.lower()), None)
        if same:
            old = ce.read_preset(files[same])[0]
            if old and old["shipped"]:
                messagebox.showerror(_("Save preset"), _("\"%s\" comes with the tool. Save "
                                                         "yours under another name.") % same,
                                     parent=win)
                return
            if not messagebox.askyesno(_("Save preset"), _("Replace your preset \"%s\"?")
                                       % same, parent=win):
                return
            n = same
        path = ce.write_preset(n, about.get().strip(), ce.preset_from(cal, parts))
        win.destroy()
        messagebox.showinfo(_("Save preset"), _("Saved %(name)s:\n\n%(path)s") % {
            "name": n, "path": path}, parent=root)

    button_row(f, (_("Save"), ok), (_("Cancel"), win.destroy))
    win.bind("<Return>", lambda e: ok())
    present(win, root, name_box)


def show_preview(root, cal):
    """What play.bat would switch at the next launch - today, or in another season - for
    the setup `cal` holds, saved or not."""
    import tempfile
    import tkinter as tk
    from tkinter import ttk
    win, f = dialog(root, _("The next launch"))
    row = ttk.Frame(f)
    row.pack(fill="x")
    # translators: a box follows, holding "today" or a season's name
    ttk.Label(row, text=_("Show what play.bat would do")).pack(side="left")
    # the choices are read back by their place in the list
    choices = [_("today")] + [title(s, cal) for s in season.SEASONS if s in cal.dates]
    keys = [None] + [s for s in season.SEASONS if s in cal.dates]
    which = tk.StringVar(value=choices[0])
    combo = ttk.Combobox(row, textvariable=which, values=choices, state="readonly",
                         width=16)
    combo.pack(side="left", padx=8)
    ttk.Label(row, text=_("Nothing is changed, and unsaved changes are included."),
              foreground=GREY).pack(side="left", padx=(8, 0))
    box = ttk.Frame(f)
    box.pack(fill="both", expand=True, pady=(10, 0))
    text = tk.Text(box, width=108, height=30, wrap="none", font=("Consolas", 9))
    ys = ttk.Scrollbar(box, orient="vertical", command=text.yview)
    xs = ttk.Scrollbar(box, orient="horizontal", command=text.xview)
    text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
    text.grid(row=0, column=0, sticky="nsew")
    ys.grid(row=0, column=1, sticky="ns")
    xs.grid(row=1, column=0, sticky="ew")
    box.rowconfigure(0, weight=1)
    box.columnconfigure(0, weight=1)

    def run(e=None):
        problems = refused_lines(cal)
        # as the file is written: a coding line says how season.py reads it
        data, why = (None, None) if problems else cal.encode(cal.render()[0])
        if problems or why:
            out = "\n".join([_("Fix these first:")] + (problems or [why]))
        else:
            fd, path = tempfile.mkstemp(suffix=".py", prefix="seasons_config_preview_")
            os.close(fd)
            try:
                with open(path, "wb") as h:
                    h.write(data)
                args = [sys.executable, os.path.join(ce.HERE, "season.py"), "apply",
                        "--dry-run"]
                key = keys[choices.index(which.get())]
                if key:
                    args += ["--season", key]
                r = subprocess.run(args, capture_output=True, text=True, cwd=season.ROOT,
                                   encoding="utf-8", errors="replace",
                                   env=dict(os.environ, SEASONS_CONFIG=path))
                out = r.stdout + r.stderr
            finally:
                os.remove(path)
        text.configure(state="normal")
        text.delete("1.0", "end")
        text.insert("end", out)
        text.configure(state="disabled")

    combo.bind("<<ComboboxSelected>>", run)
    button_row(f, (_("Close"), win.destroy))
    run()
    present(win, root, combo)


def unreadable(root, cal):
    """The file can't be edited here. Returns what the player chose: "open" it in Notepad,
    start a "new" one, or None to close."""
    import tkinter as tk
    from tkinter import ttk
    chose = {"what": None}
    win, f = dialog(root, "seasons_config.py", transient=False)
    lines = [l for l in cal.error if l.strip() != "^"]
    ttk.Label(f, text=_("seasons_config.py can't be edited here:"), justify="left").pack(
        anchor="w")
    ttk.Label(f, text="\n".join(lines), justify="left", foreground=RED, wraplength=560,
              font=("Consolas", 9)).pack(anchor="w", pady=(8, 0))
    ttk.Label(f, text=_("It is %s. Open it in Notepad and fix it there, then open "
                        "configure.bat again. Or start a new, empty one: your seasonal mods, "
                        "events and dates start over, and the old file is kept next to it "
                        "with the date in its name.") % cal.path,
              justify="left", wraplength=560).pack(anchor="w", pady=(10, 0))

    def choose(what):
        chose["what"] = what
        win.destroy()

    first = button_row(f, (_("Open it in Notepad"), lambda: choose("open")),
                       (_("Start a new one"), lambda: choose("new")),
                       (_("Close"), win.destroy))[0]
    win.bind("<Return>", lambda e: choose("open"))
    present(win, root, first)
    win.lift()
    win.focus_force()
    root.wait_window(win)
    return chose["what"]


def window(advanced=False):
    """configure.bat's window: the guided setup, or its summary once there is a setup to
    sum up. `advanced` opens the tabbed editor instead."""
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        fail(_("The window needs tkinter, which this Python does not have. Reinstall Python "
               "from python.org with \"tcl/tk and IDLE\" checked. Until then the commands "
               "work, like:"), "  " + season.command("configure.py",
                                                     "add \"<mod>\" --when winter"))
    season._check_install()
    cal = ce.Calendar()
    root = tk.Tk()
    root.withdraw()
    if cal.error:
        what = unreadable(root, cal)
        if what == "open":
            subprocess.Popen(["notepad.exe", ce.CONFIG])
        if what != "new":
            root.destroy()
            return
        kept, why = cal.start_over()
        if why:
            messagebox.showerror("seasons_config.py", why)
            root.destroy()
            return
        if kept:
            messagebox.showinfo("seasons_config.py", _(
                "Started a new, empty one. The old file is kept as %(file)s, in %(folder)s.")
                % {"file": kept, "folder": ce.HERE})
    print("  " + _("Reading your mods..."))
    inst = ce.Install()
    for n in inst.names:
        inst.files(n)
    root.deiconify()
    if advanced:
        App(root, cal, inst)
    else:
        import guide
        guide.Guide(root, cal, inst)
    if cal.fixes:
        messagebox.showinfo("seasons_config.py", _("Saving from here also fixes:") + "\n\n- "
                            + "\n- ".join(cal.fixes), parent=root)
    root.mainloop()


def usage():
    """The commands, as --help shows them: the file's docstring from its second paragraph,
    in the player's language."""
    # translators: keep each command as it is; translate what is said about it, and the rest
    return _(
        r"""configure.bat opens the window. The same changes can be made with commands, run in the
GAMMA folder (use python in place of py if that is how your Python starts):

  py _tools\configure.py list                    the seasonal mods, events and calendar
  py _tools\configure.py add "<mod>" --when winter "deep winter" [--above "<mod>"]
  py _tools\configure.py remove "<mod>"
  py _tools\configure.py event <name> <MM-DD> [<MM-DD>]
  py _tools\configure.py event <name> --weekdays sat sun
  py _tools\configure.py event <name> --days 1 15 last [--months dec jan]
  py _tools\configure.py event <name> --weekdays mon --weeks first [--between 12-01 02-28]
  py _tools\configure.py event <name> --remove
  py _tools\configure.py season                  your own seasons
  py _tools\configure.py season "<name>" <MM-DD> <MM-DD>    add or change one, a week or
                                                longer; it runs on top of the season it
                                                falls in
  py _tools\configure.py season "<name>" --rename "<new>" | --remove
  py _tools\configure.py spell                   your spells
  py _tools\configure.py spell "<name>" --in summer --chance 3 [--days 1 2] [--as winter]
                                                a short stretch, 1 to 6 days, that starts by
                                                chance; --as is the season it brings
  py _tools\configure.py spell "<name>" --rename "<new>" | --remove
  py _tools\configure.py mcm                     other mods' MCM options that follow the
                                                season
  py _tools\configure.py mcm --find <words>      MCM's options with those words in their
                                                names, and their values now
  py _tools\configure.py mcm <page/option> --in winter "deep winter" --to true --else false
  py _tools\configure.py mcm <page/option> --set "deep winter=2" winter=1.5 --else 1
  py _tools\configure.py mcm <page/option> --remove
  py _tools\configure.py calendar                when each season starts
  py _tools\configure.py calendar summer=5-1 "deep winter=11-15" [--only]
  py _tools\configure.py calendar --off "late winter" | --on "late winter"
  py _tools\configure.py calendar --dates met | --reset
  py _tools\configure.py dice                    MCM's dice, which can roll another season
                                                at each launch: on or off, and the chance
  py _tools\configure.py dice on --chance 40 | dice off
  py _tools\configure.py name                    what the seasons are called
  py _tools\configure.py name "deep winter" "The Long Cold" | name "deep winter" --reset
  py _tools\configure.py place                   where the real weather comes from
  py _tools\configure.py place "Kyiv" [--pick 2]  look a place up, and take the weather there
  py _tools\configure.py place --at 50.45 30.52 [--name "Home"] | place --reset
  py _tools\configure.py sound                   the ambient sound mod the soundscape is
                                                taken from, and the others there are
  py _tools\configure.py sound "<mod>" | sound --off  take it from that mod, or none
  py _tools\configure.py lut                     each season's LUT, and the LUT packs found
  py _tools\configure.py lut winter Iris 60 | lut winter --off  give a season a LUT, or none
  py _tools\configure.py accents                 the seasons' accents, built into their LUTs
  py _tools\configure.py accents on | accents off  Seasons' own accents, or none
  py _tools\configure.py accents --packs | --no-packs  on seasons with a LUT pack too, or not
  py _tools\configure.py rain                    the weathers that rain, and whether the
                                                winters take their rain out
  py _tools\configure.py rain --build | rain --off  take it out in the winters, or stop
  py _tools\configure.py inverno                 what setting up Project INVERNO from its
                                                archive would make; --install makes it
  py _tools\configure.py order                   whether play.bat moves seasonal mods in
                                                MO2's list
  py _tools\configure.py order keep | order move  keep your load order as it is, or not
  py _tools\configure.py --advanced              the tabbed editor, not the guided setup
  py mods\<the mod>\_tools\configure.py install  put the tools in the GAMMA folder, or
                                                update them there (configure.bat does it
                                                when opened from the mod's folder)
  py _tools\configure.py preset                  the presets there are
  py _tools\configure.py preset save "<name>" [--about "..."] [--parts calendar mods]
  py _tools\configure.py preset load "<name>" [--parts calendar events mods textures]
  py _tools\configure.py preset show "<name>"

Mod names are as MO2's mod list shows them; a name with a space goes in quotes. --above
is the mod a seasonal mod wins over, worked out from the files they share when left out.
Every change is checked with season.py's rules before it is written, and the previous
file is kept as seasons_config.py.bak, the last twenty in seasons_config-backups.
""")


def main():
    ap = lang.parser(
        description=_("Set up Seasons of the Zone. With no command, opens the window."),
        epilog=usage(), formatter_class=lang.RawHelpAsWritten)
    ap.add_argument("--advanced", action="store_true",
                    help=_("open the tabbed editor rather than the guided setup"))
    sub = ap.add_subparsers(dest="cmd", metavar="command", parser_class=lang.parser)
    sub.add_parser("list", help=_("show the seasonal mods, events and calendar"))
    p = sub.add_parser("add", help=_("make a mod seasonal, or change when it is on"))
    p.add_argument("mod", help=_("the mod as MO2's mod list names it, in quotes if it has "
                                 "spaces"))
    # the words to type go in as they are: the commands take them in English
    p.add_argument("--when", nargs="+", required=True, metavar="WHEN",
                   help=_("the seasons, events or weather it is on in, like %s")
                   % "winter \"deep winter\" christmas")
    p.add_argument("--above", metavar="MOD",
                   help=_("the mod it wins over; worked out from shared files if left out"))
    p = sub.add_parser("remove", help=_("stop switching a mod by season"))
    p.add_argument("mod", help=_("the seasonal mod to stop switching"))
    p = sub.add_parser("event", help=_("add, change or remove an event"))
    # translators: English letters, a to z: an event's name takes no others
    p.add_argument("name", help=_("lowercase letters, digits and underscores, like %s")
                   % "new_year")
    p.add_argument("start", nargs="?", help=_("the first day, month-day, like 12-24"))
    p.add_argument("end", nargs="?", help=_("the last day, month-day; left out for one day"))
    p.add_argument("--weekdays", nargs="+", metavar="DAY",
                   help=_("days of the week: %s") % "sat sun, weekends, workdays")
    p.add_argument("--days", nargs="+", metavar="N",
                   help=_("days of the month: %s") % "1 15 last")
    p.add_argument("--weeks", nargs="+", metavar="WHICH",
                   help=_("with --weekdays, which of them in the month: %s") % "first last")
    p.add_argument("--months", nargs="+", metavar="MONTH", help=_("only in these months"))
    p.add_argument("--between", nargs=2, metavar=("FROM", "TO"),
                   help=_("only between these dates, month-day"))
    p.add_argument("--remove", action="store_true", help=_("delete the event"))
    p = sub.add_parser("season", help=_("show, add, change or remove a season of your own"))
    p.add_argument("name", nargs="?", help=_("its name, in quotes if it has spaces"))
    p.add_argument("start", nargs="?", help=_("the first day, month-day, like 08-01"))
    p.add_argument("end", nargs="?", help=_("the last day, month-day, at least a week on"))
    p.add_argument("--rename", metavar="NEW", help=_("give it another name"))
    p.add_argument("--remove", action="store_true",
                   help=_("delete it, and take it off the mods on in it"))
    p = sub.add_parser("spell", help=_("show, add, change or remove a spell: a short stretch "
                                       "that starts by chance"))
    p.add_argument("name", nargs="?", help=_("its name, in quotes if it has spaces"))
    p.add_argument("--in", dest="start", nargs="+", metavar="SEASON",
                   help=_("the seasons it can start in, yours included"))
    p.add_argument("--chance", type=decimal, metavar="PERCENT",
                   help=_("the percent chance it starts on each of those days, like 3"))
    p.add_argument("--days", type=int, nargs="+", metavar="N",
                   help=_("how long it runs: a number, or the fewest and the most, 1 to %d")
                   % season.SPELL_MOST_DAYS)
    p.add_argument("--as", dest="brings", metavar="SEASON",
                   help=_("the season it brings, or %s to leave the season as it is") % "none")
    p.add_argument("--rename", metavar="NEW", help=_("give it another name"))
    p.add_argument("--remove", action="store_true",
                   help=_("delete it, and take it off the mods on during it"))
    p = sub.add_parser("mcm", help=_("show, add, change or remove another mod's MCM option "
                                     "that follows the season"))
    p.add_argument("option", nargs="?", metavar="PAGE/OPTION",
                   help=_("the option as MCM saves it, like cold_system/winter"))
    p.add_argument("--find", metavar="WORDS",
                   help=_("list MCM's options with these words in their names"))
    p.add_argument("--in", dest="start", nargs="+", metavar="NAME",
                   help=_("the seasons, events, spells or weather that take the value --to "
                          "gives"))
    p.add_argument("--to", metavar="VALUE", help=_("the value in those"))
    p.add_argument("--set", nargs="+", metavar="NAME=VALUE",
                   help=_("a value for each name, like \"deep winter=2\""))
    p.add_argument("--else", dest="otherwise", metavar="VALUE",
                   help=_("the value the rest of the year"))
    p.add_argument("--remove", action="store_true",
                   help=_("stop setting it; MCM keeps the value it has then"))
    p = sub.add_parser("calendar", help=_("show or change when each season starts"))
    p.add_argument("starts", nargs="*", metavar="SEASON=MM-DD",
                   help=_("move a season's start, turning it on if it was off"))
    p.add_argument("--only", action="store_true",
                   help=_("the seasons named are the only ones on"))
    p.add_argument("--off", nargs="+", metavar="SEASON", help=_("turn seasons off"))
    p.add_argument("--on", nargs="+", metavar="SEASON",
                   help=_("turn seasons back on, at Polesia's date"))
    p.add_argument("--dates", choices=["polesia", "met"],
                   help=_("start from Polesia's dates or the meteorological ones (month "
                          "starts), all six seasons on"))
    p.add_argument("--preset", dest="dates", choices=["polesia", "met"],
                   help=argparse.SUPPRESS)          # its name before 2.0's presets
    p.add_argument("--reset", action="store_true", help=_("back to Polesia's dates"))
    p = sub.add_parser("dice", help=_("show MCM's dice, or switch them on or off: at each "
                                      "launch, a chance of another season"))
    p.add_argument("state", nargs="?", choices=["on", "off"],
                   help=lang.or_list(["on", "off"]))
    p.add_argument("--chance", type=int, metavar="N",
                   help=_("the chance in 100 at each launch, 1 to 100; at 100 every launch "
                          "rolls"))
    p = sub.add_parser("name", help=_("show or change what the seasons are called"))
    p.add_argument("season", nargs="?", help=_("a season, like %(one)s or %(other)s") % {
        "one": "winter", "other": "\"deep winter\""})
    p.add_argument("name", nargs="?", help=_("the name to show in the game, in quotes"))
    p.add_argument("--reset", action="store_true", help=_("back to its usual name"))
    p = sub.add_parser("place", help=_("show or change where the real weather comes from"))
    p.add_argument("text", nargs="?", metavar="PLACE",
                   help=_("a place to look up on open-meteo.com, like Kyiv or \"New York\""))
    p.add_argument("--pick", type=int, metavar="N",
                   help=_("which of the places found, when there are several"))
    p.add_argument("--at", nargs=2, type=decimal, metavar=("LAT", "LON"),
                   help=_("the place's coordinates in degrees, north and east positive"))
    p.add_argument("--name", help=_("with --at, what to call the place"))
    p.add_argument("--reset", action="store_true", help=_("back to Chornobyl"))
    p = sub.add_parser("sound", help=_("show or change the mod the soundscape is taken "
                                       "from"))
    p.add_argument("mod", nargs="?", help=_("an ambient sound mod, as MO2's list names it"))
    p.add_argument("--off", action="store_true", help=_("no seasonal soundscape"))
    p = sub.add_parser("lut", help=_("show the seasons' LUTs and the LUT packs found, or give "
                                     "a season a LUT"))
    p.add_argument("season", nargs="?", help=_("the season, as a command names it"))
    p.add_argument("lut", nargs="?", help=_("the LUT, by its name in the list"))
    p.add_argument("percent", nargs="?", type=int,
                   help=_("how far the season's grade moves toward the LUT, 1 to 100 "
                          "(50 if left out)"))
    p.add_argument("--from", dest="source",
                   help=_("the pack the LUT is in, when more than one has that name"))
    p.add_argument("--off", action="store_true",
                   help=_("no LUT for the season, or with no season, for any"))
    p = sub.add_parser("accents", help=_("show the seasons' accents, or switch Seasons' own on "
                                         "or off: color built into each season's LUT"))
    p.add_argument("state", nargs="?", choices=["on", "off"],
                   help=lang.or_list(["on", "off"]))
    g = p.add_mutually_exclusive_group()
    g.add_argument("--packs", dest="packs", action="store_const", const=True, default=None,
                   help=_("put the accents on seasons with a LUT pack too"))
    g.add_argument("--no-packs", dest="packs", action="store_const", const=False,
                   help=_("keep a season's LUT pack as its author made it (the default)"))
    p = sub.add_parser("order", help=_("show whether play.bat moves seasonal mods in MO2's list, "
                                       "or keep your load order as it is"))
    p.add_argument("state", nargs="?", choices=["keep", "move"],
                   help=lang.or_list(["keep", "move"]))
    p = sub.add_parser("rain", help=_("show the weathers that rain, or take their rain out in "
                                      "the winters"))
    p.add_argument("--build", action="store_true",
                   help=_("make No Rain in Winter from the weathers that win in MO2, and put "
                          "it on the calendar"))
    p.add_argument("--off", action="store_true",
                   help=_("take it off the calendar and disable it in MO2"))
    p = sub.add_parser("inverno", help=_("set up Project INVERNO from its archive as Seasons "
                                         "runs it: its survival system on all year, its look "
                                         "and snow steps in the winters"))
    p.add_argument("archive", nargs="?",
                   help=_("INVERNO's archive; by default the newest in MO2's downloads folder "
                          "with INVERNO in its name"))
    p.add_argument("--install", action="store_true",
                   help=_("unpack it into its three mods and put the seasonal two on the "
                          "calendar"))
    p = sub.add_parser("install", help=_("copy the tools from the mod's folder into the "
                                         "GAMMA folder, or update them there; configure.bat "
                                         "does this when opened from the mod's folder"))
    p.add_argument("--yes", action="store_true",
                   help=_("in the console, without asking"))
    p = sub.add_parser("preset", help=_("save your setup under a name, or load one"))
    p.add_argument("action", nargs="?", choices=["list", "save", "load", "show"],
                   help=lang.or_list([_("%s (the default)") % "list", "save", "load", "show"]))
    p.add_argument("name", nargs="?", help=_("the preset's name, in quotes if it has spaces"))
    p.add_argument("--about", default="", help=_("a line saying what the preset is"))
    p.add_argument("--parts", nargs="+", choices=list(ce.PARTS),
                   help=_("which parts to save or load: by default, a save keeps the "
                          "parts that have something in them, and a load takes every part "
                          "the preset holds"))
    p.add_argument("--force", action="store_true",
                   help=_("save over a preset of that name, or load over your own setup"))
    a = ap.parse_args()
    {"list": cmd_list, "add": cmd_add, "remove": cmd_remove, "event": cmd_event,
     "season": cmd_season, "spell": cmd_spell, "mcm": cmd_mcm, "calendar": cmd_calendar,
     "dice": cmd_dice, "name": cmd_name, "preset": cmd_preset, "place": cmd_place, "sound": cmd_sound,
     "lut": cmd_lut, "accents": cmd_accents, "order": cmd_order, "rain": cmd_rain,
     "inverno": cmd_inverno,
     "install": lambda a: __import__("installer").main(a),
     None: lambda a: window(a.advanced)}[a.cmd](a)


if __name__ == "__main__":
    main()
