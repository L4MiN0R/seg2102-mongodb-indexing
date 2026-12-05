\# MongoDB vs PostgreSQL - Indexing Benchmark

Group project for SEG2102 Database Management Systems.



\## What we wanted to find out

When a database gets bigger, queries without an index get slow. But indexes also take space and make inserts slower. We wanted to see which kind of index (none, single-field, compound or text) works best at different data sizes, and how MongoDB compares with PostgreSQL.



\## Data

We used the free IMDb datasets (title.basics and title.ratings), joined on tconst. That gave about 1.74 million real titles. We shuffled them with seed 42 and took 3 samples: 10k, 100k and 1M.

The data is too big for GitHub so it's not here. You can rebuild it with prepare\_imdb.py.



\## Setup

MongoDB 7 and PostgreSQL 16 in Docker on one laptop (4 CPUs, about 3.6 GB RAM for Docker), Python 3.13, Windows 11.



\## What we tested

We tried 4 setups on both databases:

A = no index, B = index on genre, C = one index on genre + year + rating together, D = text index on title.

(In PostgreSQL B and C are normal B-tree indexes and D is a GIN full-text index.)



Queries:

Q1 - get 100 Drama titles

Q2 - get 100 Comedy titles from 2000-2010, highest rating first

Q3 - search titles with the word "love"

Insert - insert 1000 rows one at a time, then take the average



Each query was run 20 times. We kept the average time and the p95.

For MongoDB we also saved how many docs it had to scan, and for PostgreSQL whether it used the index or not.

We also saved index size and how long each index took to build.



\## How to run

First start the two databases in Docker:



&#x20;   docker run -d --name mongo -p 27017:27017 mongo:7

&#x20;   docker run -d --name pg -e POSTGRES\_PASSWORD=pass -p 5432:5432 postgres:16



Then install the libraries and run the scripts in this order:



&#x20;   pip install -r requirements.txt

&#x20;   python prepare\_imdb.py

&#x20;   python generate\_data.py

&#x20;   python benchmark.py

&#x20;   python benchmark\_postgres.py

&#x20;   python make\_charts.py

&#x20;   python security\_tests.py



\## Files

results\_mongo.csv and results\_postgres.csv - raw results

figures/ - charts used in the report

security\_results.txt - schema validation, NoSQL injection and access control tests

screenshots/ - screenshots from each run



\## Limitations

\- The insert test isn't totally fair: PostgreSQL saves every insert to disk right away, MongoDB uses lighter default settings.

\- Everything ran on one laptop with Docker on Windows, so exact times depend on the hardware.

\- Q1 only asks for 100 rows of a very common genre, so indexes don't change much there. Q2 is the better comparison.

