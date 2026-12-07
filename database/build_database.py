"""Build exchange_finder.db from full_list.xlsx + team data.

HOW TO RUN (from the project folder):   python database/build_database.py
You only need this if you change the source data. The finished database is already included.

Sources
- full_list.xlsx (team): universities, country food/transport/rent, scholarship, fields, languages.
- Student and Record from the earlier clean database (Joyce's CSVs, already cleaned).
- Generated (seeded, demo only): city size multipliers, terms offered, application history.
Every change to the source values is written to data_changes.csv.
"""
import csv, json, random, sqlite3, sys
from pathlib import Path
import pandas as pd
from cities import CITY, TIER
from nthu import COLLEGES

HERE = Path(__file__).parent
XLSX = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "source" / "full_list.xlsx"        # team spreadsheet
OLD_DB = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "source" / "team_records.db"     # Joyce's students + records
OUT = HERE / "exchange_finder.db"
TERMS = ["Fall 2023", "Spring 2024", "Fall 2024", "Spring 2025", "Fall 2025", "Spring 2026"]
DEMAND = {"A": 2.4, "B": 1.6, "C": 1.0, "D": 0.5}     # applicants per spot, by popularity grade
rng = random.Random(2026)
changes = []

def log(table, key, column, old, new, reason):
    changes.append({"table": table, "key": key, "column": column, "old": old, "new": new, "reason": reason})

def r500(x):
    return int(round(x / 500.0) * 500)

df = pd.read_excel(XLSX)
old = sqlite3.connect(OLD_DB)
quota = dict(old.execute("SELECT uni_id, quota FROM Host_University").fetchall())

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE Country (country_id INTEGER PRIMARY KEY, country_name TEXT NOT NULL UNIQUE,
  food INTEGER NOT NULL, transport INTEGER NOT NULL, rent INTEGER NOT NULL,
  scholarship_amount INTEGER NOT NULL CHECK (scholarship_amount >= 0));
CREATE TABLE City (city_id INTEGER PRIMARY KEY, city_name TEXT NOT NULL,
  country_id INTEGER NOT NULL REFERENCES Country(country_id),
  size_tier TEXT NOT NULL CHECK (size_tier IN ('Major city','Mid-size city','Small university town')),
  food INTEGER NOT NULL, transport INTEGER NOT NULL, rent INTEGER NOT NULL,
  UNIQUE (city_name, country_id));
CREATE TABLE University (uni_id INTEGER PRIMARY KEY, uni_name TEXT NOT NULL UNIQUE,
  city_id INTEGER NOT NULL REFERENCES City(city_id),
  qs_rank INTEGER NOT NULL CHECK (qs_rank > 0), qs_rank_open_ended INTEGER NOT NULL DEFAULT 0 CHECK (qs_rank_open_ended IN (0,1)),
  eng_program TEXT NOT NULL CHECK (eng_program IN ('YES','NO')),
  english_requirement TEXT CHECK (english_requirement IN ('A1','A2','B1','B2','C1','C2')),
  other_language TEXT,
  degree_undergrad TEXT NOT NULL CHECK (degree_undergrad IN ('Yes','No')),
  degree_master TEXT NOT NULL CHECK (degree_master IN ('Yes','No')),
  degree_doc TEXT NOT NULL CHECK (degree_doc IN ('Yes','No')),
  popularity_category TEXT NOT NULL CHECK (popularity_category IN ('A','B','C','D')),
  quota INTEGER NOT NULL CHECK (quota > 0),
  terms_offered TEXT NOT NULL CHECK (terms_offered IN ('Fall','Spring','Fall & Spring')));
CREATE TABLE Field (field_id INTEGER PRIMARY KEY, field_name TEXT NOT NULL UNIQUE);
CREATE TABLE University_Field (uni_id INTEGER NOT NULL REFERENCES University(uni_id),
  field_id INTEGER NOT NULL REFERENCES Field(field_id), PRIMARY KEY (uni_id, field_id));
CREATE TABLE NTHU_College (college_id INTEGER PRIMARY KEY, college_name TEXT NOT NULL UNIQUE);
CREATE TABLE NTHU_Department (dept_id INTEGER PRIMARY KEY, dept_name TEXT NOT NULL UNIQUE,
  college_id INTEGER NOT NULL REFERENCES NTHU_College(college_id));
CREATE TABLE Department_Field (dept_id INTEGER NOT NULL REFERENCES NTHU_Department(dept_id),
  field_id INTEGER NOT NULL REFERENCES Field(field_id), PRIMARY KEY (dept_id, field_id));
CREATE TABLE Student (student_id TEXT PRIMARY KEY, student_name TEXT NOT NULL,
  college_id INTEGER NOT NULL REFERENCES NTHU_College(college_id),
  degree TEXT NOT NULL CHECK (degree IN ('Undergraduate','Master','Doctoral')));
CREATE TABLE Record (exchange_id TEXT PRIMARY KEY, uni_id INTEGER NOT NULL REFERENCES University(uni_id),
  student_id TEXT NOT NULL UNIQUE REFERENCES Student(student_id), start_date TEXT, end_date TEXT, term TEXT);
CREATE TABLE Application (application_id INTEGER PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES Student(student_id),
  uni_id INTEGER NOT NULL REFERENCES University(uni_id), term TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('Accepted','Rejected','Waitlisted','Withdrawn')),
  UNIQUE (student_id, uni_id, term));

-- Chance of getting in: average applications per offered term (2023-2026) divided by spots per term.
CREATE VIEW v_university_chance AS
SELECT u.uni_id, u.uni_name, u.quota,
       COUNT(a.application_id) AS applications,
       SUM(a.status = 'Accepted') AS accepted,
       ROUND(1.0 * COUNT(a.application_id) / (CASE WHEN u.terms_offered = 'Fall & Spring' THEN 6 ELSE 3 END) / u.quota, 2) AS applications_per_spot,
       CASE WHEN 1.0 * COUNT(a.application_id) / (CASE WHEN u.terms_offered = 'Fall & Spring' THEN 6 ELSE 3 END) / u.quota < 1 THEN 'High'
            WHEN 1.0 * COUNT(a.application_id) / (CASE WHEN u.terms_offered = 'Fall & Spring' THEN 6 ELSE 3 END) / u.quota <= 2 THEN 'Medium'
            ELSE 'Low' END AS chance
FROM University u LEFT JOIN Application a ON a.uni_id = u.uni_id
GROUP BY u.uni_id;

-- One row per university with everything the dashboard needs (the main SQL join).
CREATE VIEW v_university_profile AS
SELECT u.uni_id, u.uni_name, ci.city_name, ci.size_tier, co.country_name,
       u.qs_rank, u.qs_rank_open_ended, u.eng_program, u.english_requirement, u.other_language,
       u.degree_undergrad, u.degree_master, u.degree_doc, u.popularity_category, u.quota, u.terms_offered,
       ci.food, ci.transport, ci.rent, ci.food + ci.transport + ci.rent AS monthly_cost,
       co.scholarship_amount, ci.food + ci.transport + ci.rent - co.scholarship_amount AS net_cost,
       ch.applications_per_spot, ch.chance
FROM University u
JOIN City ci ON u.city_id = ci.city_id
JOIN Country co ON ci.country_id = co.country_id
JOIN v_university_chance ch ON ch.uni_id = u.uni_id;
"""

if OUT.exists():
    OUT.unlink()
con = sqlite3.connect(OUT)
con.executescript(SCHEMA)

# ---- Country (base costs from the sheet; identical for every row of a country)
countries = sorted(df["country"].unique())
cid = {c: i + 1 for i, c in enumerate(countries)}
for c in countries:
    r = df[df.country == c].iloc[0]
    con.execute("INSERT INTO Country VALUES (?,?,?,?,?,?)", (cid[c], c, int(r.Food), int(r.Transport), int(r.Rent), int(r.scholarship_amount)))

# ---- City (estimated by size tier from the country base)
city_ids = {}
for uid, (name, tier) in CITY.items():
    country = df.loc[df.uni_id == uid, "country"].iloc[0]
    key = (name, country)
    if key in city_ids:
        continue
    t = TIER[tier]
    r = df[df.country == country].iloc[0]
    city_ids[key] = len(city_ids) + 1
    con.execute("INSERT INTO City VALUES (?,?,?,?,?,?,?)", (city_ids[key], name, cid[country], t["name"],
                r500(r.Food * t["food"]), r500(r.Transport * t["transport"]), r500(r.Rent * t["rent"])))

# ---- Field
F = sorted({f.strip() for s in df.department for f in s.split(";")})
fid = {f: i + 1 for i, f in enumerate(F)}
con.executemany("INSERT INTO Field VALUES (?,?)", [(fid[f], f) for f in F])

# ---- University (+ fields)
for _, r in df.iterrows():
    uid = int(r.uni_id)
    rank_txt = str(r["QS Ranking"]).strip()
    open_ended = rank_txt.endswith("+")
    if open_ended:
        log("University", uid, "qs_rank", rank_txt, rank_txt.rstrip("+"), "stored as number; open_ended flag = 1")
    lang = None if pd.isna(r["Other Lang"]) else str(r["Other Lang"])
    if lang and lang != lang.strip():
        log("University", uid, "other_language", repr(lang), lang.strip(), "removed trailing space")
    lang = lang.strip() if lang else None
    req = None if pd.isna(r.english_requirement) else r.english_requirement
    if r.eng_program == "NO" and req:
        log("University", uid, "english_requirement", req, req, "kept: listed although not English-taught (team to confirm)")
    name = r.uni_name.strip()
    if name != r.uni_name:
        log("University", uid, "uni_name", repr(r.uni_name), name, "removed extra space")
    if " ".join(name.split()) != name:
        log("University", uid, "uni_name", repr(name), " ".join(name.split()), "removed double space")
    name = " ".join(name.split())
    roll = rng.random()
    terms = "Fall & Spring" if roll < 0.75 else ("Fall" if roll < 0.9 else "Spring")
    city = city_ids[(CITY[uid][0], r.country)]
    con.execute("INSERT INTO University VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (uid, name, city, int(rank_txt.rstrip("+")), int(open_ended), r.eng_program, req, lang,
                 r.degree_undergrad, r.degree_master, r.degree_doc, r.popularity_category, quota[uid], terms))
    for f in {x.strip() for x in r.department.split(";")}:
        con.execute("INSERT INTO University_Field VALUES (?,?)", (uid, fid[f]))

# ---- NTHU colleges, departments, department -> field
dept_id = 0
for ci_, (cname, depts) in enumerate(COLLEGES, start=1):
    con.execute("INSERT INTO NTHU_College VALUES (?,?)", (ci_, cname))
    for dname, fields in depts:
        dept_id += 1
        con.execute("INSERT INTO NTHU_Department VALUES (?,?,?)", (dept_id, dname, ci_))
        for f in fields:
            con.execute("INSERT INTO Department_Field VALUES (?,?)", (dept_id, fid[f]))
college_id = {c: i for i, (c, _) in enumerate(COLLEGES, start=1)}

# ---- Student and Record (team data, from the earlier clean database)
for sid, sname, college, degree in old.execute("SELECT student_id, student_name, college, degree FROM Student"):
    con.execute("INSERT INTO Student VALUES (?,?,?,?)", (sid, sname, college_id[college], degree))
con.executemany("INSERT INTO Record VALUES (?,?,?,?,?,?)",
                old.execute("SELECT exchange_id, uni_id, student_id, start_date, end_date, term FROM Record").fetchall())

# ---- Application history (generated, demo only)
students = {d: [s for (s,) in con.execute("SELECT student_id FROM Student WHERE degree=?", (d,))]
            for d in ("Undergraduate", "Master", "Doctoral")}
deg_col = {"Undergraduate": "degree_undergrad", "Master": "degree_master", "Doctoral": "degree_doc"}

def poisson(lam):
    # Knuth's method; fine for small lambda
    import math
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1

app_id = 0
unis = con.execute("SELECT uni_id, qs_rank, popularity_category, quota, terms_offered, degree_undergrad, degree_master, degree_doc FROM University ORDER BY uni_id").fetchall()
for term in TERMS:
    accepted_this_term = set()
    for uid, rank, pop, q, offered, ug, ms, phd in unis:
        if term.split()[0] not in offered:
            continue
        rank_boost = 1.25 if rank <= 100 else 1.1 if rank <= 300 else 1.0 if rank <= 700 else 0.85
        n = poisson(q * DEMAND[pop] * rank_boost)
        pool = [s for d, ok in (("Undergraduate", ug), ("Master", ms), ("Doctoral", phd)) if ok == "Yes" for s in students[d]]
        applicants = rng.sample(pool, min(n, len(pool)))
        spots = q
        for s in applicants:
            r = rng.random()
            if r < 0.12:
                status = "Withdrawn"
            elif spots > 0 and s not in accepted_this_term:
                status, spots = "Accepted", spots - 1
                accepted_this_term.add(s)
            else:
                status = "Waitlisted" if r < 0.3 else "Rejected"
            app_id += 1
            con.execute("INSERT INTO Application VALUES (?,?,?,?,?)", (app_id, s, uid, term, status))

con.commit()
bad = con.execute("PRAGMA foreign_key_check").fetchall()
assert not bad, bad
with open(HERE / "data_changes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["table", "key", "column", "old", "new", "reason"])
    w.writeheader(); w.writerows(changes)
for t in ["Country", "City", "University", "Field", "University_Field", "NTHU_College", "NTHU_Department", "Department_Field", "Student", "Record", "Application"]:
    print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
print("chance:", con.execute("SELECT chance, COUNT(*) FROM v_university_chance GROUP BY chance").fetchall())
print("changes logged:", len(changes))
