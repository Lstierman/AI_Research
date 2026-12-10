-- Pipeline state DB schema (SQLite). Single source of truth for the orchestrator.
CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY,
    arxiv_id TEXT,
    doi TEXT,
    title TEXT,
    source_file TEXT,          -- corpus path or download URL
    source_type TEXT,          -- tex | pdf | html | none
    layer_reached INTEGER DEFAULT 0,   -- 0..5 furthest layer completed
    status TEXT DEFAULT 'pending',     -- pending|active|done|failed|blocked|retry_tomorrow|no_arxiv
    direction TEXT,             -- for|against|no-direction|auxiliary (H-specific verdicts in h_verdicts)
    added_by TEXT,              -- ppt_seed | arxiv_search | snowball | crossref | manual
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(arxiv_id), UNIQUE(doi)
);
CREATE TABLE IF NOT EXISTS h_verdicts (
    paper_id INTEGER REFERENCES papers(id),
    hypothesis TEXT,            -- H1|H2|H3
    verdict TEXT,               -- for|against|no-direction
    evidence TEXT,              -- verbatim quote or field extract
    checked_by TEXT,            -- beam|human
    PRIMARY KEY (paper_id, hypothesis)
);
CREATE TABLE IF NOT EXISTS retries (
    paper_id INTEGER REFERENCES papers(id),
    layer INTEGER,
    reason TEXT,                -- quota_429 | service_error | missing_tool | config_missing
    retry_after TEXT,
    PRIMARY KEY (paper_id, layer)
);
CREATE TABLE IF NOT EXISTS checkpoints (
    name TEXT PRIMARY KEY,      -- gate1_template | gate2_top_review | gate3_final
    status TEXT DEFAULT 'open', -- open|passed|blocked
    requested_at TEXT,
    passed_at TEXT,
    note TEXT
);
CREATE TABLE IF NOT EXISTS tool_gaps (
    tool TEXT PRIMARY KEY,      -- e.g. sqlite_db, beam_env, coci_dump, headless_runner
    status TEXT DEFAULT 'missing', -- missing|present|verified
    checked_at TEXT DEFAULT (datetime('now')),
    note TEXT
);
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY,
    round INTEGER,
    decision TEXT, layer INTEGER, payload TEXT, reason TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
