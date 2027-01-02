#!/usr/bin/env python3
"""What changed in the catalog: docs/changes.json for the website and docs/feed.xml (RSS).

Compares data/catalog.json with the same file in a git revision and adds the difference to the entry of today.
Scores and latency move every night, so only changes that matter to a reader are kept: a service was added or
removed, or its offer, limits, access or card requirement changed.

Usage:
    python3 scripts/whats_new.py                 # working tree against HEAD (the nightly job, before its commit)
    python3 scripts/whats_new.py --base v4.1.0   # against any revision
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CHANGES_PATH = ROOT / "docs" / "changes.json"
FEED_PATH = ROOT / "docs" / "feed.xml"
SITE = "https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/"
KEEP_DAYS = 60
WATCHED = {
    "free_offer": "бесплатно",
    "limits": "лимиты",
    "tier": "тип",
    "signup": "вход",
    "card_required": "карта",
}


RAW_ENUM = re.compile(r"^[a-z]+(?:_[a-z]+)+$")  # an internal code that once stood in `limits`, e.g. recurring_monthly


def _plain(reason: str) -> str:
    return "Несколько проверок подряд не отвечал: " + reason.rsplit(": ", 1)[-1] if reason.startswith("Auto-pruned") else reason


def _card(p: dict[str, Any]) -> dict[str, Any]:
    return {"id": p["id"], "name": p["name"], "url": p["url"], "text": (p.get("free_offer_ru") or p.get("free_offer") or "")[:200]}


def diff(old: list[dict[str, Any]], new: list[dict[str, Any]], graveyard: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    was, now = {p["id"]: p for p in old}, {p["id"]: p for p in new}
    why = {g["name"]: _plain(g["reason"]) for g in graveyard}
    why.update({i: _plain(g["reason"]) for g in graveyard for i in g.get("ids", [])})
    changed = []
    for pid, p in now.items():
        fields = [
            {"field": f, "from": was[pid].get(f), "to": p.get(f)}
            for f in WATCHED
            if pid in was and p.get(f) not in ("", None)  # an emptied field is a cleanup, not news
            and (was[pid].get(f) or "") != (p.get(f) or "") and not RAW_ENUM.match(str(was[pid].get(f) or ""))
        ]
        if fields:
            changed.append({**_card(p), "fields": fields})
    return {
        "added": [_card(p) for pid, p in now.items() if pid not in was],
        # without a reason in the graveyard it was a second entry of a service that is still listed
        "removed": [{**_card(p), "text": why.get(pid) or why.get(p["name"]) or "Дубль: сервис остался в каталоге под другой записью"} for pid, p in was.items() if pid not in now],
        "changed": changed,
    }


def merge_day(days: list[dict[str, Any]], date: str, d: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """The job may run several times a day: later runs add to the day, and the newest word on a service wins."""
    day = next((x for x in days if x["date"] == date), {"date": date, "added": [], "removed": [], "changed": []})
    for kind in ("added", "removed", "changed"):
        touched = {x["id"] for x in d[kind]}
        for other in ("added", "removed", "changed"):
            # a service that was added today and then corrected is still news as an added one
            if not (kind == "changed" and other == "added"):
                day[other] = [x for x in day[other] if x["id"] not in touched]
        already = {x["id"] for x in day["added"]}
        day[kind] = day[kind] + [x for x in d[kind] if not (kind == "changed" and x["id"] in already)]
    rest = [x for x in days if x["date"] != date]
    if day["added"] or day["removed"] or day["changed"]:
        rest.append(day)
    return sorted(rest, key=lambda x: x["date"], reverse=True)[:KEEP_DAYS]


def render_feed(days: list[dict[str, Any]]) -> str:
    items = []
    for day in days:
        when = datetime.strptime(day["date"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        html = []
        for kind, title in (("added", "Добавлены"), ("removed", "Убраны"), ("changed", "Изменились условия")):
            if day[kind]:
                rows = "".join(f'<li><a href="{escape(x["url"], {chr(34): "&quot;"})}">{escape(x["name"])}</a>: {escape(x["text"])}</li>' for x in day[kind][:40])
                more = f"<p>И ещё {len(day[kind]) - 40}.</p>" if len(day[kind]) > 40 else ""
                html.append(f"<h3>{title}: {len(day[kind])}</h3><ul>{rows}</ul>{more}")
        items.append(
            f"<item><title>{day['date']}: +{len(day['added'])} новых, −{len(day['removed'])} убрано, {len(day['changed'])} изменений</title>"
            f"<link>{SITE}?tab=news</link><guid isPermaLink=\"false\">awesome-free-ai-apis-{day['date']}</guid>"
            f"<pubDate>{format_datetime(when)}</pubDate><description>{escape(''.join(html))}</description></item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Awesome Free AI APIs: что нового</title>'
        f"<link>{SITE}</link><description>Новые, закрытые и изменившиеся бесплатные AI API</description><language>ru</language>\n"
        + "\n".join(items)
        + "\n</channel></rss>\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Write docs/changes.json and docs/feed.xml from the catalog's git history")
    ap.add_argument("--base", default="HEAD", help="git revision to compare the working tree with")
    args = ap.parse_args()
    old = json.loads(subprocess.check_output(["git", "show", f"{args.base}:data/catalog.json"], cwd=ROOT))["providers"]
    new = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))["providers"]
    graveyard = json.loads((ROOT / "data" / "graveyard.json").read_text(encoding="utf-8"))["entries"]
    days = json.loads(CHANGES_PATH.read_text(encoding="utf-8"))["days"] if CHANGES_PATH.exists() else []
    d = diff(old, new, graveyard)
    days = merge_day(days, datetime.now(timezone.utc).strftime("%Y-%m-%d"), d)
    CHANGES_PATH.write_text(json.dumps({"days": days}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    FEED_PATH.write_text(render_feed(days), encoding="utf-8")
    print(f"[whats_new] against {args.base}: +{len(d['added'])} added, -{len(d['removed'])} removed, {len(d['changed'])} changed")


if __name__ == "__main__":
    main()
