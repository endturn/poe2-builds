#!/usr/bin/env python3
"""Prints a fingerprint of everything tools/compile reads for one build spec.

tools/compile stores it next to the compiled result and skips the compile while it
stays the same. Guide text the compiler ignores is left out, so editing a summary or a
stage note does not cause a recompile. Gear advice is kept: the compiler writes it into
the Path of Building file as item notes.

Usage: tools/fingerprint.py <path/to/spec.json>
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POB_HOME = Path(os.environ.get("POB_HOME", ROOT / ".cache" / "pob"))

# Text fields that only the site generator reads.
TOP_TEXT = {
    "tagline", "buttons", "summary", "how_it_works", "strengths", "weaknesses", "originality",
    "evidence", "verify_in_game", "guild_handoffs", "crafting", "endgame",
}
STAGE_TEXT = {"goal", "passive_notes", "gear_priorities", "notes", "estimates"}
SKILL_TEXT = {"note", "calc_only"}

# The compiler itself: a change to any of these makes every saved result stale.
COMPILER_FILES = [
    ROOT / "tools" / "pob" / "compile.lua",
    ROOT / "tools" / "pob" / "lib.lua",
    ROOT / "tools" / "pob" / "headless.lua",
    POB_HOME / "repo" / "manifest.xml",
]


def mechanical(spec):
    """The spec without the text the compiler does not read."""
    kept = {k: v for k, v in spec.items() if k not in TOP_TEXT and not k.startswith("_")}
    stages = []
    for stage in spec.get("stages", []):
        stage = {k: v for k, v in stage.items() if k not in STAGE_TEXT}
        stage["skills"] = [
            {k: v for k, v in skill.items() if k not in SKILL_TEXT} if isinstance(skill, dict) else skill
            for skill in stage.get("skills", [])
        ]
        stages.append(stage)
    kept["stages"] = stages
    return kept


def fingerprint(spec_path):
    digest = hashlib.sha256()
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    digest.update(json.dumps(mechanical(spec), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for path in COMPILER_FILES:
        digest.update(b"\0" + path.name.encode("utf-8") + b"\0")
        if path.exists():
            digest.update(path.read_bytes())
    return digest.hexdigest()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(fingerprint(sys.argv[1]))
