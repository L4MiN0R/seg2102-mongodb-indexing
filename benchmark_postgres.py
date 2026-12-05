# benchmark_postgres.py - same experiment on PostgreSQL
import time, statistics, csv, psycopg2

conn = psycopg2.connect(host="localhost", port=5432, user="postgres", password="pass", dbname="postgres")
conn.autocommit = True
cur = conn.cursor()
RUNS = 20
COLS = "tconst,title_type,title,release_year,runtime_min,rating,votes,genre"

STRATEGIES = {
    "A_none": [],
    "B_single": ["CREATE INDEX ix_b ON {t} (genre)"],
    "C_compound": ["CREATE INDEX ix_c ON {t} (genre, release_year, rating DESC)"],
    "D_text": ["CREATE INDEX ix_d ON {t} USING GIN (to_tsvector('english', title))"],
}

def timed(sql, runs=RUNS):
    t = []
    for _ in range(runs):
        s = time.perf_counter(); cur.execute(sql); cur.fetchall()
        t.append((time.perf_counter() - s) * 1000)
    t.sort()
    return round(statistics.mean(t), 3), round(t[int(len(t) * 0.95) - 1], 3)

def drop_indexes(t):
    for ix in ["ix_b", "ix_c", "ix_d"]:
        cur.execute(f"DROP INDEX IF EXISTS {ix}")

rows = []
for name in ["movies_10k", "movies_100k", "movies_1m"]:
    t = name
    cur.execute(f"DROP TABLE IF EXISTS {t}")
    cur.execute(f"""CREATE TABLE {t} (tconst text PRIMARY KEY, title_type text, title text,
        release_year double precision, runtime_min double precision, rating double precision,
        votes bigint, genre text)""")
    with open(f"data/{name}.csv", encoding="utf-8") as f:
        cur.copy_expert(f"COPY {t} ({COLS}) FROM STDIN WITH CSV HEADER", f)
    cur.execute(f"ANALYZE {t}")
    print("loaded", t)

    for strat, stmts in STRATEGIES.items():
        drop_indexes(t)
        s = time.perf_counter()
        for st in stmts:
            cur.execute(st.format(t=t))
        build_ms = round((time.perf_counter() - s) * 1000, 1)
        cur.execute(f"ANALYZE {t}")
        cur.execute(f"SELECT pg_indexes_size('{t}') - pg_relation_size('{t}_pkey')")
        idx_mb = round(cur.fetchone()[0] / 1e6, 2)

        q3 = (f"SELECT * FROM {t} WHERE to_tsvector('english', title) @@ to_tsquery('english','love') LIMIT 100"
              if strat == "D_text" else f"SELECT * FROM {t} WHERE title ILIKE '%love%' LIMIT 100")
        queries = {
            "Q1_equality": f"SELECT * FROM {t} WHERE genre='Drama' LIMIT 100",
            "Q2_range_sort": f"SELECT * FROM {t} WHERE genre='Comedy' AND release_year BETWEEN 2000 AND 2010 ORDER BY rating DESC LIMIT 100",
            "Q3_text": q3,
        }
        for qname, sql in queries.items():
            avg, p95 = timed(sql)
            cur.execute("EXPLAIN " + sql)
            plan = " | ".join(r[0].strip() for r in cur.fetchall())
            used_index = "Index" in plan or "Bitmap" in plan
            rows.append([name, strat, qname, avg, p95, used_index, idx_mb, build_ms, ""])
            print(name, strat, qname, "avg", avg, "ms  p95", p95, "index used", used_index)

        s = time.perf_counter()
        for i in range(1000):
            cur.execute(f"INSERT INTO {t} ({COLS}) VALUES (%s,'movie',%s,2020,100,7.0,10,'Drama')",
                        (f"bench{i}", f"Bench Movie {i}"))
        ins_ms = round((time.perf_counter() - s) * 1000 / 1000, 3)
        cur.execute(f"DELETE FROM {t} WHERE tconst LIKE 'bench%'")
        rows.append([name, strat, "INSERT_1doc", "", "", "", idx_mb, build_ms, ins_ms])
        print(name, strat, "insert avg per row", ins_ms, "ms  index size", idx_mb, "MB")
    drop_indexes(t)
    cur.execute(f"DROP TABLE {t}")

with open("results_postgres.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["table","strategy","query","avg_ms","p95_ms","index_used",
                "index_mb","index_build_ms","insert_ms_per_row"])
    w.writerows(rows)
print("saved results_postgres.csv")