# make_charts.py - build report figures from results CSVs
import os
import pandas as pd
import matplotlib.pyplot as plt

os.makedirs("figures", exist_ok=True)
m = pd.read_csv("results_mongo.csv").rename(columns={"collection": "dataset", "insert_ms_per_doc": "insert_ms"})
p = pd.read_csv("results_postgres.csv").rename(columns={"table": "dataset", "insert_ms_per_row": "insert_ms"})
SIZES = {"movies_10k": 10_000, "movies_100k": 100_000, "movies_1m": 1_000_000}
STRATS = ["A_none", "B_single", "C_compound", "D_text"]
LABELS = ["No index", "Single-field", "Compound", "Text"]

def line_chart(df, query, title, fname):
    plt.figure(figsize=(7, 4.5))
    for s, lab in zip(STRATS, LABELS):
        d = df[(df["strategy"] == s) & (df["query"] == query)].copy()
        d["n"] = d["dataset"].map(SIZES)
        d = d.sort_values("n")
        plt.plot(d["n"], d["avg_ms"].astype(float), marker="o", label=lab)
    plt.xscale("log"); plt.yscale("log")
    plt.xlabel("Number of records (log scale)"); plt.ylabel("Average latency (ms, log scale)")
    plt.title(title); plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(f"figures/{fname}", dpi=200); plt.close()

def bar_1m(col, query, ylabel, title, fname):
    vals_m, vals_p = [], []
    for s in STRATS:
        fm = (m["dataset"] == "movies_1m") & (m["strategy"] == s)
        fp = (p["dataset"] == "movies_1m") & (p["strategy"] == s)
        if query:
            fm &= m["query"] == query; fp &= p["query"] == query
        vals_m.append(float(m[fm][col].dropna().iloc[0]))
        vals_p.append(float(p[fp][col].dropna().iloc[0]))
    x = range(len(STRATS)); w = 0.38
    plt.figure(figsize=(7, 4.5))
    b1 = plt.bar([i - w/2 for i in x], vals_m, w, label="MongoDB")
    b2 = plt.bar([i + w/2 for i in x], vals_p, w, label="PostgreSQL")
    plt.bar_label(b1, fmt="%.1f", fontsize=8); plt.bar_label(b2, fmt="%.1f", fontsize=8)
    plt.xticks(list(x), LABELS); plt.ylabel(ylabel); plt.title(title)
    plt.legend(); plt.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(f"figures/{fname}", dpi=200); plt.close()

line_chart(m, "Q2_range_sort", "MongoDB: range + sort query latency vs data size", "fig1_mongo_q2_scaling.png")
line_chart(p, "Q2_range_sort", "PostgreSQL: range + sort query latency vs data size", "fig2_pg_q2_scaling.png")
bar_1m("avg_ms", "Q2_range_sort", "Average latency (ms)", "Range + sort query at 1M records", "fig3_q2_1m_compare.png")
bar_1m("avg_ms", "Q3_text", "Average latency (ms)", "Text search query at 1M records", "fig4_q3_1m_compare.png")
bar_1m("index_mb", "Q1_equality", "Index size (MB)", "Index storage cost at 1M records", "fig5_index_size_1m.png")
bar_1m("insert_ms", "INSERT_1doc", "Insert time per record (ms)", "Write cost at 1M records", "fig6_insert_1m.png")
print("saved 6 figures in figures/")