"""
FireWatch Antalya — Spatial SQL Query Runner & CSV Exporter (W3)
Executes all 6 PostGIS queries in database/02_spatial_queries.sql, prints formatted
previews with latencies, and exports CSVs to data/processed/.
"""

import os
import re
import time

import pandas as pd
import psycopg2

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://firewatch_user:firewatch_pass@localhost:5434/firewatch_antalya",
)

SQL_FILE = os.path.join(os.path.dirname(__file__), "..", "database", "02_spatial_queries.sql")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)


def parse_named_queries(path: str) -> list[tuple[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    parts = re.split(r"--\s*>>>\s*QUERY:\s*(\w+)\s*\n", text)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def main():
    queries = parse_named_queries(SQL_FILE)
    print(f"Loaded {len(queries)} named spatial queries from {SQL_FILE}\n")

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    for name, sql in queries:
        t0 = time.perf_counter()
        cur.execute(sql)
        rows = cur.fetchall()
        ms = (time.perf_counter() - t0) * 1000.0
        cols = [d[0] for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)
        out_csv = os.path.join(OUT_DIR, f"{name}.csv")
        df.to_csv(out_csv, index=False)

        print("=" * 88)
        print(f"QUERY: {name} | Rows: {len(df)} | Latency: {ms:.1f} ms | Exported: {out_csv}")
        print("=" * 88)
        print(df.head(15).to_string(index=False))
        print()

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
