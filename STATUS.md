# Status on 2026-12-29, 16:50

Saved because the session was about to run out of usage. Delete this file once the ten builds are published.

## Where things are

- Worktree: `/home/ziglef/dev/endturn/poe2-builds-site`, branch `builds-site`. **Nothing is committed.**
- Main checkout: `/home/ziglef/dev/endturn/poe2` (research report in `reports/`, notes in `research_notes/`).
- Path of Building PoE 2 v0.28.0 lives in `.cache/pob/` (ignored by git; rebuild with `tools/pob/setup.sh`).

## Done

- Research report: `reports/PoE2 low button build mechanics.md` in the main checkout.
- Headless Path of Building tooling: `tools/compile`, `tools/q`, `tools/pob/*.lua` (see `README.md`, `tools/AUTHORING.md`).
- Site generator `tools/build_site.py` with `tools/site/style.css` and `tools/site/app.js`: index page, one guide page per build, passive tree viewer, `.build` downloads (leveling and final-only), Path of Building codes.
- Round-trip check `tools/pob/verify.lua` (run through `tools/build_site.py --verify`). Passes on the sample in `tools/examples/sample.json`.
- Pages checked by screenshot at desktop and phone widths, using the sample build only.

## The ten builds (specs in `builds/`)

| Build | Spec | Last compile |
|---|---|---|
| infernalist (Ember pack) | 8 stages | OK |
| infiltrator (Self-arming traps) | 8 stages | OK |
| spirit-walker (Beast pack) | 8 stages | OK |
| lich (Curse walker) | 8 stages | errors |
| knight (Shield and squire) | 8 stages | errors |
| invoker (Auto-caster) | 8 stages | errors |
| witchhunter (Chain-reaction inquisitor) | 8 stages | errors |
| oracle (Totem grove) | 8 stages | not compiled yet |
| smith-of-kitava (Living forge) | 3 of 8 stages | errors |
| deadeye (Auto-marked archer) | no spec yet | only scratch notes in `out/deadeye/` |

"OK" means the compiler's checks pass. It does not mean the guide text is complete or that I have reviewed the build: none of the ten has been reviewed yet. Each author was also keeping working notes under `out/<slug>/scratch`.

## Next steps

1. For each build: `tools/compile <slug>`, fix what it reports, and fill in any missing guide text (fields listed in `tools/AUTHORING.md`). Finish `smith-of-kitava` and write `deadeye`.
2. Review each build for sense: button count honest, gear obtainable self-found, `verify_in_game` list filled in.
3. `tools/build_site.py --verify` to write `docs/` and check every file loads back into Path of Building.
4. Look at the real pages in a browser (the index has only been seen with one build).
5. Ask before committing, before merging `builds-site`, and before uploading anything to pobb.in.

## Not yet tested

- Whether the game's Build Planner honours `level_interval` on passives. The final-only `.build` file is the fallback.
- No build has been played in game.

## Later

Builds for the other 16 ascendancies (the index already lists them as not written).
