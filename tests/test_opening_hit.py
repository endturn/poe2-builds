"""The opening hit: each stage's main skill against an untouched normal monster.

Run with `pytest tests/test_opening_hit.py`. Needs Path of Building (tools/pob/setup.sh).
One spec with many stages is compiled twice, once as usual and once by a copy of the
compiler that skips the measurement, so the module takes a few minutes.
"""
import copy
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = json.loads((ROOT / "tools" / "examples" / "sample.json").read_text(encoding="utf-8"))
MEASURE_LINE = "res.opening = measureOpening(stage)"

DEBUFFS = {
    "conditionEnemyArmourBroken": True,
    "multiplierWitheredStackCount": 10,
    "conditionEnemyPoisoned": True,
    "multiplierPoisonOnEnemy": 5,
    "multiplierFaerieFireStackCount": 10,
}
# Debuffs a config can set whose names do not start with "conditionEnemy" or end in "OnEnemy".
NAMED_DEBUFFS = [
    "multiplierFaerieFireStackCount", "conditionBleedAggravated", "multiplierIncisionStackCount",
    "multiplierRuptureStacks", "multiplierCorrosionStackCount", "multiplierEnsnaredStackCount",
    "enemyMultiplierEnemyPresenceSeconds",
]


def level_90(stage_id, skills, **extra):
    """A level 90 stage that allocates nothing new and keeps the act 3 gear."""
    return {"id": stage_id, "label": stage_id, "level": 90, "skills": skills,
            "gear": SAMPLE["stages"][1]["gear"], **extra}


def opening_spec():
    spec = copy.deepcopy(SAMPLE)
    spec["slug"] = "opening"
    dot_skills = [{"gem": "Contagion", "level": 9, "main": True}, {"gem": "Withering Presence", "level": 9}]
    hit_skills = [{"gem": "Bonestorm", "level": 9, "main": True}]
    minion_skills = [{"gem": "Ravenous Swarm", "level": 9, "main": True}]
    spec["stages"] += [
        level_90("dot", dot_skills),
        level_90("dot_debuffed", dot_skills, config=DEBUFFS),
        level_90("dot_opening", dot_skills, opening_config={"multiplierWitheredStackCount": 10}),
        level_90("hit", hit_skills),
        level_90("hit_debuffed", hit_skills, config=DEBUFFS),
        level_90("hit_opening", hit_skills, opening_config={"conditionEnemyArmourBroken": True}),
        level_90("minion", minion_skills),
        level_90("average", [{"gem": "Fire Trap", "level": 9, "main": True}], config={"customMods": "Culling Strike"}),
    ]
    return spec


def compile_spec(command, spec_path, out):
    run = subprocess.run(command + [str(spec_path), str(out)], capture_output=True, text=True, timeout=900)
    result = out / "opening.json"
    assert result.exists(), run.stdout + run.stderr
    return json.loads(result.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    path = tmp_path_factory.mktemp("opening")
    (path / "opening.json").write_text(json.dumps(opening_spec()), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def compiled(folder):
    result = compile_spec([str(ROOT / "tools" / "compile")], folder / "opening.json", folder / "new")
    assert "combined_error" not in result
    for stage in result["stages"]:
        assert not [e for e in stage["errors"] if e.startswith("internal error")], stage["errors"]
    return {stage["id"]: stage for stage in result["stages"]}


@pytest.fixture(scope="module")
def unmeasured(folder):
    """The same spec compiled without the second calculation."""
    source = (ROOT / "tools" / "pob" / "compile.lua").read_text(encoding="utf-8")
    assert source.count(MEASURE_LINE) == 1
    script = folder / "compile_unmeasured.lua"
    script.write_text(source.replace(MEASURE_LINE, ""), encoding="utf-8")
    out = folder / "unmeasured"
    out.mkdir()
    result = compile_spec([str(ROOT / "tools" / "pob" / "run.sh"), str(script)], folder / "opening.json", out)
    return {stage["id"]: stage for stage in result["stages"]}


def test_opening_enemy(compiled):
    opening = compiled["dot"]["opening"]
    assert opening["enemy_level"] == 79 and opening["enemy_life"] == 24852


def test_campaign_enemy_level(compiled):
    assert compiled["act1"]["opening"]["enemy_level"] == 15
    assert compiled["act3"]["opening"]["enemy_level"] == 45


def test_hit_skill_figures(compiled):
    opening = compiled["hit"]["opening"]
    assert opening["average"] > 0 and opening["speed"] > 0


def test_damage_over_time_figure(compiled):
    assert compiled["dot"]["opening"]["dot"] > 0


def test_minion_figures(compiled):
    opening = compiled["minion"]["opening"]
    assert opening["minion_average"] > 0 and opening["minion_speed"] > 0
    assert compiled["hit"]["opening"]["minion_average"] == 0
    assert not compiled["minion"]["errors"]


def test_shown_as_average_is_recorded(compiled):
    stats = compiled["average"]["stats"]
    assert stats["showAverage"] is True
    # One use times the Culling Strike multiplier: neither the average hit nor a rate.
    assert stats["CullMultiplier"] > 1
    assert stats["CombinedDPS"] == pytest.approx(stats["AverageDamage"] * stats["CullMultiplier"], rel=0.01)
    assert compiled["hit"]["stats"]["showAverage"] is False
    assert compiled["minion"]["minion"]["showAverage"] is False


def test_modes_are_recorded_only_when_there_are_several(compiled):
    assert compiled["hit"]["main_modes"] == ["Projectile", "Explosion"]
    assert "main_mode" not in compiled["hit"]  # the first mode is not named on the page
    assert "main_modes" not in compiled["average"]


def test_debuffs_do_not_count(compiled):
    for skill in ("dot", "hit"):
        assert compiled[skill + "_debuffed"]["opening"] == compiled[skill]["opening"]
        # The same debuffs do change the boss figures, so the comparison above means something.
        assert compiled[skill + "_debuffed"]["stats"] != compiled[skill]["stats"]


def test_opening_config_counts(compiled):
    assert compiled["dot_opening"]["opening"]["dot"] > compiled["dot"]["opening"]["dot"]
    assert compiled["hit_opening"]["opening"]["average"] > compiled["hit"]["opening"]["average"]
    assert compiled["dot_opening"]["stats"] == compiled["dot"]["stats"]
    assert compiled["hit_opening"]["stats"] == compiled["hit"]["stats"]


def test_boss_stats_and_xml_unchanged(folder, compiled, unmeasured):
    for stage_id, stage in compiled.items():
        before = unmeasured[stage_id]
        assert "opening" not in before
        assert {k: v for k, v in stage.items() if k != "opening"} == before, stage_id
    saved = sorted((folder / "unmeasured").glob("*.xml"))
    assert len(saved) == len(compiled) + 1
    for path in saved:
        assert (folder / "new" / path.name).read_bytes() == path.read_bytes(), path.name


def test_fingerprint_reads_opening_config_but_not_estimates(tmp_path):
    def fingerprint(spec):
        path = tmp_path / "spec.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        return subprocess.check_output([str(ROOT / "tools" / "fingerprint.py"), str(path)], text=True)

    spec = copy.deepcopy(SAMPLE)
    plain = fingerprint(spec)
    spec["stages"][0]["estimates"] = {"hit": {"value": 1, "source": "a test"}}
    assert fingerprint(spec) == plain
    spec["stages"][0]["opening_config"] = {"multiplierWitheredStackCount": 10}
    assert fingerprint(spec) != plain


def compiler_source():
    return (ROOT / "tools" / "pob" / "compile.lua").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMED_DEBUFFS)
def test_named_debuffs_are_cleared(name):
    cleared = compiler_source().split("local OPENING_CLEARED = {", 1)[1].split("}", 1)[0]
    assert f"{name} = true" in cleared


def test_attribute_ties_are_broken_in_a_fixed_order():
    assert "pairs(need)" not in compiler_source().replace("ipairs(", "")


def test_config_is_restored_when_the_measurement_fails(folder, compiled):
    """The stage file is saved after a failed stage too: it must not keep the opening enemy."""
    line = "local minion = output.Minion or {}"
    source = compiler_source()
    assert source.count(line) == 1
    script = folder / "compile_failing.lua"
    script.write_text(source.replace(line, line + '\n\t\terror("measurement failed on purpose")'), encoding="utf-8")
    out = folder / "failing"
    out.mkdir()
    result = compile_spec([str(ROOT / "tools" / "pob" / "run.sh"), str(script)], folder / "opening.json", out)
    assert result["ok"] is False
    for stage in result["stages"]:
        assert any("measurement failed on purpose" in e for e in stage["errors"]), stage["errors"]
    for stage_id in compiled:
        name = f"opening.{stage_id}.xml"
        assert (out / name).read_bytes() == (folder / "new" / name).read_bytes(), name
