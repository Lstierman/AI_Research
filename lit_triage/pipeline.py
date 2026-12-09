#!/usr/bin/env python3
"""Minimal lit-triage pipeline: OpenAlex search + forward snowball + keyword prefilter
+ saturation stop, with per-hypothesis tracks (H1/H2/H3).

Usage:
  python3 lit_triage/pipeline.py            # run all tracks, until saturation or budget
  python3 lit_triage/pipeline.py --rounds 1 # single pass
  python3 lit_triage/pipeline.py --track H2_wrong_content

No third-party dependencies. Raw API responses are cached under lit_triage/cache/
(content-addressed by URL hash) so reruns are free and reproducible.
"""
import argparse, csv, hashlib, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "lit_triage")
CACHE = os.path.join(BASE, "cache")
OUT = os.path.join(BASE, "output")
STATE = os.path.join(BASE, "state.json")


def load(p, default):
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)


def get_json(url, mailto):
    """Fetch with content-hash cache; returns parsed JSON."""
    h = hashlib.sha1(url.encode()).hexdigest()[:16]
    path = os.path.join(CACHE, h + ".json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    sep = "&" if "?" in url else "?"
    full = url + sep + "mailto=" + urllib.parse.quote(mailto)
    req = urllib.request.Request(full, headers={"User-Agent": "lit-triage/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            os.makedirs(CACHE, exist_ok=True)
            with open(path, "w") as f:
                json.dump(data, f)
            return data
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(5)  # transient failures: retry same call after sleep
    return None


def abstract_from_inverted(inv):
    if not inv:
        return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos.get(i, "") for i in range(max(pos) + 1)) if pos else ""


def norm_tokens(text):
    return set(re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).split())


def resolve_seed(title, mailto, state):
    """Resolve a seed title to an OpenAlex id once, cached in state."""
    if title in state.get("seed_ids", {}):
        return state["seed_ids"][title]
    url = ("https://api.openalex.org/works?filter=title.search:"
           + urllib.parse.quote(title) + "&per-page=1&select=id,title")
    d = get_json(url, mailto)
    if d.get("results"):
        wid = d["results"][0]["id"].rsplit("/", 1)[-1]
        state.setdefault("seed_ids", {})[title] = wid
        return wid
    print(f"  !! seed not resolved: {title[:60]}", file=sys.stderr)
    return None


def prefilter(rec, track):
    """Returns (passed, dv_hits, missing_sets)."""
    text = (rec.get("title") or "") + " " + rec.get("abstract", "")
    toks = norm_tokens(text)
    missing = []
    for group in track["include"]:
        if not (toks & set(group)):
            missing.append(group[0])
    if any(e.lower() in text.lower() for e in track.get("exclude", [])):
        return False, 0, ["excluded"]
    dv_hits = len(toks & set(track["dv"]))
    return (len(missing) == 0), dv_hits, missing


def run_track(name, track, cfg, state, max_rounds):
    mailto = cfg["mailto"]
    corpus_dir = os.path.join(ROOT, cfg["corpus_dir"])
    corpus = set()
    if os.path.isdir(corpus_dir):
        for f in os.listdir(corpus_dir):
            corpus |= norm_tokens(f.replace(".pdf", ""))
    seen = state.setdefault("seen", {})
    stats = state.setdefault("stats", {}).setdefault(name, {"rounds": [], "stopped": None})
    if stats["stopped"]:
        print(f"[{name}] already stopped: {stats['stopped']}")
        return
    outdir = os.path.join(OUT, name)
    os.makedirs(outdir, exist_ok=True)

    stall = 0
    for rnd in range(1, max_rounds + 1):
        candidates, sources = {}, {}
        # 1) keyword queries
        for q in track["queries"]:
            url = ("https://api.openalex.org/works?search=" + urllib.parse.quote(q)
                   + f"&per-page={cfg['per_page']}&select=id,title,abstract_inverted_index,publication_year,cited_by_count,doi")
            for w in get_json(url, mailto).get("results", []):
                wid = w["id"].rsplit("/", 1)[-1]
                candidates[wid] = w
                sources.setdefault(wid, set()).add("query")
        # 2) forward snowball from resolved seeds
        for title in track["seeds"]:
            wid = resolve_seed(title, mailto, state)
            if not wid:
                continue
            url = (f"https://api.openalex.org/works?filter=cites:{wid}"
                   + f"&per-page={cfg['snowball_top']}&sort=cited_by_count:desc"
                   + "&select=id,title,abstract_inverted_index,publication_year,cited_by_count,doi")
            for w in get_json(url, mailto).get("results", []):
                cid = w["id"].rsplit("/", 1)[-1]
                if cid not in candidates:
                    candidates[cid] = w
                sources.setdefault(cid, set()).add("snowball")

        seed_ids = {state.get("seed_ids", {}).get(t) for t in track["seeds"]}
        seed_ids.discard(None)
        new_total = new_passed = 0
        rows = []
        for wid, w in candidates.items():
            if wid in seen or wid in seed_ids:
                continue
            seen[wid] = name
            new_total += 1
            title = w.get("title") or ""
            # dedupe against existing 44-paper corpus (token overlap)
            tt = norm_tokens(title)
            if len(tt & corpus) / max(len(tt), 1) > 0.6:
                continue
            rec = {
                "id": wid, "year": w.get("publication_year"),
                "cited": w.get("cited_by_count"), "doi": w.get("doi"),
                "title": title, "abstract": abstract_from_inverted(w.get("abstract_inverted_index")),
                "source": "+".join(sorted(sources.get(wid, set()))),
            }
            passed, dv_hits, missing = prefilter(rec, track)
            rec["passed"] = passed
            rec["dv_hits"] = dv_hits
            rec["missing"] = ",".join(missing)
            rows.append(rec)
            if passed:
                new_passed += 1

        rows.sort(key=lambda r: (-(r["dv_hits"] or 0), -(r["cited"] or 0)))
        csv_path = os.path.join(outdir, f"round_{rnd}.csv")
        with open(csv_path, "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=["id", "year", "cited", "doi", "title", "source", "passed", "dv_hits", "missing", "abstract"])
            wr.writeheader()
            wr.writerows(rows)

        stats["rounds"].append({"round": rnd, "new": new_total, "passed": new_passed})
        print(f"[{name}] round {rnd}: {new_total} new candidates, {new_passed} passed prefilter -> {csv_path}")

        if new_passed == 0:
            stall += 1
            if stall >= cfg["stall_rounds"]:
                stats["stopped"] = f"marginal_yield: {stall} consecutive rounds with 0 passed"
                print(f"[{name}] STOP: {stats['stopped']}")
                return
        else:
            stall = 0
        total_passed = sum(r["passed"] for r in stats["rounds"])
        if total_passed >= cfg["budget"]:
            stats["stopped"] = f"budget: {total_passed} >= {cfg['budget']}"
            print(f"[{name}] STOP: {stats['stopped']}")
            return
    stats["stopped"] = stats["stopped"] or f"round limit {max_rounds} reached"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--track", default=None)
    args = ap.parse_args()
    cfg = load(os.path.join(BASE, "config.json"), None)
    if not cfg:
        sys.exit("missing lit_triage/config.json")
    state = load(STATE, {})
    tracks = cfg["tracks"]
    if args.track:
        tracks = {args.track: cfg["tracks"][args.track]}
    for name, track in tracks.items():
        run_track(name, track, cfg, state, args.rounds)
    save(STATE, state)
    # summary
    lines = ["# Lit triage summary", ""]
    for name, st in state.get("stats", {}).items():
        lines.append(f"## {name}")
        lines.append(f"- stopped: {st['stopped']}")
        for r in st["rounds"]:
            lines.append(f"- round {r['round']}: {r['new']} new, {r['passed']} passed")
        lines.append("")
    with open(os.path.join(OUT, "summary.md"), "w") as f:
        f.write("\n".join(lines))
    print("wrote", os.path.join(OUT, "summary.md"))


if __name__ == "__main__":
    main()