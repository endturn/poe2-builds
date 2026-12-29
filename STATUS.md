# Status on 2026-12-29, 22:15

Working notes for whoever picks this up next. Delete this file once every ascendancy has a published guide.

## Where things are

- This checkout: `/home/ziglef/dev/endturn/poe2-builds-site`, branch `master`, pushed to `github.com/endturn/poe2-builds`.
- GitHub Pages serves `docs/` from `master`: https://endturn.github.io/poe2-builds/
- Research: `/home/ziglef/dev/endturn/poe2/reports/` and `research_notes/` (a separate checkout).
- Path of Building PoE 2 v0.28.0 lives in `.cache/pob/` (ignored by git; rebuild with `tools/pob/setup.sh`).

## Builds

"Published" means: every guide field written, reviewed by someone other than its author, compiles `RESULT: OK`, files round-trip through Path of Building (`tools/build_site.py --verify <slug>`), page looked at in a browser, pushed.

| Build | State |
|---|---|
| infiltrator (Clockwork Minefield) | Published |
| lich (Curse Walker) | Published |
| martial-artist (Bell Ringer) | Published |
| acolyte-of-chayula (Keeper's Shadow) | Published |
| infernalist (Ember Pack) | Published. The review found it is a variant of the ladder's standard Infernalist, not an original chassis; the guide says so |
| oracle (Totem Grove Oracle) | Compiles; guide text being written. An unreviewed page from the first commit is live |
| knight (Shield and squire) | Compiles; not reviewed; text not checked. An unreviewed page is live |
| spirit-walker (Beast pack) | Compiles; no guide text. An unreviewed page is live |
| invoker (Auto-caster) | Compile errors |
| witchhunter (Chain-reaction inquisitor) | Compile errors |
| smith-of-kitava (Living forge) | 3 of 8 stages; compile errors |
| deadeye (Auto-marked archer) | No spec; scratch notes in `out/deadeye/` |

The other 14 ascendancies have nothing yet; the index lists them as not written.

## How a build gets finished

1. `tools/compile <slug>` and fix what it reports. It reuses its saved result while nothing the compiler reads has changed.
2. Fill in every guide text field (`tools/AUTHORING.md`), with numbers taken from the compiler output.
3. Review for sense: honest button count per stage, gear obtainable self-found, supports that really apply, `verify_in_game` filled in with fallbacks.
4. `tools/build_site.py --verify <slug>` rebuilds that build's page, downloads and the index.
5. Look at the page in a browser, then commit and push. Ask before pushing a build nobody has agreed to publish.

## Not yet tested

- Whether the game's Build Planner honours `level_interval` on passives. The final-only `.build` file is the fallback.
- No build has been played in game. Each guide lists what to check first.
