# prepare_imdb.py - build data/IMDBCombined.csv from the official IMDb files
# Download first into data/:
#   https://datasets.imdbws.com/title.basics.tsv.gz
#   https://datasets.imdbws.com/title.ratings.tsv.gz
import pandas as pd

basics = pd.read_csv("data/title.basics.tsv.gz", sep="\t", na_values="\\N", quoting=3, dtype=str,
                     usecols=["tconst", "titleType", "primaryTitle", "startYear", "runtimeMinutes", "genres"])
ratings = pd.read_csv("data/title.ratings.tsv.gz", sep="\t", na_values="\\N")
df = basics.merge(ratings, on="tconst", how="inner")
df.to_csv("data/IMDBCombined.csv", index=False)
print("rows:", len(df))