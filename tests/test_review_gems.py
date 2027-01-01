"""design/review.py must report gem setups that the game does not allow."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LUA = '''
skills["A"] = {
\tname = "Expand",
\tgemFamily = { "Area", },
}
skills["B"] = {
\tname = "Magnified Area II",
\tgemFamily = { "Area", },
}
skills["C"] = {
\tname = "Heft",
\tgemFamily = { "Heft", },
}
'''


def report(tmp_path, skills):
    data = tmp_path / ".cache/pob/repo/src/Data/Skills"
    data.mkdir(parents=True)
    (data / "sup_str.lua").write_text(LUA)
    (tmp_path / "builds").mkdir()
    spec = {"stages": [{"id": "act1", "level": 15, "skills": skills}]}
    (tmp_path / "builds/x.json").write_text(json.dumps(spec))
    return subprocess.run([sys.executable, str(ROOT / "design/review.py"), str(tmp_path), "x"],
                          capture_output=True, text=True, check=True).stdout


def test_two_supports_of_one_category(tmp_path):
    out = report(tmp_path, [{"gem": "Detonate Dead", "supports": ["Expand", "Heft", "Magnified Area II"]}])
    assert "act1: Detonate Dead: Expand and Magnified Area II cannot share a skill (Area)" in out


def test_same_skill_gem_twice(tmp_path):
    out = report(tmp_path, [{"gem": "Detonate Dead", "supports": ["Expand"]},
                            {"gem": "Detonate Dead", "supports": ["Heft"]}])
    assert "act1: Detonate Dead is socketed twice" in out


def test_legal_setup_and_calc_only_copy(tmp_path):
    out = report(tmp_path, [{"gem": "Detonate Dead", "supports": ["Expand", "Heft"]},
                            {"gem": "Detonate Dead", "supports": ["Heft"], "calc_only": True}])
    assert "cannot share a skill" not in out and "socketed twice" not in out
