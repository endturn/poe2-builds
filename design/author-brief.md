# Brief for build authors

You are reworking one Path of Exile 2 (patch 1.0.1) build guide. Your own brief names the
build. This file holds what is the same for every author. The rules themselves are in
`tools/AUTHORING.md`; if the two ever disagree, `design/2026-12-31-damage-first-design.md`
decides.

## Why the builds are being reworked

The old guides were written to minimum hit pools and as few buttons as possible, with no
damage target. Many take too much defence early and kill too slowly late. The guild leader
wants normal Tier 15 monsters to die almost at once, and blue ones close to that. Rapid small
hits and damage over time are fine, as long as the kill is that fast.

## Where to work

- Repository checkout: `/home/ziglef/dev/endturn/worktrees/poe2-builds-damage-first`. Run
  every command from that directory.
- Several authors and reviewers work here at the same time, each on a different build. Touch only
  `builds/<your slug>.json` and `out/<your slug>/`. Compile only your slug.
- Do not commit. The coordinator commits.
- Do not read from, write to or run anything in `/home/ziglef/dev/endturn/poe2-builds-site`,
  another checkout of the same repository. The one exception is `.cache` here, a link into it:
  the tools read Path of Building through it, and so may you. Never write there.
- `/home/ziglef/dev/endturn/worktrees/poe2-builds-batch1/out/` holds the scratch folders of
  earlier authors: cached poe2db pages and helper scripts. You may read them and copy from
  them into your own `out/<slug>/scratch/`. Do not write there. Read a script before you run
  it: some have paths in them. Skip the old briefs in its `_brief` folder.

## Read first, in this order

1. `tools/AUTHORING.md`: the damage targets, how they are measured, the spec format, the
   tools, and what "done" means. Follow it exactly.
2. `/home/ziglef/dev/endturn/poe2/reports/PoE2 low button build mechanics.md`: what 1.0
   removed, what works, the campaign skeleton, self-found gearing, the ladder numbers. Detail
   by topic is in `/home/ziglef/dev/endturn/poe2/research_notes/PoE2 low button build mechanics/`.
   Read only. Use the facts, not its search for the fewest buttons.
3. `builds/<your slug>.json`: the guide you are replacing.
4. `builds/deadeye.json` and `builds/spirit-walker.json`: use them for structure, tone,
   length and level of detail of the text fields only. They were written to the old rules, so
   do not copy their priorities.

## Order of work

1. Save the old spec and its compiled result to `out/<slug>/scratch/before/`. If `out/<slug>/`
   has no compiled result, run `tools/compile <slug>` first.
2. **Choose the clearing skill first and prove its kill time before you plan any defence.**
   Compile a draft of the level 90 stage alone (`tools/AUTHORING.md`, "Tools", says how) and
   show that it passes the kill targets for normal and blue monsters. Give it gear within the
   limits.
3. The clearing skill must be usable again for the next pack. A big hit on a long cooldown
   does not count, though the checker cannot see that. State its cooldown or repeat rate.
4. If two different main skills fail at level 90, stop. Do not write the other stages. Report
   the best honest figures for both.
5. Then add the boss damage, the campaign and the defence, in the tree order given in
   `tools/AUTHORING.md`. Write all eight stages and all guide text.
6. Finish with the checks under "Before you report".

The ascendancy stays. The main skill, supports, tree and gear are yours to change, and so are
the build's name and tagline if they no longer fit.

**A target must not be met by optimistic settings.** Conditions must be ones the player keeps
up. An estimate is only for what Path of Building cannot compute, or for boss damage with a
hand-cast curse, exposure or mark (see below). It needs a source that a reviewer can
recompute. If the target cannot be met honestly, report the best honest figure instead. That
is a useful result; a loosened setting is not.

## Buttons

At most 2 in maps and 4 on bosses. Use the ones that pay: each button above the first states
the damage it adds. Fewer buttons are welcome only if every damage target is still met.

- Walking does not count. A held key counts as one. A skill you re-press during a map
  (totems, banners, offerings, a mark) counts as one each.
- Something done once per character or play session outside combat (taming a beast, putting a
  weapon on a companion) is setup, not a button. State it plainly anyway.
- State the real count per stage. No ascendancy skill exists before level 22, so Act 1 and
  early Act 2 need their own plan.

## The league

A private guild league. Members play solo and self-found, but may pass items to each other.
`guild_handoffs` may name one or two optional items. No unique item is required, and the
modifier limits in `tools/AUTHORING.md` hold at every stage.

## The other builds

Your build must play differently from these. This is each one's main engine. Your own build's
old engine may be in the list too: you may keep it.

- Infiltrator: Null Trap and Fire Trap thrown by hand; on bosses Fire Trap detonates Poison Trap clouds.
- Lich: held Hexblast, detonating the curses of Blasphemy auras, with Withering Presence.
- Acolyte of Chayula: Storm Wave with a quarterstaff, Falling Thunder up close, War Banner on bosses.
- Martial Artist: Shattering Palm and Tempest Bell with a quarterstaff.
- Infernalist: held Arc fed by mana (Archmage, Pyromantic Pact), Orb of Storms on bosses.
- Oracle: Rolling Magma as a wyvern, Flame Breath on bosses.
- Knight: Leap Slam with a maul on packs, Sunder on bosses, a Squire beside.
- Invoker: Gathering Storm with a quarterstaff, released with Perfect Timing.
- Witchhunter: held Rapid Shot with a crossbow, chaining bolts.
- Smith of Kitava: Temper Weapon charges, Mace Strike and Combust explosions.
- Amazon: held Spear Throw with chaining, accuracy turned into damage.
- Titan: Furious Slam as a bear.
- Blood Mage: Detonate Dead on its own skeletons.
- Deadeye: Lightning Arrow on packs, perfectly timed Snipe on bosses.
- Spirit Walker: in work (Wild Protector and two tamed beasts until now).
- Stormweaver: hand-cast Comet whose cold hits Shock, Elemental Storms.
- Tactician: Supporting Fire on command (Unleash Hell!), with minions between volleys.
- Chronomancer: held Flameblast centred on Solar Orb, Inevitable Agony on bosses.
- Warbringer: Shield Wall shattered by Fortifying Cry, Shield Wave.
- Ritualist: Thunderous Leap, bleeding from lightning.
- Assassin: held Shadow Assault with two daggers, Final Strikes through Crescendo.
- Gemling Legionnaire: Explosive Shot with a crossbow, Explosive Grenades on bosses.
- Master at Arms: Stampede with a two-hand mace, Earthquake on bosses.
- Shaman: in work (nineteen Skeletal Snipers until now).
- Disciple of Varashta: Reap from a Reaping Staff.
- Pathfinder: in work (eight kinds of Spirit-reserved skeletons until now).

Do not open or edit the files of the other builds in work.

## Mechanics come from the data, not from memory

Patch 1.0 changed a great deal. For what a skill, support, passive or item does, read it:

- `tools/q` for passives, gems, bases and uniques (about 3 seconds per call; use it freely).
- poe2db for exact gem and modifier text: `https://poe2db.tw/us/<Name_With_Underscores>`,
  fetched with `curl`. In the batch1 scratch folders, `lich/scratch/fetch.sh <Page_Name>`
  prints a page as text and `desc.sh` prints only the gem box. Copy both, with the `pages`
  folder if you want its cache: they store pages beside themselves. Modifier tables per item
  class are on poe2db too (for example `Body_Armours_str`, `Rings`, `Quarterstaves`).
- Do not use a browser.

## What earlier reviews caught

Each of these was found in a build that its author had called finished. Check your own work
for every one before you report.

Skills and damage:

- **Supports that do nothing.** A support must apply to the skill it sits in. Check the
  compiled result (`out/<slug>/<slug>.json`) per skill, and read the support's text.
- **Gems the game does not allow.** Since patch 0.3.0 the same skill gem cannot be socketed
  twice, so one skill cannot have a map version and a boss version. Two supports of the same
  category (Expand and Magnified Area II, for example) cannot share a skill: Path of Building
  drops one and reports nothing. `design/review.py` checks both.
- **Hidden delays.** Some skills hit later than their use time. Look for fields such as
  `explosion_delay_ms` in the gem data, and count them in kill and pack times.
- **Empty sockets and unused Spirit.** By late maps every main skill has its sockets filled,
  and Spirit left over is spent or explained. If a skill reserves Spirit that Path of Building
  does not count (a sceptre's Skeletal Warriors beyond its two free ones), put `"spirit": N`
  on that skill entry, and say in the stage's notes where the Spirit goes.
- **The page enemy.** The page's boss damage is measured against Path of Building's default
  enemy, a level 82 pinnacle boss, at every stage. Do not change the enemy in `config`. Early
  damage, hit chance and leech therefore read low. Where that matters (Acts 1 to 3), also give
  the figure against a boss of the stage's level in the notes, and say which is which.
- **A page that shows no damage.** If Path of Building cannot compute the clearing skill, the
  level 90 page shows no damage per second for it unless you give a `boss_dps` estimate. Do not mark another skill as `main` there:
  the checker would read that skill's hit as the clearing hit. Give sourced `estimates`, and
  say in the text what they cover. A `calc_only` copy of the same skill is fine. In earlier
  stages another skill may be `main`, if the text says what its number covers.
- **The page figure, not another one.** The page prints the largest of the main skill's
  combined damage per second (which includes Culling Strike), plain damage per second,
  damage over time, and hits plus damage over time plus ailments. Where Path of Building puts
  one use of the skill in the combined figure, that figure is left out, and the page may print
  the hits and each ailment separately (their sum is what the checker reads). Quote what the
  page prints. If the stage has a `boss_dps` estimate, the page prints
  that instead, marked as an estimate: quote it, and say in the notes what it covers. The
  checker also accepts Full DPS, which the page does not print: if you pass by it, give it in
  the notes. If a figure rests on a condition (Rage, an Ignited enemy, a charge), say so in one place, and do not include a
  condition the build cannot keep up.
- **A skill with several modes.** Put `"mode": "<label>"` on it, so that the page shows the
  mode the build really uses.
- **Low hit chance in the campaign.** For an attack build, check the compiled hit chance at
  every stage and fix it where the rules allow.
- **A hand-cast curse in the kill figure.** In `maps-late`, every hand-cast curse, exposure and
  mark is `"enabled": false`, or it inflates the opening hit. If it is part of the boss damage,
  give a `boss_dps` estimate from a draft with it enabled, and say so in the stage's notes.
- **Campaign Mana.** Check the main skill's cost against Mana and regeneration at each
  campaign stage.
- **A layer in the tagline that adds little.** Put a number on every automatic layer (its
  share of the damage on a boss and in a map). Drop a layer that does not earn its ascendancy
  points or Spirit, and do not advertise a small extra.

- **Ignored cooldowns.** Every figure respects every cooldown, including that of an Ignite or an
  explosion that only a skill on cooldown can cause.
- **One use read as a rate.** For a skill whose damage Path of Building shows per use, divide by
  the real time per use yourself.
- **One dead monster is not a dead pack.** State the time from key press to dead pack for 12
  monsters spread over a 4 metre radius, with ordinary aim, from the skill's real shape and
  size. Aim for about 2 seconds at level 90, and give it for levels 65 and 78 too. A delayed
  second hit, such as an Aftershock, does not count as an immediate kill. Damage far above a
  monster's life is better spent on speed or area.
- **Unproven upkeep or interactions.** Count nothing unproven towards a target. Give it in the
  text as a bonus.
- **A moving boss.** The checked boss figure assumes the boss stands still. Give the figure for a
  moving one in the text.
- **Running out of Mana.** State for each stage how many seconds of a boss fight the Mana lasts
  without a flask, and whether clearing packs back to back empties it.

Items and tree:

- **Illegal items.** A Magic item has at most one prefix and one suffix. A Rare has at most
  three of each. Modifier tiers need a required level at or below the stage level, with
  middling rolls.
- **Gear over the limits.** Count the modifier lines after the implicits on every Rare at
  every stage: 3 in the campaign, 4 in early maps, 5 in late maps and not all top tier. If two
  lines are one hybrid modifier, say so in your report with the page you read it on.
- **A weapon that carries the target.** Four drafts met the boss target only with a lucky weapon.
  List one an ordinary self-found player can hope for (two good prefixes, middling rolls, one
  useful suffix), meet the targets with it, and show the lucky one only as an upgrade with its
  figures. Aim for about 10% margin on the boss targets.
- **Mana of channelled skills.** For some skills (Flameblast, Snipe, Gathering Storm and others)
  the gem text says that cast or attack speed also raises the cost. Path of Building ignores it, so
  its cost per second is too low. Scale it yourself and say how long Mana lasts on a boss.
- **Too lucky at level 90.** A self-found player has five chosen modifiers on two or three
  pieces, not on all of them. Put the rest in `endgame.upgrades` with the figure they add.
- **Unspent passive points.** Every stage spends all its points, on nodes that stay in the
  final tree.
- **A main path that needs an unknown drop rate.** If the build wants a resource whose drop
  rate nobody knows (Idols, Verisium, a specific rare monster), the listed path assumes a
  modest amount, and the text gives the figures with none.

Defence:

- **Defence glossed over.** Report it; do not chase it before early maps. Say what the
  character has at levels 65, 78 and 90 (Armour, Evasion, block, Energy Shield, chaos
  resistance, the effective hit pool the compiler prints, the largest physical hit survived)
  and what it lacks.
- **When defence is a goal.** From early maps, aim for an effective hit pool around 20,000
  before you return to damage at Tier 15. It is a guide, not a check, and it does not excuse a
  missed damage target. If you stay well under it, say so and say why.
- **Layers tried, not listed.** Name the defensive layers you tested against large physical
  hits in early maps and later, and the figure each gave.

Text:

- **Numbers that do not match.** Every figure in the text is either the compiler's, or says in
  the same sentence where it comes from (gem text, an estimate).
- **Originality claimed, not checked.** Compare the engine with the ladder percentages and the
  published builds in the report. If it is a variant of a standard build, say so.
- **`verify_in_game` too thin.** List every untested interaction the build depends on, graded
  confirmed, inferred or unverified, with a fallback the player can actually use.
- **Comparisons with the rest of the site.** Do not rank your build against the other guides.
  The sentence goes stale. Give the numbers.

Working beside others:

- **Stopping your own programs.** Other authors run scripts with the same names as yours.
  Stop a program of yours by its process id, never by name (`pkill -f`, `killall`).

## Compiling is slow, so be economical

- Plan the tree with `tools/q` (`search`, `near`, `path` with `--spec ... --stage ...`) before
  compiling.
- `tools/compile <slug>` takes about half a minute, a one-stage draft about ten seconds. It
  skips the compile when nothing the compiler reads has changed. Guide text and `estimates` do
  not count as a change; gear `advice`, `opening_config` and `balance_reason` do.
- Finish the mechanical spec first and get it to `RESULT: OK` and `TARGETS: MET`. Then write
  the text, and compile once more at the very end. Fix all reported errors in one pass.

## Before you report

1. `tools/compile <slug>` ends with `RESULT: OK`.
2. `tools/check_targets.py <slug>` ends with `TARGETS: MET`. Recompute every
   `relies on estimates` line yourself: the reviewer will.
3. `python3 -I design/review.py . <slug>` has an empty PROBLEMS list, or you explain each line
   that is a false alarm. It also lists figures of four or more digits that the text quotes and
   the compiled stats do not contain. It does not look at `opening` or `estimates`, so those
   figures are listed too. Each listed figure must say in the text where it comes from.
4. `builds/<slug>.json` is valid JSON.

## Boundaries

- Do not edit anything under `tools/` or `design/`. If a tool gets in your way, work around it
  and say so in your report.
- Do not run `tools/build_site.py`. Do not commit, push or run any other git command that
  changes the repository.
- Keep scratch files in `out/<slug>/scratch/`.

## Final report

It goes to the reviewer, not to the guild. Keep it factual and under about 600 words, in plain
sentences.

1. The engine: what kills things, what the player presses, which skills you rejected and the
   kill time each gave.
2. Kill time for a normal and a blue monster at level 90, old and new: the hit, the hits per
   second, every condition it assumes, and the sum behind each estimate.
3. Boss damage at levels 65 and 90, old and new, and where each figure comes from.
4. The button count for maps and bosses per phase, and the damage each button above the first
   adds.
5. The checker's full output, the last compile's stat line for every stage, and every
   remaining warning.
6. Defence at levels 65, 78 and 90, and the layers you tried.
7. Every claim graded inferred or unverified, and its fallback.
8. What is weak, and what the reviewer should double-check.
9. Tool workarounds, if any.

The checker output and stat lines do not count towards the 600 words.
