"""The kill figure in the stats note of the level 90 stage. Nothing is compiled.

Run with `pytest tests/test_page_hit.py`.
"""
import html
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build_site  # noqa: E402

KILLS = "Kills a normal Tier 15 monster"


def note(estimates=None, stage="maps-late", compiled_opening=True, **hit):
    """The text of the stats note for a stage with this opening hit and these estimates."""
    compiled = {"id": stage, "level": 90, "stats": {}, "main_skill": "Firestorm"}
    if compiled_opening:
        compiled["opening"] = {"enemy_level": 79, "enemy_life": 24852, "average": 0, "speed": 0, "dot": 0,
                               "minion_average": 0, "minion_speed": 0, "minion_dot": 0, **hit}
    authored = {"id": stage}
    if estimates is not None:
        authored["estimates"] = {name: {"value": value, "source": source}
                                 for name, (value, source) in estimates.items()}
    block = build_site.stats_block(compiled, authored)
    return re.search(r'<p class="stats-note">(.*?)</p>', block).group(1)


def test_big_hit():
    text = note(average=45000, speed=1)
    assert f"{KILLS} in one hit (about 45,000 against 24,852 life)" in text
    assert "(estimate)" not in text


def test_big_hit_of_a_minion():
    assert f"{KILLS} in one hit (about 45,000 against 24,852 life)" in note(minion_average=45000, minion_speed=1)


def test_fast_hits():
    # Two hits, 0.2 seconds apart.
    text = note(average=13000, speed=5)
    assert f"{KILLS} in about 0.2 seconds" in text
    assert "(estimate)" not in text


def test_time_at_the_limit_is_not_rounded_away():
    assert f"{KILLS} in about 0.25 seconds" in note(average=13000, speed=4)


def test_tiny_time_reads_as_a_sentence():
    # Two hits, 0.001 seconds apart, and an estimate of zero.
    assert f"{KILLS} in less than 0.01 seconds." in note(average=13000, speed=1000)
    assert f"{KILLS} in less than 0.01 seconds (estimate)." in note({"kill_time": (0, "gem text")})


def test_estimated_hit():
    text = note({"hit": (45000, "gem text")})
    assert f"{KILLS} in one hit (about 45,000 against 24,852 life) (estimate)" in text


def test_estimated_time():
    text = note({"kill_time": (0.2, "gem text")}, average=100, speed=1)
    assert f"{KILLS} in about 0.2 seconds (estimate)" in text


def test_estimated_hit_is_ignored_beside_a_computed_one():
    text = note({"hit": (45000, "gem text")}, average=13000, speed=1)
    assert KILLS not in text and "45,000" not in text


def test_computed_route_comes_before_the_estimate():
    text = note({"kill_time": (0.1, "gem text")}, average=45000, speed=1)
    assert "in one hit" in text and "(estimate)" not in text


def test_estimate_without_a_source_is_not_shown():
    text = note({"kill_time": (0.1, " ")}, average=13000, speed=1)
    assert KILLS not in text and "(estimate)" not in text


def test_slow_build_gets_a_plain_time():
    # Two hits, 1.6 seconds apart.
    text = note(average=13000, speed=0.625)
    assert "On its own, the main skill takes about 1.6 seconds to kill a normal Tier 15 monster" in text
    assert KILLS not in text and "(estimate)" not in text


def test_slow_minion_is_named_as_one_minion():
    text = note(minion_average=57.04, minion_speed=1.43)
    assert "On its own, one minion of the main skill takes about 304 seconds to kill a normal Tier 15 monster" in text


def test_slow_estimate():
    text = note({"kill_time": (0.6, "gem text")}, average=100, speed=1)
    assert "takes about 0.6 seconds to kill a normal Tier 15 monster (estimate)" in text
    assert KILLS not in text


@pytest.mark.parametrize("hit", [{}, {"dot": 500000}, {"average": 13000}])
def test_no_reliable_figure(hit):
    # Damage over time is counted at full stacks, so it never supports a claim on its own.
    text = note(**hit)
    assert "no reliable figure for how fast" in text
    assert KILLS not in text and "inf" not in text


def test_absent_without_opening():
    assert "Tier 15 monster" not in note({"kill_time": (0.1, "gem text")}, compiled_opening=False)


@pytest.mark.parametrize("stage", ["act6", "maps-early"])
def test_absent_on_other_stages(stage):
    assert "Tier 15 monster" not in note(stage=stage, average=45000, speed=1)


# ---------- boss damage ----------

def boss_note(estimates=None, stage="maps-late"):
    compiled = {"id": stage, "level": 90, "main_skill": "Shrapnel Trap",
                "stats": {"TotalDPS": 900000}, "minion": {"TotalDPS": 70000}}
    block = build_site.stats_block(compiled, {"id": stage, "estimates": estimates or {}})
    return html.unescape(re.search(r'<p class="stats-note">(.*?)</p>', block).group(1))


@pytest.mark.parametrize("stage", ["act4", "act6", "maps-late"])
def test_boss_estimate_replaces_the_computed_damage(stage):
    text = boss_note({"boss_dps": {"value": 120000, "source": "gem text"}}, stage)
    assert "about 120,000 damage per second against a pinnacle boss (estimate)" in text
    assert "900,000" not in text and "70,000" not in text and "covers one skill" not in text


@pytest.mark.parametrize("estimates", [None, {"boss_dps": {"value": 120000, "source": ""}},
                                       {"hit": {"value": 45000, "source": "gem text"}}])
def test_computed_boss_damage_stays_without_a_valid_estimate(estimates):
    assert boss_note(estimates).endswith(
        " Its damage estimate (Shrapnel Trap: about 900,000 damage per second against a pinnacle boss; "
        "each minion of the main skill: about 70,000 damage per second) covers one skill only, under the conditions "
        "in this stage's notes; it can be higher or lower in play.")


def test_disabled_skill_is_not_called_optional():
    authored = {"skills": [{"gem": "Despair", "level": 20, "enabled": False, "note": "Press it on bosses."}]}
    compiled = {"skills": [{"enabled": False, "gems": [{"name": "Despair", "level": 20}]}]}
    text = build_site.skills_table(authored, compiled)
    assert "(not in the computed numbers)" in text and "optional" not in text


def computed_note(stats, minion=None):
    compiled = {"id": "maps-late", "level": 90, "main_skill": "Leap", "stats": stats, "minion": minion or {}}
    block = build_site.stats_block(compiled, {"id": "maps-late"})
    return html.unescape(re.search(r'<p class="stats-note">(.*?)</p>', block).group(1))


def test_one_hit_is_not_printed_as_damage_per_second():
    one_hit = {"AverageDamage": 100000, "CombinedDPS": 100000, "TotalDPS": 10000}
    assert "Leap: about 10,000 damage per second" in computed_note(one_hit)
    assert "100,000" not in computed_note(one_hit)
    assert "each minion of the main skill: about 10,000" in computed_note({}, one_hit)
    text = computed_note({**one_hit, "TotalDot": 500, "BleedDPS": 2000})
    assert "about 10,000 damage per second from hits" in text and "2,000 per second from bleeding" in text
    assert "500 per second from damage over time" in text and "100,000" not in text


def test_delayed_hit_is_not_claimed_as_a_kill():
    compiled = {"id": "maps-late", "level": 90, "stats": {}, "main_mode": "Aftershock",
                "opening": {"average": 60000, "speed": 1}}
    text = build_site.kill_note(compiled, {"id": "maps-late"})
    assert "no reliable figure" in text and "Kills" not in text
    slow = {"id": "maps-late", "estimates": {"kill_time": {"value": 2.4, "source": "the gem"}}}
    assert "takes about 2.4 seconds" in build_site.kill_note(compiled, slow)
