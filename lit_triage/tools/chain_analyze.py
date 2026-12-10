#!/usr/bin/env python3
"""Chain reaction — step 2: fetch, full-text analysis with verbatim evidence, scoring.

Reads lit_triage/output/chain/hop<N>_refs.json, downloads the resolved arXiv PDFs,
has beam read each FULL text and answer, per hypothesis H1/H2/H3:
    related (yes|no|uncertain) + a verbatim quote (<=25 words) + why
then verifies that every quote really occurs in the PDF (substring check, normalized).
A quote that cannot be found in the text is recorded as quote_verified=0 and scores 0.

Writes:
  lit_triage/output/chain/hop<N>_analyzed.jsonl
  lit_triage/output/chain/hop<N>_report.md      (ranked table + seed nominations)
  SQLite: paper_evidence, chain_seeds, papers (new rows, added_by='snowball')

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_analyze.py --hop 1 --concurrency 12
  lit_triage/venv/bin/python lit_triage/tools/chain_analyze.py --hop 1 --top 10 --no-download
"""
import argparse, json, math, os, re, sqlite3, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
OUT = os.path.join(ROOT, "lit_triage", "output", "chain")
PDFDIR = os.path.join(ROOT, "lit_triage", "output", "pdf", "chain")
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
UA = "lit-triage-chain/0.1"

SYSTEM = """You are reading the FULL TEXT of one paper for a systematic review on AI delivery modality.

The review's hypotheses:
H1 (correct content): with correct AI content, do text / voice / face deliveries change decisions, accuracy or trust?
H2 (wrong content, primary outcome): with WRONG AI content, does a more human-like delivery (voice, face/avatar) increase adoption of the AI's error?
H3 (detection): after the interaction, do voice/face participants detect, report or override the AI's error LESS often than text readers?

For EACH hypothesis decide whether this paper provides evidence bearing on it, and quote the paper verbatim.
Rules:
- related = "yes" if the paper reports data that bears on that hypothesis. A text-only study that measures
  error adoption, trust or detection IS evidence (the review needs text baselines); it does not have to
  compare delivery channels itself.
- related = "no" only if the paper has no bearing (e.g. pure model benchmark, unrelated domain).
- related = "uncertain" if the text is ambiguous.
- quote: copy a sentence FROM THE PAPER, at most 25 words, verbatim, preferring the results section.
  If related = "no", quote "".
- Also fill the design fields from the full text.

Return ONLY one JSON object, no prose, no code fences:
{"title": str, "year": int|null,
 "H1": {"related": "yes"|"no"|"uncertain", "quote": str, "why": "<=20 words"},
 "H2": {"related": "yes"|"no"|"uncertain", "quote": str, "why": "<=20 words"},
 "H3": {"related": "yes"|"no"|"uncertain", "quote": str, "why": "<=20 words"},
 "tests_delivery_comparison": "yes"|"no",
 "delivery_modality_manipulated": "yes"|"no"|"unclear",
 "modalities_compared": "<=15 words",
 "planted_error": "yes"|"no"|"unclear",
 "n_participants": "<number or NA>",
 "study_type": "experiment"|"survey"|"field study"|"interview"|"review/meta-analysis"|"theory/position"|"technical"|"other",
 "main_outcome": "<=15 words"}
"""


def load_env():
    for line in open(ENV_FILE):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def norm_text(t):
    t = (t or "").lower().replace("’", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return " ".join(t.split())


def quote_support(quote, text_norm, shingle=5, threshold=0.6):
    """Return (supported: bool, ratio: float) for a verbatim claim.

    Exact normalized substring is ideal; PDFs hyphenate and re-wrap, so fall back to the
    share of 5-token shingles of the quote that also occur in the paper.
    """
    qn = norm_text(quote)
    if not qn:
        return False, 0.0
    if qn[:120] and qn[:120] in text_norm:
        return True, 1.0
    toks = qn.split()
    if len(toks) < shingle + 1:
        return False, 0.0
    shingles = [" ".join(toks[i:i + shingle]) for i in range(len(toks) - shingle + 1)]
    if not shingles:
        return False, 0.0
    present = sum(1 for s in shingles if s in text_norm)
    ratio = present / len(shingles)
    return ratio >= threshold, round(ratio, 3)


def pdf_text(path, max_chars=200000):
    import fitz
    doc = fitz.open(path)
    parts, total = [], 0
    for page in doc:
        t = page.get_text()
        parts.append(t)
        total += len(t)
        if total >= max_chars:
            break
    doc.close()
    return " ".join(" ".join(" ".join(p.split()).split()) for p in parts)[:max_chars]


def download(arxiv_id, dest, attempts=3):
    if os.path.exists(dest) and os.path.getsize(dest) > 50_000:
        return True, "cached"
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    last = ""
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if not data.startswith(b"%PDF") or len(data) < 50_000:
                raise ValueError("invalid pdf payload")
            with open(dest, "wb") as fh:
                fh.write(data)
            return True, ""
        except Exception as e:
            last = str(e)[:100]
            time.sleep(5)
    return False, last


def download_url(url, dest, attempts=1, timeout=45):
    """Download any open-access PDF url (Unpaywall target)."""
    if os.path.exists(dest) and os.path.getsize(dest) > 50_000:
        return True, "cached"
    last = ""
    for _ in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "application/pdf,*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if not data.startswith(b"%PDF") or len(data) < 50_000:
                raise ValueError("not a pdf payload")
            with open(dest, "wb") as fh:
                fh.write(data)
            return True, ""
        except Exception as e:
            last = str(e)[:100]
            time.sleep(3)
    return False, last


def parse_json(text):
    if not text:
        return None
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M)
    start = text.find("{")
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def score_paper(rec, seed_count):
    """Deterministic value score — see DIAGNOSIS/NIGHT_RUN for why not a model score."""
    s = 0.0
    for h in ("H1", "H2", "H3"):
        part = rec.get(h) or {}
        if part.get("related") == "yes" and part.get("quote_verified"):
            s += 3.0
        elif part.get("related") == "yes":
            s += 1.0
        elif part.get("related") == "uncertain":
            s += 0.5
    if rec.get("delivery_modality_manipulated") == "yes":
        s += 2.0
    if rec.get("planted_error") == "yes":
        s += 2.0
    if rec.get("delivery_modality_manipulated") == "yes" and rec.get("planted_error") == "yes":
        s += 3.0
    try:
        n = float(re.sub(r"[^0-9.]", "", str(rec.get("n_participants") or "")) or 0)
        if n > 0:
            s += 0.5 * math.log10(n)
    except ValueError:
        pass
    s += max(0, seed_count - 1) * 1.0
    if rec.get("study_type") == "technical":
        s -= 10
    return round(s, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hop", type=int, default=1)
    ap.add_argument("--concurrency", type=int, default=12)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--limit", type=int, help="analyse at most N papers (smoke test)")
    ap.add_argument("--max-targets", type=int, default=60, help="download/analyse cap after triage")
    ap.add_argument("--triage-top", type=int, default=0,
                    help="keep only the N most promising candidates after a cheap title triage")
    ap.add_argument("--use-oa", action="store_true", help="also use Unpaywall OA urls as targets")
    args = ap.parse_args()

    load_env()
    sys.path.insert(0, HERE)
    from beam_client import Beam, SlotLimiter
    bclient = Beam(max_tokens=32768, min_interval=0.3, max_inflight=max(8, args.concurrency))
    arxiv_slots = SlotLimiter(3.5)

    refs_path = os.path.join(OUT, f"hop{args.hop}_refs.json")
    data = json.load(open(refs_path))
    refs = data["references"]
    targets = {}
    for r in refs:
        aid = r.get("arxiv_id")
        oa = r.get("oa_url") if args.use_oa else None
        if not aid and not oa:
            continue
        key = aid or ("doi:" + (r.get("doi") or r["title"])[:60])
        tgt = targets.setdefault(key, {"key": key, "arxiv_id": aid, "oa_url": oa,
                                       "title": r.get("crossref_title") or r.get("oa_title") or r["title"],
                                       "year": r.get("year"), "seeds": list(r["seeds"]), "refs": []})
        tgt["refs"].append(r["title"])
        for s in r["seeds"]:
            if s not in tgt["seeds"]:
                tgt["seeds"].append(s)
    targets = list(targets.values())

    # ---- cheap title triage: one beam call per 25 titles, before any download
    if args.triage_top and len(targets) > args.triage_top:
        def triage(chunk):
            lines = "\n".join(f"[{i}] {t['title'][:180]} ({t.get('year') or 'n.d.'})" for i, t in enumerate(chunk))
            out = bclient.json(
                "You screen candidate papers for a review on AI delivery modality (text vs voice vs face), "
                "trust, over-reliance and error detection. For each numbered title give a 0-100 relevance score "
                "for that topic. Return ONLY a JSON array of {\"i\": int, \"score\": int}.",
                lines, max_tokens=16384) or []
            scored = {}
            for item in out:
                try:
                    scored[int(item["i"])] = int(item["score"])
                except Exception:
                    continue
            return scored

        chunks = [targets[i:i + 25] for i in range(0, len(targets), 25)]
        t_tr = time.time()
        with ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(triage, chunks))
        for chunk, scored in zip(chunks, res):
            for i, t in enumerate(chunk):
                t["triage"] = scored.get(i, 0)
        targets.sort(key=lambda t: -t.get("triage", 0))
        before = len(targets)
        targets = targets[:args.triage_top]
        print(f"triage: kept {len(targets)}/{before} most promising titles in {time.time()-t_tr:.1f}s")

    if args.max_targets and len(targets) > args.max_targets:
        targets = targets[:args.max_targets]
    if args.limit:
        targets = targets[:args.limit]
    print(f"hop {args.hop}: {len(refs)} refs, {len(targets)} distinct arXiv papers")

    os.makedirs(PDFDIR, exist_ok=True)
    if not args.no_download:
        oa_slots = SlotLimiter(1.0)

        def fetch_one(t):
            if t.get("arxiv_id"):
                arxiv_slots.wait()
                dest = os.path.join(PDFDIR, f"{t['arxiv_id']}.pdf")
                good, err = download(t["arxiv_id"], dest)
            else:
                oa_slots.wait()
                safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", t["key"])[:80]
                dest = os.path.join(PDFDIR, f"{safe}.pdf")
                good, err = download_url(t["oa_url"], dest)
            t["pdf"] = dest if good else None
            return good, err
        t_dl = time.time()
        with ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(fetch_one, targets))
        ok = sum(1 for good, _ in res if good)
        for t, (good, err) in zip(targets, res):
            if not good:
                print(f"  fail {t['arxiv_id']}: {err}", file=sys.stderr)
        print(f"downloads ok: {ok}/{len(targets)} in {time.time()-t_dl:.1f}s")

    out_path = os.path.join(OUT, f"hop{args.hop}_analyzed.jsonl")
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path):
            try:
                done.add(json.loads(line)["arxiv_id"])
            except Exception:
                pass

    todo = [t for t in targets if (t.get("arxiv_id") or t["key"]) not in done
            and t.get("pdf") and os.path.exists(t["pdf"])]
    print(f"analysing {len(todo)} papers (skipping {len(targets)-len(todo)} cached/download-failed)")

    results = {}
    if os.path.exists(out_path):
        for line in open(out_path):
            try:
                rec = json.loads(line)
                results[rec["arxiv_id"]] = rec
            except Exception:
                pass

    def analyse(t):
        text = pdf_text(t["pdf"])
        if len(text) < 2000:
            return None, "text too short"
        user = f"paper: {t['arxiv_id']}\ntitle guess: {t['title']}\n\nFULL TEXT:\n{text}"
        for attempt in range(2):
            try:
                obj = parse_json(bclient.complete(SYSTEM, user, max_tokens=32768))
                if not obj:
                    continue
                obj["arxiv_id"] = t.get("arxiv_id") or t["key"]
                obj["seeds_citing"] = t["seeds"]
                obj["chars_read"] = len(text)
                obj["pdf_path"] = os.path.relpath(t["pdf"], ROOT)
                nt = norm_text(text)
                for h in ("H1", "H2", "H3"):
                    part = obj.get(h) or {}
                    ok, ratio = quote_support(part.get("quote"), nt)
                    part["quote_verified"] = 1 if ok else 0
                    part["quote_match"] = ratio
                    obj[h] = part
                return obj, ""
            except Exception as e:
                if "429" in str(e):
                    return None, "429"
                time.sleep(2)
        return None, "parse/LLM failure"

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = {ex.submit(analyse, t): t for t in todo}
        with open(out_path, "a") as fh:
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    rec, err = fut.result()
                except Exception as e:
                    rec, err = None, str(e)[:80]
                if rec:
                    rec["score"] = score_paper(rec, len(t["seeds"]))
                    results[rec["arxiv_id"]] = rec
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()
                else:
                    print(f"  {t['arxiv_id']} failed: {err}", file=sys.stderr)

    # evidence quote audit
    all_recs = list(results.values())
    quoted = sum(1 for r in all_recs if any((r.get(h) or {}).get("quote_verified") for h in ("H1", "H2", "H3")))
    print(f"analysed: {len(all_recs)}; with >=1 verified quote: {quoted}")

    con = sqlite3.connect(DB)
    for rec in all_recs:
        for h in ("H1", "H2", "H3"):
            part = rec.get(h) or {}
            con.execute("INSERT OR REPLACE INTO paper_evidence(arxiv_id, hop, hypothesis, related, quote, "
                        "quote_verified, why, delivery_iv, planted_error, n_participants, study_type, title, score) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (rec["arxiv_id"], args.hop, h, part.get("related"), part.get("quote"),
                         part.get("quote_verified"), part.get("why"),
                         rec.get("delivery_modality_manipulated"), rec.get("planted_error"),
                         str(rec.get("n_participants")), rec.get("study_type"),
                         rec.get("title") or "", rec.get("score")))
        con.execute("INSERT OR IGNORE INTO papers(arxiv_id, title, source_file, source_type, status, "
                    "layer_reached, direction, added_by) VALUES(?,?,?,'pdf','pending',1,?, 'snowball')",
                    (rec["arxiv_id"], rec.get("title") or "", os.path.relpath(
                        (rec.get("pdf_path") or os.path.join(PDFDIR, f"{rec['arxiv_id']}.pdf")), ROOT),
                     "auxiliary" if not any((rec.get(h) or {}).get("related") == "yes" for h in ("H1", "H2", "H3")) else "no-direction"))
    con.commit()

    ranked = sorted(all_recs, key=lambda r: (-r.get("score", 0), r["arxiv_id"]))
    picks = [r for r in ranked if r.get("score", 0) > 0 and
             any((r.get(h) or {}).get("related") == "yes" and (r.get(h) or {}).get("quote_verified")
                 for h in ("H1", "H2", "H3"))][:args.top]
    for i, r in enumerate(picks, 1):
        con.execute("INSERT OR REPLACE INTO chain_seeds(hop, arxiv_id, title, score, reason, selected_by) "
                    "VALUES(?,?,?,?,?,?)",
                    (args.hop + 1, r["arxiv_id"], r.get("title") or "", r["score"],
                     f"hop{args.hop} rank {i}: verified quotes for "
                     f"{','.join(h for h in ('H1','H2','H3') if (r.get(h) or {}).get('related')=='yes')}",
                     "rule"))
    con.commit()

    lines = [f"# Chain reaction — hop {args.hop}",
             "",
             f"- seeds: {len(data['seeds'])}; unique references: {data['n_refs']}; "
             f"resolved to arXiv: {data['n_resolved_arxiv']} ({data['coverage']*100:.0f}%)",
             f"- distinct arXiv papers analysed: {len(all_recs)}; at least one verified quote: {quoted}",
             "",
             "## Nominated seeds for the next hop (verified verbatim evidence only)",
             "",
             "| # | arxiv | score | year | delivery IV | planted error | N | H1/H2/H3 | title |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(picks, 1):
        hs = "/".join((r.get(h) or {}).get("related", "-")[0].upper() for h in ("H1", "H2", "H3"))
        lines.append(f"| {i} | {r['arxiv_id']} | {r['score']} | {r.get('year') or '-'} | "
                     f"{r.get('delivery_modality_manipulated','-')} | {r.get('planted_error','-')} | "
                     f"{r.get('n_participants','-')} | {hs} | {(r.get('title') or '')[:70].replace('|','/')} |")
    lines += ["", "## Everything analysed, ranked (top 40)", "",
              "| # | arxiv | score | D | P | title | H1 quote | H2 quote | H3 quote |",
              "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(ranked[:40], 1):
        def q(h):
            part = r.get(h) or {}
            if part.get("related") == "no":
                return "-"
            mark = "" if part.get("quote_verified") else " (UNVERIFIED)"
            return (re.sub(r"\s+", " ", part.get("quote") or "")[:70].replace("|", "/") + mark) or "-"
        lines.append(f"| {i} | {r['arxiv_id']} | {r.get('score')} | "
                     f"{'Y' if r.get('delivery_modality_manipulated')=='yes' else '-'} | "
                     f"{'Y' if r.get('planted_error')=='yes' else '-'} | "
                     f"{(r.get('title') or '')[:58].replace('|','/')} | {q('H1')} | {q('H2')} | {q('H3')} |")
    report = os.path.join(OUT, f"hop{args.hop}_report.md")
    open(report, "w").write("\n".join(lines) + "\n")
    print(f"report -> {report}  ({len(picks)} seed nominations)")
    con.close()


if __name__ == "__main__":
    main()
