#!/usr/bin/env python3
"""Refresh official career sources and add transparent preliminary discoveries."""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JOBS_PATH = ROOT / "data" / "jobs.json"
DECISIONS_PATH = ROOT / "data" / "decisions.json"
SOURCES_PATH = ROOT / "config" / "job_sources.json"
META_PATH = ROOT / "data" / "search_meta.json"

KEYWORDS = (
    " ai", "ki ", "artificial intelligence", "generative", "genai", "agentic",
    "data science", "intelligent automation", "conversational", "machine learning",
)
EXCLUDE_PREFIXES = (
    "senior ", "manager ", "lead ", "principal ", "head of ", "werkstudent",
    "praktikum", "internship", "phd", "master thesis", "bachelor thesis",
)
MAX_NEW_JOBS_PER_RUN = 10


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Bewerbungspipeline/1.0 (+local job research)"},
    )
    with urllib.request.urlopen(request, timeout=35) as response:
        return response.read().decode("utf-8", errors="replace")


def normalize_title(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value))).strip()


def canonical_url(value: str) -> str:
    return urllib.parse.unquote(html.unescape(value)).rstrip("/")


def title_is_relevant(title: str) -> bool:
    lowered = f" {title.lower()}"
    if any(title.lower().startswith(prefix) for prefix in EXCLUDE_PREFIXES):
        return False
    return any(keyword in lowered for keyword in KEYWORDS)


def score_title(title: str) -> int:
    lowered = title.lower()
    score = 52
    if any(word in lowered for word in ("consultant", "berater")):
        score += 14
    if any(word in lowered for word in ("genai", "generative", "agentic", "conversational")):
        score += 13
    if any(word in lowered for word in ("einstieg", "junior", "trainee", "masterclass")):
        score += 10
    if any(word in lowered for word in ("data", "automation", "machine learning")):
        score += 6
    if any(word in lowered for word in ("senior", "manager", "lead", "architect")):
        score -= 20
    return max(35, min(85, score))


def guess_location(url: str, title: str) -> tuple[str, float, float]:
    value = urllib.parse.unquote(f"{url} {title}").lower()
    cities = [
        ("München", 48.1351, 11.5820),
        ("Stuttgart", 48.7758, 9.1829),
        ("Nürnberg", 49.4521, 11.0767),
        ("Karlsruhe", 49.0069, 8.4037),
        ("Augsburg", 48.3705, 10.8978),
        ("Heilbronn", 49.1427, 9.2109),
        ("Ulm", 48.4011, 9.9876),
    ]
    for city, lat, lon in cities:
        if city.lower() in value:
            return city, lat, lon
    return "Mehrere Standorte / prüfen", 48.8, 10.2


def successfactors(source: dict, body: str) -> list[dict]:
    matches = re.findall(
        r'<a[^>]+href="([^"]+)"[^>]*class="jobTitle-link"[^>]*>(.*?)</a>|'
        r'<a[^>]+class="jobTitle-link"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        body,
        flags=re.I | re.S,
    )
    results = []
    for href_a, title_a, href_b, title_b in matches:
        href = html.unescape(href_a or href_b)
        results.append({
            "title": normalize_title(title_a or title_b),
            "url": urllib.parse.urljoin(source["url"], href),
            "company": source["company"],
            "source_name": source["name"],
        })
    return results


def smartrecruiters(source: dict, body: str) -> list[dict]:
    payload = json.loads(body)
    return [{
        "title": item["name"],
        "url": f'https://jobs.smartrecruiters.com/{source["company_id"]}/{item["id"]}',
        "company": source["company"],
        "source_name": source["name"],
        "published_at": item.get("releasedDate", "")[:10] or None,
        "location": item.get("location", {}).get("city"),
        "lat": item.get("location", {}).get("latitude"),
        "lon": item.get("location", {}).get("longitude"),
    } for item in payload.get("content", [])]


def personio(source: dict, body: str) -> list[dict]:
    root = ET.fromstring(body)
    results = []
    for position in root.findall("position"):
        job_id = position.findtext("id", "")
        results.append({
            "title": position.findtext("name", ""),
            "url": source["job_base"] + job_id,
            "company": source["company"],
            "source_name": source["name"],
            "published_at": (position.findtext("createdAt", "") or "")[:10] or None,
            "location": position.findtext("office", ""),
        })
    return results


def rexx(source: dict, body: str) -> list[dict]:
    return [{
        "title": normalize_title(title),
        "url": urllib.parse.urljoin(source["url"], html.unescape(href)),
        "company": source["company"],
        "source_name": source["name"],
    } for href, title in re.findall(
        r'<div class="joboffer_title_text[^>]*>.*?<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        body,
        flags=re.I | re.S,
    )]


def make_preliminary(item: dict, checked_at: str) -> dict:
    location, lat, lon = guess_location(item["url"], item["title"])
    if item.get("location"):
        location = item["location"]
    try:
        lat = float(item.get("lat") or lat)
        lon = float(item.get("lon") or lon)
    except (TypeError, ValueError):
        pass
    digest = hashlib.sha1(item["url"].encode("utf-8")).hexdigest()[:12]
    return {
        "id": f"discovery-{digest}",
        "title": item["title"],
        "company": item["company"],
        "locations": [location],
        "primary_location": location,
        "lat": lat,
        "lon": lon,
        "work_model": "Zu prüfen",
        "employment_type": "Zu prüfen",
        "source_url": item["url"],
        "source_name": item["source_name"],
        "published_at": item.get("published_at"),
        "checked_at": checked_at,
        "fit_score": score_title(item["title"]),
        "confidence": "niedrig",
        "summary": "Im neuen Suchlauf entdeckt. Detailanforderungen und Standort müssen noch geprüft werden.",
        "matches": ["Titel passt zum erweiterten Suchkorridor"],
        "gaps": ["Noch nicht redaktionell vollständig verifiziert"],
        "verification": "preliminary",
    }


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    jobs = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
    decisions = json.loads(DECISIONS_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    existing_urls = {canonical_url(job["source_url"]) for job in jobs}
    rejected_urls = {
        canonical_url(job["source_url"]) for job in jobs
        if decisions.get(job["id"]) == "rejected"
    }
    checked_at = datetime.now(timezone.utc).date().isoformat()
    source_results = []
    errors = []
    candidates = []

    for source in sources:
        try:
            body = fetch(source["url"])
            source_type = source["type"]
            if source_type == "successfactors":
                found = successfactors(source, body)
            elif source_type == "smartrecruiters":
                found = smartrecruiters(source, body)
            elif source_type == "personio_xml":
                found = personio(source, body)
            elif source_type == "rexx":
                found = rexx(source, body)
            else:
                found = []
            source_results.append({"name": source["name"], "status": "ok", "found": len(found)})
            for item in found:
                item_url = canonical_url(item["url"])
                if item_url in existing_urls or item_url in rejected_urls:
                    continue
                if not title_is_relevant(item["title"]):
                    continue
                candidates.append(make_preliminary(item, checked_at))
                existing_urls.add(item_url)
        except Exception as exc:
            errors.append(f'{source["name"]}: {exc}')
            source_results.append({"name": source["name"], "status": "error", "found": 0})

    candidates.sort(key=lambda job: (-job["fit_score"], job["company"], job["title"]))
    new_jobs = candidates[:MAX_NEW_JOBS_PER_RUN]
    jobs.extend(new_jobs)
    jobs.sort(key=lambda job: (-job["fit_score"], job["company"], job["title"]))
    meta = {
        "last_run": datetime.now(timezone.utc).isoformat(),
        "status": "completed_with_errors" if errors else "completed",
        "sources_checked": len(sources),
        "source_errors": len(errors),
        "new_jobs": len(new_jobs),
        "sources": source_results,
        "errors": errors,
        "note": "Neue Treffer werden zunächst als vorläufig markiert; verworfene URLs bleiben ausgeschlossen.",
    }
    if not dry_run:
        JOBS_PATH.write_text(
            json.dumps(jobs, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        META_PATH.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(json.dumps({
        "jobs_total": len(jobs),
        "new_jobs": len(new_jobs),
        "sources_checked": len(sources),
        "source_errors": len(errors),
        "dry_run": dry_run,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
