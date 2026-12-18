"""
check_values.py  -  are the numbers on the dashboard correct?
==============================================================

Each check compares a number the dashboard shows (calculated in data.py with pandas)
with the same number calculated DIRECTLY with SQL on the database.
If both agree -> PASS.

Run:   python check_values.py        (no Dash needed)
"""
import sqlite3

import data

connection = sqlite3.connect(data.DB_PATH)


def sql_one(query, params=()):
    """Run a SQL query that returns one number."""
    return connection.execute(query, params).fetchone()[0]


failures = 0


def check(description, dashboard_value, sql_value):
    global failures
    ok = dashboard_value == sql_value
    failures += 0 if ok else 1
    print(("PASS  " if ok else "FAIL  ") + description + f"   dashboard={dashboard_value}  sql={sql_value}")


# ---- CHECK 1: "Universities that fit" with the default profile -----------------
# Default profile = English "All levels", budget NTD 50,000, everything else "any".
default = data.match_universities(data.DEFAULT_PROFILE)
check("KPI 'Universities that fit' (default profile)",
      int(default["fits"].sum()),
      sql_one("SELECT COUNT(*) FROM v_university_profile WHERE monthly_cost <= 50000"))

# ---- CHECK 2: "Best QS rank" with the default profile --------------------------
check("KPI 'Best QS rank' (default profile)",
      int(default[default["fits"]]["qs_rank"].min()),
      sql_one("SELECT MIN(qs_rank) FROM v_university_profile WHERE monthly_cost <= 50000"))

# ---- CHECK 3: Country filter (Japan, no budget limit) --------------------------
japan = data.match_universities(dict(data.DEFAULT_PROFILE, country="Japan", budget=0))
check("Country filter: universities in Japan",
      int(japan["fits"].sum()),
      sql_one("SELECT COUNT(*) FROM v_university_profile WHERE country_name = 'Japan'"))

# ---- CHECK 4: Department filter (Computer Science -> 'Computer Science & IT') ---
cs = data.match_universities(dict(data.DEFAULT_PROFILE, dept="Computer Science", budget=0))
check("Department filter: universities with Computer Science & IT courses",
      int(cs["fits"].sum()),
      sql_one("""SELECT COUNT(DISTINCT uf.uni_id) FROM University_Field uf
                 JOIN Field f ON f.field_id = uf.field_id
                 JOIN Department_Field df ON df.field_id = f.field_id
                 JOIN NTHU_Department d ON d.dept_id = df.dept_id
                 WHERE d.dept_name = 'Computer Science'"""))

# ---- CHECK 5: Monthly cost of one university = food + transport + rent of its city
tum = data.UNIS[data.UNIS["uni_name"] == "Technical University of Munich"].iloc[0]
check("Monthly cost of TU Munich (Munich)",
      int(tum["monthly_cost"]),
      sql_one("""SELECT ci.food + ci.transport + ci.rent FROM University u
                 JOIN City ci ON ci.city_id = u.city_id
                 WHERE u.uni_name = 'Technical University of Munich'"""))

# ---- CHECK 6: Chance of TU Munich = applications / terms / spots ---------------
check("Applicants per spot of TU Munich",
      float(tum["applications_per_spot"]),
      sql_one("""SELECT ROUND(1.0 * COUNT(*) /
                        (CASE WHEN u.terms_offered = 'Fall & Spring' THEN 6 ELSE 3 END) / u.quota, 2)
                 FROM Application a JOIN University u ON u.uni_id = a.uni_id
                 WHERE u.uni_name = 'Technical University of Munich'"""))

# ---- CHECK 7: Empty result does not crash --------------------------------------
nothing = data.match_universities(dict(data.DEFAULT_PROFILE, budget=1000))
check("Budget NTD 1,000 gives 0 universities (no crash)", int(nothing["fits"].sum()), 0)

# ---- CHECK 8: choosing English B2 hides universities that need C1 or C2 -------
b2 = data.match_universities(dict(data.DEFAULT_PROFILE, english="B2"))
check("English B2 + budget NTD 50,000",
      int(b2["fits"].sum()),
      sql_one("""SELECT COUNT(*) FROM v_university_profile
                 WHERE monthly_cost <= 50000
                   AND (eng_program = 'NO' OR english_requirement IS NULL
                        OR english_requirement IN ('A1','A2','B1','B2'))"""))

print("\nALL CHECKS PASSED" if failures == 0 else f"\n{failures} CHECK(S) FAILED")
raise SystemExit(1 if failures else 0)
