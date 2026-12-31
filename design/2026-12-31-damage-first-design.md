# Damage-first rework: design

Approved in conversation on 2026-12-31, with two changes by the guild leader: normal Tier 15 monsters must die in a single hit and blue (Magic) monsters close to that; then, rapid low-damage hits and damage over time are fine too, as long as the kill is almost immediate.

## Why

The 26 published guides were written to a brief that set minimum hit pools and pushed for zero buttons, but set no damage target. Several builds take too much defence early and are too weak late. Guild members need builds that level quickly and still work in Tier 15 maps.

## Goals

**Damage at level 90 (Tier 15)**
- Normal monsters die almost immediately. A normal level 79 monster has 24,852 life in Path of Building's table. Either route passes:
  - **Big hit:** the main clearing hit averages at least 40,000 against that monster. The margin covers low damage rolls.
  - **Fast hits or damage over time:** the monster is dead within 0.25 seconds of the first damage it takes.
- Blue monsters: two big hits at most, or dead within 0.5 seconds. No source found gives their life. We assume twice normal life (49,704). Replace the assumption if someone measures it.
- Boss damage of at least 100,000 per second against Path of Building's pinnacle boss.

**Damage at level 65:** 20,000 per second against the same boss.

The boss figures are our own targets; no published threshold was found.

**How kill time is measured:** against a monster nothing has touched yet, from the first damage it takes. Hits: (hits needed - 1) / hits per second. Damage over time: life / damage per second of what the first use applies. Withered stacks, poison, broken Armour and similar effects count only if they are there before the first hit (an aura, for example) or if the skill itself applies them within that time. A delayed part such as an Aftershock counts from the first damage, so a slow one fails. Culling Strike's threshold is checked before a hit's damage is applied, so it can only shorten the last hit of several. Several minions may count together if they really attack the same monster; the author states how many monsters the group kills per second.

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
2. **Trial of three, then the rest (chosen).** New brief and automatic check, then Infiltrator, Lich and Acolyte of Chayula (chosen by the guild leader) with before-and-after numbers. The guild leader checks those before the other builds start.
3. **All 26 at once.** Faster, but repeats the first mistake 26 times if the brief is wrong again.

## Left to the builders

Skills, supports, tree routes and gear within these rules. Shaman and Spirit Walker stay zero-button options, subject to the same kill time. Shaman's Snipers need about three arrows per normal monster, but nineteen of them shoot at once, so it may already pass.

## Our calls, open to correction

- The 40,000 average, the blue-monster assumption and the boss figures. (The guild leader confirmed the 0.25 and 0.5 second limits.)
- Rapid-fire skills (Witchhunter, Gemling Legionnaire, Smith of Kitava) pass on kill time, not hit size. By their boss figures they take about 0.3 to 0.5 seconds today, so they need more damage, not a new skill. None of them is in the trial.
- This file is outside `docs/` because GitHub Pages publishes that folder.
