#!/usr/bin/env python3
"""Builds the static site in docs/ from the build specs in builds/.

For every builds/<slug>.json it compiles the spec with headless Path of Building
(tools/compile, which reuses its saved result for a build that has not changed), then writes:
  docs/builds/<slug>.html            the guide page
  docs/downloads/<slug>.build        in-game Build Planner file with the whole leveling path
  docs/downloads/<slug>-endgame.build  the final tree, skills and gear only
  docs/downloads/<slug>.pob.txt      Path of Building import code holding every stage
and docs/index.html, plus the shared assets.

Usage: tools/build_site.py [--no-compile] [--allow-errors] [--verify] [slug ...]

--no-compile    reuse the compiled results in out/ where they exist
--allow-errors  write pages for builds whose compile reported errors
--verify        load every generated file back into Path of Building and compare
"""
import base64
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

from check_targets import (HIT_TARGET, KILL_STAGE, NORMAL_LIFE, NORMAL_SECONDS, best_seconds,
                           damage_per_second, delayed_mode, opening_routes, read_estimates)

ROOT = Path(__file__).resolve().parent.parent
# SITE_BUILDS / SITE_OUT / SITE_DOCS let a preview run use other folders.
BUILDS = Path(os.environ.get("SITE_BUILDS", ROOT / "builds"))
OUT = Path(os.environ.get("SITE_OUT", ROOT / "out"))
DOCS = Path(os.environ.get("SITE_DOCS", ROOT / "docs"))
SITE = ROOT / "tools" / "site"

SITE_TITLE = "Low-button builds"
GAME_VERSION = "1.0.1"

QUEST_POINT_LEVELS = [8, 13, 22, 29, 36, 43, 48, 52, 56, 59, 62, 64]
ASCENDANCY_LEVELS = [22, 22, 38, 38, 65, 65, 75, 75]

ROSTER = [
    ("Warrior", ["Titan", "Warbringer", "Smith of Kitava"]),
    ("Duelist", ["Knight", "Master at Arms"]),
    ("Mercenary", ["Tactician", "Witchhunter", "Gemling Legionnaire"]),
    ("Ranger", ["Deadeye", "Pathfinder"]),
    ("Huntress", ["Amazon", "Spirit Walker", "Ritualist"]),
    ("Shadow", ["Assassin", "Infiltrator"]),
    ("Monk", ["Martial Artist", "Invoker", "Acolyte of Chayula"]),
    ("Sorceress", ["Stormweaver", "Chronomancer", "Disciple of Varashta"]),
    ("Witch", ["Infernalist", "Blood Mage", "Lich"]),
    ("Druid", ["Oracle", "Shaman"]),
]

STAT_ROWS = [
    ("Life", "Life"), ("EnergyShield", "Energy shield"), ("Mana", "Mana"),
    ("Spirit", "Spirit"), ("SpiritUnreserved", "Spirit left over"),
    ("Str", "Strength"), ("Dex", "Dexterity"), ("Int", "Intelligence"),
    ("FireResist", "Fire resistance"), ("ColdResist", "Cold resistance"),
    ("LightningResist", "Lightning resistance"), ("ChaosResist", "Chaos resistance"),
    ("Armour", "Armour"), ("Evasion", "Evasion"), ("EffectiveBlockChance", "Block chance"),
]
PERCENT_STATS = {"FireResist", "ColdResist", "LightningResist", "ChaosResist", "EffectiveBlockChance"}


def esc(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def points_at_level(level):
    return level - 1 + 2 * sum(1 for q in QUEST_POINT_LEVELS if level >= q)


GRANTED_POINTS = re.compile(r"Grants (\d+) Passive Skill Points?")


def allocation_levels(result, node_index):
    """The level at which each passive is taken, following the allocation order.

    Ascendancy passives come at the levels of the trials. An option picked on a passive that
    offers several (choice_of) comes with that passive. Passive points that an ascendancy
    passive grants are there to spend from its level on."""
    order = [n for n in result.get("allocation_order", [])
             if node_index.get(n) and not node_index[n].get("free")]
    levels, grants = {}, []
    asc_point, last = 0, ASCENDANCY_LEVELS[0]
    for node_id in order:
        node = node_index[node_id]
        if not node.get("ascendancy"):
            continue
        if node.get("choice_of"):
            level = last
        else:
            level = ASCENDANCY_LEVELS[min(asc_point, len(ASCENDANCY_LEVELS) - 1)]
            if not node.get("no_cost"):
                asc_point += 1
        levels[node_id] = last = level
        for stat in node.get("stats") or []:
            found = GRANTED_POINTS.search(stat)
            if found:
                grants.append((level, int(found.group(1))))
    point = 0
    for node_id in order:
        if node_index[node_id].get("ascendancy"):
            continue
        point += 1
        levels[node_id] = next(
            (level for level in range(1, 101)
             if points_at_level(level) + sum(n for at, n in grants if at <= level) >= point), 100)
    return levels


def pob_code(xml_text):
    packed = zlib.compress(xml_text.encode("utf-8"), 9)
    return base64.b64encode(packed).decode("ascii").replace("+", "-").replace("/", "_")


def strip_markup(text):
    return re.sub(r"[{}<>]", "", str(text))


# ---------- key caps ----------

def parse_buttons(text):
    """'0' -> (0, 0); '1-2' -> (1, 2); '0–1' -> (0, 1)."""
    numbers = [int(n) for n in re.findall(r"\d+", str(text or ""))]
    if not numbers:
        return 0, 0
    return min(numbers), max(numbers)


def keys_html(text, big=False):
    low, high = parse_buttons(text)
    caps = []
    total = max(high, 1)
    for i in range(total):
        if i < low:
            caps.append('<span class="key on"></span>')
        elif i < high:
            caps.append('<span class="key maybe"></span>')
        else:
            caps.append('<span class="key"></span>')
    label = "no buttons" if high == 0 else (f"{low} button" + ("" if low == 1 else "s") if low == high else f"{low} to {high} buttons")
    cls = "keys keys-big" if big else "keys"
    return f'<span class="{cls}" role="img" aria-label="{esc(label)}">{"".join(caps)}</span>', label


# ---------- items ----------

def parse_item(raw):
    lines = [re.sub(r"\{[^}]*\}", "", line).strip() for line in str(raw or "").split("\n")]
    lines = [line for line in lines if line]
    rarity = "normal"
    if lines and lines[0].lower().startswith("rarity:"):
        rarity = lines.pop(0).split(":", 1)[1].strip().lower()
    name, base = None, None
    if rarity in ("rare", "unique") and len(lines) >= 2:
        name, base = lines[0], lines[1]
        lines = lines[2:]
    elif lines:
        base = lines[0]
        lines = lines[1:]
    mods, implicits, pending = [], [], 0
    skip = ("item level:", "quality:", "levelreq:", "sockets:", "unique id:", "version:", "selected version:",
            "base variant:", "selected base variant:", "armour:", "evasion:", "energy shield:", "spirit:", "rune:")
    for line in lines:
        low = line.lower()
        if low.startswith("implicits:"):
            pending = int(re.findall(r"\d+", line)[0]) if re.findall(r"\d+", line) else 0
            continue
        if low.startswith(skip):
            continue
        if pending > 0:
            implicits.append(line)
            pending -= 1
        else:
            mods.append(line)
    return {"rarity": rarity, "name": name, "base": base, "mods": mods, "implicits": implicits}


def item_card(gear):
    item = parse_item(gear.get("item")) if gear.get("item") else None
    advice = gear.get("advice") or gear.get("note") or ""
    parts = [f'<div class="gear-item {esc(item["rarity"]) if item else ""}">', f'<span class="slot">{esc(gear.get("slot"))}</span>']
    if item:
        title = item["base"] if not item["name"] else f'{item["name"]}, {item["base"]}'
        if item["rarity"] == "rare":
            title = item["base"]
        parts.append(f'<span class="base">{esc(title)}</span>')
        if item["implicits"] or item["mods"]:
            parts.append("<ul>")
            parts += [f'<li class="implicit">{esc(line)}</li>' for line in item["implicits"]]
            parts += [f"<li>{esc(line)}</li>" for line in item["mods"]]
            parts.append("</ul>")
    if advice:
        parts.append(f"<p>{esc(advice)}</p>")
    parts.append("</div>")
    return "".join(parts)


def item_planner_text(gear):
    item = parse_item(gear.get("item")) if gear.get("item") else None
    lines = []
    if item:
        colour = {"unique": "unique", "rare": "yellow", "magic": "blue"}.get(item["rarity"], "white")
        title = item["base"] if item["rarity"] != "unique" else f'{item["name"]}, {item["base"]}'
        lines.append("<%s>{<b>{%s}}" % (colour, strip_markup(title)))
        lines += ["<grey>{%s}" % strip_markup(line) for line in item["implicits"] + item["mods"]]
    advice = gear.get("advice") or gear.get("note")
    if advice:
        if lines:
            lines.append("")
        lines.append(strip_markup(advice))
    return "\n".join(lines)


# ---------- .build files ----------

def stage_ranges(stages):
    ranges, start = [], 1
    for i, stage in enumerate(stages):
        end = 100 if i == len(stages) - 1 else stage["level"]
        ranges.append((start, end))
        start = stage["level"] + 1
    return ranges


def ascendancy_internal_id(xml_text):
    match = re.search(r'ascendancyInternalId="([^"]*)"', xml_text or "")
    return match.group(1) if match and match.group(1) else None


def merge_runs(entries):
    """entries: list of (key, start, end, payload) in stage order -> merge adjacent equal keys."""
    runs = []
    for key, start, end, payload in entries:
        for run in runs:
            if run["key"] == key and run["end"] + 1 == start:
                run["end"] = end
                run["payload"] = payload
                break
        else:
            runs.append({"key": key, "start": start, "end": end, "payload": payload})
    return runs


def calc_only_names(authored_stage):
    """Skills listed only so Path of Building prints their numbers: never shown to the player."""
    return {(s.get("gem") or s.get("granted") or "").lower()
            for s in authored_stage.get("skills", []) if s.get("calc_only")}


def skill_entries(spec, result, only_last=False):
    ranges = stage_ranges(result["stages"])
    collected = []
    indices = [len(result["stages"]) - 1] if only_last else range(len(result["stages"]))
    for i in indices:
        stage, authored = result["stages"][i], spec["stages"][i]
        notes = {}
        for skill in authored.get("skills", []):
            notes[(skill.get("gem") or skill.get("granted") or "").lower()] = skill.get("note")
        hidden = calc_only_names(authored)
        for group in stage.get("skills", []):
            gems = [g for g in group.get("gems", []) if g.get("name")]
            if not gems or (not group.get("enabled", True) and gems[0]["name"].lower() in hidden):
                continue
            active = gems[0]
            if not active.get("game_id") or active.get("from_tree") or active.get("from_item") or group.get("source"):
                continue
            supports = [g for g in gems[1:] if g.get("game_id") and g.get("support")]
            start, end = (0, 100) if only_last else ranges[i]
            collected.append((active["game_id"], start, end, {
                "level": active.get("level"), "note": notes.get(active["name"].lower()),
                "supports": [s["game_id"] for s in supports], "stage": i,
            }))
    out = []
    for run in merge_runs(collected):
        payload = run["payload"]
        entry = {"id": run["key"]}
        if not only_last:
            entry["level_interval"] = [run["start"], run["end"]]
        text = f'Level {payload["level"]}' if payload.get("level") else ""
        if payload.get("note"):
            text = (text + ". " if text else "") + strip_markup(payload["note"])
        if text:
            entry["additional_text"] = text
        # supports: interval per support across the stages of this run
        support_runs = merge_runs([
            (sid, s, e, None)
            for (gid, s, e, p) in collected if gid == run["key"] and s >= run["start"] and e <= run["end"]
            for sid in p["supports"]
        ])
        supports = []
        for srun in support_runs:
            if only_last:
                supports.append(srun["key"])
            else:
                supports.append({"id": srun["key"], "level_interval": [srun["start"], srun["end"]]})
        if supports:
            entry["support_skills"] = supports
        out.append(entry)
    return out


def planner_file(spec, result, node_index, only_last=False):
    stages = result["stages"]
    final = stages[-1]
    data = {
        "name": spec.get("name", spec["slug"]) + ("" if not only_last else " (endgame)"),
        "author": SITE_TITLE,
        "description": strip_markup(spec.get("tagline", "")),
    }
    internal = result.get("_ascendancy_internal")
    if internal:
        data["ascendancy"] = internal
    passives = []
    levels = allocation_levels(result, node_index)
    for node_id in result.get("allocation_order", []):
        node = node_index.get(node_id)
        if not node or node.get("free") or not node.get("string_id"):
            continue
        entry = {"id": node["string_id"], "weapon_set": 0}
        level = levels[node_id]
        if not only_last:
            entry["level_interval"] = [level, 100]
        if node.get("attribute"):
            entry["additional_text"] = "Allocate " + node["name"]
        passives.append(entry)
    data["passives"] = passives
    data["skills"] = skill_entries(spec, result, only_last)
    slots = []
    ranges = stage_ranges(stages)
    collected = []
    indices = [len(stages) - 1] if only_last else range(len(stages))
    for i in indices:
        authored = spec["stages"][i]
        compiled = {item.get("slot"): item for item in stages[i].get("items", [])}
        for gear in authored.get("gear", []):
            info = compiled.get(gear.get("slot")) or {}
            if not info.get("inventory_id"):
                continue
            text = item_planner_text(gear)
            if not text:
                continue
            start, end = (0, 100) if only_last else ranges[i]
            collected.append(((info["inventory_id"], info.get("slot_x") or 0, text), start, end, None))
    for run in merge_runs(collected):
        inventory_id, slot_x, text = run["key"]
        entry = {"inventory_id": inventory_id, "additional_text": text}
        if slot_x:
            entry["slot_x"] = slot_x
        if not only_last:
            entry["level_interval"] = [run["start"], run["end"]]
        slots.append(entry)
    data["inventory_slots"] = slots
    return json.dumps(data, indent=1, ensure_ascii=False)


# ---------- page pieces ----------

def page(title, body, depth, description="", script_data=None, tree=False):
    up = "../" * depth
    scripts = ""
    if script_data is not None:
        scripts += "<script>window.BUILD = %s;</script>\n" % json.dumps(script_data, separators=(",", ":")).replace("</", "<\\/")
    if tree:
        scripts += f'<script src="{up}assets/tree-data.js"></script>\n'
    scripts += f'<script src="{up}assets/app.js"></script>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&family=Public+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<header class="site-head"><div class="wrap"><a href="{up}index.html">{esc(SITE_TITLE)}</a><span class="muted small">Path of Exile 2, patch {GAME_VERSION}</span></div></header>
{body}
<footer class="site-foot"><div class="wrap">
<p>These builds were designed from the live {GAME_VERSION} game data and checked in Path of Building for PoE 2. Nobody has play-tested them yet: each guide lists what still needs checking in game.</p>
<p>Not affiliated with Grinding Gear Games. Path of Exile is a trademark of Grinding Gear Games.</p>
</div></footer>
{scripts}
</body>
</html>
"""


def paragraphs(value):
    if not value:
        return ""
    if isinstance(value, str):
        value = [value]
    return "".join(f"<p>{esc(p)}</p>" for p in value)


def bullet_list(items, cls=""):
    if not items:
        return ""
    return f'<ul class="{cls}">' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def skill_mode(note):
    low = (note or "").lower()
    if re.search(r"\bautomatic|\bauto\b|by itself|no button|passive|always on|persistent", low):
        return '<span class="skill-auto">automatic</span>'
    if re.search(r"\bhold|\bheld\b", low):
        return '<span class="skill-held">held</span>'
    if re.search(r"\bpress|\bcast\b|\bplace|\bthrow|\buse\b", low):
        return '<span class="skill-press">pressed</span>'
    return ""


def skills_table(authored_stage, compiled_stage):
    notes, labels = {}, {}
    for skill in authored_stage.get("skills", []):
        key = (skill.get("gem") or skill.get("granted") or "").lower()
        notes[key] = skill.get("note")
        labels[key] = skill.get("label")
    rows = []
    hidden = calc_only_names(authored_stage)
    for group in compiled_stage.get("skills", []):
        gems = [g for g in group.get("gems", []) if g.get("name")]
        if not gems:
            continue
        active = gems[0]
        key = active["name"].lower()
        if key not in notes:
            continue  # generated groups the author did not list (default attack and so on)
        enabled = group.get("enabled", True)
        if not enabled and key in hidden:
            continue
        note = notes.get(key) or ""
        source = ""
        if not enabled:
            # The author kept it out of the computed numbers; an estimated boss figure may include it.
            source = ' <span class="muted small">(not in the computed numbers)</span>'
        if group.get("source") or active.get("from_tree") or active.get("from_item"):
            source = ' <span class="muted small">(granted)</span>' + source
        inside = [g for g in gems[1:] if not g.get("support")]
        supports = [g for g in gems[1:] if g.get("support")]
        detail = ""
        if inside:
            detail += '<span class="supports">Holds: ' + ", ".join(f'{esc(g["name"])} {g.get("level", "")}' for g in inside) + "</span><br>"
        if supports:
            detail += '<span class="supports">' + ", ".join(esc(g["name"]) for g in supports) + "</span>"
        level = active.get("level") if not source else (active.get("level") or "")
        rows.append(
            f'<tr><td><span class="skill-name">{esc(active["name"])}</span>{source}{skill_mode(note)}</td>'
            f'<td class="num">{esc(level)}</td><td>{detail or "<span class=muted>None</span>"}</td><td>{esc(note)}</td></tr>')
    if not rows:
        return ""
    return ('<div class="scroll-x"><table class="data"><thead><tr><th>Skill</th><th>Gem level</th><th>Supports</th><th>How you use it</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def seconds_text(seconds):
    """0.25 -> 'about 0.25', 1.55 -> 'about 1.6', 304.2 -> 'about 304'. Two decimals under a second, where the limits are."""
    if seconds < 0.01:
        return "less than 0.01"
    shown = f"{seconds:.0f}" if seconds >= 10 else f"{seconds:.1f}" if seconds >= 1 else f"{round(seconds, 2):g}"
    return f"about {shown}"


def kill_note(compiled_stage, authored_stage):
    """How fast the build kills a normal Tier 15 monster, by the route tools/check_targets.py
    uses; it says "Kills" only where that check passes. Empty for the other stages and for
    results compiled before the opening hit was measured."""
    opening = compiled_stage.get("opening")
    if compiled_stage.get("id") != KILL_STAGE or not opening:
        return ""
    estimates = read_estimates(authored_stage, [])
    if delayed_mode(compiled_stage):
        # Its computed hit lands late: only the author's kill time can say anything.
        opening, estimates = {}, {k: v for k, v in estimates.items() if k != "hit"}
    player, minion = (average for average, _, _ in opening_routes(opening))
    hit, hit_source = max(player, minion), ""
    if hit <= 0:
        # An estimated hit counts only where Path of Building computes none.
        hit, hit_source = estimates.get("hit", 0), " (estimate)"
    if hit >= HIT_TARGET:
        return f" Kills a normal Tier 15 monster in one hit (about {hit:,.0f} against {NORMAL_LIFE:,} life){hit_source}."
    seconds, estimated = best_seconds(opening, NORMAL_LIFE), estimates.get("kill_time")
    if seconds <= NORMAL_SECONDS:
        return f" Kills a normal Tier 15 monster in {seconds_text(seconds)} seconds."
    if estimated is not None:
        if estimated <= NORMAL_SECONDS:
            return f" Kills a normal Tier 15 monster in {seconds_text(estimated)} seconds (estimate)."
        return f" The build takes {seconds_text(estimated)} seconds to kill a normal Tier 15 monster (estimate)."
    if seconds == math.inf:
        return " There is no reliable figure for how fast this build kills a normal Tier 15 monster."
    # The quicker of the two is the one the seconds belong to.
    alone = {**opening, "minion_average": 0, "minion_dot": 0}
    who = "the main skill" if best_seconds(alone, NORMAL_LIFE) == seconds else "one minion of the main skill"
    return f" On its own, {who} takes {seconds_text(seconds)} seconds to kill a normal Tier 15 monster, counting hits only."


def stats_block(compiled_stage, authored_stage):
    stats = compiled_stage.get("stats", {})
    rows = []
    for key, label in STAT_ROWS:
        if key not in stats:
            continue
        value = stats[key]
        if key in ("EnergyShield", "Armour", "Evasion", "EffectiveBlockChance", "ChaosResist") and not value:
            continue
        cls = ""
        if key in ("FireResist", "ColdResist", "LightningResist") and value < 75 and compiled_stage["level"] >= 60:
            cls = ' class="low"'
        if key == "SpiritUnreserved" and value < 0:
            cls = ' class="low"'
        shown = f"{value:,.0f}" + ("%" if key in PERCENT_STATS else "")
        rows.append(f"<div><dt>{label}</dt><dd{cls}>{shown}</dd></div>")
    note = "Computed by Path of Building at this level with the gear listed below, including the act's resistance penalty."
    damage = []
    combined, hits, average = stats.get("CombinedDPS", 0), stats.get("TotalDPS", 0), stats.get("AverageDamage", 0)
    dps = damage_per_second(stats, full=False)
    mode = f' ({compiled_stage["main_mode"]})' if compiled_stage.get("main_mode") else ""
    # For some skills Path of Building reports the damage of one use as the combined figure and
    # keeps damaging ailments out of it. That is not a per-second number, so print the two parts.
    per_use = average > 0 and abs(combined - average) < 1 and abs(hits - average) > 1
    ailments = [(name, stats[key]) for key, name in (("BleedDPS", "bleeding"), ("IgniteDPS", "ignite"), ("PoisonDPS", "poison"),
                                                  ("TotalDot", "damage over time"))
                if stats.get(key, 0) > 0]
    if per_use and ailments and hits > 0 and compiled_stage.get("main_skill"):
        text = f'{compiled_stage["main_skill"]}{mode}: about {hits:,.0f} damage per second from hits'
        for name, value in ailments:
            text += f" and about {value:,.0f} per second from {name}"
        damage.append(text + " against a pinnacle boss")
    elif dps > 0 and compiled_stage.get("main_skill"):
        damage.append(f'{compiled_stage["main_skill"]}{mode}: about {dps:,.0f} damage per second against a pinnacle boss')
    minion = compiled_stage.get("minion") or {}
    minion_dps = damage_per_second(minion, full=False)
    if minion_dps > 0:
        damage.append(f"each minion of the main skill: about {minion_dps:,.0f} damage per second")
    boss_estimate = read_estimates(authored_stage, []).get("boss_dps")
    if boss_estimate is not None:
        # The author gives one where the computed figure is wrong or missing, so it stands alone.
        note += f" Boss damage: about {boss_estimate:,.0f} damage per second against a pinnacle boss (estimate)."
    elif damage:
        note += " Its damage estimate (" + "; ".join(damage) + ") covers one skill only, under the conditions in this stage's notes; it can be higher or lower in play."
    note += kill_note(compiled_stage, authored_stage)
    return f'<dl class="stats">{"".join(rows)}</dl><p class="stats-note">{esc(note)}</p>'


def passive_table(compiled_stage, node_index, levels):
    """Passives new at this stage, in order. Runs of the same attribute node are folded into one row."""
    entries = []
    for node_id in compiled_stage.get("new_nodes", []):
        node = node_index.get(node_id)
        if not node or node.get("free") or node.get("ascendancy"):
            continue
        kind = node.get("type")
        level = levels.get(node_id, "")
        if node.get("attribute"):
            last = entries[-1] if entries else None
            if last and last.get("attribute") == node.get("name"):
                last["count"] += 1
                last["to"] = level
            else:
                entries.append({"attribute": node.get("name"), "count": 1, "from": level, "to": level})
            continue
        cls = "travel" if kind == "Normal" else ("keystone" if kind == "Keystone" else "notable")
        name = "Jewel socket" if kind == "Socket" else (node.get("name") or "")
        entries.append({"cls": cls, "name": name, "stats": " / ".join(node.get("stats") or []), "from": level})
    rows = []
    for entry in entries:
        if "attribute" in entry:
            span = str(entry["from"]) if entry["from"] == entry["to"] else f'{entry["from"]} to {entry["to"]}'
            points = "" if entry["count"] == 1 else f' <span class="fx inline">{entry["count"]} points</span>'
            rows.append(f'<tr class="travel"><td class="num">{span}</td><td><span class="nm">+5 {esc(entry["attribute"])}</span>{points}</td></tr>')
        elif entry["cls"] == "travel":
            stats = f' <span class="fx inline">{esc(entry["stats"])}</span>' if entry["stats"] else ""
            rows.append(f'<tr class="travel"><td class="num">{entry["from"]}</td><td><span class="nm">{esc(entry["name"])}</span>{stats}</td></tr>')
        else:
            stats = f'<span class="fx">{esc(entry["stats"])}</span>' if entry["stats"] else ""
            rows.append(f'<tr class="{entry["cls"]}"><td class="num">{entry["from"]}</td><td><span class="nm">{esc(entry["name"])}</span>{stats}</td></tr>')
    if not rows:
        return '<p class="muted">No new passives at this stage.</p>'
    return ('<table class="data passives"><thead><tr><th>Level</th><th>Passive, in the order to take them</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table>")


def build_page(spec, result):
    slug = spec["slug"]
    stages = result["stages"]
    node_index = {}
    for stage in stages:
        for node in stage.get("nodes", []):
            node_index.setdefault(node["id"], node)
            if node.get("attribute"):
                node_index[node["id"]] = node
    # level at which each passive point is taken
    levels = allocation_levels(result, node_index)

    buttons = spec.get("buttons", {})
    maps_keys, maps_label = keys_html(buttons.get("maps"), big=True)
    boss_keys, boss_label = keys_html(buttons.get("bosses"), big=True)

    xml_all = (OUT / slug / f"{slug}.xml").read_text(encoding="utf-8") if (OUT / slug / f"{slug}.xml").exists() else ""
    result["_ascendancy_internal"] = ascendancy_internal_id(xml_all)
    code_all = pob_code(xml_all) if xml_all else ""

    downloads = DOCS / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    (downloads / f"{slug}.build").write_text(planner_file(spec, result, node_index), encoding="utf-8")
    (downloads / f"{slug}-endgame.build").write_text(planner_file(spec, result, node_index, only_last=True), encoding="utf-8")
    if code_all:
        (downloads / f"{slug}.pob.txt").write_text(code_all, encoding="utf-8")

    body = ['<main class="wrap">']
    body.append(f"""<section class="build-hero">
<div>
<p class="asc">{esc(spec.get("class"))}, {esc(spec.get("ascendancy"))}</p>
<h1>{esc(spec.get("name"))}</h1>
<p class="tag">{esc(spec.get("tagline"))}</p>
<div class="actions">
<a class="btn" href="../downloads/{slug}.build" download>Download the .build file</a>
<button class="btn quiet" type="button" data-copy="code-all">Copy the Path of Building code</button>
<a class="btn quiet" href="#stages">Go to the leveling path</a>
</div>
</div>
<div class="button-card">
<div class="keyline">{maps_keys}<b>Maps: {esc(maps_label)}</b></div>
<p>{esc(buttons.get("maps_detail"))}</p>
<div class="keyline">{boss_keys}<b>Bosses: {esc(boss_label)}</b></div>
<p>{esc(buttons.get("bosses_detail"))}</p>
</div>
</section>
<pre id="code-all" hidden>{esc(code_all)}</pre>""")

    body.append('<section id="overview">')
    body.append(paragraphs(spec.get("summary")))
    if spec.get("how_it_works"):
        body.append("<h2>How it works</h2><dl class=\"mech\">")
        for part in spec["how_it_works"]:
            body.append(f'<dt>{esc(part.get("title"))}</dt><dd>{esc(part.get("text"))}</dd>')
        body.append("</dl>")
    if spec.get("strengths") or spec.get("weaknesses"):
        body.append('<div class="two-col"><div><h3>Good at</h3>' + bullet_list(spec.get("strengths"), "plain-list plus")
                    + "</div><div><h3>Weak at</h3>" + bullet_list(spec.get("weaknesses"), "plain-list minus") + "</div></div>")
    if spec.get("originality") or spec.get("evidence"):
        body.append('<div class="two-col"><div><h3>What is new here</h3>' + paragraphs(spec.get("originality"))
                    + "</div><div><h3>What supports it</h3>" + paragraphs(spec.get("evidence")) + "</div></div>")
    checks = spec.get("verify_in_game") or []
    if checks:
        body.append('<h2 id="verify">Check these in game first</h2>'
                    '<p>This build has not been play-tested. These are the points it depends on, with what to do if one turns out false.</p>'
                    '<div class="scroll-x"><table class="checks"><thead><tr><th>Claim</th><th>Status</th><th>If it is false</th></tr></thead><tbody>')
        for check in checks:
            status = str(check.get("status", "unverified")).lower()
            status = status if status in ("confirmed", "inferred", "unverified") else "unverified"
            body.append(f'<tr><td>{esc(check.get("claim"))}</td><td><span class="status {status}">{status}</span></td><td>{esc(check.get("if_false"))}</td></tr>')
        body.append("</tbody></table></div>")
    body.append("</section>")

    # ----- stages -----
    body.append('<section id="stages"><h2>Leveling path</h2>'
                '<p>Eight stages from the first act to tier 15 maps. Each one shows the passives to take in order, the skills, the gear to aim for and what Path of Building computes for it.</p>'
                '<div class="stage-layout"><ol class="route">')
    for i, stage in enumerate(stages):
        body.append(f'<li><a href="#stage-{esc(stage["id"])}"><span class="lv">{stage["level"]}</span><span>{esc(stage.get("label"))}</span></a></li>')
    body.append('</ol><div class="stage-panels">')
    for i, stage in enumerate(stages):
        authored = spec["stages"][i]
        prev_level = stages[i - 1]["level"] if i else 1
        xml_path = OUT / slug / (stage.get("xml_file") or "")
        code = pob_code(xml_path.read_text(encoding="utf-8")) if stage.get("xml_file") and xml_path.exists() else ""
        points = stage.get("points", {})
        asc_all = [node_index[n] for n in stage.get("new_nodes", []) if node_index.get(n, {}).get("ascendancy")]
        asc_new = [n for n in asc_all if n.get("type") != "Normal"]
        asc_small = [n for n in asc_all if n.get("type") == "Normal" and not n.get("choice_of")]
        asc_choice = {n["choice_of"]: n for n in asc_all if n.get("choice_of")}
        quest_new = [node_index[n] for n in stage.get("new_nodes", []) if node_index.get(n, {}).get("free")]
        body.append(f'<article class="stage" id="stage-{esc(stage["id"])}" data-stage="{esc(stage["id"])}">')
        body.append(f'<header><h3 tabindex="-1">{esc(stage.get("label"))}: levels {prev_level} to {stage["level"]}</h3>'
                    f'<p class="goal">{esc(authored.get("goal"))}</p></header>')
        body.append(stats_block(stage, authored))
        body.append(f'<h4>Passive tree ({points.get("used", 0)} of {points.get("available", 0)} points used at level {stage["level"]})</h4>')
        body.append(paragraphs(authored.get("passive_notes")))
        body.append('<div class="tree-slot"></div>')
        if asc_new or asc_small:
            names = ", ".join(f"<b>{esc(n['name'])}</b>" for n in asc_new)
            small = f" (through {len(asc_small)} small ascendancy passive{'s' if len(asc_small) != 1 else ''})" if asc_small else ""
            body.append(f'<p>Ascendancy: {names or "small passives only"}{small}.</p>')
            lines = []
            for n in asc_new:
                picked = asc_choice.get(n["name"])
                stats = esc(" / ".join((n.get("stats") or []) + ((picked.get("stats") or []) if picked else [])))
                choose = f" Choose <b>{esc(picked['name'])}</b>." if picked else ""
                lines.append(f"<li><b>{esc(n['name'])}</b>:{choose} {stats}</li>")
            body.append("<ul>" + "".join(lines) + "</ul>")
        if quest_new:
            body.append("<p>Campaign rewards to pick up: " + ", ".join(
                f"{esc(n['name'])} ({esc(' / '.join(n.get('stats') or []))})" for n in quest_new) + ".</p>")
        table = passive_table(stage, node_index, levels)
        body.append(f'<details class="fold" open><summary>Passives in order</summary><div class="scroll-x">{table}</div></details>')
        body.append("<h4>Skills</h4>" + skills_table(authored, stage))
        gear = authored.get("gear") or []
        if gear:
            body.append("<h4>Gear to aim for</h4>")
            body.append(bullet_list(authored.get("gear_priorities"), "") and ("<p class=\"muted small\">In order of importance:</p>" + "<ol>" + "".join(f"<li>{esc(p)}</li>" for p in authored.get("gear_priorities")) + "</ol>"))
            body.append('<div class="gear">' + "".join(item_card(g) for g in gear) + "</div>")
        if authored.get("notes"):
            body.append("<h4>Notes</h4>" + bullet_list(authored.get("notes")))
        if code:
            body.append(f'<div class="code-row"><button class="btn quiet small" type="button" data-copy="code-{esc(stage["id"])}">Copy the Path of Building code for this stage</button>'
                        f'<span class="muted small">Level {stage["level"]} character with this tree, these skills and this gear.</span></div>'
                        f'<pre id="code-{esc(stage["id"])}" hidden>{esc(code)}</pre>')
        body.append("</article>")
    body.append("</div></div></section>")

    # ----- gearing -----
    if spec.get("crafting") or spec.get("guild_handoffs"):
        body.append('<section id="gearing"><h2>Gearing path</h2>'
                    "<p>Everything here can be found or made self-found. Each stage above lists what to wear; this is how to get the pieces that matter most.</p>")
        for craft in spec.get("crafting") or []:
            body.append(f'<h3>{esc(craft.get("slot"))}</h3><ol>' + "".join(f"<li>{esc(step)}</li>" for step in craft.get("steps", [])) + "</ol>")
        if spec.get("guild_handoffs"):
            body.append('<h3>Worth asking the guild for</h3><p>Optional. The build works without these.</p><ul>'
                        + "".join(f"<li><b>{esc(h.get('item'))}</b>: {esc(h.get('why'))}</li>" for h in spec["guild_handoffs"]) + "</ul>")
        body.append("</section>")

    endgame = spec.get("endgame") or {}
    if endgame:
        body.append('<section id="endgame"><h2>After tier 15</h2>')
        if endgame.get("atlas"):
            body.append("<h3>What to run</h3>" + paragraphs(endgame["atlas"]))
        if endgame.get("upgrades"):
            body.append("<h3>Next upgrades, in order</h3><ol>" + "".join(f"<li>{esc(u)}</li>" for u in endgame["upgrades"]) + "</ol>")
        if endgame.get("pinnacle"):
            body.append("<h3>Pinnacle bosses</h3>" + paragraphs(endgame["pinnacle"]))
        body.append("</section>")

    body.append(f"""<section id="files"><h2>Files</h2>
<div class="howto">
<div><h3>In-game Build Planner</h3>
<p>Put the file in <code>Documents/My Games/Path of Exile 2/BuildPlanner</code>, then open the Build Planner in game. The leveling file marks each passive with the level to take it at.</p>
<div class="actions"><a class="btn small" href="../downloads/{slug}.build" download>Leveling path (.build)</a>
<a class="btn quiet small" href="../downloads/{slug}-endgame.build" download>Final build only (.build)</a></div>
<p class="muted small">The game's planner format does not support trigger and aura gems that hold other gems; follow the skill tables for those.</p></div>
<div><h3>Path of Building</h3>
<p>In Path of Building for PoE 2, choose Import/Export Build, then Import from code. The full code holds every stage as a loadout; each stage above also has its own code at the right character level.</p>
<div class="actions"><button class="btn small" type="button" data-copy="code-all">Copy the full code</button>
<a class="btn quiet small" href="../downloads/{slug}.pob.txt" download>Download it as text</a></div>
<p class="muted small">Made with Path of Building PoE 2 v{esc(result.get("pob_version") or "0.28.0")}, passive tree {esc(str(result.get("tree_version") or "").replace("_", "."))}.</p></div>
</div></section>""")
    body.append("</main>")

    script_data = {
        "ascendancy": spec.get("ascendancy"),
        "stageCount": len(stages),
        "stageLabels": [s.get("label") for s in stages],
        "nodes": {},
    }
    stage_of = {}
    for i, stage in enumerate(stages):
        for node_id in stage.get("new_nodes", []):
            stage_of.setdefault(node_id, i)
    for node_id, node in node_index.items():
        if node.get("free"):
            continue
        name = "Jewel socket" if node.get("type") == "Socket" else node.get("name")
        script_data["nodes"][str(node_id)] = {"n": name, "s": node.get("stats") or [], "st": stage_of.get(node_id, 0)}

    title = f'{spec.get("name")}: {spec.get("ascendancy")} | {SITE_TITLE}'
    html_text = page(title, "\n".join(part for part in body if part), 1, spec.get("tagline", ""), script_data, tree=True)
    (DOCS / "builds").mkdir(parents=True, exist_ok=True)
    (DOCS / "builds" / f"{slug}.html").write_text(html_text, encoding="utf-8")


def index_page(specs):
    by_asc = {spec.get("ascendancy"): spec for spec in specs}
    index_file = DOCS / "index.html"
    old_rows = {}
    if index_file.exists():
        for line in index_file.read_text(encoding="utf-8").split("\n"):
            found = re.match(r"<tr><td>([^<]+)</td><td><a class=\"build-name\"", line)
            if found:
                old_rows[html.unescape(found.group(1))] = line
    body = ['<main class="wrap">', f"""<section class="hero">
<h1>Builds with few buttons</h1>
<p class="lede">Path of Exile 2 builds for patch {GAME_VERSION} that favour few buttons: up to two in maps and four on bosses. Each has a level-by-level passive path, a gearing path you can follow self-found, a Path of Building code and a file for the in-game Build Planner.</p>
<div class="legend">
<span><span class="keys"><span class="key"></span></span> no button</span>
<span><span class="keys"><span class="key on"></span></span> one button, every time</span>
<span><span class="keys"><span class="key maybe"></span></span> a button you sometimes need</span>
</div>
</section>"""]
    done = sum(1 for _, ascs in ROSTER for a in ascs if a in by_asc)
    total = sum(len(ascs) for _, ascs in ROSTER)
    body.append(f'<section><h2>The builds</h2><p>{done} of {total} ascendancies have a guide so far. Moving does not count as a button; a key you hold down counts as one.</p>')
    body.append('<table class="roster"><thead><tr><th>Ascendancy</th><th>Build</th><th>Maps</th><th>Bosses</th></tr></thead><tbody>')
    for class_name, ascendancies in ROSTER:
        body.append(f'<tr class="class-row"><td colspan="4">{esc(class_name)}</td></tr>')
        for asc in ascendancies:
            spec = by_asc.get(asc)
            if not spec:
                body.append(f'<tr class="pending"><td>{esc(asc)}</td><td colspan="3">Not written yet</td></tr>')
                continue
            if spec.get("_keep_row") and asc in old_rows:
                body.append(old_rows[asc])
                continue
            buttons = spec.get("buttons", {})
            maps_keys, maps_label = keys_html(buttons.get("maps"))
            boss_keys, boss_label = keys_html(buttons.get("bosses"))
            body.append(
                f'<tr><td>{esc(asc)}</td>'
                f'<td><a class="build-name" href="builds/{esc(spec["slug"])}.html">{esc(spec.get("name"))}</a><span class="tagline">{esc(spec.get("tagline"))}</span></td>'
                f'<td class="keys-cell" data-label="Maps">{maps_keys}<span class="count">{esc(buttons.get("maps"))}</span></td>'
                f'<td class="keys-cell" data-label="Bosses">{boss_keys}<span class="count">{esc(buttons.get("bosses"))}</span></td></tr>')
    body.append("</tbody></table></section>")
    body.append("""<section><h2>How to use a guide</h2>
<div class="howto">
<div><h3>Follow the stages</h3><p>Every guide has eight stages, from the first act to tier 15 maps. Each stage lists the passives to take in order with the level for each, the skills and supports, and the gear to aim for.</p></div>
<div><h3>Load it in game</h3><p>Download the build's <code>.build</code> file into <code>Documents/My Games/Path of Exile 2/BuildPlanner</code>. The in-game Build Planner then shows the passive path on your tree as you level.</p></div>
<div><h3>Open it in Path of Building</h3><p>Copy the code from a guide and use Import from code in Path of Building for PoE 2. Every stage is a separate loadout, so you can compare your character with the plan.</p></div>
</div>
<div class="callout"><p>These builds were designed from game data and checked in Path of Building, not play-tested. Each guide has a short list of things to check in game first, with a fallback for each. If you try one, tell the guild what you find.</p></div>
</section>""")
    body.append("</main>")
    text = page(f"{SITE_TITLE} for Path of Exile 2 {GAME_VERSION}", "\n".join(body), 0,
                "Path of Exile 2 builds that favour few buttons, with leveling and gearing paths.")
    (DOCS / "index.html").write_text(text, encoding="utf-8")


def export_tree():
    target = OUT / "_tree" / "tree.json"
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(ROOT / "tools/pob/run.sh"), str(ROOT / "tools/pob/export_tree.lua"), str(target)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = json.loads(target.read_text(encoding="utf-8"))
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "assets" / "tree-data.js").write_text(
        "window.TREE=" + json.dumps(data, separators=(",", ":")) + ";", encoding="utf-8")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    no_compile = "--no-compile" in sys.argv
    allow_errors = "--allow-errors" in sys.argv
    spec_files = sorted(p for p in BUILDS.glob("*.json") if not p.name.startswith("_"))
    specs, failed = [], []
    for path in spec_files:
        spec = json.loads(path.read_text(encoding="utf-8"))
        slug = spec.setdefault("slug", path.stem)
        if args and slug not in args:
            # still listed on the index if an earlier run wrote its page; its row is kept
            # as that run wrote it, so text edited since does not reach the index early
            if (DOCS / "builds" / f"{slug}.html").exists():
                spec["_keep_row"] = True
                specs.append(spec)
            continue
        if not no_compile or not (OUT / slug / f"{slug}.json").exists():
            run = subprocess.run([str(ROOT / "tools/compile"), str(path), str(OUT / slug)], capture_output=True, text=True)
            if "RESULT: OK" not in run.stdout:
                print(run.stdout[-3000:])
        result_path = OUT / slug / f"{slug}.json"
        if not result_path.exists():
            failed.append(slug + " (did not compile)")
            continue
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if not result.get("ok") and not allow_errors:
            failed.append(slug + " (has errors; pass --allow-errors to publish anyway)")
            continue
        if len(result.get("stages", [])) != len(spec.get("stages", [])):
            failed.append(slug + " (compiled result is out of date)")
            continue
        spec["_result"] = result
        specs.append(spec)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "assets").mkdir(exist_ok=True)
    for name in ("style.css", "app.js"):
        shutil.copyfile(SITE / name, DOCS / "assets" / name)
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    export_tree()
    written = []
    for spec in specs:
        if "_result" in spec:
            build_page(spec, spec["_result"])
            written.append(spec["slug"])
    index_page(specs)
    print("pages written:", ", ".join(written) or "none")
    if "--verify" in sys.argv:
        for slug in written:
            run = subprocess.run([str(ROOT / "tools/pob/run.sh"), str(ROOT / "tools/pob/verify.lua"),
                                  str(OUT / slug / f"{slug}.json"), str(OUT / slug), str(DOCS / "downloads")],
                                 capture_output=True, text=True)
            lines = [l for l in run.stdout.splitlines() if l.startswith(("FAIL", "VERIFY", "      "))]
            print(f"{slug}: " + (lines[-1] if lines else "VERIFY: did not run"))
            for line in lines[:-1]:
                print("  " + line)
            if not lines or "OK" not in lines[-1]:
                failed.append(slug + " (round-trip check failed)")
    if failed:
        print("skipped:", "; ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
