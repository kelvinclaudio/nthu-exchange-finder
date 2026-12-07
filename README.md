# NTHU Exchange Finder

A dashboard that helps an NTHU student find, shortlist and compare exchange partner universities.
Built with **Python, SQLite, Plotly, Dash** and **Bootstrap** (dash-bootstrap-components).

---

## How to run it (Windows)

Open PowerShell **inside this folder** (the one with `app.py`), then:

```
py -m pip install -r requirements.txt
py app.py
```

Open **http://127.0.0.1:8050** in your browser. Keep PowerShell open while you use the page (closing it stops the app).

Mac / Linux: use `python3 -m pip install -r requirements.txt` and `python3 app.py`.

> Why `py -m pip`? Your computer has two Pythons (MSYS2 and the normal Windows one).
> `py` always uses the normal one, and `py -m pip` installs into that same Python.

### Check the numbers
```
py check_values.py
```
It compares numbers shown on the dashboard with direct SQL queries. It should end with `ALL CHECKS PASSED`.

### Rebuild the database (only if you change the source data)
```
py database/build_database.py
```

---

## Files

| File | What it does |
|---|---|
| `app.py` | The dashboard: page layout (Part 3) and callbacks (Part 4) |
| `data.py` | SQL JOIN queries on the database + the matching rules (why a university fits or not) |
| `charts.py` | Every Plotly chart (value map, ranking, cost, English) |
| `assets/style.css` | Colours and spacing (purple + white). Dash loads it automatically |
| `check_values.py` | Displayed-value checks against SQL |
| `database/exchange_finder.db` | The SQLite database (11 tables, 2 views) |
| `database/build_database.py` | Builds the database from the sources |
| `database/cities.py` | City and city size of each university |
| `database/nthu.py` | NTHU colleges → departments → fields they can study |
| `database/data_changes.csv` | Every change made to the source data |
| `database/source/` | Source data: `full_list.xlsx` (team) and `team_records.db` (Joyce's students + exchange records) |
| `docs/mockup_v5.html` | The HTML mockup the app is based on |
| `requirements.txt`, `render.yaml` | Install list and Render deployment settings |

## How the page works

1. **01 Your profile** – About you (department, degree, term, English, other language) and your preferences
   (country/continent, budget, chance). Every view below follows these filters.
2. **KPI cards** – how many universities fit, best rank, lowest cost, how many have a high chance.
3. **02 Explore** – *Results* table (search, sort, "+ Add") and *Value map* (cost vs. QS rank; click a dot to see
   why it does or does not fit). Shortlist up to 4.
4. **03 Compare** – charts for the shortlist, then summary cards.

### The interactive Plotly views and their controls

| View | Question it answers | Its own control | Code |
|---|---|---|---|
| Value map | Where do I get the best ranking for my money? | "Colour dots by" (fits me / chance) + all profile filters + click a dot | `charts.value_map_chart`, `app.update_explore` |
| QS ranking | How do my choices rank, and are there better options? | "Show" (my shortlist / + top 10 that fit) | `charts.ranking_chart`, `app.update_ranking_chart` |
| Cost breakdown | What will I pay, and does the scholarship cover it? | "Period" (per month / per semester) | `charts.cost_chart`, `app.update_cost_chart` |
| English requirement | Can I meet each university's English level? | "My English (CEFR)" in the profile | `charts.english_chart`, `app.update_english_chart` |

## Database

| Table | Rows | Source |
|---|---|---|
| Country | 48 | full_list.xlsx (food, transport, rent, scholarship) |
| City | 159 | estimated: country costs × city-size factor |
| University | 202 | full_list.xlsx (+ quota and terms offered: demo data) |
| Field, University_Field | 15, 1,714 | full_list.xlsx |
| NTHU_College, NTHU_Department, Department_Field | 11, 41, 62 | team mapping |
| Student, Record | 1,000, 900 | Joyce's data |
| Application | 6,347 | demo data (2023–2026), drives "chance" |

Views: `v_university_profile` (the main JOIN used by the app) and `v_university_chance`.

**Chance of getting in** = expected applicants per spot (High < 1, Medium 1–2, Low > 2). The demo application
history was generated from the NTHU survey popularity grade (A–D), QS rank and spots per term.

**Demo / estimated data** (say so in the guide and video): city costs, quota, terms offered, application history.

## Deploy on Render

1. Put this folder in a GitHub repository (`git init`, `git add .`, `git commit -m "Exchange Finder"`, push).
2. render.com → **New → Web Service** → connect the repository.
3. Build command `pip install -r requirements.txt`, start command `gunicorn app:server` (already in `render.yaml`).
4. Wait for **Live**, open the link, test every part.

## If something breaks

* `ModuleNotFoundError` → run the install line again with `py -m pip ...`.
* Any red error box in the browser or error in PowerShell → copy the full message and send it.
