"""
data.py  -  everything about the DATA (no Dash code in this file)
=====================================================================

What this file does
  1. Opens the SQLite database  database/exchange_finder.db
  2. Runs SQL JOIN queries to get one row per university
  3. Holds the MATCHING RULES: does a university fit the student's profile?
     If not, it explains WHY (e.g. "needs English C1").

Because there is no Dash here, you can test this file on its own:
    python check_values.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# 1. Where the database is
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "database" / "exchange_finder.db"


def run_sql(sql, params=()):
    """Run one SQL query and return the result as a pandas DataFrame."""
    connection = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, connection, params=params)
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# 2. SQL queries (these are the JOINs the course asks for)
# ---------------------------------------------------------------------------

# One row per university.
# v_university_profile is a VIEW inside the database that already joins
#   University + City + Country + v_university_chance.
# Here we also join v_university_chance (number of applications, for the chance tooltip)
# and University_Field + Field to list each university's fields.
UNIVERSITY_SQL = """
SELECT p.*,
       ch.applications,
       GROUP_CONCAT(f.field_name, ';') AS fields
FROM v_university_profile AS p
JOIN v_university_chance  AS ch ON ch.uni_id  = p.uni_id
JOIN University_Field     AS uf ON uf.uni_id  = p.uni_id
JOIN Field                AS f  ON f.field_id = uf.field_id
GROUP BY p.uni_id
ORDER BY p.uni_id
"""

# Which fields each NTHU department can study abroad.
# Joins NTHU_College + NTHU_Department + Department_Field + Field.
DEPARTMENT_SQL = """
SELECT c.college_name, d.dept_name, f.field_name
FROM NTHU_Department  AS d
JOIN NTHU_College     AS c  ON c.college_id = d.college_id
JOIN Department_Field AS df ON df.dept_id   = d.dept_id
JOIN Field            AS f  ON f.field_id   = df.field_id
ORDER BY c.college_id, d.dept_id
"""

# ---------------------------------------------------------------------------
# 3. Fixed lists used by the dashboard
# ---------------------------------------------------------------------------
ENGLISH_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]   # CEFR levels, lowest to highest
NO_ENGLISH_FILTER = "Any"   # value of the "All levels" option in "My English (CEFR)" (the default)

# Countries grouped by continent (for the Country dropdown)
CONTINENTS = {
    "Asia": ["Brunei", "India", "Indonesia", "Israel", "Japan", "Kazakhstan", "Kuwait", "Malaysia",
             "Mongolia", "Nepal", "Philippines", "Singapore", "South Korea", "Thailand", "Vietnam"],
    "Europe": ["Austria", "Cyprus", "Czechia", "Finland", "France", "Germany", "Hungary", "Italy",
               "Latvia", "Lithuania", "Netherlands", "Norway", "Poland", "Russia", "Slovenia", "Spain",
               "Sweden", "Switzerland", "Türkiye", "Ukraine", "United Kingdom"],
    "North & Central America": ["Canada", "Costa Rica", "Mexico", "United States"],
    "South America": ["Argentina", "Brazil", "Chile", "Ecuador", "Peru"],
    "Africa": ["South Africa", "Tanzania"],
    "Oceania": ["Australia"],
}

DEGREE_COLUMN = {"ug": "degree_undergrad", "ms": "degree_master", "phd": "degree_doc"}
DEGREE_WORDS = {"ug": "undergraduates", "ms": "Master students", "phd": "doctoral students"}
TERM_WORDS = {"F": "Fall", "S": "Spring"}
CHANCE_ORDER = {"High": 0, "Medium": 1, "Low": 2}       # used for sorting (best chance first)

# The profile a student sees when the page first opens (and after "Reset profile")
DEFAULT_PROFILE = {
    "dept": "All", "degree": "All", "term": "All", "english": "Any", "lang": "All",   # "Any" = All levels
    "country": "All", "budget": 50000, "chance": "All",
    "eng_only": False, "covered": False,
}

MAX_SHORTLIST = 4   # how many universities a student can compare at once


# ---------------------------------------------------------------------------
# 4. Load the data ONCE when the app starts
# ---------------------------------------------------------------------------
def load_universities():
    """Read all 202 universities and add a few helper columns."""
    df = run_sql(UNIVERSITY_SQL)

    # "Engineering;Law" -> ["Engineering", "Law"]  (sorted so it always looks the same)
    df["fields"] = df["fields"].apply(lambda text: sorted(text.split(";")))

    # Which continent is each country in?
    continent_of = {country: cont for cont, countries in CONTINENTS.items() for country in countries}
    df["continent"] = df["country_name"].map(continent_of)

    # "#25"  or  "#1401+"  (the "+" means the QS list only says "1401 or lower")
    df["rank_text"] = "#" + df["qs_rank"].astype(str) + df["qs_rank_open_ended"].map({1: "+", 0: ""})

    # English shown in one short phrase
    def english_text(row):
        if row["eng_program"] == "NO":
            return "Not English-taught"
        if pd.isna(row["english_requirement"]):
            return "English, level not listed"
        return "English " + row["english_requirement"]

    df["english_text"] = df.apply(english_text, axis=1)

    # "UG, Master, PhD"
    df["degrees_text"] = df.apply(
        lambda r: ", ".join(name for name, col in [("UG", "degree_undergrad"), ("Master", "degree_master"),
                                                   ("PhD", "degree_doc")] if r[col] == "Yes"), axis=1)
    return df


def load_departments():
    """Return (colleges, dept_fields).

    colleges    = {"Electrical Engineering and Computer Science": ["Electrical Engineering", ...], ...}
    dept_fields = {"Computer Science": ["Computer Science & IT"], ...}
    """
    rows = run_sql(DEPARTMENT_SQL)
    colleges, dept_fields = {}, {}
    for _, r in rows.iterrows():
        college = r["college_name"].replace("College of ", "")
        colleges.setdefault(college, [])
        if r["dept_name"] not in colleges[college]:
            colleges[college].append(r["dept_name"])
        dept_fields.setdefault(r["dept_name"], []).append(r["field_name"])
    return colleges, dept_fields


UNIS = load_universities()
COLLEGES, DEPT_FIELDS = load_departments()
OTHER_LANGUAGES = sorted(UNIS["other_language"].dropna().unique())


# ---------------------------------------------------------------------------
# 5. MATCHING RULES  -  the heart of the dashboard
# ---------------------------------------------------------------------------
def reasons_not_a_fit(uni, profile):
    """Return a list of reasons why this university does NOT fit the profile.

    An empty list means: it fits!
    `uni` is one row of UNIS, `profile` is a dict like DEFAULT_PROFILE.
    """
    reasons = []

    # Department: the university must offer at least one field the department can study
    if profile["dept"] != "All":
        wanted_fields = DEPT_FIELDS.get(profile["dept"], [])
        if not any(field in uni["fields"] for field in wanted_fields):
            reasons.append("has no courses for " + profile["dept"])

    # Degree level: e.g. "Master" -> column degree_master must be "Yes"
    if profile["degree"] != "All":
        if uni[DEGREE_COLUMN[profile["degree"]]] != "Yes":
            reasons.append("does not take " + DEGREE_WORDS[profile["degree"]])

    # Term: "Fall & Spring" contains both words
    if profile["term"] != "All":
        if TERM_WORDS[profile["term"]] not in uni["terms_offered"]:
            reasons.append("only takes students in " + uni["terms_offered"])

    # English: the student's CEFR level must be at least the required level
    # ("All levels" = skip this rule, so universities with any English requirement stay visible)
    required = uni["english_requirement"]
    if profile["english"] != NO_ENGLISH_FILTER and uni["eng_program"] == "YES" and pd.notna(required):
        if ENGLISH_LEVELS.index(required) > ENGLISH_LEVELS.index(profile["english"]):
            reasons.append("needs English " + required)

    if profile["eng_only"] and uni["eng_program"] == "NO":
        reasons.append("is not English-taught")

    # Other language the student speaks (e.g. Japanese)
    if profile["lang"] != "All" and uni["other_language"] != profile["lang"]:
        reasons.append("does not teach in " + profile["lang"])

    # Country or continent.  Continent values start with "C:" e.g. "C:Asia"
    country = profile["country"]
    if country != "All":
        if country.startswith("C:"):
            if uni["continent"] != country[2:]:
                reasons.append("is not in " + country[2:])
        elif uni["country_name"] != country:
            reasons.append("is not in " + country)

    # Budget (empty or 0 budget = no limit)
    budget = profile["budget"]
    if budget and uni["monthly_cost"] > budget:
        reasons.append(f"is NTD {uni['monthly_cost'] - budget:,} over your budget")

    if profile["covered"] and uni["net_cost"] > 0:
        reasons.append("is not fully covered by the scholarship")

    # Chance of getting in
    if profile["chance"] == "H" and uni["chance"] != "High":
        reasons.append("has a " + uni["chance"].lower() + " chance")
    if profile["chance"] == "M" and uni["chance"] == "Low":
        reasons.append("has a low chance")

    return reasons


def match_universities(profile):
    """Return a COPY of UNIS with two new columns:
         reasons : list of reasons it does not fit
         fits    : True if the list is empty
    """
    df = UNIS.copy()
    df["reasons"] = df.apply(lambda uni: reasons_not_a_fit(uni, profile), axis=1)
    df["fits"] = df["reasons"].apply(lambda r: len(r) == 0)
    return df


def search_and_sort(fits, search_text, sort_by):
    """Filter the matching universities by a search word, then sort them."""
    df = fits
    if search_text:
        word = search_text.lower().strip()
        text = (df["uni_name"] + " " + df["city_name"] + " " + df["country_name"]).str.lower()
        df = df[text.str.contains(word, regex=False)]

    if sort_by == "chance":
        df = df.assign(_order=df["chance"].map(CHANCE_ORDER)).sort_values(["_order", "qs_rank", "uni_name"])
    elif sort_by == "cost":
        df = df.sort_values(["monthly_cost", "uni_name"])
    elif sort_by == "net":
        df = df.sort_values(["net_cost", "uni_name"])
    elif sort_by == "name":
        df = df.sort_values("uni_name")
    else:  # "rank" (default)
        df = df.sort_values(["qs_rank", "uni_name"])
    return df


# ---------------------------------------------------------------------------
# 6. Small text helpers used by the page
# ---------------------------------------------------------------------------
POPULARITY_WORDS = {"A": "A (most chosen)", "B": "B", "C": "C", "D": "D (least chosen)"}


def chance_details(uni):
    """Text shown when the student hovers over a High / Medium / Low label."""
    terms = 6 if uni["terms_offered"] == "Fall & Spring" else 3
    return (f"{uni['chance']} chance of getting in\n"
            f"Survey popularity: grade {POPULARITY_WORDS[uni['popularity_category']]}\n"
            f"Spots per term: {uni['quota']}\n"
            f"Takes students in: {uni['terms_offered']}\n"
            f"Applications 2023–2026: {uni['applications']} over {terms} terms\n"
            f"Expected applicants per spot: {uni['applications_per_spot']:.1f}\n"
            f"({uni['applications']} ÷ {terms} terms ÷ {uni['quota']} spots)")


def money(amount):
    """12345 -> 'NTD 12,345'"""
    return f"NTD {int(amount):,}"


def after_scholarship(uni):
    """'Covered' if the scholarship pays everything, else the amount the student pays."""
    return "Covered" if uni["net_cost"] <= 0 else money(uni["net_cost"])
