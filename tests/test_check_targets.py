"""The target checker, on hand-made specs and compiled results (nothing is compiled).

Run with `pytest tests/test_check_targets.py`.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_targets  # noqa: E402
from check_targets import check, classify, kill_time  # noqa: E402

STAGES = ["act1", "act2", "act3", "act4", "act5", "act6", "maps-early", "maps-late"]
LEVELS = [15, 31, 45, 53, 60, 65, 78, 90]
DAMAGE = "10% increased Damage"
DEFENCE = "10% increased maximum Life"


def opening(**values):
    base = {"enemy_level": 79, "enemy_life": 24852, "average": 0, "speed": 0, "dot": 0,
            "minion_average": 0, "minion_speed": 0, "minion_dot": 0}
    return {**base, **values}


def build(estimates=None, boss=None, buttons=None, **hit):
    """A spec and a compiled result that meet every target unless told otherwise.

    hit: fields of the level 90 opening hit (default: a 50,000 hit once a second).
    estimates: the level 90 stage's estimates. boss: {stage id: stats}.
    """
    spec = {"buttons": buttons or {"maps": "1", "bosses": "2"}, "stages": [{"id": i} for i in STAGES]}
    if estimates is not None:
        spec["stages"][-1]["estimates"] = estimates
    stats = {"act6": {"CombinedDPS": 20000}, "maps-late": {"CombinedDPS": 100000}, **(boss or {})}
    compiled = {"ok": True, "stages": [
        {"id": i, "level": level, "nodes": [], "stats": stats.get(i, {}), "opening": opening()}
        for i, level in zip(STAGES, LEVELS)]}
    compiled["stages"][-1]["opening"] = opening(**(hit or {"average": 50000, "speed": 1}))
    for phase in (0, 2):  # one damage passive in each phase: a phase without any is a problem
        compiled["stages"][phase]["nodes"] = [{"stats": [DAMAGE], "stage": phase + 1}]
    return spec, compiled


def unplanned():
    """A build that meets every target but has no passives yet, for the balance tests."""
    spec, compiled = build()
    for stage in compiled["stages"]:
        stage["nodes"] = []
    return spec, compiled


def problems(*args, **kwargs):
    return check(*build(*args, **kwargs))


def one(found, *words):
    assert len(found) == 1, found
    for word in words:
        assert word in found[0]


def estimate(value, source="worked out from the gem's page"):
    return {"value": value, "source": source}


def passives(compiled, stage_id, damage=0, defence=0, **extra):
    index = STAGES.index(stage_id)
    for stats, count in ((DAMAGE, damage), (DEFENCE, defence)):
        compiled["stages"][index]["nodes"] += [{"stats": [stats], "stage": index + 1, **extra} for _ in range(count)]


def test_a_build_that_meets_everything():
    assert problems() == []


def test_hit_boundary():
    assert problems(average=40000, speed=1) == []
    one(problems(average=39999, speed=1), "normal monster")


def test_kill_time():
    assert kill_time(10000, 8, 0, 24852) == 0.25
    assert kill_time(0, 0, 100000, 24852) == pytest.approx(0.24852)
    assert kill_time(50000, 1, 0, 24852) == 0
    assert kill_time(30000, 2, 0, 24852) == 0.5  # over the life, but a low roll leaves a survivor
    assert kill_time(30000, 2, 100, 24852) == 0.5
    assert kill_time(30000, 0, 100, 24852) == float("inf")
    assert kill_time(0, 0, 0, 24852) == float("inf")
    assert kill_time(10000, 0, 0, 24852) == float("inf")


def test_kill_time_adds_hits_and_damage_over_time():
    # 10000 at once, then damage over time alone covers the other 14852 before the second hit.
    assert kill_time(10000, 1, 100000, 24852) == pytest.approx(0.14852)
    # Here the second hit (at 0.5 s) is what reaches the life: 20000 + 0.5 * 10000 >= 24852.
    assert kill_time(10000, 2, 10000, 24852) == 0.5


def test_rapid_fire_passes():
    assert problems(average=10000, speed=8) == []
    found = problems(average=10000, speed=7)
    assert any("normal monster" in p for p in found)


def test_dot_needs_estimate():
    found = problems(dot=100000)
    assert any("normal monster" in p and "kill_time" in p for p in found), found
    assert any("Blue" in p for p in found)


def test_dot_never_helps_the_computed_route():
    found = problems(average=10000, speed=1, dot=100000)
    assert any("kill_time" in p for p in found), found


def both(seconds=0.2, blue=0.5):
    return {"kill_time": estimate(seconds), "kill_time_blue": estimate(blue)}


def test_dot_with_estimate():
    assert problems(both(0.2), dot=100000) == []
    assert problems(both(0.25), dot=100000) == []
    one(problems(both(0.3), dot=100000), "normal monster", "0.30")


def test_blue_needs_its_own_estimate():
    one(problems({"kill_time": estimate(0.2)}, dot=100000), "Blue monster", "kill_time_blue")
    assert problems(both(0.2, 0.5), dot=100000) == []
    one(problems(both(0.2, 0.51), dot=100000), "Blue monster", "0.51")
    found = problems({"kill_time": estimate(0.2), "kill_time_blue": estimate(0.4, "")}, dot=100000)
    assert any("kill_time_blue has no source" in p for p in found), found
    assert any("Blue monster" in p for p in found)


def test_blue_computed_needs_no_estimate():
    # Three hits at 4 per second: a blue monster dies in 0.5 s. The normal one (0.25 s) too.
    assert problems({"kill_time": estimate(0.2)}, average=20000, speed=4) == []
    # A computed blue pass with a normal monster that needs the estimate.
    assert problems({"kill_time": estimate(0.2)}, average=40000, speed=1) == []


def test_kill_time_estimate_beside_a_computed_hit():
    assert problems(both(0.2), minion_average=5000, minion_speed=1) == []


def test_blue():
    assert problems(average=40000, speed=0.1) == []  # two big hits at most
    # Three hits at 4 per second take 0.5 s on a blue monster (49704); normals die in 0.25 s.
    assert problems(average=20000, speed=4) == []
    # Two hits kill a normal monster in 0.2 s, but the four a blue one needs take 0.6 s.
    one(problems(average=12500, speed=5), "Blue monster")


def test_uses_minion_hit():
    assert problems(minion_average=45000, minion_speed=1) == []
    assert problems(average=100, speed=1, minion_average=45000, minion_speed=1) == []


def test_estimate_needs_source():
    for source in ("", "   ", None):
        found = problems({"hit": {"value": 50000, "source": source}}, average=0)
        assert any("source" in p for p in found), found
        assert any("normal monster" in p for p in found), "the estimate must not be used"
    assert any("source" in p for p in problems({"kill_time": {"value": 0.1}}))
    assert any("source" in p for p in problems({"boss_dps": {"value": 1e6}}))


def test_estimate_needs_a_number():
    found = problems({"kill_time": {"value": "0.1", "source": "x"}}, dot=1)
    assert any("value" in p for p in found), found


def test_estimates_that_are_not_a_table():
    found = problems(["kill_time"], dot=100000)
    assert any("estimates" in p for p in found), found


def test_estimate_only_when_uncomputed():
    assert problems({"hit": estimate(50000)}, average=0) == []
    assert problems({"hit": estimate(50000)}, average=12000, speed=1)
    assert problems({"hit": estimate(50000)}, minion_average=12000, minion_speed=1)
    assert problems({"hit": estimate(39999)}, average=0)


def test_nothing_computed():
    found = problems(average=0)
    assert any("computes no hit" in p for p in found), found


def test_boss_targets():
    one(problems(boss={"act6": {"CombinedDPS": 19999}}), "act6", "20,000")
    one(problems(boss={"maps-late": {"TotalDot": 99999}}), "maps-late", "100,000")
    for key in ("CombinedDPS", "TotalDPS", "TotalDot", "FullDPS"):
        assert problems(boss={"maps-late": {key: 100000}}) == []


def test_boss_counts_the_minion():
    spec, compiled = build(boss={"maps-late": {}})
    compiled["stages"][-1]["minion"] = {"CombinedDPS": 120000}
    assert check(spec, compiled) == []


def test_boss_estimate_replaces_the_computed_figure():
    assert problems({"boss_dps": estimate(150000)}, boss={"maps-late": {}}) == []
    one(problems({"boss_dps": estimate(50000)}), "maps-late", "estimate")


def test_buttons():
    one(problems(buttons={"maps": "1-3", "bosses": "1"}), "maps")
    one(problems(buttons={"maps": "1", "bosses": "0–5"}), "bosses")
    assert problems(buttons={"maps": "0-2", "bosses": "0-4"}) == []
    one(problems(buttons={"maps": "", "bosses": "1"}), "maps")


def test_acts_1_2_balance():
    spec, compiled = unplanned()
    passives(compiled, "act1", damage=7, defence=8)
    passives(compiled, "act2", defence=10)
    passives(compiled, "act3", damage=1)
    one(check(spec, compiled), "Acts 1-2", "7 damage", "18 defence")
    passives(compiled, "act2", damage=65)  # 72 against 18 is exactly 4 to 1
    assert check(spec, compiled) == []


def test_acts_3_6_balance():
    spec, compiled = unplanned()
    passives(compiled, "act1", damage=1)
    passives(compiled, "act3", damage=5, defence=3)
    passives(compiled, "act6", damage=4, defence=2)
    one(check(spec, compiled), "Acts 3-6", "9 damage", "5 defence")
    passives(compiled, "act4", damage=1)
    assert check(spec, compiled) == []


def test_balance_leaves_out_free_ascendancy_and_mixed_passives():
    spec, compiled = unplanned()
    passives(compiled, "act1", damage=4, defence=1)
    passives(compiled, "act4", damage=1)
    passives(compiled, "act1", defence=5, ascendancy="Lich")
    passives(compiled, "act1", defence=5, free=True)
    index = 0
    compiled["stages"][index]["nodes"].append({"stats": [DAMAGE, DEFENCE], "stage": 1})
    # A later stage's list repeats every earlier passive; each counts once, in its own phase.
    compiled["stages"][2]["nodes"] = list(compiled["stages"][0]["nodes"])
    assert check(spec, compiled) == []


def test_balance_reason_explains_only_balance():
    spec, compiled = unplanned()
    spec["buttons"] = {"maps": "3", "bosses": "1"}
    passives(compiled, "act1", defence=3)
    passives(compiled, "act3", damage=1)
    spec["balance_reason"] = "The keystone that makes the build work sits behind three life nodes."
    one(check(spec, compiled), "maps")
    _, explained = check_targets.evaluate(spec, compiled)
    one(explained, "Acts 1-2")
    spec["balance_reason"] = "  "
    assert len(check(spec, compiled)) == 2


def test_a_phase_without_damage_passives():
    spec, compiled = unplanned()
    found = check(spec, compiled)
    assert len(found) == 2 and "Acts 1-2" in found[0] and "Acts 3-6" in found[1], found
    spec["balance_reason"] = "Every passive is on a jewel."
    assert check(spec, compiled) == []


def test_missing_stage_and_compile_errors():
    spec, compiled = build()
    del compiled["stages"][5]
    assert any("act6" in p for p in check(spec, compiled))
    spec, compiled = build()
    compiled["ok"] = False
    one(check(spec, compiled), "errors")


def test_ok_must_be_true():
    for value in (None, "yes", 1):
        spec, compiled = build()
        compiled["ok"] = value
        one(check(spec, compiled), "ok")
    spec, compiled = build()
    del compiled["ok"]
    one(check(spec, compiled), "ok")


@pytest.mark.parametrize("stage", STAGES)
def test_every_stage_is_required(stage):
    spec, compiled = build()
    compiled["stages"] = [s for s in compiled["stages"] if s["id"] != stage]
    assert any("missing" in p and stage in p for p in check(spec, compiled))


@pytest.mark.parametrize("stage, level", [("maps-late", 65), ("act6", 90), ("maps-early", 90), ("act1", None)])
def test_every_stage_is_at_its_level(stage, level):
    spec, compiled = build()
    compiled["stages"][STAGES.index(stage)]["level"] = level
    one(check(spec, compiled), stage, f"level {level}", str(LEVELS[STAGES.index(stage)]))


def test_stages_are_in_order_and_not_repeated():
    spec, compiled = build()
    compiled["stages"].insert(6, dict(compiled["stages"][5]))
    one(check(spec, compiled), "order")
    spec, compiled = build()
    compiled["stages"][3:5] = compiled["stages"][4], compiled["stages"][3]
    one(check(spec, compiled), "order")


ENEMY = {"enemyIsBoss": "None", "enemyLevel": 1, "enemyArmour": 0, "enemyEvasion": 0, "enemyPhysicalReduction": -60,
         "enemyFireResist": -60, "enemyColdResist": -60, "enemyLightningResist": -60, "enemyChaosResist": -60,
         "enemyMaxResist": 0}


@pytest.mark.parametrize("key", list(ENEMY))
def test_the_enemy_may_not_be_changed(key):
    for table in ("config", "opening_config"):
        spec, compiled = build()
        spec["stages"][-1][table] = {key: ENEMY[key]}
        one(check(spec, compiled), "maps-late", table, key)
    # The whole build's config counts for every stage. A default value is no excuse, nor is a reason.
    spec, compiled = build()
    spec["config"] = {key: ENEMY[key]}
    spec["balance_reason"] = "Every passive is on a jewel."
    one(check(spec, compiled), "build", "config", key)


def test_other_settings_are_allowed():
    spec, compiled = build()
    spec["config"] = {"enemyDistance": 40, "conditionCritRecently": True}
    spec["stages"][-1]["config"] = {"conditionEnemyShocked": True, "multiplierRage": 30}
    spec["stages"][-1]["opening_config"] = {"conditionOpeningBlow": True}
    assert check(spec, compiled) == []


def test_classify():
    def kind(*stats, **extra):
        return classify({"stats": list(stats), **extra})

    assert kind("Minions have 10% increased maximum Life") == "defence"
    assert kind("Minions have +10% to all Elemental Resistances") == "defence"
    assert kind("Minions Revive 10% faster") == "defence"
    assert kind("Minions deal 10% increased Damage") == "damage"
    assert kind("Allies in your Presence deal 15% increased Damage") == "damage"
    assert kind("Attack Skills deal 10% increased Damage while holding a Shield") == "damage"
    assert kind("1% increased Damage per 1% Chance to Block") == "damage"
    assert kind("20% increased Armour if you've dealt a Critical Hit Recently") == "defence"
    assert kind("Damage Penetrates 10% Fire Resistance") == "damage"
    assert kind("Break 20% increased Armour") == "damage"
    assert kind("15% of Damage is taken from Mana before Life") == "defence"
    assert kind("20% increased Life Regeneration rate") == "defence"
    assert kind("+5 to any Attribute", attribute=True) == "travel"
    assert kind("+25 to Spirit") == "travel"
    assert kind("3% increased Movement Speed") == "travel"
    assert kind() == "travel"
    assert kind("16% increased Magnitude of Poison you inflict") == "damage"
    assert kind("15% increased effect of Fully Broken Armour") == "damage"
    assert kind("Withered you inflict also increases Chaos Hit Damage Taken") == "damage"
    assert kind("25% increased Culling Strike Threshold") == "damage"
    assert kind("+15% of Armour also applies to Cold Damage") == "defence"
    assert kind("Minions have 20% additional Physical Damage Reduction") == "defence"
    assert kind("25% reduced Armour Break taken") == "defence"
    assert kind("30% reduced effect of Shock on you") == "defence"
    assert kind("20% reduced Armour") == "travel"
    assert kind("5% reduced Attack Speed") == "travel"
    assert kind("Gain 3 Life per enemy killed") == "defence"
    assert kind("10% increased Area of Effect") == "travel"
    for line in ("Take 30% less Damage from Hits while Dodge Rolling",
                 "Take 50% less Damage over Time if you've started taking Damage over Time in the past second",
                 "Take -150 Physical Damage from Hits while you have Defiler",
                 "Enemies Blinded by you have 15% reduced Critical Hit Chance",
                 "Withered also causes enemies to deal 1% reduced Damage",
                 "Enemies Pinned by you deal 25% reduced Damage",
                 "Cannot be Critically Hit while Parrying",
                 "+1 Life per 4 Dexterity",
                 "7% chance to Avoid Death from Hits",
                 "15% increased Life and Mana Recovery from Flasks",
                 "10% of Thorns Damage Leeched as Life",
                 "Every Rage also grants 1% increased Armour",
                 "Gain 8% of Evasion Rating as extra Armour",
                 "+2% to Maximum Resistances of each Elemental Damage Type you have been Hit with Recently"):
        assert kind(line) == "defence", line
    for line in ("Skills used while Readied have 10% increased Critical Damage Bonus",
                 "Hits ignore Physical Damage Reduction of Pinned Enemy Monsters",
                 "Your Hits cannot be Evaded by Heavy Stunned Enemies",
                 "50% increased Shock Chance against Electrocuted Enemies",
                 "Gain Physical Thorns damage equal to 8% of maximum Life while Shapeshifted",
                 "Enemies you kill on Blood Ground have a 10% chance to explode, dealing a tenth of their maximum Life as Physical Damage"):
        assert kind(line) == "damage", line
    for line in ("20% increased Frenzy Charge Duration", "10% increased Power Charge Duration",
                 "25% increased Armour Break Duration", "Take 50% more Damage over Time if you haven't started",
                 "Hits against you have 50% more Critical Damage Bonus", "Dodge Roll cannot Avoid Damage",
                 "200% faster start of inherent Rage loss"):
        assert kind(line) == "travel", line
    assert kind("10% increased maximum Life", "10% increased Spell Damage") == "mixed"
    assert kind("10% increased Spell Damage and maximum Energy Shield") == "mixed"


def run_cli(tmp_path, capsys, spec=None, compiled=None, stamp="now"):
    if spec is not None:
        (tmp_path / "builds").mkdir(exist_ok=True)
        (tmp_path / "builds" / "x.json").write_text(json.dumps(spec), encoding="utf-8")
    if compiled is not None:
        (tmp_path / "out" / "x").mkdir(parents=True, exist_ok=True)
        (tmp_path / "out" / "x" / "x.json").write_text(json.dumps(compiled), encoding="utf-8")
        if stamp:
            (tmp_path / "out" / "x" / ".fingerprint").write_text(stamp + "\n", encoding="utf-8")
    code = check_targets.main(["x"], root=tmp_path)
    captured = capsys.readouterr()
    return code, captured.out + captured.err


REAL_FINGERPRINT = check_targets.fingerprint


@pytest.fixture(autouse=True)
def current_fingerprint(monkeypatch):
    monkeypatch.setattr(check_targets, "fingerprint", lambda path: "now")


def test_command_met_and_missed(tmp_path, capsys):
    code, text = run_cli(tmp_path, capsys, *build({"boss_dps": estimate(150000)}))
    assert code == 0 and "TARGETS: MET" in text
    assert "100,000" in text and "150,000" in text  # computed and estimated side by side
    code, text = run_cli(tmp_path, capsys, *build(average=10))
    assert code == 1 and "TARGETS: MISSED" in text


def test_command_names_the_estimates_a_pass_rests_on(tmp_path, capsys):
    spec, compiled = build({"kill_time": estimate(0.2, "Contagion's page"), "kill_time_blue": estimate(0.4, "its spread"),
                            "boss_dps": estimate(150000, "three totems")}, dot=100000)
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 0
    assert "relies on estimates.kill_time (maps-late): Contagion's page" in text
    assert "relies on estimates.kill_time_blue (maps-late): its spread" in text
    assert "relies on estimates.boss_dps (maps-late): three totems" in text
    assert "kill s" in text and "est blue" in text and "0.40" in text
    # An estimate that the computed figures make unnecessary is not relied on.
    code, text = run_cli(tmp_path, capsys, *build({"kill_time": estimate(0.2), "hit": estimate(50000)}))
    assert code == 0 and "relies on" not in text
    code, text = run_cli(tmp_path, capsys, *build({"hit": estimate(50000, "gem page")}, average=0))
    assert code == 0 and "relies on estimates.hit (maps-late): gem page" in text


def test_command_shows_opening_config_and_custom_mods(tmp_path, capsys):
    spec, compiled = build()
    spec["config"] = {"customMods": "33% less Attack Damage", "multiplierRage": 10}
    spec["stages"][4]["config"] = {"customMods": "10% more Damage\nNearby Enemies have -9% to Fire Resistance"}
    spec["stages"][-1]["opening_config"] = {"conditionOpeningBlow": True, "customMods": "5% more Damage"}
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 0 and "TARGETS: MET" in text
    assert "config.customMods (build): 33% less Attack Damage" in text
    assert "config.customMods (act5): 10% more Damage / Nearby Enemies have -9% to Fire Resistance" in text
    assert "opening_config.conditionOpeningBlow (maps-late): True" in text
    assert "opening_config.customMods (maps-late): 5% more Damage" in text
    assert "multiplierRage" not in text
    # A miss shows them too.
    spec, compiled = build(average=10)
    spec["stages"][-1]["opening_config"] = {"conditionOpeningBlow": True}
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 1 and "opening_config.conditionOpeningBlow (maps-late): True" in text


def one_hit_stats(average, per_second, **more):
    """What Path of Building reports for a skill it shows as average damage: the combined figure is one use."""
    return {"AverageDamage": average, "CombinedDPS": average, "TotalDPS": per_second, **more}


def test_one_hit_is_not_damage_per_second():
    slow = one_hit_stats(100000, 10000)
    one(problems(boss={"maps-late": slow}), "maps-late", "10,000 per second")
    assert check_targets.boss_dps({"stats": slow}) == 10000
    assert check_targets.boss_dps({"stats": {}, "minion": slow}) == 10000
    # One use a second: the combined figure and the hits agree, so there is nothing to skip.
    assert check_targets.boss_dps({"stats": one_hit_stats(100000, 100000)}) == 100000
    # A combined figure that is not the average hit is damage per second.
    assert check_targets.boss_dps({"stats": {"AverageDamage": 500, "CombinedDPS": 9000, "TotalDPS": 4000}}) == 9000


def test_one_use_is_known_from_the_compilers_flag():
    # Culling Strike or Impale lifts one use above the average hit, so only the flag tells.
    culled = one_hit_stats(100000, 10000, showAverage=True, CullMultiplier=1.05)
    culled["CombinedDPS"] = 105263
    assert check_targets.boss_dps({"stats": culled}) == 10000
    assert check_targets.boss_dps({"stats": {}, "minion": culled}) == 10000
    one(problems(boss={"maps-late": culled}), "maps-late", "10,000 per second")
    # Without the flag set, a combined figure that happens to equal the average is a rate.
    assert check_targets.boss_dps({"stats": one_hit_stats(100000, 10000, showAverage=False)}) == 100000


def combined_warnings(tmp_path, capsys, key="stats", **stats):
    spec, compiled = build({"boss_dps": estimate(150000)}, {"act6": {"TotalDPS": 20000}, "maps-late": {}})
    compiled["stages"][-1][key] = {"showAverage": False, **stats}
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 0 and "TARGETS: MET" in text  # a warning never fails a build
    return [line for line in text.splitlines() if line.startswith("warning: ")]


def test_command_warns_when_the_combined_figure_exceeds_its_parts(tmp_path, capsys):
    def warnings(**stats):
        return combined_warnings(tmp_path, capsys, **stats)

    one(warnings(CombinedDPS=116000, TotalDPS=100000), "maps-late", "116,000", "100,000")
    assert warnings(CombinedDPS=114900, TotalDPS=100000) == []
    # Every part counts once: hits, damage over time and each ailment, bleeding included.
    parts = {"TotalDPS": 60000, "TotalDot": 10000, "IgniteDPS": 10000, "BleedDPS": 10000, "PoisonDPS": 10000}
    assert warnings(CombinedDPS=114900, **parts) == []
    one(warnings(CombinedDPS=116000, **parts), "100,000")
    # Culling Strike multiplies them all.
    assert warnings(CombinedDPS=125000, TotalDPS=100000, CullMultiplier=1.11) == []
    one(warnings(CombinedDPS=130000, TotalDPS=100000, CullMultiplier=1.11), "111,000")
    # One use is not compared with a rate: the checker leaves it out already.
    assert warnings(CombinedDPS=300000, TotalDPS=100000, AverageDamage=300000, showAverage=True) == []
    one(warnings(key="minion", CombinedDPS=116000, TotalDPS=100000), "minion")


def test_command_prints_the_mode_of_a_skill_with_several(tmp_path, capsys):
    spec, compiled = build()
    assert "mode" not in run_cli(tmp_path, capsys, spec, compiled)[1]
    late = compiled["stages"][-1]
    late.update(main_skill="Furious Slam", main_modes=["Base", "Enraged"])
    assert "main skill's mode (maps-late): Furious Slam, Base (of: Base, Enraged)" in run_cli(tmp_path, capsys, spec, compiled)[1]
    late["main_mode"] = "Enraged"
    assert "main skill's mode (maps-late): Furious Slam, Enraged (of: Base, Enraged)" in run_cli(tmp_path, capsys, spec, compiled)[1]


def test_ailments_are_added_to_the_hits():
    stats = one_hit_stats(13043.98, 10389.37, BleedDPS=141338.01, TotalDot=0)
    assert check_targets.boss_dps({"stats": stats}) == pytest.approx(151727.38)
    stats = one_hit_stats(100, 1000, TotalDot=1, IgniteDPS=20, BleedDPS=300, PoisonDPS=4000)
    assert check_targets.boss_dps({"stats": stats}) == 5321


def aftershock(estimates=None):
    spec, compiled = build(estimates, average=60000, speed=1)
    compiled["stages"][-1]["main_mode"] = "Aftershock"
    return spec, compiled


def test_a_delayed_hit_needs_a_kill_time():
    found = check(*aftershock())
    one(found, "Aftershock", "estimates.kill_time", "Blue monster")
    assert check(*aftershock(both(0.2, 0.4))) == []
    # The computed hit comes late, so it cannot overrule the estimate.
    one(check(*aftershock(both(2.4, 0.4))), "normal monster", "2.40")
    one(check(*aftershock({"kill_time": estimate(0.2)})), "kill_time_blue")
    assert check(*aftershock({"hit": estimate(60000)}))
    spec, compiled = build(average=60000, speed=1)
    compiled["stages"][-1]["main_mode"] = "Enraged"
    assert check(spec, compiled) == []


def test_table_has_no_kill_time_for_a_delayed_hit():
    def kill_seconds(spec, compiled):
        lines = check_targets.table(spec, compiled).splitlines()
        row = next(line for line in lines if line.startswith("maps-late")).split()
        return row[5]  # no header before it has a space except "est hit"

    assert kill_seconds(*build(average=60000, speed=1)) == "0.00"
    assert kill_seconds(*aftershock()) == "-"


def test_command_shows_points_overrides(tmp_path, capsys):
    spec, compiled = build()
    spec["stages"][-1]["passive_points"] = 120
    spec["stages"][5]["ascendancy_points"] = 8
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 0
    assert "passive_points (maps-late): 120" in text and "ascendancy_points (act6): 8" in text


def test_table_shows_a_minions_damage_over_time():
    spec, compiled = build(speed=2, minion_dot=4321)
    row = next(line for line in check_targets.table(spec, compiled).splitlines() if line.startswith("maps-late"))
    assert "4,321" in row, row


def test_command_without_a_usable_result(tmp_path, capsys):
    spec, compiled = build()
    code, text = run_cli(tmp_path, capsys, spec)
    assert code == 1 and "tools/compile x" in text
    del compiled["stages"][0]["opening"]
    code, text = run_cli(tmp_path, capsys, spec, compiled)
    assert code == 1 and "tools/compile" in text and "opening" in text


def test_command_refuses_a_stale_result(tmp_path, capsys):
    spec, compiled = build()
    # A compile that did not reach its verdict leaves no stamp beside an older result.
    for stamp in (None, "old"):
        code, text = run_cli(tmp_path, capsys, spec, compiled, stamp=stamp)
        assert code == 1 and "run tools/compile x" in text and "TARGETS" not in text


def test_command_with_the_real_fingerprint(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(check_targets, "fingerprint", REAL_FINGERPRINT)
    spec, compiled = build()
    (tmp_path / "builds").mkdir()
    path = tmp_path / "builds" / "x.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    # The stamp as tools/compile writes it: the output of tools/fingerprint.py.
    script = Path(check_targets.__file__).with_name("fingerprint.py")
    stamp = subprocess.check_output([sys.executable, str(script), str(path)], text=True).strip()
    code, text = run_cli(tmp_path, capsys, spec, compiled, stamp=stamp)
    assert code == 0 and "TARGETS: MET" in text
    spec["stages"][-1]["notes"] = "Guide text does not make the result stale."
    assert run_cli(tmp_path, capsys, spec, compiled, stamp=stamp)[0] == 0
    spec["stages"][-1]["config"] = {"multiplierRage": 20}
    code, text = run_cli(tmp_path, capsys, spec, compiled, stamp=stamp)
    assert code == 1 and "run tools/compile x" in text and "TARGETS" not in text
