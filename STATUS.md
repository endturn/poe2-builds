# Status on 2026-12-31

Working notes for whoever picks this up next. Every ascendancy now has a published guide; what is left is under "Not yet tested" and "Known leftovers".

## Where things are

- Main checkout: `/home/ziglef/dev/endturn/poe2-builds-site`, branch `master`, pushed to `github.com/endturn/poe2-builds`.
- GitHub Pages serves `docs/` from `master`: https://endturn.github.io/poe2-builds/
- Research: `/home/ziglef/dev/endturn/poe2/reports/` and `research_notes/` (a separate checkout).
- Path of Building PoE 2 v0.28.0 lives in `.cache/pob/` (ignored by git; rebuild with `tools/pob/setup.sh`).

## Damage-first rework

The rules changed on 2026-12-31: see `design/` (design, plan, author brief, trial results). Infiltrator, Lich, Acolyte of Chayula, Knight, Warbringer, Invoker, Witchhunter, Smith of Kitava, Amazon, Blood Mage, Titan, Disciple of Varashta, Master at Arms, Gemling Legionnaire, Stormweaver, Ritualist, Martial Artist, Infernalist, Oracle and Chronomancer are reworked and published. The others are being reworked three at a time. Check a build with `tools/check_targets.py <slug>`.

## Builds

"Published" means: every guide field written, reviewed by someone other than its author, compiles `RESULT: OK`, files round-trip through Path of Building (`tools/build_site.py --verify <slug>`), page looked at in a browser, pushed.

| Build | State |
|---|---|
| infiltrator (Gas and Spark) | Published. Reworked for damage on 2026-12-31 |
| lich (Curse Breaker) | Published. Reworked for damage on 2026-12-31. A guild member confirmed that Hexblast detonates Blasphemy curses; how fast a used-up curse returns is unknown, and the boss figures depend on it |
| martial-artist (Shatterbell) | Published. Reworked for damage on 2027-01-01. Boss figures are estimates with four buttons and a cautious War Banner count; whether ice chains between monsters is untested |
| acolyte-of-chayula (Purple Fissure) | Published. Reworked for damage on 2026-12-31 |
| infernalist (Kindled Arc) | Published. Reworked for damage on 2027-01-01. Boss figures are estimates with Orb of Storms, ordinary gear and no Shock; that the Orb's bolts take the mana bonuses is inferred |
| oracle (Ember Wyrm) | Published. Reworked for damage on 2027-01-01. Boss figures are estimates for Flame Breath alone with 30 Rage and an ordinary talisman |
| knight (Hammer and Squire) | Published. Reworked for damage on 2026-12-31. Leap Slam timing is unpublished; the level 90 boss figure needs about a fifth of the Aftershocks to land |
| witchhunter (Fire Hose) | Published. Reworked for damage on 2027-01-01. Targets hold without the Fresh Clip bonus; the swap time of the Explosive Shot opener is untested |
| invoker (Perfect Storm) | Published. Reworked for damage on 2027-01-01. The boss figure is an estimate with one release in four mistimed; it needs War Banner and a dash cycle of about 1.26 seconds, both untested |
| deadeye (Frostmark Archer) | Published. One held key |
| spirit-walker (Beast Pack) | Published. Nothing pressed from level 22. Nobody has confirmed it clears tier 15 |
| smith-of-kitava (Anvil Song) | Published. Reworked for damage on 2027-01-01. Targets hold on Mace Strike alone; the pack speed rests on Earthshatter setting off Combust at range and on charges surviving the walk, both untested |
| stormweaver (Comet Season) | Published. Reworked for damage on 2027-01-01. Boss figures are Comet alone with no Shock; they need the listed +4 staff, and at level 90 a good amulet |
| titan (Hungry Bear) | Published. Reworked for damage on 2027-01-01. Targets hold without Rageforged; the Rage income rests on inferred readings, with a fallback in the guide |
| blood-mage (Blood for Bones) | Published. Reworked for damage on 2027-01-01. The boss figure is an estimate that counts only its own skeletons; it falls under target if they need two seconds to reach the boss each round, and to about 36,000 if Sacrifice does not feed Detonate Dead (game text, untested) |
| amazon (Lucky Javelin) | Published. Reworked for damage on 2027-01-01. Lightning Spear clears packs in the campaign. The level 90 boss target needs the lucky spear listed, or War Banner with an ordinary one |
| tactician (Rank and File) | Published. Nothing pressed from level 26. The swarms reach only 4 metres, so the character stands in the crowd. Nobody has confirmed it clears tier 15 |
| chronomancer (Sundial) | Published. Reworked for damage on 2027-01-01. Boss figures are estimates for Flameblast alone; ten stages counted as 8.5 times the first |
| warbringer (Wall Breaker) | Published. Reworked for damage on 2026-12-31. The level 90 boss figure rests on Fortifying Cry supplying the Shield Wave (inferred) or on the doubled wall (inferred); with neither it is about 61,000 per second |
| ritualist (Stormblood Leaper) | Published. Reworked for damage on 2027-01-01. Kill times are worked estimates on average rolls; about 26% of normal and 43% of blue monsters take longer than the limits. Boss figures assume leaps with almost no pause |
| assassin (Shade Chorus) | Published. One held key. The page figure is the character's own strikes; the total with seven Shades is a hand estimate and rests on a dagger modifier Path of Building does not count |
| gemling-legionnaire (Breach Loader) | Published. Reworked for damage on 2027-01-01. Boss figures are estimates with four buttons and two of three grenades and gas clouds landing; they also need a good crossbow |
| master-at-arms (Stampede and Aftershock) | Published. Reworked for damage on 2027-01-01. The level 90 boss figure is an estimate with War Banner up 41% of a fight on a boss that stands still; on a moving boss it is about 56,000 at most |
| shaman (Silent Volley) | Published. Zero buttons in maps and on bosses. Tier 15 clear speed and Sniper survival are unverified; the page line shows one Sniper, the group figures are in the notes |
| disciple-of-varashta (Free Reaper) | Published. Reworked for damage on 2027-01-01. Targets hold without full Mana or a recent critical hit; Reap's cast range and the Reap level a level 90 staff carries are unproven |
| pathfinder (The Regiment) | Published. Nothing pressed from early Act 1. A skeleton army; the ascendancy adds points and defence, not damage. Nobody has confirmed it clears tier 15 |

All 26 ascendancies have a published guide.

## How a build gets finished

1. `tools/compile <slug>` and fix what it reports. It reuses its saved result while nothing the compiler reads has changed.
2. Fill in every guide text field (`tools/AUTHORING.md`), with numbers taken from the compiler output.
3. Review for sense: honest button count per stage, gear obtainable self-found, supports that really apply, `verify_in_game` filled in with fallbacks.
4. `tools/build_site.py --verify <slug>` rebuilds that build's page, downloads and the index.
5. Look at the page in a browser, then commit and push. Ask before pushing a build nobody has agreed to publish.

## Not yet tested

- Whether the game's Build Planner honours `level_interval` on passives. The final-only `.build` file is the fallback.
- No build has been played in game. Each guide lists what to check first.

## Known leftovers

- The guides published before Warbringer give early-act damage only against the pinnacle boss. The later ones also give the figure against a boss of the character's level.
- Master at Arms: Path of Building cannot take a Weapon Mastery or weapon set points, so neither is in the downloaded files. The guide says to do both by hand.
- Gemling Legionnaire: a zero-button variant (wolves and swarms, about 65,000 on paper) was found in review and not written.
- The authors' generator scripts are in the git-ignored `out/<slug>/` folders of the worktree they were written in; a later edit to a build is easier with them.
