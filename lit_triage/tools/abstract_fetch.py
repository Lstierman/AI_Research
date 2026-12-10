#!/usr/bin/env python3
"""Fetch arXiv abstracts for all papers in pipeline_state.db (read-only).

Layer-1 discovery prep: pulls <summary> for every arxiv_id in the `papers`
table via the arXiv Atom API, in chunks of 100 ids, >=3.5s between chunks,
3 retries with 5s backoff. Writes {arxiv_id: abstract} to
lit_triage/output/abstracts.json and prints per-chunk counts plus a final
`have=<n> missing=<k>` line.

Usage:
  python3 lit_triage/tools/abstract_fetch.py
"""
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
OUT = os.path.join(ROOT, "lit_triage", "output", "abstracts.json")
API = "https://export.arxiv.org/api/query"
UA = "lit-triage/0.1"
CHUNK = 100
SPACING = 3.5
RETRIES = 3
BACKOFF = 5

ATOM = "{http://www.w3.org/2005/Atom}"


def fetch_chunk(url):
    """Fetch one chunk URL; 3 attempts, 5s backoff between them."""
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


def parse_entries(body):
    """Return {arxiv_id (no version): abstract} from an Atom feed."""
    out = {}
    root = ET.fromstring(body)
    for entry in root.findall(ATOM + "entry"):
        pid = None
        summary = ""
        for child in entry:
            tag = child.tag.split("}", 1)[-1]
            if tag == "id":
                pid = (child.text or "").strip()
            elif tag == "summary":
                summary = " ".join((child.text or "").split())
        if not pid:
            continue
        m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5}(v\d+)?)", pid)
        if not m:
            continue
        arxiv_id = re.sub(r"v\d+$", "", m.group(1))
        out[arxiv_id] = summary
    return out


def main():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT arxiv_id FROM papers WHERE arxiv_id IS NOT NULL ORDER BY id"
    ).fetchall()
    con.close()
    ids = [r[0] for r in rows]
    print(f"papers with arxiv_id: {len(ids)}")

    abstracts = {}
    for i in range(0, len(ids), CHUNK):
        chunk = ids[i:i + CHUNK]
        q = urllib.parse.quote(",".join(chunk), safe="")
        url = f"{API}?id_list={q}&max_results={len(chunk)}"
        try:
            body = fetch_chunk(url)
        except Exception as e:
            print(f"  ERROR chunk starting at {i}: {e}", file=sys.stderr)
            body = None
        if body:
            try:
                got = parse_entries(body)
            except ET.ParseError as e:
                print(f"  ERROR parse at chunk {i}: {e}", file=sys.stderr)
                got = {}
        else:
            got = {}
        for aid, ab in got.items():
            if aid in set(chunk):
                abstracts[aid] = ab
        have_chunk = sum(1 for aid in chunk if aid in abstracts)
        print(f"chunk {i // CHUNK + 1}: requested={len(chunk)} "
              f"returned={len(got)} have_in_chunk={have_chunk}")
        time.sleep(SPACING)

    missing = [aid for aid in ids if aid not in abstracts]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(abstracts, f, ensure_ascii=False, indent=1)
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes)")
    print(f"have={len(ids) - len(missing)} missing={len(missing)}")
    if missing:
        print("missing ids: " + ", ".join(missing))


if __name__ == "__main__":
    main()