#!/usr/bin/env python3
"""ReviewAid headless extraction runner (P1-4, gap-list item 4).

Input: list of PDFs (+ field template lit_triage/extract_fields.json)
Output: per-paper JSON with fields Modality / Anthropomorphism_level /
Content_accuracy / Planted_error / Design / N / DV_list / H1-H3 direction /
Key_numbers, plus a non-empty-rate summary.

LLM: beam via OpenAI-compatible endpoint. Config from lit_triage/.env:
  OPENCODE_CONSOLE_TOKEN  (secret; never commit)
  BEAM_BASE_URL           (OpenAI-compatible base URL)
  BEAM_MODEL              (default: beam-contributor)
Optional: OPENCODE_SESSION_HEADER (x-opencode-session header).

--mock mode: no LLM call; fills fields with text heuristics + 'mock' markers.
Used to validate the pipeline structure before beam credentials exist.

Usage (run with the lit_triage venv python):
  lit_triage/venv/bin/python lit_triage/tools/runner.py paper1.pdf paper2.pdf
  lit_triage/venv/bin/python lit_triage/tools/runner.py --mock paper1.pdf
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_TEMPLATE = os.path.join(ROOT, "lit_triage", "extract_fields.json")
DEFAULT_OUTDIR = os.path.join(ROOT, "lit_triage", "output", "extract")
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
MAX_CHARS = 60000  # prompt text cap (~15k tokens)

def load_env():
    """Load lit_triage/.env if present (never commit it)."""
    if os.path.exists(ENV_FILE):
        for line in open(ENV_FILE):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

def pdf_text(path, max_chars=MAX_CHARS):
    import fitz
    doc = fitz.open(path)
    parts = []
    total = 0
    for page in doc:
        t = page.get_text()
        parts.append(t)
        total += len(t)
        if total >= max_chars:
            break
    doc.close()
    return " ".join(" ".join(p.split()) for p in parts)[:max_chars]

FIELD_KEYS = None  # set in main from template

def mock_extract(text):
    """Heuristic filler used only for --mock validation runs."""
    n_m = re.search(r"\bN\s*=\s*([0-9,]+)", text) or re.search(r"\b([0-9,]{2,7})\s+participants", text)
    design = "unknown"
    for kw, val in [("randomized controlled", "RCT"), ("within-subjects", "within-subjects experiment"),
                    ("between-subjects", "between-subjects experiment"), ("pre-registered", "pre-registered study"),
                    ("meta-analysis", "meta-analysis"), ("qualitative", "qualitative study")]:
        if kw in text.lower():
            design = val
            break
    dv = [m.group(0) for m in re.finditer(r"\b(accuracy|accuracy|trust|confidence|override|adoption|error rate)\b", text.lower())][:5]
    return {
        "Modality": "unknown (mock)",
        "Anthropomorphism_level": "unknown (mock)",
        "Content_accuracy": "unknown (mock)",
        "Planted_error": "unknown (mock)",
        "Design": design if design != "unknown" else "unknown (mock)",
        "N": n_m.group(1) if n_m else "NA (mock)",
        "DV_list": ", ".join(dict.fromkeys(dv)) if dv else "unknown (mock)",
        "H1_direction": "no-direction (mock)",
        "H2_direction": "no-direction (mock)",
        "H3_direction": "no-direction (mock)",
        "Key_numbers": "mock run — no LLM extraction",
    }

def beam_extract(text, template):
    from openai import OpenAI
    api_key = os.environ.get("OPENCODE_CONSOLE_TOKEN")
    base_url = os.environ.get("BEAM_BASE_URL")
    model = os.environ.get("BEAM_MODEL", "beam-contributor")
    if not api_key or not base_url:
        raise SystemExit("beam config missing: set OPENCODE_CONSOLE_TOKEN and BEAM_BASE_URL in lit_triage/.env (or use --mock)")
    headers = {}
    hdr = os.environ.get("OPENCODE_SESSION_HEADER")
    if hdr:
        headers["x-opencode-session"] = hdr
    client = OpenAI(api_key=api_key, base_url=base_url, default_headers=headers or None)
    fields_desc = "\n".join(f"- {k}: {v}" for k, v in template["fields"].items())
    system = template["system_prompt"] + "\n\nField definitions:\n" + "\n".join(
        f"- {k}: {v}" for k, v in template["fields"].items())
    out = None
    for mt in (4096, 8192):  # retry once with larger budget if reasoning eats the first
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": text}],
            temperature=0.1, max_tokens=mt)
        out = resp.choices[0].message.content
        if out is not None:
            break
    if out is None:
        raise ValueError("model returned no content after retries (reasoning token exhaustion)")
    # strip code fences / extract first JSON object
    m = re.search(r"\{.*\}", out, re.S)
    if not m:
        raise ValueError(f"no JSON in model output: {out[:200]}")
    data = json.loads(m.group(0))
    return {k: data.get(k, "NA") for k in FIELD_KEYS}

def main():
    global FIELD_KEYS
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--mock", action="store_true", help="no LLM; heuristic fill (validation only)")
    args = ap.parse_args()

    template = json.load(open(args.template))
    FIELD_KEYS = list(template["fields"].keys())
    load_env()
    os.makedirs(args.outdir, exist_ok=True)

    results = []
    for path in args.pdfs:
        if not os.path.exists(path):
            print(f"SKIP missing: {path}", file=sys.stderr)
            continue
        text = pdf_text(path)
        try:
            fields = mock_extract(text) if args.mock else beam_extract(text, template)
            source = "mock" if args.mock else f"beam:{os.environ.get('BEAM_MODEL', 'beam-contributor')}"
        except Exception as e:
            print(f"EXTRACT FAILED {path}: {e}", file=sys.stderr)
            fields = {k: f"ERROR: {e}" for k in FIELD_KEYS}
            source = "error"
        missing = [k for k, v in fields.items()
                   if not v or str(v).strip() in ("", "NA", "unknown")
                   or str(v).startswith("ERROR:")]
        rec = {"file": os.path.basename(path), "source": source,
               "chars": len(text), "fields": fields,
               "non_empty": len(FIELD_KEYS) - len(missing), "total_fields": len(FIELD_KEYS)}
        results.append(rec)
        out_path = os.path.join(args.outdir, os.path.basename(path).rsplit(".", 1)[0] + ".json")
        json.dump(rec, open(out_path, "w"), indent=1, ensure_ascii=False)
        print(f"{rec['file']}: source={source} non_empty={rec['non_empty']}/{len(FIELD_KEYS)} -> {out_path}")

    if results:
        tot = sum(r["non_empty"] for r in results)
        poss = len(FIELD_KEYS) * len(results)
        print(f"\nSUMMARY: {tot}/{poss} fields non-empty ({100*tot/poss:.0f}%) across {len(results)} papers")

if __name__ == "__main__":
    main()