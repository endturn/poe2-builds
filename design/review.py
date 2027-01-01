#!/usr/bin/env python3
"""Reviewer's checklist for one build: review.py <repo root> <slug>

Prints what a reviewer would otherwise have to dig out by hand: missing or placeholder
text, item rule counts, sockets and Spirit per stage, and figures quoted in the text that
are not in the compiled result. It judges nothing about game mechanics.
"""
import json
import re
import sys
from pathlib import Path

root, slug = Path(sys.argv[1]), sys.argv[2]
spec = json.loads((root / "builds" / f"{slug}.json").read_text())
res_path = root / "out" / slug / f"{slug}.json"
res = json.loads(res_path.read_text()) if res_path.exists() else None

PLACEHOLDER = {"", "x", "todo", "tbd", "..."}
MOD_LIMIT = {"act1": 3, "act2": 3, "act3": 3, "act4": 3, "act5": 3, "act6": 3, "maps-early": 4, "maps-late": 5}


def empty(v):
    if v is None:
        return True
    if isinstance(v, str):
        return v.strip().lower() in PLACEHOLDER
    if isinstance(v, (list, dict)):
        return len(v) == 0 or all(empty(x) for x in (v.values() if isinstance(v, dict) else v))
    return False


def texts(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for x in v:
            yield from texts(x)
    elif isinstance(v, dict):
        for x in v.values():
            yield from texts(x)


def support_categories(data):
    """Each support gem's categories, from Path of Building's data. A skill takes one per category."""
    found = {}
    for path in sorted(data.glob("sup_*.lua")):
        for block in re.split(r'\nskills\["', path.read_text(encoding="utf-8"))[1:]:
            name = re.search(r'\n\tname = "([^"]+)"', block)
            family = re.search(r"\n\tgemFamily = \{(.*?)\}", block)
            if name and family:
                found.setdefault(name[1], set()).update(re.findall(r'"([^"]+)"', family[1]))
    return found


def gem_rules(stage, categories):
    """Two game rules the compiler does not check (Path of Building drops a support silently)."""
    gems = []
    for skill in stage.get("skills") or []:
        if skill.get("calc_only"):
            continue
        supports = [x for x in skill.get("supports") or [] if isinstance(x, str)]
        for i, one in enumerate(supports):
            for other in supports[i + 1:]:
                shared = categories.get(one, set()) & categories.get(other, set())
                if shared or one == other:
                    yield f"{skill.get('gem') or skill.get('granted')}: {one} and {other} cannot share a skill ({', '.join(sorted(shared)) or 'same gem'})"
        if skill.get("gem"):
            gems.append(skill["gem"])
    for gem in sorted({g for g in gems if gems.count(g) > 1}):
        yield f"{gem} is socketed twice; the game allows one copy of a skill gem (patch 0.3.0)"


CATEGORIES = support_categories(root / ".cache/pob/repo/src/Data/Skills")
problems = []
if not CATEGORIES:
    problems.append("no support gem data under .cache/pob: gem rules not checked")
print(f"== {slug}: {spec.get('name')} ({spec.get('class')} / {spec.get('ascendancy')})")
print("tagline:", spec.get("tagline"))
print("buttons:", json.dumps(spec.get("buttons"), ensure_ascii=False))

TOP = ["tagline", "buttons", "summary", "how_it_works", "strengths", "weaknesses", "originality",
       "evidence", "verify_in_game", "guild_handoffs", "crafting", "endgame"]
for f in TOP:
    if f not in spec or empty(spec[f]):
        problems.append(f"top-level field missing or placeholder: {f}")
for f in ("maps", "bosses", "maps_detail", "bosses_detail"):
    if empty((spec.get("buttons") or {}).get(f)):
        problems.append(f"buttons.{f} missing")
for f in ("atlas", "upgrades", "pinnacle"):
    if empty((spec.get("endgame") or {}).get(f)):
        problems.append(f"endgame.{f} missing")
for i, v in enumerate(spec.get("verify_in_game") or []):
    for f in ("claim", "status", "if_false"):
        if empty(v.get(f)):
            problems.append(f"verify_in_game[{i}].{f} missing")
print("verify_in_game:", [(v.get("status"), v.get("claim", "")[:70]) for v in spec.get("verify_in_game") or []])

stage_ids = [s["id"] for s in spec["stages"]]
if stage_ids != list(MOD_LIMIT):
    problems.append(f"stage ids are {stage_ids}")

res_stages = {s["id"]: s for s in (res or {}).get("stages", [])}
all_numbers = set()
for st in spec["stages"]:
    sid = st["id"]
    for f in ("goal", "passive_notes", "gear_priorities", "notes"):
        if empty(st.get(f)):
            problems.append(f"{sid}: {f} missing")
    rs = res_stages.get(sid)
    line = f"-- {sid} L{st.get('level')}"
    if rs:
        s = rs["stats"]
        p = rs["points"]
        line += (f"  pts {p['used']}/{p['available']} asc {p['ascendancy_used']}/{p['ascendancy_available']}"
                 f"  Life {s.get('Life')} ES {s.get('EnergyShield')} Mana {s.get('Mana')}"
                 f"  Spirit {s.get('Spirit')} free {s.get('SpiritUnreserved')}"
                 f"  Res {s.get('FireResist')}/{s.get('ColdResist')}/{s.get('LightningResist')}/{s.get('ChaosResist')}"
                 f"  Arm {s.get('Armour')} Eva {s.get('Evasion')} Blk {s.get('EffectiveBlockChance')}"
                 f"  EHP {round(s.get('TotalEHP') or 0)}  main {rs.get('main_skill')}"
                 f"  DPS {round(s.get('CombinedDPS') or 0)} full {round(s.get('FullDPS') or 0)}")
        if rs.get("minion"):
            line += f"  minion DPS {round(rs['minion'].get('CombinedDPS') or 0)} life {rs['minion'].get('Life')}"
        for k, v in list(s.items()) + list((rs.get("minion") or {}).items()):
            if isinstance(v, (int, float)):
                all_numbers.add(round(v))
        for e in rs.get("errors", []):
            problems.append(f"{sid}: compile ERROR {e}")
        for w in rs.get("warnings", []):
            print("     warn:", w)
        if p["used"] != p["available"]:
            problems.append(f"{sid}: passive points {p['used']}/{p['available']}")
        if p["ascendancy_used"] != p["ascendancy_available"]:
            problems.append(f"{sid}: ascendancy points {p['ascendancy_used']}/{p['ascendancy_available']}")
    print(line)
    problems += [f"{sid}: {text}" for text in gem_rules(st, CATEGORIES)]
    for sk in st.get("skills", []):
        name = sk.get("gem") or ("granted:" + sk.get("granted", "?"))
        sups = [(x if isinstance(x, str) else x.get("gem")) for x in sk.get("supports", [])]
        flags = "".join(f" [{f}]" for f in ("main", "full_dps", "calc_only") if sk.get(f))
        if sk.get("enabled") is False:
            flags += " [disabled]"
        print(f"     {name} L{sk.get('level')} {sups}{flags}")
        if empty(sk.get("note")) and not sk.get("calc_only"):
            problems.append(f"{sid}: skill {name} has no note")
        if sk.get("level", 0) and isinstance(sk.get("level"), int) and sk["level"] > 20:
            problems.append(f"{sid}: skill {name} level {sk['level']}")
    for g in st.get("gear", []):
        lines = g.get("item", "").split("\n")
        rarity = lines[0].replace("Rarity:", "").strip().upper() if lines else "?"
        body = lines[1:]
        if rarity in ("RARE", "UNIQUE"):
            body = body[2:]
        else:
            body = body[1:]
        mods = []
        implicits = 0
        for ln in body:
            if ln.startswith("Item Level:") or ln.startswith("Quality:") or ln.startswith("Sockets:") or ln.startswith("Rune:"):
                continue
            m = re.match(r"Implicits:\s*(\d+)", ln)
            if m:
                implicits = int(m.group(1))
                continue
            if implicits > 0:
                implicits -= 1
                continue
            if ln.strip():
                mods.append(ln)
        slot = g.get("slot")
        if empty(g.get("advice")):
            problems.append(f"{sid}: gear {slot} has no advice")
        if slot.startswith("Flask") or slot.startswith("Charm"):
            continue
        if rarity == "UNIQUE":
            problems.append(f"{sid}: UNIQUE in main path: {slot} {lines[1] if len(lines) > 1 else ''}")
        elif rarity == "MAGIC" and len(mods) > 2:
            problems.append(f"{sid}: MAGIC {slot} has {len(mods)} modifiers: {mods}")
        elif rarity == "RARE" and len(mods) > 6:
            problems.append(f"{sid}: RARE {slot} has {len(mods)} modifiers")
        elif rarity == "RARE" and len(mods) > MOD_LIMIT.get(sid, 5):
            problems.append(f"{sid}: RARE {slot} has {len(mods)} modifiers (limit {MOD_LIMIT.get(sid)}): {mods}")
        elif rarity == "NORMAL" and mods and not slot.startswith("Jewel"):
            problems.append(f"{sid}: NORMAL {slot} has modifier lines: {mods}")

# Figures in the text that the compiled result does not contain (within 1%).
quoted = {}
for t in texts({k: v for k, v in spec.items() if k != "stages"}):
    for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d{4,})(?![\w%])", t):
        quoted.setdefault(int(m.group(1).replace(",", "")), t)
for st in spec["stages"]:
    for f in ("goal", "passive_notes", "gear_priorities", "notes"):
        for t in texts(st.get(f)):
            for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d{4,})(?![\w%])", t):
                quoted.setdefault(int(m.group(1).replace(",", "")), t)
    for sk in st.get("skills", []):
        for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d{4,})(?![\w%])", sk.get("note") or ""):
            quoted.setdefault(int(m.group(1).replace(",", "")), sk["note"])
unmatched = []
for n, t in sorted(quoted.items()):
    if not any(abs(n - a) <= max(1, 0.01 * abs(a)) for a in all_numbers):
        i = t.find(f"{n:,}")
        if i < 0:
            i = max(0, t.find(str(n)))
        unmatched.append((n, t[max(0, i - 90): i + 60].replace("\n", " ")))
print(f"\nFigures of 4+ digits quoted in the text but not in the compiled stats ({len(unmatched)}):")
for n, ctx in unmatched:
    print(f"   {n:>8,}  …{ctx}…")

print(f"\nPROBLEMS ({len(problems)}):")
for p in problems:
    print("  -", p)
