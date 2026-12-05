# security_tests.py - data integrity, NoSQL injection, access control
import psycopg2
from pymongo import MongoClient
from pymongo.errors import WriteError

out = []
def log(s): print(s); out.append(s)
db = MongoClient("mongodb://localhost:27017")["moviesdb"]

# 1) Data integrity: MongoDB schema validation
db.drop_collection("movies_validated")
db.create_collection("movies_validated", validator={"$jsonSchema": {
    "bsonType": "object", "required": ["title", "rating"],
    "properties": {"title": {"bsonType": "string"},
                   "rating": {"bsonType": ["double", "int"], "minimum": 0, "maximum": 10}}}})
col = db["movies_validated"]
col.insert_one({"title": "Valid Movie", "rating": 7.5})
log("[Integrity] valid document accepted")
for bad in [{"title": "Bad Rating", "rating": -3}, {"rating": 5.0}, {"title": 123, "rating": 5.0}]:
    try:
        col.insert_one(bad); log(f"[Integrity] NOT rejected: {bad}")
    except WriteError:
        log(f"[Integrity] rejected invalid document: {bad}")

# 2) Security: NoSQL injection
users = db["users_demo"]; users.drop()
users.insert_many([{"username": "admin", "password": "S3cret!"}, {"username": "alice", "password": "pass123"}])
attack = {"username": "admin", "password": {"$ne": None}}
r = users.find_one(attack)
log(f"[Injection] UNSAFE login with password={{'$ne': None}} -> {'LOGGED IN as ' + r['username'] if r else 'blocked'}")
def safe_login(u, p):
    if not isinstance(u, str) or not isinstance(p, str):
        return None
    return users.find_one({"username": u, "password": p})
log(f"[Injection] SAFE login with same attack -> {'LOGGED IN' if safe_login(attack['username'], attack['password']) else 'blocked'}")

# 3) Access control: PostgreSQL roles (read-only user)
conn = psycopg2.connect(host="localhost", user="postgres", password="pass", dbname="postgres")
conn.autocommit = True; cur = conn.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS acl_demo (id int, title text)")
cur.execute("DROP ROLE IF EXISTS analyst")
cur.execute("CREATE ROLE analyst LOGIN PASSWORD 'readonly'")
cur.execute("GRANT SELECT ON acl_demo TO analyst")
c2 = psycopg2.connect(host="localhost", user="analyst", password="readonly", dbname="postgres")
c2.autocommit = True; k = c2.cursor()
k.execute("SELECT count(*) FROM acl_demo"); log("[Access] read-only user can SELECT")
try:
    k.execute("INSERT INTO acl_demo VALUES (1, 'hack')"); log("[Access] INSERT NOT blocked")
except psycopg2.errors.InsufficientPrivilege:
    log("[Access] read-only user INSERT blocked: permission denied")

open("security_results.txt", "w").write("\n".join(out))
print("saved security_results.txt")