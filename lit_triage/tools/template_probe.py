#!/usr/bin/env python3
"""Gate-1 template probe: one arXiv API call per query template.

For each template in lit_triage/arxiv_queries.json, issue a single
search_query call (start=0, max_results=100), >=3.5s between calls, and
record reported_total (opensearch:totalResults), the first-100 sample
(rank/arxiv_id/title), and which sample ids already exist in the read-only
papers table. Writes lit_triage/output/gate1/template_probe.json.

Usage:
  python3 lit_triage/tools/template_probe.py
"""
import datetime
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
TEMPLATES = os.path.join(ROOT, "lit_triage", "arxiv_queries.json")
OUT = os.path.join(ROOT, "lit_triage", "output", "gate1", "template_probe.json")
API = "https://export.arxiv.org/api/query"
UA = "lit-triage/0.1"
SPACING = 3.5
RETRIES = 3
BACKOFF = 5
MAX_RESULTS = 100
ATOM = "{http://www.w3.org/2005/Atom}"


def fetch(url):
    req = urllib.request.Request(url=url, headers={"User-Agent": UA})
    last = None
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            print(f"  WARN attempt {attempt + 1}/{RETRIES} failed: {e}", file=sys.stderr)
            if attempt < RETRIES - 1:
                time.sleep(BACKOFF)
    raise last


def parse_feed(body):
    root = ET.fromstring(body)
    reported_total = None
    for el in root.iter():
        if el.tag.endswith("totalResults"):
            reported_total = int((el.text or "0").strip())
            break
    results = []
    for rank, entry in enumerate(root.findall(ATOM + "entry"), 1):
        pid = title = None
        for child in entry:
            tag = child.tag.split("}", 1)[-1]
            if tag == "id":
                pid = (child.text or "").strip()
            elif tag == "title":
                title = " ".join((child.text or "").split())
        arxiv_id = None
        if pid:
            m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5}(v\d+)?)", pid)
            if m:
                arxiv_id = re.sub(r"v\d+$", "", m.group(1))
        results.append({"rank": rank, "arxiv_id": arxiv_id, "title": title or ""})
    return reported_total, results


def main():
    cfg = json.load(open(TEMPLATES))
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    db_ids = {r[0] for r in con.execute(
        "SELECT arxiv_id FROM papers WHERE arxiv_id IS NOT NULL")}
    con.close()

    out = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "templates": []}
    for i, t in enumerate(cfg["templates"]):
        if i > 0:
            time.sleep(SPACING)
        q = urllib.parse.quote(t["query"], safe="")
        url = f"{API}?search_query={q}&start=0&max_results={MAX_RESULTS}"
        print(f"template {t['name']}: fetching ...")
        try:
            body = fetch(url)
        except Exception as e:
            print(f"  ERROR {t['name']}: {e}", file=sys.stderr)
            out["templates"].append({"name": t["name"], "hypothesis": t.get("hypothesis", ""),
                                     "query": t["query"], "reported_total": 0,
                                     "sample_size": 0, "results": [],
                                     "in_db_arxiv_ids": [], "error": str(e)})
            continue
        reported_total, results = parse_feed(body)
        in_db = [r["arxiv_id"] for r in results if r["arxiv_id"] in db_ids]
        out["templates"].append({"name": t["name"], "hypothesis": t.get("hypothesis", ""),
                                 "query": t["query"],
                                 "reported_total": reported_total if reported_total is not None else 0,
                                 "sample_size": len(results), "results": results,
                                 "in_db_arxiv_ids": in_db})
        print(f"  reported_total={reported_total} sample={len(results)} in_db={len(in_db)}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    main()