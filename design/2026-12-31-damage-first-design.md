# Damage-first rework: design

Approved in conversation on 2026-12-31, with one change by the guild leader: normal Tier 15 monsters must die in a single hit, and blue (Magic) monsters should be close to that.

## Why

The 26 published guides were written to a brief that set minimum hit pools and pushed for zero buttons, but set no damage target. Several builds take too much defence early and are too weak late. Guild members need builds that level quickly and still work in Tier 15 maps.

## Goals

**Damage at level 90 (Tier 15)**
- Normal monsters die in one hit. A normal level 79 monster has 24,852 life in Path of Building's table.
- The build's main clearing hit averages at least 40,000 against that monster. The margin covers low damage rolls and blue monsters.
- Blue monsters: the target is one hit, two at most. No source found gives their life. We assume twice normal life (49,704), which makes 40,000 about 80% of a blue monster. Replace the assumption if someone measures it.
- Boss damage of at least 100,000 per second against Path of Building's pinnacle boss.

**Damage at level 65:** 20,000 per second against the same boss.

The boss figures are our own targets; no published threshold was found.

**What counts as one hit:** one use of the main skill, or one attack by one minion, against a monster nothing has touched yet. Withered stacks, poison, broken Armour, ignite and similar effects on the monster do not count unless they are there before the first hit (an aura, for example). Delayed parts such as Aftershocks, ailments and follow-up hits do not count. Culling Strike does not count: its threshold is checked before the hit's damage is applied.

**Tree priorities**

| Phase | Priority |
|---|---|
| Acts 1-2 | Nearly all damage, short paths; defence from gear |
| Acts 3-6 | About 2 damage passives per defence passive; core damage done by level 65 |
| Early maps | Survivability: life or Energy Shield, chaos resistance |
| Tier 15 | Damage again once the effective hit pool is around 20,000 |

**Buttons:** up to 2 in maps and 4 on bosses. Each one above the first must state the damage it adds.

## Non-goals and limits

- Self-found rules stay: no required unique item, the same modifier limits on gear.
- The site stays; its wording changes from "as few buttons as possible" to an honest description.
- Do not reach a target with optimistic settings. Estimates are allowed only where Path of Building cannot compute the skill, and must name their source.
- A build that needs a different main skill gets one. The ascendancy stays.

## Approaches considered

1. **Reorder the trees only.** Cheap, but cannot fix builds whose main skill is too weak.
2. **Trial of three, then the rest (chosen).** New brief and automatic check, then Knight, Lich and Warbringer with before-and-after numbers. The guild leader checks those before the other builds start.
3. **All 26 at once.** Faster, but repeats the first mistake 26 times if the brief is wrong again.

## Left to the builders

Skills, supports, tree routes and gear within these rules. Shaman and Spirit Walker stay zero-button options, but Shaman's Snipers need about three arrows for a normal monster today, so it also needs rework.

## Our calls, open to correction

- The 40,000 average, the blue-monster assumption and the boss figures.
- Rapid-fire skills (Witchhunter, Gemling Legionnaire, Smith of Kitava) are held to the same one-hit rule. None of them is in the trial.
- This file is outside `docs/` because GitHub Pages publishes that folder.
