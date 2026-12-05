# generate_data.py - load real IMDb data (IMDBCombined.csv) into MongoDB + CSV
import pandas as pd
from pymongo import MongoClient

df = pd.read_csv("data/IMDBCombined.csv")
df = df.rename(columns={"primaryTitle":"title","titleType":"title_type",
                        "startYear":"release_year","runtimeMinutes":"runtime_min",
                        "averageRating":"rating","numVotes":"votes"})
df.loc[df["runtime_min"] > 1000, "runtime_min"] = None   # remove bad values
df["genre"] = df["genres"].fillna("Unknown").str.split(",").str[0]
df = df.drop(columns=["genres"]).sample(frac=1, random_state=42)
print("total real titles:", len(df))

db = MongoClient("mongodb://localhost:27017")["moviesdb"]
for size, name in [(10_000,"movies_10k"), (100_000,"movies_100k"), (1_000_000,"movies_1m")]:
    sub = df.head(size)
    sub.to_csv(f"data/{name}.csv", index=False)
    docs = [{k: v for k, v in r.items() if pd.notna(v)} for r in sub.to_dict("records")]
    db[name].drop()
    for i in range(0, len(docs), 10_000):
        db[name].insert_many(docs[i:i+10_000], ordered=False)
    print(name, db[name].count_documents({}))