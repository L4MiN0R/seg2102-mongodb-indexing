# benchmark.py - MongoDB indexing strategies benchmark
import time, statistics, csv
from pymongo import MongoClient, ASCENDING, DESCENDING, TEXT

db = MongoClient("mongodb://localhost:27017")["moviesdb"]
RUNS = 20
STRATEGIES = {
    "A_none": [],
    "B_single": [[("genre", ASCENDING)]],
    "C_compound": [[("genre", ASCENDING), ("release_year", ASCENDING), ("rating", DESCENDING)]],
    "D_text": [[("title", TEXT)]],
}

def timed(fn, runs=RUNS):
    t = []
    for _ in range(runs):
        s = time.perf_counter(); fn(); t.append((time.perf_counter() - s) * 1000)
    t.sort()
    return round(statistics.mean(t), 3), round(t[int(len(t) * 0.95) - 1], 3)

def queries(col, strat):
    q1 = {"genre": "Drama"}
    q2 = {"genre": "Comedy", "release_year": {"$gte": 2000, "$lte": 2010}}
    if strat == "D_text":
        q3 = {"$text": {"$search": "love"}}
    else:
        q3 = {"title": {"$regex": "love", "$options": "i"}}
    return {
        "Q1_equality": (lambda: list(col.find(q1).limit(100)), q1, None),
        "Q2_range_sort": (lambda: list(col.find(q2).sort("rating", -1).limit(100)), q2, [("rating", -1)]),
        "Q3_text": (lambda: list(col.find(q3).limit(100)), q3, None),
    }

rows = []
for name in ["movies_10k", "movies_100k", "movies_1m"]:
    col = db[name]
    for strat, idx_list in STRATEGIES.items():
        col.drop_indexes()
        s = time.perf_counter()
        for keys in idx_list:
            col.create_index(keys)
        build_ms = round((time.perf_counter() - s) * 1000, 1)
        stats = db.command("collstats", name)
        idx_mb = round((stats["totalIndexSize"] - stats["indexSizes"]["_id_"]) / 1e6, 2)

        for qname, (fn, filt, sort) in queries(col, strat).items():
            avg, p95 = timed(fn)
            cur = col.find(filt).limit(100)
            if sort: cur = cur.sort(sort)
            ex = cur.explain()["executionStats"]
            rows.append([name, strat, qname, avg, p95, ex["totalDocsExamined"], idx_mb, build_ms, ""])
            print(name, strat, qname, "avg", avg, "ms  p95", p95, "docsExamined", ex["totalDocsExamined"])

        docs = [{"title": f"Bench Movie {i}", "genre": "Drama", "release_year": 2020,
                 "rating": 7.0, "votes": 10, "bench": True} for i in range(1000)]
        s = time.perf_counter()
        for d in docs:
            col.insert_one(dict(d))
        ins_ms = round((time.perf_counter() - s) * 1000 / 1000, 3)
        col.delete_many({"bench": True})
        rows.append([name, strat, "INSERT_1doc", "", "", "", idx_mb, build_ms, ins_ms])
        print(name, strat, "insert avg per doc", ins_ms, "ms  index size", idx_mb, "MB")
    col.drop_indexes()

with open("results_mongo.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["collection","strategy","query","avg_ms","p95_ms","docs_examined",
                "index_mb","index_build_ms","insert_ms_per_doc"])
    w.writerows(rows)
print("saved results_mongo.csv")