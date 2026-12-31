# Damage-First Rework Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the damage targets measurable, rewrite the authoring rules around them, and rework Infiltrator, Lich and Acolyte of Chayula as a trial.

**Architecture:** The compiler runs a second calculation per stage against an untouched normal monster. A separate checker judges the compiled result against the targets. Build authors work to the checker; pages show the new figure.

**Tech Stack:** Lua (headless Path of Building), Python 3 standard library, pytest.

**Spec:** `design/2026-12-31-damage-first-design.md`

## Global Constraints

- Work in `/home/ziglef/dev/endturn/worktrees/poe2-builds-damage-first`, branch `damage-first-rework`. Never touch the main checkout, except that `.cache` here is a link to its `.cache` and is only read.
- Level 90, normal level 79 monster (24,852 life): clearing hit averages at least 40,000, or kill time at most 0.25 seconds. Blue monster (assumed 49,704 life): at most two such hits, or 0.5 seconds. Boss damage at least 100,000 per second. Level 65: at least 20,000 per second.
- Buttons: at most 2 in maps, 4 on bosses.
- No required unique item. Modifier limits in `tools/AUTHORING.md` stay.
- Build specs are written by Opus subagents, one per build. They do not edit `tools/`.
- Nothing is pushed until the guild leader has checked the trial.

## Review Focus

- A stage config that sets Withered, poison or broken Armour must not inflate the opening hit (Task 1).
- The second calculation must not leak into the saved Path of Building files or the boss figures (Task 1).
- A minion build must be judged on the minion's hit, not the player's zero (Task 2).
- A skill Path of Building cannot compute, with no estimate given, must fail, not pass silently (Task 2).
- An estimate without a source must be rejected (Task 2).

---

### Task 1: Measure the opening hit

**Files:** Modify `tools/pob/compile.lua`, `tools/fingerprint.py`. Test: `tests/test_opening_hit.py`.

**Interfaces:**
- Produces: each compiled stage has `opening = { enemy_level, enemy_life, average, speed, dot, minion_average, minion_speed, minion_dot }`. `average` and `minion_average` are Path of Building's `AverageDamage` for the main skill and its minion; `speed` is hits per second; `dot` is damage over time per second including ailments. All are 0 when absent.
- Produces: optional stage fields in a spec. `opening_config` (config inputs true before the first hit; read by the compiler) and `estimates` = `{ "hit": {"value", "source"}, "kill_time": {"value", "source"}, "boss_dps": {"value", "source"} }` (not read by the compiler).

- [ ] **Step 1:** Link `.cache` to the main checkout's `.cache`. Compile `lich`, `warbringer` and `tools/examples/sample.json` unchanged and keep copies of their `out/` folders as the baseline.
- [ ] **Step 2: Write the failing tests** (they run `tools/compile` into a temporary folder):

```python
def test_opening_enemy():          # level 90 stage
    assert o["enemy_level"] == 79 and o["enemy_life"] == 24852
def test_campaign_enemy_level():   # act1 stage, level 15
    assert o["enemy_level"] == 15
def test_debuffs_do_not_count():   # same spec with and without conditionEnemyArmourBroken + 10 Withered
    assert with_debuffs["average"] == without["average"]
def test_opening_config_counts():  # opening_config {"multiplierWitheredStackCount": 10}, chaos skill
    assert withered["average"] > plain["average"]
def test_boss_stats_and_xml_unchanged():
    assert new["stats"] == baseline["stats"] and new_xml_config == baseline_xml_config
```

- [ ] **Step 3:** Run `pytest tests/test_opening_hit.py -v`. Expected: failures on the missing `opening` field.
- [ ] **Step 4:** At the end of `applyStage`, after all boss results are read: save the config inputs; set `enemyIsBoss` to `None` and `enemyLevel` to `min(stage.level, 79)`; clear every `conditionEnemy*` input and `multiplierWitheredStackCount`; apply `opening_config`; rebuild; record `opening`; restore the saved inputs and rebuild.
- [ ] **Step 5:** Add `estimates` to `STAGE_TEXT` in `tools/fingerprint.py`. Leave `opening_config` out of it, so changing it forces a recompile.
- [ ] **Step 6:** Run the tests. Expected: PASS. Commit.

### Task 2: Check a build against the targets

**Files:** Create `tools/check_targets.py`. Test: `tests/test_check_targets.py`.

**Interfaces:**
- Consumes: `opening` and `estimates` from Task 1.
- Produces: `check(spec: dict, compiled: dict) -> list[str]` (problems, empty when all is met); `classify(node: dict) -> str` returning `damage`, `defence`, `mixed` or `travel`; `kill_time(average, speed, dot, life) -> float` in seconds; command `tools/check_targets.py <slug>` prints a per-stage table and `TARGETS: MET` or `TARGETS: MISSED`, exit code 0 or 1.

- [ ] **Step 1: Write the failing tests** with small hand-made dicts:

```python
def test_hit_boundary():      # average 40000, speed 1 -> no kill problem; 39999, speed 1 -> one
def test_kill_time():         # (10000, 8, 0, 24852) -> 0.25; (0, 0, 100000, 24852) -> 0.24852
def test_rapid_fire_passes(): # average 10000, speed 8 -> none; speed 7 -> problem
def test_dot_needs_estimate():# dot 100000, no hits, no estimate -> problem naming "kill_time"
def test_dot_with_estimate(): # dot 100000 plus kill_time estimate 0.2 with source -> none; estimate 0.3 -> problem
def test_blue():              # one big hit then a second -> none; rapid fire over 0.5 s at 49704 -> problem
def test_uses_minion_hit():   # average 0, minion_average 45000 -> no hit problem
def test_estimate_needs_source():  # value 50000, source "" -> problem naming "source"
def test_estimate_only_when_uncomputed():  # average 12000 plus estimate 50000 -> still a problem
def test_nothing_computed():  # average 0, no estimate -> problem
def test_boss_targets():      # act6 19999 -> problem; maps-late 100000 -> none
def test_buttons():           # maps "1-3" -> problem; bosses "0-4" -> none
def test_acts_1_2_balance():  # 7 damage / 18 defence -> problem
def test_acts_3_6_balance():  # damage below 2 x defence -> problem
def test_classify():          # "Minions have 10% increased maximum Life" -> defence
                              # "Attack Skills deal 10% increased Damage while holding a Shield" -> damage
                              # "1% increased Damage per 1% Chance to Block" -> damage; +5 attribute -> travel
```

- [ ] **Step 2:** Run them. Expected: import failure.
- [ ] **Step 3:** Implement. When both hits and damage over time exist, `kill_time` takes the first moment their sum reaches the life. A single hit under 40,000 but over the life still needs a second hit, because low rolls leave survivors. `opening.dot` is Path of Building's sustained figure with every stack applied, not what the first use applies. So a build that passes only because of `dot` needs an `estimates.kill_time` with a source; without one it fails. Computed boss damage is the largest of `CombinedDPS`, `TotalDPS`, `TotalDot` and `FullDPS`. `estimates.boss_dps` may replace it when one skill or one minion is not the whole build; the table then prints both. Acts 1-2 rule: damage passives at least 4 times defence passives. Acts 3-6 rule: at least 2 times. Ascendancy passives, quest rewards and mixed passives are left out of both counts. A build may answer a balance problem with a top-level `balance_reason`, which prints the problem as `explained`; damage and button problems cannot be explained away.
- [ ] **Step 4:** Run the tests. Expected: PASS. Then run it on `lich` and `warbringer`: both must report `TARGETS: MISSED`. Commit.

### Task 3: Rewrite the rules and the page wording

**Files:** Modify `tools/AUTHORING.md`, `tools/build_site.py`, `README.md`. Create `design/author-brief.md`. Test: `tests/test_page_hit.py`.

**Interfaces:** Consumes: Tasks 1 and 2.

- [ ] **Step 1:** In `tools/AUTHORING.md`, replace the "Low-button" rule with the design's targets, kill-time measurement, tree priorities and button limits. Document `opening_config`, `estimates` and `balance_reason`. State the limits of the measurement: every enabled curse, exposure or aura counts as already on the monster, so a hand-cast one must be disabled (`"enabled": false`) or left out of the kill claim; `speed` leaves out the number of totems, projectiles and minions; `dot` is at full stacks; Path of Building calculates one mode of a skill at a time, so for Essence Drain and similar skills the hit and the damage over time need two readings (`"mode"`). Add `tools/check_targets.py <slug>` printing `TARGETS: MET` to "What done means".
- [ ] **Step 2:** Write `design/author-brief.md` from the old brief (`../poe2-builds-batch1/out/_brief/common2.md`). Keep its review lessons and working rules. Drop "The design target", the 8,000 and 10,000 hit pool floors as goals, and the search for zero buttons. Add: choose the clearing skill first and prove its kill time before planning defence. The clearing skill must be usable again for the next pack: a big hit on a long cooldown does not count, though the checker cannot see that.
- [ ] **Step 3: Failing test:** the level 90 stats note contains `Kills a normal Tier 15 monster in one hit (about 45,000 against 24,852 life)`, or `in about 0.2 seconds` for the fast route, adds `(estimate)` when it comes from `estimates`, and is absent for results compiled without `opening`.
- [ ] **Step 4:** Implement in the stats note of `tools/build_site.py`. Change the index lede to say the builds favour few buttons, up to two in maps and four on bosses. Keep the site title.
- [ ] **Step 5:** Run all tests; build one untouched page and confirm it still renders. Commit.

### Task 4: Rework Infiltrator

One Opus subagent. Tasks 4, 5 and 6 may run in parallel: each touches only its own `builds/<slug>.json` and `out/<slug>/`, and the controller commits.

**Files:** Modify `builds/infiltrator.json`.

**Interfaces:** Consumes: `design/author-brief.md`, `tools/AUTHORING.md`, `tools/check_targets.py`.

**Starting point:** One Shrapnel Trap explosion averages 5,343 against a boss and one dart 1,548. Path of Building leaves out Impales, rearming, several traps per throw and the Prototype's pulses, so every group figure needs a sourced estimate. Traps arm after 0.4 seconds; kill time runs from the first damage, but the guide must state the delay. The build is also thin: 2,820 life and an effective hit pool of 8,505 at level 90, so it cannot pay for damage with defence.

- [ ] **Step 1:** Save the old spec and compiled result to `out/infiltrator/scratch/before/`.
- [ ] **Step 2:** Pick the clearing skill. Compile a level 90 draft and show it passes either kill route before writing the other stages. If two main skills fail, report back with the figures instead of loosening the settings.
- [ ] **Step 3:** Write all eight stages and the guide text.
- [ ] **Step 4:** Run `tools/compile infiltrator` (expect `RESULT: OK`), `tools/check_targets.py infiltrator` (expect `TARGETS: MET`) and the old `review.py` (no unexplained problems).
- [ ] **Step 5:** A different agent reviews the build: supports apply, conditions are ones the player can keep up, estimates are recomputed from their source. Fixes go back to the author.
- [ ] **Step 6:** Run `tools/build_site.py --verify infiltrator`, look at the page in a browser, commit.

### Task 5: Rework Lich

One Opus subagent. Tasks 4, 5 and 6 may run in parallel: each touches only its own `builds/<slug>.json` and `out/<slug>/`, and the controller commits.

**Files:** Modify `builds/lich.json`.

**Interfaces:** Consumes: `design/author-brief.md`, `tools/AUTHORING.md`, `tools/check_targets.py`.

**Starting point:** totem projectiles hit a normal monster for about 5,700, and explosions need a first kill. Needs a fast way to start the chain: a direct hit or strong damage over time (Essence Drain with Contagion is the known one). Dark Effigy moves to bosses. Check whether Withering Disintegration, which removes the build's own damage over time, still earns its place.

- [ ] **Step 1:** Save the old spec and compiled result to `out/lich/scratch/before/`.
- [ ] **Step 2:** Pick the clearing skill. Compile a level 90 draft and show it passes either kill route before writing the other stages. If two main skills fail, report back with the figures instead of loosening the settings.
- [ ] **Step 3:** Write all eight stages and the guide text.
- [ ] **Step 4:** Run `tools/compile lich` (expect `RESULT: OK`), `tools/check_targets.py lich` (expect `TARGETS: MET`) and the old `review.py` (no unexplained problems).
- [ ] **Step 5:** A different agent reviews the build: supports apply, conditions are ones the player can keep up, estimates are recomputed from their source. Fixes go back to the author.
- [ ] **Step 6:** Run `tools/build_site.py --verify lich`, look at the page in a browser, commit.

### Task 6: Rework Acolyte of Chayula

One Opus subagent. Tasks 4, 5 and 6 may run in parallel: each touches only its own `builds/<slug>.json` and `out/<slug>/`, and the controller commits.

**Files:** Modify `builds/acolyte-of-chayula.json`.

**Interfaces:** Consumes: `design/author-brief.md`, `tools/AUTHORING.md`, `tools/check_targets.py`.

**Starting point:** The Keeper of the Flame does the killing and Path of Building cannot compute it. The old hand estimate is about 19,500 per Storm Wave hit with 5 flames and 28,000 with 10, at roughly 1.3 attacks per second, so normal monsters take two hits. The player has no attack. The campaign tree takes about 24 defence passives against 11 damage ones, and Acts 3 to 5 are slow. Give the player a damage skill of their own beside the Keeper, and do not rest the kill time on the Keeper estimate alone.

- [ ] **Step 1:** Save the old spec and compiled result to `out/acolyte-of-chayula/scratch/before/`.
- [ ] **Step 2:** Pick the clearing skill. Compile a level 90 draft and show it passes either kill route before writing the other stages. If two main skills fail, report back with the figures instead of loosening the settings.
- [ ] **Step 3:** Write all eight stages and the guide text.
- [ ] **Step 4:** Run `tools/compile acolyte-of-chayula` (expect `RESULT: OK`), `tools/check_targets.py acolyte-of-chayula` (expect `TARGETS: MET`) and the old `review.py` (no unexplained problems).
- [ ] **Step 5:** A different agent reviews the build: supports apply, conditions are ones the player can keep up, estimates are recomputed from their source. Fixes go back to the author.
- [ ] **Step 6:** Run `tools/build_site.py --verify acolyte-of-chayula`, look at the page in a browser, commit.

### Task 7: Before-and-after report, then stop

**Files:** Create `design/trial-results.md`. Modify `STATUS.md`.

- [ ] **Step 1:** For each trial build, table old against new: kill time and opening hit, boss damage at levels 65 and 90, hit pool, buttons, damage and defence passives per phase. Compile the old specs with the new compiler so both sides are measured the same way.
- [ ] **Step 2:** Run the checker on the other 23 builds and list them by how far they miss.
- [ ] **Step 3:** Update `STATUS.md`, commit, and hand the results to the guild leader. Do not push or start another build before their answer.
