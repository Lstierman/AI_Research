#!/usr/bin/env python3
"""Init the pipeline state DB from schema.sql. Usage: python init_db.py [db_path]"""
import sqlite3, sys, os
db = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "pipeline_state.db")
schema = os.path.join(os.path.dirname(__file__), "schema.sql")
con = sqlite3.connect(db)
con.executescript(open(schema).read())
con.commit()
tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print(f"DB initialized: {db}")
print(f"Tables: {', '.join(sorted(tables))}")
