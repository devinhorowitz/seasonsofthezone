# For Claude Code

## To do: retake five screenshots

Noted on 2026-12-25, for the next session that has the game running. These pictures in
`docs/images/` are from September 23, 2026, and the pages have changed since. **Bring this up at
the start of a session that can take screenshots in the game.** Use 2.16.1 or later.

| File | Take | Missing from the old one |
|---|---|---|
| `mcm-main.png` | MCM, Seasons of the Zone, Main, at the top, with the year dial | The key that opens the app, and the PDA tab option |
| `mcm-main-layers.png` | The same page, further down, with the switch for each layer | The dice, the calendar's clock, the season's LUT, the weather odds and the grass |
| `mcm-season-winter.png` | MCM, Seasons of the Zone, Winter, with seasonal mods ticked | The grass slider. The old one also reads "(from season table)" |
| `pda-forecast.png` | The app's Forecast page, CLASSIFIED | The Silence button and the credit line at the foot |
| `pda-forecast-cleared.png` | The same page, CLEARED | Those two, The Year / Forecast switch and the chances |

- One picture may no longer hold all of a page. If so, add one rather than shrink it.
- Keep the names and the sizes: 1400 x 753 for MCM, 1400 x 903 for the PDA.
- `docs/INTERFACE.md` shows all five, and the README shows `mcm-season-winter.png`. Check the
  text and the alt text around each against the new picture. Under `pda-forecast-cleared.png`,
  the text says the psi storm is an hour out and the emission seven.
- While there, look at MCM's texts that 2.16.1 changed (Season, exact forecast, PDA
  notifications, INVERNO), in English and Russian. Nobody has seen them in the game yet.

Take each line out once its picture is on main, and this section with the last one.

## To consider: the launcher tools in Rust

[RUST-PLAN.md](RUST-PLAN.md) is a proposal, written on 2026-12-30, to remake the Python behind
`play.bat` and `configure.bat` as one program. Nothing in it is decided.

- **Bring it up once, at the start of the next session here.** Read it, check it against the
  code, and give Devin your view. A session with the game installed can answer two of its open
  questions: how long a launch spends in the tools, and whether a bundled Python runs under MO2.
- **Don't start the rewrite without his word.** The Python tools stay the tools until he says
  otherwise.

Take this section out once he has decided, either way.
