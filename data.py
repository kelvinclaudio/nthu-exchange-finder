import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "database" / "exchange_finder.db"


def run_sql(sql, params=()):
    connection = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, connection, params=params)
    finally:
        connection.close()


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

DEPARTMENT_SQL = """
SELECT c.college_name, d.dept_name, f.field_name
FROM NTHU_Department  AS d
JOIN NTHU_College     AS c  ON c.college_id = d.college_id
JOIN Department_Field AS df ON df.dept_id   = d.dept_id
JOIN Field            AS f  ON f.field_id   = df.field_id
ORDER BY c.college_id, d.dept_id
"""

ENGLISH_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
NO_ENGLISH_FILTER = "Any"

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
CHANCE_ORDER = {"High": 0, "Medium": 1, "Low": 2}

DEFAULT_PROFILE = {
    "dept": "All", "degree": "All", "term": "All", "english": "Any", "lang": "All",
    "country": "All", "budget": 50000, "chance": "All",
    "eng_only": False, "covered": False,
}

MAX_SHORTLIST = 4


def load_universities():
    df = run_sql(UNIVERSITY_SQL)

    df["fields"] = df["fields"].apply(lambda text: sorted(text.split(";")))

    continent_of = {country: cont for cont, countries in CONTINENTS.items() for country in countries}
    df["continent"] = df["country_name"].map(continent_of)

    df["rank_text"] = "#" + df["qs_rank"].astype(str) + df["qs_rank_open_ended"].map({1: "+", 0: ""})

    def english_text(row):
        if row["eng_program"] == "NO":
            return "Not English-taught"
        if pd.isna(row["english_requirement"]):
            return "English, level not listed"
        return "English " + row["english_requirement"]

    df["english_text"] = df.apply(english_text, axis=1)

    df["degrees_text"] = df.apply(
        lambda r: ", ".join(name for name, col in [("UG", "degree_undergrad"), ("Master", "degree_master"),
                                                   ("PhD", "degree_doc")] if r[col] == "Yes"), axis=1)
    return df


def load_departments():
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


def reasons_not_a_fit(uni, profile):
    reasons = []

    if profile["dept"] != "All":
        wanted_fields = DEPT_FIELDS.get(profile["dept"], [])
        if not any(field in uni["fields"] for field in wanted_fields):
            reasons.append("has no courses for " + profile["dept"])

    if profile["degree"] != "All":
        if uni[DEGREE_COLUMN[profile["degree"]]] != "Yes":
            reasons.append("does not take " + DEGREE_WORDS[profile["degree"]])

    if profile["term"] != "All":
        if TERM_WORDS[profile["term"]] not in uni["terms_offered"]:
            reasons.append("only takes students in " + uni["terms_offered"])

    required = uni["english_requirement"]
    if profile["english"] != NO_ENGLISH_FILTER and uni["eng_program"] == "YES" and pd.notna(required):
        if ENGLISH_LEVELS.index(required) > ENGLISH_LEVELS.index(profile["english"]):
            reasons.append("needs English " + required)

    if profile["eng_only"] and uni["eng_program"] == "NO":
        reasons.append("is not English-taught")

    if profile["lang"] != "All" and uni["other_language"] != profile["lang"]:
        reasons.append("does not teach in " + profile["lang"])

    country = profile["country"]
    if country != "All":
        if country.startswith("C:"):
            if uni["continent"] != country[2:]:
                reasons.append("is not in " + country[2:])
        elif uni["country_name"] != country:
            reasons.append("is not in " + country)

    budget = profile["budget"]
    if budget and uni["monthly_cost"] > budget:
        reasons.append(f"is NTD {uni['monthly_cost'] - budget:,} over your budget")

    if profile["covered"] and uni["net_cost"] > 0:
        reasons.append("is not fully covered by the scholarship")

    if profile["chance"] == "H" and uni["chance"] != "High":
        reasons.append("has a " + uni["chance"].lower() + " chance")
    if profile["chance"] == "M" and uni["chance"] == "Low":
        reasons.append("has a low chance")

    return reasons


def match_universities(profile):
    df = UNIS.copy()
    df["reasons"] = df.apply(lambda uni: reasons_not_a_fit(uni, profile), axis=1)
    df["fits"] = df["reasons"].apply(lambda r: len(r) == 0)
    return df


def search_and_sort(fits, search_text, sort_by):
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
    else:
        df = df.sort_values(["qs_rank", "uni_name"])
    return df


POPULARITY_WORDS = {"A": "A (most chosen)", "B": "B", "C": "C", "D": "D (least chosen)"}


def chance_details(uni):
    terms = 6 if uni["terms_offered"] == "Fall & Spring" else 3
    return (f"{uni['chance']} chance of getting in\n"
            f"Survey popularity: grade {POPULARITY_WORDS[uni['popularity_category']]}\n"
            f"Spots per term: {uni['quota']}\n"
            f"Takes students in: {uni['terms_offered']}\n"
            f"Applications 2023–2026: {uni['applications']} over {terms} terms\n"
            f"Expected applicants per spot: {uni['applications_per_spot']:.1f}\n"
            f"({uni['applications']} ÷ {terms} terms ÷ {uni['quota']} spots)")


def money(amount):
    return f"NTD {int(amount):,}"


def after_scholarship(uni):
    return "Covered" if uni["net_cost"] <= 0 else money(uni["net_cost"])
