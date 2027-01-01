#!/usr/bin/env python3
"""Check a compiled build against the damage targets (design/2026-12-31-damage-first-design.md).

Usage: tools/check_targets.py <slug>   (reads builds/<slug>.json and out/<slug>/<slug>.json)
Prints a table per stage, then TARGETS: MET or TARGETS: MISSED. Exit code 0 only when met.
"""
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NORMAL_LIFE = 24852          # a normal level 79 monster in Path of Building's table
# ASSUMPTION: no source found gives a Magic (blue) monster's life. We take twice a normal
# monster's. Replace it if someone measures it.
BLUE_LIFE = 2 * NORMAL_LIFE
HIT_TARGET = 40000           # an average hit this big kills a normal monster despite low rolls
NORMAL_SECONDS = 0.25
BLUE_SECONDS = 0.5
BOSS_TARGETS = {"act6": 20000, "maps-late": 100000}     # damage per second on the boss
COMBINED_MARGIN = 1.15       # a combined figure this far above its parts gets a warning
KILL_STAGE = "maps-late"     # the stage the kill-time targets apply to
# Every build has these stages, in this order, at these levels (tools/AUTHORING.md, "Spec format").
STAGE_LEVELS = {"act1": 15, "act2": 31, "act3": 45, "act4": 53, "act5": 60, "act6": 65,
                "maps-early": 78, "maps-late": 90}
# Settings that weaken or replace the enemy the targets are measured against.
ENEMY_SETTING = re.compile(r"enemy(IsBoss|Level|Armour|Evasion|PhysicalReduction|\w*Resist)")
BUTTON_LIMITS = {"maps": 2, "bosses": 4}
# Phase name, its stages, and the damage passives required for each defence passive.
PHASES = [("Acts 1-2", ("act1", "act2"), 4), ("Acts 3-6", ("act3", "act4", "act5", "act6"), 2)]

# ---------- passives ----------

# The classifier was checked by eye against every passive of the compiled builds.
# Stat text that protects the character, its minions or its totems.
DEFENCE = re.compile(
    r"maximum (\w+ )?(life|energy shield)|energy shield|\barmou?r\b|\bevasion\b|\bdeflect|"
    r"\bblock|resistances?\b|(stun|ailment|freeze|chill) threshold|life (and mana )?regeneration|"
    r"regenerat\w+ .*\blife|life leech|leech\w* .*\blife|life gained|gain \d+ life|recoup|"
    r"damage (is )?taken|taken from|taken as|life flask|recover\w* .*\blife|life recovery|\bguard\b|"
    r"nightguard|\bcharms?\b|reviv|\bon you\b|against you|\bward\b|stun recovery|totem life|"
    r"cannot die|cannot be (light |heavy )?stunned|being stunned|stun buildup (empties|on)|"
    r"hits taken|immune to", re.I)
# Lines that only protect, although they speak of damage.
ONLY_DEFENCE = re.compile(
    r"armour also applies|damage prevented|^prevent |^(?!hits ignore).*damage reduction|^defend with|"
    r"enemies hitting you|immune to|armour break taken|enem\w+ .*(accuracy|deal critical)|"
    r"^(minions?|totems?) .*(\blife\b|resist|reviv)|^take (\d+% less|-\d+)|cannot be critically hit|"
    r"\+\d+ life\b|avoid death|increased [\w ]*recovery from flasks|leeched as life|"
    r"also grants .*(armour|evasion|threshold)|as extra armour|maximum resistances|"
    r"enem\w+ .*(deal \d+% (reduced|less)|(reduced|less) critical)", re.I)
# Stat text that raises the damage dealt. Area, range, duration, slows and buildup are left
# out: they are neither, so they cannot be used to pad the damage count.
DAMAGE = re.compile(
    r"\bdamage\b|(attack|cast|skill|use|reload|warcry|totem placement) speed|"
    r"attack and cast speed|critical|penetrat|magnitude|chance to (inflict )?(poison|bleed|ignite|shock)|"
    r"chance to (inflict|aggravate)|(shock|ignite|poison|bleeding) chance|to be aggravated|gain .* as extra|\brage\b|(power|frenzy) charge|"
    r"level of all .*skills|accuracy|exposure|additional projectile|fire .* additional|"
    r"cooldown recovery|culling|aftershock|are withered", re.I)
# The effect is on the enemy and raises what it takes, whatever other words the line has.
ON_ENEMY = re.compile(r"penetrat|break\w* .*armour|armour break|broken armour|^break |"
                      r"resistances? of enemies|you inflict .*damage taken|"
                      r"enem\w+ .*(resistances?|damage taken|take .*damage)|exposure|"
                      r"explode|^tenth of|corrupted blood per second|^hits ignore|ignore enemy armour|"
                      r"cannot be evaded|thorns damage equal", re.I)
# Neither: a slower, weaker or forbidden something of one's own, or a slow on the enemy.
NEITHER = re.compile(r"slow magnitude|effect of (arcane surge|archon)|^never |deal no damage|^no rage|rage loss|"
                     r"dodge roll cannot avoid|^take \d+% more|against you have \d+% more|cannot recharge", re.I)
DOWNSIDE = re.compile(r"\b(reduced|less|slower)\b", re.I)
# A longer duration is not more damage.
DURATION = re.compile(r"\b(increased|reduced|more|less) [\w, ]*duration\b", re.I)
BENEFIT = re.compile(r"\bon you\b|taken|against you|slowing|penalty|cost", re.I)
# A condition is not the effect: "while holding a Shield", "per 1% Chance to Block".
CONDITION = re.compile(r"\b(while|whilst|if|when|per|during|for each|for every|against enemies|after)\b.*$", re.I)
LEADING_CONDITION = re.compile(r"^(while|if|when|after|during)\b[^,]*,\s*", re.I)


def line_kinds(line):
    """What one stat line adds to: a set holding "damage", "defence", both or neither."""
    # "Skills used while Readied have ...": the words after the condition are still the effect.
    effect = re.sub(r"\bused (while|if) \w+", "", line, flags=re.I)
    effect = CONDITION.sub("", LEADING_CONDITION.sub("", effect)) or effect
    if ONLY_DEFENCE.search(effect):
        return {"defence"}
    if NEITHER.search(effect) or (DOWNSIDE.search(effect) and not BENEFIT.search(effect)):
        return set()
    if ON_ENEMY.search(effect):
        if DURATION.search(effect):
            return set()
        return {"damage"}
    kinds = set()
    # "Damage taken" and "Damage from Hits" describe what arrives, not what is dealt.
    dealt = re.sub(r"damage (is )?taken( from)?|taken as .*|critical damage bonus (against|on) you|"
                   r"damage (bonus )?from (critical )?hits", "taken", effect, flags=re.I)
    if DEFENCE.search(effect):
        kinds.add("defence")
    if DAMAGE.search(dealt) and not DURATION.search(dealt) and not re.search(r"against you|\bon you\b|taken\b", dealt, re.I):
        kinds.add("damage")
    return kinds


def classify(node):
    """"damage", "defence", "mixed" or "travel" (neither) for one passive of a compiled stage."""
    kinds = set()
    if not node.get("attribute"):
        for line in node.get("stats") or []:
            kinds |= line_kinds(line)
    if len(kinds) == 2:
        return "mixed"
    return kinds.pop() if kinds else "travel"


def stage_passives(compiled_stage, number):
    """How many passives of each kind were first taken in this stage (1-based number)."""
    counts = {"damage": 0, "defence": 0, "mixed": 0, "travel": 0}
    for node in compiled_stage.get("nodes") or []:
        if node.get("stage") == number and not node.get("ascendancy") and not node.get("free"):
            counts[classify(node)] += 1
    return counts


# ---------- kill time ----------

def kill_time(average, speed, dot, life):
    """Seconds from the first damage until a monster with this much life is dead.

    average: damage of one hit; speed: hits per second; dot: damage over time per second.
    A hit under HIT_TARGET never counts as a one-hit kill: low rolls leave survivors.
    """
    if average <= 0:
        return life / dot if dot > 0 else math.inf
    hits = math.ceil(life / average)
    if average < HIT_TARGET:
        hits = max(hits, 2)
    by_hits = math.inf
    if hits == 1:
        return 0.0
    if speed > 0:
        by_hits = (hits - 1) / speed
    # One hit that covers the life but is too small to trust: only the second hit is sure.
    if dot <= 0 or average >= life:
        return by_hits
    if speed <= 0:
        return max(life - average, 0) / dot
    # The hit that brings hits plus damage over time up to the life, if damage over time
    # does not get there first.
    step = average + dot / speed
    needed = max(math.ceil((life + dot / speed) / step), 2)
    return min((needed - 1) / speed, max(life - (needed - 1) * average, 0) / dot)


def opening_routes(opening):
    """The computed (average, speed, dot) of the player's skill and of its minion."""
    return [(opening.get(prefix + "average") or 0, opening.get(prefix + "speed") or 0,
             opening.get(prefix + "dot") or 0) for prefix in ("", "minion_")]


def best_seconds(opening, life, with_dot=False):
    """The quicker of the player and the minion. Damage over time is off unless asked for:
    Path of Building's figure has every stack applied, so it never passes a build."""
    return min(kill_time(average, speed, dot if with_dot else 0, life)
               for average, speed, dot in opening_routes(opening))


def shows_one_use(source):
    """Whether CombinedDPS is the damage of ONE use, with no damage over time: not a rate.

    Path of Building does that for a skill it shows as average damage (showAverage).
    """
    if "showAverage" in source:
        return source["showAverage"]
    # A result from before the compiler recorded it: one use is the average hit.
    combined, hits, average = (source.get(key) or 0 for key in ("CombinedDPS", "TotalDPS", "AverageDamage"))
    return average > 0 and abs(combined - average) <= 1 and abs(combined - hits) > 1


def parts_per_second(source):
    """The hits, the skill's own damage over time (TotalDot holds no ailment) and each ailment."""
    return sum(source.get(key) or 0 for key in ("TotalDPS", "TotalDot", "IgniteDPS", "BleedDPS", "PoisonDPS"))


def damage_per_second(source, full=True):
    """The largest damage per second in one set of Path of Building figures (stats or minion).

    full: count FullDPS too. The page does not print it.
    """
    combined, hits, dot = (source.get(key) or 0 for key in ("CombinedDPS", "TotalDPS", "TotalDot"))
    return max(0 if shows_one_use(source) else combined, hits, dot, parts_per_second(source),
               (source.get("FullDPS") or 0) if full else 0)


def combined_warnings(compiled):
    """Main skills whose CombinedDPS is well above its parts: it may hold damage nobody checked."""
    for stage in compiled.get("stages") or []:
        for key, who in (("stats", "the main skill"), ("minion", "the main skill's minion")):
            source = stage.get(key) or {}
            combined = source.get("CombinedDPS") or 0
            parts = parts_per_second(source) * max(source.get("CullMultiplier") or 1, 1)
            # One use is no rate, so there is nothing to compare; it is left out already.
            if not shows_one_use(source) and combined > COMBINED_MARGIN * parts:
                yield (f"{stage.get('id')}: {who}'s combined damage is {combined:,.0f} per second, but its hits, damage "
                       f"over time, ailments and Culling Strike come to {parts:,.0f}: find out what the rest is")


def boss_dps(compiled_stage):
    """Path of Building's largest boss damage figure, the player's or the minion's."""
    return max(damage_per_second(compiled_stage.get(key) or {}) for key in ("stats", "minion"))


def delayed_mode(compiled_stage):
    """The main skill's mode when it is a part that lands late (Earthquake's Aftershock), else None."""
    mode = compiled_stage.get("main_mode")
    return mode if str(mode).lower() == "aftershock" else None


# ---------- the checks ----------

ESTIMATES = ("hit", "kill_time", "kill_time_blue", "boss_dps")

def read_estimates(spec_stage, problems):
    """The stage's usable estimates, {name: value}. One without a source is rejected."""
    usable = {}
    given = spec_stage.get("estimates") or {}
    if not isinstance(given, dict):
        problems.append(f"{spec_stage.get('id')}: estimates must be a table of name: {{value, source}}")
        return usable
    for name, entry in given.items():
        entry = entry if isinstance(entry, dict) else {}
        value, source = entry.get("value"), entry.get("source")
        where = f"{spec_stage.get('id')}: estimates.{name}"
        if name not in ESTIMATES:
            problems.append(f"{where} is not a known estimate ({', '.join(ESTIMATES)})")
        elif not isinstance(source, str) or not source.strip():
            problems.append(f"{where} has no source; say where the figure comes from")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            problems.append(f"{where} needs a number as its value")
        else:
            usable[name] = value
    return usable


def config_settings(spec):
    """Every (where, table name, setting, value) in the build's and the stages' config tables."""
    for where, owner in [("build", spec)] + [(stage.get("id"), stage) for stage in spec.get("stages") or []]:
        for name in ("config", "opening_config"):
            for key, value in (owner.get(name) or {}).items():
                yield where, name, key, value


def check_enemy(spec, problems):
    """The targets hold against Path of Building's own enemy, so no spec may change it."""
    for where, name, key, _ in config_settings(spec):
        if ENEMY_SETTING.fullmatch(key):
            problems.append(f"{where}: {name}.{key} changes the enemy the targets are measured against; remove it")


def check_stages(compiled, problems):
    """All eight stages, once each, in order and at their levels."""
    found = [(stage.get("id"), stage.get("level")) for stage in compiled.get("stages") or []]
    ids = [stage_id for stage_id, _ in found]
    missing = [stage_id for stage_id in STAGE_LEVELS if stage_id not in ids]
    if missing:
        problems.append("stages missing from the compiled result: " + ", ".join(missing))
    elif ids != list(STAGE_LEVELS):
        problems.append("the stages must be exactly these, in this order: " + ", ".join(STAGE_LEVELS))
    for stage_id, level in found:
        if stage_id in STAGE_LEVELS and level != STAGE_LEVELS[stage_id]:
            problems.append(f"{stage_id}: compiled at level {level}, it must be level {STAGE_LEVELS[stage_id]}")


def check_kill(opening, estimates, problems, relied, delayed=None):
    """The level 90 targets: a normal and a blue monster die almost at once.

    Each estimate a pass rests on is added to relied. delayed: the main skill's delayed mode.
    Its computed hit lands late, so only the kill_time estimates, counted from the first
    damage, can pass such a build.
    """
    if delayed:
        opening, estimates = {}, {k: v for k, v in estimates.items() if k != "hit"}
    routes = opening_routes(opening)
    computed = any(average > 0 for average, _, _ in routes)
    big_hit = max(average for average, _, _ in routes)
    # An estimated hit stands in only where Path of Building computes none.
    if not computed:
        big_hit = estimates.get("hit", 0)

    failures = []
    # A normal monster's kill time says nothing certain about a blue one: each has its own.
    for name, life, limit, key in (("normal monster", NORMAL_LIFE, NORMAL_SECONDS, "kill_time"),
                                   ("Blue monster", BLUE_LIFE, BLUE_SECONDS, "kill_time_blue")):
        seconds = best_seconds(opening, life)
        if big_hit >= HIT_TARGET or seconds <= limit:
            if not computed and big_hit >= HIT_TARGET:
                relied.append(("hit", KILL_STAGE))
            continue
        estimated = estimates.get(key)
        if estimated is not None and estimated <= limit:
            relied.append((key, KILL_STAGE))
            continue
        if estimated is None and delayed:
            why = (f"the main skill's mode is {delayed}, which lands late, so its computed hit does not count: "
                   f"give a worked estimates.{key}, counted from the first damage, with its source")
        elif estimated is not None:
            why = f"estimates.{key} gives {estimated:.2f} s, the limit is {limit} s"
        elif key == "kill_time_blue" and "kill_time" in estimates:
            why = f"give a worked estimates.{key} with its source (estimates.kill_time is for a normal monster)"
        elif best_seconds(opening, life, with_dot=True) <= limit:
            why = ("it dies in time only through damage over time, which Path of Building counts "
                   f"at full stacks: give a worked estimates.{key} with its source")
        elif not computed and "hit" not in estimates:
            why = f"Path of Building computes no hit: give estimates.hit or estimates.{key}, with a source"
        elif seconds == math.inf:
            why = f"no computed or estimated route reaches it (a hit of {HIT_TARGET:,} or {limit} s)"
        else:
            why = f"the computed hits take {seconds:.2f} s, the limit is {limit} s"
        failures.append(f"a {name} ({life:,} life) does not die fast enough: {why}")
    if failures:
        problems.append(f"{KILL_STAGE}: " + "; ".join(failures))


def evaluate(spec, compiled):
    """(problems, explained): what is missed, and balance misses the build's reason covers."""
    return judge(spec, compiled)[:2]


def judge(spec, compiled):
    """evaluate(), and the (name, stage id) of every estimate a pass rests on."""
    problems, explained, relied = [], [], []
    if compiled.get("ok") is not True:
        problems.append("the compiled result is not marked ok: fix the compile's errors first (tools/compile)")
    check_stages(compiled, problems)
    check_enemy(spec, problems)

    buttons = spec.get("buttons") or {}
    for where, limit in BUTTON_LIMITS.items():
        # "1", "0-2": the upper number counts.
        numbers = [int(n) for n in re.findall(r"\d+", str(buttons.get(where, "")))]
        if not numbers:
            problems.append(f"buttons.{where} is not stated")
        elif max(numbers) > limit:
            problems.append(f"buttons.{where} is {buttons[where]}: at most {limit}")

    spec_stages = {stage.get("id"): stage for stage in spec.get("stages") or []}
    estimates = {stage_id: read_estimates(stage, problems) for stage_id, stage in spec_stages.items()}
    stages = {stage.get("id"): (number, stage) for number, stage in enumerate(compiled.get("stages") or [], 1)}

    for stage_id, target in BOSS_TARGETS.items():
        if stage_id not in stages:
            continue
        estimated = estimates.get(stage_id, {}).get("boss_dps")
        dps = boss_dps(stages[stage_id][1]) if estimated is None else estimated
        if dps < target:
            source = "computed" if estimated is None else "estimate"
            problems.append(f"{stage_id}: boss damage is {dps:,.0f} per second ({source}), the target is {target:,}")
        elif estimated is not None:
            relied.append(("boss_dps", stage_id))

    if KILL_STAGE in stages:
        check_kill(stages[KILL_STAGE][1].get("opening") or {}, estimates.get(KILL_STAGE, {}), problems, relied,
                   delayed_mode(stages[KILL_STAGE][1]))

    reason = str(spec.get("balance_reason") or "").strip()
    for name, ids, ratio in PHASES:
        counts = [stage_passives(stages[i][1], stages[i][0]) for i in ids if i in stages]
        damage, defence = (sum(c[kind] for c in counts) for kind in ("damage", "defence"))
        if damage == 0 or damage < ratio * defence:
            text = (f"{name}: {damage} damage passives against {defence} defence passives; "
                    f"at least {ratio} to 1 is wanted")
            (explained if reason else problems).append(text)
    return problems, explained, list(dict.fromkeys(relied))


def check(spec, compiled):
    """The problems that keep a build from its targets; empty when all are met."""
    return evaluate(spec, compiled)[0]


# ---------- command ----------

def table(spec, compiled):
    """One row per stage: computed figures beside the estimated ones."""
    spec_stages = {stage.get("id"): stage for stage in spec.get("stages") or []}

    def number(value, form="{:,.0f}"):
        return "-" if value is None or value == math.inf else form.format(value)

    row = "{:<11} {:>9} {:>6} {:>9} {:>9} {:>7} {:>7} {:>8} {:>10} {:>10}  {:>3} {:>3} {:>3} {:>3}"
    lines = [row.format("stage", "hit", "/s", "dot/s", "est hit", "kill s", "est s", "est blue", "boss/s", "est boss",
                        "dmg", "def", "mix", "trv")]
    for index, stage in enumerate(compiled.get("stages") or [], 1):
        opening = stage.get("opening") or {}
        # The player or the minion: the bigger hit, then the bigger damage over time.
        average, speed, dot = max(opening_routes(opening), key=lambda route: (route[0], route[2], route[1]))
        estimates = read_estimates(spec_stages.get(stage.get("id"), {}), [])
        # Kill time of a normal monster of this stage's own level, from hits alone.
        life = opening.get("enemy_life") or NORMAL_LIFE
        # A delayed mode's hit lands late, so a time worked out from it means nothing.
        seconds = None if delayed_mode(stage) else best_seconds(opening, life)
        counts = stage_passives(stage, index)
        lines.append(row.format(
            str(stage.get("id")), number(average), number(speed, "{:.2f}"), number(dot),
            number(estimates.get("hit")), number(seconds, "{:.2f}"),
            number(estimates.get("kill_time"), "{:.2f}"), number(estimates.get("kill_time_blue"), "{:.2f}"),
            number(boss_dps(stage)),
            number(estimates.get("boss_dps")), *counts.values()))
    lines.append("hit, /s, dot/s: the player or the minion, by hit then damage over time. kill s: a normal monster of the stage's\n"
                 "level from computed hits alone (- if they land late). est: the spec's estimates. dmg/def/mix/trv: passives first taken here.")
    return "\n".join(lines)


def fingerprint(spec_path):
    """What tools/compile stamps its result with (tools/fingerprint.py)."""
    module_spec = importlib.util.spec_from_file_location("fingerprint", ROOT / "tools" / "fingerprint.py")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module.fingerprint(spec_path)


def main(argv, root=ROOT):
    if len(argv) != 1:
        print("usage: tools/check_targets.py <slug>", file=sys.stderr)
        return 2
    slug = argv[0]
    spec_path = root / "builds" / f"{slug}.json"
    result_path = root / "out" / slug / f"{slug}.json"
    for path, hint in ((spec_path, "no such build"), (result_path, f"run tools/compile {slug} first")):
        if not path.is_file():
            print(f"{path} not found: {hint}", file=sys.stderr)
            return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    compiled = json.loads(result_path.read_text(encoding="utf-8"))
    stamp = result_path.parent / ".fingerprint"
    # tools/compile stamps a result only when it ran to its verdict on the spec as it stands.
    if not stamp.is_file() or stamp.read_text(encoding="utf-8").strip() != fingerprint(spec_path):
        print(f"the compiled result is older than the spec or the compiler: run tools/compile {slug}",
              file=sys.stderr)
        return 1
    if not all("opening" in stage for stage in compiled.get("stages") or []):
        print(f"the compiled result has no opening hit figures: run tools/compile --force {slug}",
              file=sys.stderr)
        return 1

    print(f"{spec.get('name', slug)} ({slug}): buttons maps {(spec.get('buttons') or {}).get('maps')}, "
          f"bosses {(spec.get('buttons') or {}).get('bosses')}")
    print(table(spec, compiled))
    problems, explained, relied = judge(spec, compiled)
    for stage in compiled.get("stages") or []:
        modes = stage.get("main_modes") or []
        if stage.get("id") == KILL_STAGE and len(modes) > 1:
            print(f"main skill's mode ({KILL_STAGE}): {stage.get('main_skill')}, "
                  f"{stage.get('main_mode') or modes[0]} (of: {', '.join(modes)})")
    for text in combined_warnings(compiled):
        print(f"warning: {text}")
    sources = {stage.get("id"): stage.get("estimates") for stage in spec.get("stages") or []}
    for name, stage_id in relied:
        print(f"relies on estimates.{name} ({stage_id}): {sources[stage_id][name]['source']}")
    # Settings the checker cannot judge, shown so that a reader can: free modifiers, and what
    # is put on the untouched monster.
    for where, name, key, value in config_settings(spec):
        if name == "opening_config" or key == "customMods":
            print(f"{name}.{key} ({where}): " + " / ".join(str(value).splitlines()))
    # A stage may state how many points it has, in place of what its level gives.
    for stage in spec.get("stages") or []:
        for key in ("passive_points", "ascendancy_points"):
            if key in stage:
                print(f"{key} ({stage.get('id')}): {stage[key]}")
    for text in explained:
        print(f"explained: {text} ({spec['balance_reason']})")
    for text in problems:
        print(f"problem: {text}")
    print("TARGETS: MISSED" if problems else "TARGETS: MET")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
