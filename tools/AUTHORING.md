# Authoring a build

A build is one JSON file, `builds/<slug>.json`. It holds everything: the passive tree per stage, skills, gear and the guide text. `tools/compile <slug>` runs it through headless Path of Building (PoE 2, v0.28.0, patch 1.0.1 tree) and checks it. The site generator turns the checked result into a guide page, a Path of Building import code and a `.build` file for the in-game Build Planner.

## Who the guides are for

A guild playing Path of Exile 2 1.0 in a private league. Members mostly play solo and self-found, but they can trade and party with each other (never with outsiders). They want to pick a build and follow it without theorycrafting.

Every build must be:

- **Strong enough.** It meets the damage targets below. They come first: choose the skill that clears maps, prove how fast it kills, then plan the rest.
- **Few buttons.** At most 2 skills pressed in maps and 4 on bosses. Fewer is welcome, but never at the cost of a damage target. Moving does not count. A held key counts as one, and so does a skill you re-press during a map. Each button above the first must state the damage it adds, in `maps_detail`, `bosses_detail` or the skill's `note`. State the real count honestly, per stage.
- **Late-game viable.** The bar is comfortable Tier 15 maps and the quest versions of the Arbiters.
- **Self-found.** Startable alone with no unique item. A guide may name one or two items a guildmate could hand over, as optional upgrades.
- **Original where possible.** Do not copy a published guide. Using a proven ascendancy is fine; the engine should be yours.

Nobody can play-test these. Say what is confirmed from game data, what is inferred and what is unverified, and give a fallback for anything unverified that the build depends on.

## Damage targets

`tools/check_targets.py <slug>` checks these. The reasons are in `design/2026-12-31-damage-first-design.md`.

| When | Target |
|---|---|
| Level 90, normal monster (level 79, 24,852 life) | The clearing hit averages at least 40,000, or the monster is dead within 0.25 seconds |
| Level 90, blue (Magic) monster (assumed 49,704 life) | Dead in at most two hits of at least 40,000, or within 0.5 seconds |
| Level 90, boss | At least 100,000 damage per second |
| Level 65, boss | At least 20,000 damage per second |

The boss is Path of Building's default enemy, a level 82 pinnacle boss. The blue monster's life is an assumption (twice a normal one's); no source was found.

Many fast small hits or damage over time are as good as one big hit, as long as the kill is that fast. The clearing skill must also be ready again for the next pack. A big hit on a long cooldown does not count, though the checker cannot see that.

Never reach a target with optimistic settings. Every condition you set must be one the player keeps up. The checker rejects any change to the enemy in `config` or `opening_config`: `enemyIsBoss`, `enemyLevel`, `enemyArmour`, `enemyEvasion`, `enemyPhysicalReduction` and every `enemy…Resist` (`enemyDistance` is fine). It prints every `opening_config` and `customMods` value for the reviewer. If the target cannot be met honestly, report the best honest figure.

### How kill time is measured

Kill time runs from the first damage the monster takes, on a monster nothing has touched yet.

- **Hits:** (hits needed − 1) / hits per second. A hit that averages under 40,000 never counts as a one-hit kill, because low rolls leave survivors.
- **Damage over time:** life / damage per second of what the first use applies, not of full stacks.
- **Debuffs** (Withered, poison, broken Armour and the like) count only if they are there before the first hit, from an aura for example, or if the skill itself applies them within the time counted.
- **A delayed part**, such as an Aftershock, counts from the first damage, so a slow one fails.
- **Culling Strike** checks its threshold before a hit's damage is applied. It can only shorten the last hit of several.
- **Several minions** count together only if they really attack the same monster. State how many monsters the group kills per second.
- A delay before the first damage (a trap arming, a totem being placed) is not in the kill time. State it in the guide.

### What the compiler measures

For every stage the compiled result has an `opening` table: the `main` skill against an untouched normal monster of the stage's level, at most 79. `average` is the damage of one hit, `speed` the hits per second, `dot` the damage over time per second. `minion_average`, `minion_speed` and `minion_dot` are the same for one minion of that skill.

It uses the stage's config with the enemy debuffs removed (`conditionEnemy…`, `…OnEnemy`, Withered stacks, broken Armour). If a debuff really is there before the first hit, put it back with the stage's `opening_config`. It takes the same names as `config`, and it changes only the opening figures.

Know its limits:

- Only the `main` skill is measured. In `maps-late`, `main` must be the clearing skill.
- Every enabled curse, exposure or aura counts as already on the monster. That is right for an automatic one. In `maps-late`, set every hand-cast curse, exposure and mark to `"enabled": false`: left on, it inflates `opening`, and the page prints that figure. If it is part of the boss damage, compile a draft with it enabled, give that draft's boss figure as a sourced `boss_dps` estimate, and say so in the stage's `notes`.
- Player-side settings from `config`, such as Rage, charges or "critical hit recently", stay on, and so do `customMods`. Set only what the player has when a new pack comes into view. Do not set enemy resistances or Armour by hand; the compiler does not remove those.
- `speed` leaves out the number of totems, projectiles and minions. The `minion_…` figures are for one minion, so a claim for several minions together needs a worked `kill_time` and `kill_time_blue`.
- `dot` is at full stacks. The computed `dot` never counts towards a pass, not even added to hits. If damage over time is part of the kill, give a worked `kill_time` and `kill_time_blue`.
- Path of Building calculates one mode of a skill at a time. For Essence Drain and similar skills the hit and the damage over time need two readings: compile once with each `"mode"`, one of them as a draft.

### Estimates

Where Path of Building cannot compute something, give your own figure in the stage's `estimates`. The one other use is a `boss_dps` taken from a draft with a hand-cast curse, exposure or mark enabled, as described above. Every entry needs a `value` and a `source`. The source says where each input comes from and shows the sum, so that a reviewer can repeat it. An entry without a source is rejected.

```json
"estimates": {
  "kill_time": { "value": 0.2, "source": "Gem page: ... 24,852 / 124,260 per second = 0.2 s." },
  "kill_time_blue": { "value": 0.4, "source": "Same rate: 49,704 / 124,260 = 0.4 s." }
}
```

| Name | Meaning | Stage |
|---|---|---|
| `hit` | Average damage of one clearing hit on an untouched normal monster. Ignored when Path of Building computes any hit for the `main` skill or its minion | `maps-late` |
| `kill_time` | Seconds to kill a normal monster (24,852 life). Allowed beside a computed hit | `maps-late` |
| `kill_time_blue` | Seconds to kill a blue monster (49,704 life), limit 0.5. Work it out separately: twice the life can need more than twice the time in hits. Required whenever `kill_time` is what passes the target, unless the computed hits already meet the blue target | `maps-late` |
| `boss_dps` | Damage per second on the boss. Replaces the computed figure on the page and in the check, even when it is lower | Any stage: the page prints it. Checked against the targets at `act6` and `maps-late` |

An estimate belongs to its own stage only. The checker prints a `relies on estimates` line for every pass that rests on one, and the build's reviewer recomputes those.

Without an estimate, the boss figure is the largest of combined damage, hit damage, damage over time, hits plus damage over time plus ailments, and Full DPS, for the player or one minion. If you use Full DPS, flag only skills the player really uses at the same time. For some skills Path of Building puts the damage of one use in the combined figure; that figure is left out, because it is not damage per second.

A `main` skill in a delayed mode (`"mode": "Aftershock"`) needs `kill_time` and `kill_time_blue` in `maps-late`, counted from the first damage: its computed hit lands late and does not count.

## Tree priorities

| Phase | Priority |
|---|---|
| Acts 1–2 | Nearly all damage, by short paths. Defence comes from gear |
| Acts 3–6 | About 2 damage passives for each defence passive. The core damage is done by level 65 |
| Early maps | Survivability: Life or Energy Shield, and chaos resistance |
| Tier 15 | Damage again, once the effective hit pool is around 20,000 |

The checker counts the passives first taken in each phase. It wants at least 4 damage passives per defence passive in Acts 1–2, and at least 2 in Acts 3–6. A phase with no damage passives is a problem too. Ascendancy and quest passives, travel nodes and passives that give both are not counted. If a phase misses the ratio for a good reason, or the checker misreads a passive, say so in the top-level `balance_reason`. It excuses the balance only, never a damage target.

The checker does not test the last two phases or the hit pool. Report the hit pool; do not give up a damage target for it.

## Tools

Run all of these from the repository root.

- `tools/q <Class> <Ascendancy|-> <command> ...` looks things up in Path of Building's 1.0 data:
  - `search <text> [more text]`: passives whose name or stats contain every text given.
  - `near <points> [Notable|Keystone|Socket]`: passives within N points of the tree so far.
  - `path <node>`: the nodes allocated to reach a passive.
  - `ascendancy`: every passive of the ascendancy. `quest`: campaign reward nodes.
  - `gems <text>`, `gem <exact name>`: gem names, tiers, attribute needs, level requirements, Spirit cost.
  - `bases <text>`: item base types (by name or item class, for example `bases sceptre`).
  - `unique <text>`: unique items with their full text. `slots`: gear slot names.
  - Add `--spec builds/<slug>.json --stage <id>` so distances and paths start from that stage's tree.
- `tools/compile <slug>` compiles `builds/<slug>.json` into `out/<slug>/` and prints, per stage, points used, key stats, errors and warnings. `out/<slug>/<slug>.json` has the full result (every allocated node, every gem, every stat). A compile takes about half a minute, so when nothing the compiler reads has changed since the last one it prints the saved report again and does not compile; guide text other than gear `advice` does not count as a change. `--force` compiles regardless.
- `tools/check_targets.py <slug>` compares the compiled result with the damage targets and prints a table per stage, the main skill's mode in `maps-late` if it has several, a warning where the combined damage is more than 1.15 times its parts (find out why; it does not fail the build), each problem, and `TARGETS: MET` or `TARGETS: MISSED`. It refuses a result that is older than the spec or the compiler; run `tools/compile <slug>` first.
- A draft can be compiled on its own: `tools/compile out/<slug>/scratch/draft.json out/<slug>/scratch/draft`. It may hold a single stage, if that stage lists the whole tree so far (passives, ascendancy, quest). The result is `<slug>.json` in the draft folder. The checker does not read drafts, so take `opening` and `stats` from that file.
- A small working example is `tools/examples/sample.json` (`tools/compile tools/examples/sample.json`).

Path of Building is the authority for names. If `tools/compile` rejects a gem, passive or item name, look it up with `tools/q` and use that spelling. For what a skill, support or item actually does in 1.0, read its page on poe2db (`https://poe2db.tw/us/<Name_With_Underscores>`); fetch pages with `curl`, not the shared browser. Do not rely on memory of earlier patches: 1.0 changed a great deal.

Research already done is in the main checkout:

- `/home/ziglef/dev/endturn/poe2/reports/PoE2 low button build mechanics.md` (read this first; its mechanics are still good, but its search for the fewest buttons is not the goal any more)
- `/home/ziglef/dev/endturn/poe2/research_notes/PoE2 low button build mechanics/*.md` (detail by topic)

Do not edit anything under `tools/`. If a tool gets in your way, work around it and say so in your final report. Keep scratch files in `out/<slug>/`.

## Spec format

```json
{
  "slug": "lich",
  "name": "Curse Walker",
  "class": "Witch",
  "ascendancy": "Lich",
  "default_attribute": "Intelligence",
  "balance_reason": "Only if a phase misses the damage-to-defence ratio: why. Otherwise leave it out.",

  "tagline": "One sentence: what kills things and what you press.",
  "buttons": {
    "maps": "1", "bosses": "2-3",
    "maps_detail": "Hold ... at each pack.",
    "bosses_detail": "Add ..., which is worth about ... damage per second."
  },
  "summary": ["Two or three short paragraphs."],
  "how_it_works": [{ "title": "Short heading", "text": "One mechanic, explained plainly, with exact names." }],
  "strengths": ["..."],
  "weaknesses": ["..."],
  "originality": "What is new here compared with published 1.0 builds.",
  "evidence": "What ladder or data evidence supports the chassis.",
  "verify_in_game": [
    { "claim": "Ravenous Swarm kills count for Rupture the Soul.", "status": "inferred", "if_false": "Swap the swarm for ..." }
  ],
  "guild_handoffs": [{ "item": "Radiant Grief", "why": "Adds a walk-only ignite aura. Optional." }],
  "crafting": [{ "slot": "Weapon", "steps": ["How to make or find this self-found, step by step."] }],
  "endgame": {
    "atlas": "What content to favour and avoid.",
    "upgrades": ["Ordered list of the next upgrades after the last stage."],
    "pinnacle": "What to expect on the Arbiters."
  },
  "config": {},

  "stages": [
    {
      "id": "act1", "label": "Act 1", "level": 15,
      "goal": "One sentence on what this stage is for.",
      "passives": ["Raw Destruction", "#17973", { "node": 4203, "attr": "Dexterity" }],
      "ascendancy": [],
      "quest": ["Gembloom Skull", "Head of the Winter Wolf", "Candlemass' Essence"],
      "passive_notes": "Why these passives, in a sentence or two.",
      "skills": [
        { "gem": "Contagion", "level": 5, "supports": ["Unleash"], "main": true, "note": "What it is for and when you press it." },
        { "granted": "Skeletal Warrior", "level": 5, "supports": ["Brutality I"], "note": "From the sceptre. Automatic." },
        { "gem": "Blasphemy", "level": 9, "supports": [{ "gem": "Despair", "level": 9 }], "label": "Curse aura" }
      ],
      "gear": [
        { "slot": "Weapon 1", "item": "Rarity: RARE\nGrim Bane\nRattling Sceptre\nItem Level: 12\nImplicits: 1\nGrants Skill: Level 5 Skeletal Warrior Minion\n+12 to Intelligence\n+10% to Fire Resistance",
          "advice": "What to look for in this slot and how to get it self-found." }
      ],
      "gear_priorities": ["Ordered list of what matters most on gear at this stage."],
      "notes": ["Leveling and boss tips for this stage."],
      "config": {},
      "opening_config": {},
      "estimates": {}
    }
  ]
}
```

### Stages

Use exactly these eight stages, in this order. The level is the character level at the end of the stage. Each stage lists only what is **new** for the tree (passives, ascendancy, quest); the tree is cumulative. Skills and gear are restated in full for every stage.

| id | label | level | passive points | ascendancy points |
|---|---|---|---|---|
| `act1` | Act 1 | 15 | 18 | 0 |
| `act2` | Act 2 | 31 | 38 | 2 |
| `act3` | Act 3 | 45 | 56 | 4 |
| `act4` | Act 4 | 53 | 68 | 4 |
| `act5` | Act 5 | 60 | 79 | 4 |
| `act6` | Act 6 and first maps | 65 | 88 | 6 |
| `maps-early` | Maps, tiers 1–10 | 78 | 101 | 8 |
| `maps-late` | Maps, tier 15 | 90 | 113 | 8 |

Your ascendancy skill does not exist before level 22, so `act1` (and the first part of `act2`) needs its own plan. Choose what kills fastest within the button limits, and grow the leveling tree into the final tree: respec costs gold per point and gets expensive after level 60.

### Passives

- A passive is a name (`"Raw Destruction"`) or an id (`"#17973"` or `17973`). Path of Building allocates the shortest path to it, so list the notables, keystones and jewel sockets you want, in the order you want them taken. That order becomes the level-by-level order in the guide.
- If a name is ambiguous or the automatic path is not the one you want, the compiler tells you; use ids, and list intermediate nodes to force a route.
- `ascendancy` takes names from `tools/q <Class> <Ascendancy> ascendancy`.
- An ascendancy passive that grants passive points ("Grants 4 Passive Skill Point") raises the points available from its stage on. The compiler and the page count them; do not set a total yourself.
- Attribute travel nodes are chosen for you: first to cover unmet gem and gear requirements, the rest as `default_attribute`. To force one, use `{ "node": <id>, "attr": "Dexterity" }`.
- Choice nodes take `{ "node": "Venom Draught", "choice": "Venom Draught of the Veil" }`.
- Do not use weapon-set passive points.

### Quest rewards

List these under `quest` in the stage where they are earned. They cost no passive points.

| Stage | Rewards |
|---|---|
| `act1` | `Gembloom Skull` (+30 Spirit), `Head of the Winter Wolf` (+10% cold resistance), `Candlemass' Essence` (+20 life) |
| `act2` | `Sisters of Garukhan` (+10% lightning resistance), `Clan Relics` (choice; both give +1 charm slot) |
| `act3` | `Gemrot Skull` (+30 Spirit), `The Flame Core` (+10% fire resistance), `Venom Draught` (choice) |
| `act4` | `Eye of Hinekora` (5% mana), `Tattoo of Ngamahu`, `Tattoo of Tawhoa`, `Tattoo of Tasalio` (each: +5 attribute or +5% resistance), `Goddess of Justice` (flask choice), `Karui Lesson` (defence choice) |
| `act5` | `Gemcrust Skull` (+40 Spirit), `Mysterious Vial` (5% life) |

Leave out `Uhtred's Boon`, `Vorana's Boon` and `Medved's Boon`: where they come from in 1.0 is not confirmed.

### Skills

- `gem` is a gem you socket; `granted` is a skill given by the tree, the ascendancy or an item (it appears only once that passive or item is in the stage). The compiler lists the granted skills it can see when a name does not match.
- `level` is the gem level. A gem's level requirement must not exceed the stage level, and a tier-N skill cannot be below gem level N. Support tiers 2/3/4/5 drop from level 16/33/45/55.
- Gems socketed inside a meta gem (curses in Blasphemy, spells in a Cast on … gem) go in `supports` as `{ "gem": ..., "level": ... }`.
- Mark one skill per stage as `"main": true`. In `maps-late` it must be the clearing skill, because the opening hit is measured on it. In the other stages take the skill whose numbers best represent the build's damage. If another skill does the work on bosses, give that one `"full_dps": true`.
- Expect about 2 support sockets early, 3 from around level 30, 4 from the low 50s and 5 only in late maps. Ascendancy-granted skills get 3 at level 36, 4 at 64 and 5 at 90. Each support needs 5 points of its colour's attribute (the compiler checks this).
- Lineage supports are endgame boss drops. Do not require one.
- In `note`, say whether the skill is automatic, held or pressed, and when.
- `"enabled": false` keeps a skill out of the computed numbers while still showing it to the player, marked "not in the computed numbers". Use it for a press whose effect should not inflate the stats (for example an offering or a curse used only on bosses). Say in its `note` whether the build needs it or it is optional.
- `"mode": "Enraged"` picks which of a skill's modes Path of Building calculates, for a skill whose dropdown there offers several (Furious Slam: Base, Enraged; Elemental Storm: one per element). Give the label as the dropdown shows it. A wrong label is a compile error that lists the valid ones. The page prints the mode after the skill's name.
- `"spirit": 234` on a skill is Spirit it reserves that Path of Building does not count. The known case is a sceptre's Skeletal Warriors beyond the two it gives for nothing: give the cost of the extra ones together. The compiler takes it off the Spirit left over and reports an error if that goes below zero. Say in the skill's `note` how many minions it pays for.
- `"full_dps": true` adds a skill to Path of Building's Full DPS. The compiler cannot select a skill socketed inside a meta gem as `main`; to print its numbers, list the same gem a second time as its own skill with `"main": true, "enabled": false, "calc_only": true`. A `calc_only` skill is never shown on the page or written to the Build Planner file.

### Gear

- `slot` is a name from `tools/q Witch - slots` (`Weapon 1`, `Weapon 2`, `Helmet`, `Body Armour`, `Gloves`, `Boots`, `Amulet`, `Ring 1`, `Ring 2`, `Belt`, `Flask 1`, `Flask 2`, `Charm 1`…). Passive tree jewel sockets are `Jewel <socket node id>`.
- `item` is Path of Building item text: a `Rarity:` line (`NORMAL`, `MAGIC`, `RARE` or `UNIQUE`), a name line for rare and unique items, the base type, optional `Item Level:`, then modifier lines. Base implicits are not added for you: write `Implicits: 1` followed by the implicit line when it matters (for example a sceptre's granted skill). For a unique, copy the text from `tools/q <Class> - unique <name>` and pick values inside the ranges.
- Gear must be something a self-found player plausibly has at that level:
  - Check the modifier pages on poe2db for the item class and only use tiers whose required level is at or below the stage level. Use middling rolls, not maximum rolls.
  - Campaign rares: at most 3 useful modifiers. Early maps: at most 4. Late maps: at most 5, and not all top tier.
  - No unique items in the main path. Put optional ones in `guild_handoffs` and mention them in `advice`.
- `advice` is what the player reads: what to look for in that slot at this stage and how to get it (vendor checks, essences, runes, the league's Forgemark reforging, a specific base type).
- You may leave a slot out of `gear` when nothing about it matters yet.
- By `act6` the character should be at or near the 75% cap for fire, cold and lightning resistance with the gear you list. The compiler applies the act penalty for the stage level (−10% per act, −60% in maps) and warns below the cap.

### Config

`config` (build-wide or per stage) sets Path of Building configuration inputs by their internal name, for example `{ "multiplierRage": 20 }`. The default enemy is a pinnacle boss; leave it so, because the boss targets are measured on it. Only set what you understand, and only conditions the player keeps up. `opening_config` (per stage) is described under "What the compiler measures".

## What "done" means

- `tools/compile <slug>` ends with `RESULT: OK`: no errors in any stage.
- `tools/check_targets.py <slug>` ends with `TARGETS: MET`. If that cannot be done honestly, the reviewer gets the best honest figures and the guide states them.
- Remaining warnings are either fixed or explained in the guide text (for example a modifier Path of Building does not model).
- All eight stages have skills, gear with advice, gear priorities and notes.
- Every guide text field in the format above is filled in.
- Numbers quoted in the text match what the compiler printed. A figure from `estimates` is called an estimate in the text. The page prints the kill time itself, and a `boss_dps` estimate in place of the computed damage; say in the stage's `notes` what that estimate covers. It does not print Full DPS, so give that in the `notes`. Where Path of Building cannot compute the build's damage (new 1.0 skills, companions, percent-of-life explosions), say so plainly; do not invent a figure. A worked estimate with its source is not an invented figure.

## Writing the guide text

Write for a guild member who knows Path of Exile 2 but has not read any of the research. Plain, short sentences. Use the exact in-game names for gems, passives and items. Say what to do, then why in a few words. No hype, no filler, no invented jargon. Keep each text field short: the page shows them next to the tree and gear lists.
