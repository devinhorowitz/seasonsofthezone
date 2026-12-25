# Release notes

One file per version, named `v<version>.md`. The first line is `# ` and the release's title,
which names the version. The rest is the text of the release.

To publish a version:

1. Put it on main: the new version in `_tools/season.py`, `sotz_pda.script`, `meta.ini` and `CHANGELOG.md`, and its notes here.
2. On GitHub, open **Actions**, then **Publish release**, and press **Run workflow**.

It builds and checks the zip and publishes it with its tag. A version that is already released is
refused, and nothing changes.
