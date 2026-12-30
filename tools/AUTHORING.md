# Authoring a build

A build is one JSON file, `builds/<slug>.json`. It holds everything: the passive tree per stage, skills, gear and the guide text. `tools/compile <slug>` runs it through headless Path of Building (PoE 2, v0.28.0, patch 1.0.1 tree) and checks it. The site generator turns the checked result into a guide page, a Path of Building import code and a `.build` file for the in-game Build Planner.

## Who the guides are for

A guild playing Path of Exile 2 1.0 in a private league. Members mostly play solo and self-found, but they can trade and party with each other (never with outsiders). They want to pick a build and follow it without theorycrafting.

Every build must be:

- **Low-button.** Target 0–1 skills pressed while mapping and at most 2 on bosses. Moving does not count. A held key counts as one. State the real count honestly, per stage.
- **Late-game viable.** The bar is comfortable Tier 15 maps and the quest versions of the Arbiters.
- **Self-found.** Startable alone with no unique item. A guide may name one or two items a guildmate could hand over, as optional upgrades.
- **Original where possible.** Do not copy a published guide. Using a proven ascendancy is fine; the engine should be yours.

Nobody can play-test these. Say what is confirmed from game data, what is inferred and what is unverified, and give a fallback for anything unverified that the build depends on.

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
- A small working example is `tools/examples/sample.json` (`tools/compile tools/examples/sample.json`).

Path of Building is the authority for names. If `tools/compile` rejects a gem, passive or item name, look it up with `tools/q` and use that spelling. For what a skill, support or item actually does in 1.0, read its page on poe2db (`https://poe2db.tw/us/<Name_With_Underscores>`); fetch pages with `curl`, not the shared browser. Do not rely on memory of earlier patches: 1.0 changed a great deal.

Research already done is in the main checkout:

- `/home/ziglef/dev/endturn/poe2/reports/PoE2 low button build mechanics.md` (read this first)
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

  "tagline": "One sentence: what kills things and what you press.",
  "buttons": {
    "maps": "0", "bosses": "1-2",
    "maps_detail": "Walk. Auras and the swarm do the rest.",
    "bosses_detail": "Place Dark Effigy, re-place it when it expires."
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
      "config": {}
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

Your ascendancy skill does not exist before level 22, so `act1` (and the first part of `act2`) needs its own plan. Keep it as low-button as you can, and grow the leveling tree into the final tree: respec costs gold per point and gets expensive after level 60.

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
- Mark the skill whose numbers best represent the build's damage as `"main": true`.
- Expect about 2 support sockets early, 3 from around level 30, 4 from the low 50s and 5 only in late maps. Ascendancy-granted skills get 3 at level 36, 4 at 64 and 5 at 90. Each support needs 5 points of its colour's attribute (the compiler checks this).
- Lineage supports are endgame boss drops. Do not require one.
- In `note`, say whether the skill is automatic, held or pressed, and when.
- `"enabled": false` keeps a skill out of the computed numbers while still showing it to the player, marked optional. Use it for an optional press whose buff should not inflate the stats (for example an offering used only on bosses).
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

`config` (build-wide or per stage) sets Path of Building configuration inputs by their internal name, for example `{ "enemyIsBoss": "None" }`. The default enemy is a pinnacle boss. Only set what you understand.

## What "done" means

- `tools/compile <slug>` ends with `RESULT: OK`: no errors in any stage.
- Remaining warnings are either fixed or explained in the guide text (for example a modifier Path of Building does not model).
- All eight stages have skills, gear with advice, gear priorities and notes.
- Every guide text field in the format above is filled in.
- Numbers quoted in the text match what the compiler printed. Where Path of Building cannot compute the build's damage (new 1.0 skills, companions, percent-of-life explosions), say so plainly; do not invent a figure.

## Writing the guide text

Write for a guild member who knows Path of Exile 2 but has not read any of the research. Plain, short sentences. Use the exact in-game names for gems, passives and items. Say what to do, then why in a few words. No hype, no filler, no invented jargon. Keep each text field short: the page shows them next to the tree and gear lists.
