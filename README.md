# NTHU Exchange Uni Finder

A dashboard that helps an NTHU student find, shortlist and compare exchange partner universities.
Built with **Python, SQLite, Plotly, Dash** and **Bootstrap** (dash-bootstrap-components).

## How to run it (Windows)

```
py -m pip install -r requirements.txt
py app.py
```

Open **http://127.0.0.1:8050**

### Check the numbers

```
py check_values.py
```

It compares numbers shown on the dashboard with direct SQL queries. It should end with `ALL CHECKS PASSED`.

### Rebuild the database

```
py database/build_database.py
```

---

## Files

| File | What it does |
| `app.py` | The dashboard: page layout and callbacks |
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

## How the code is organised

**`app.py`** – runs the dashboard.

1. Setup: creates the Dash app; `server = app.server` is what Render uses.
2. Helper functions that build parts of the page (`results_table`, `summary_card`, `chart_box`, ...).
3. Layout: the header and the three tabs (`profile_tab`, `explore_tab`, `compare_tab`), then `app.layout`.
4. Callbacks – each one updates part of the page when something changes:

**`data.py`** – everything about the data (no Dash code, so it can be tested on its own).

- `UNIVERSITY_SQL` joins the view `v_university_profile` with `v_university_chance`, `University_Field` and `Field`:
  one row per university. `DEPARTMENT_SQL` joins `NTHU_College`, `NTHU_Department`, `Department_Field` and `Field`.
- `reasons_not_a_fit(uni, profile)` holds every matching rule and returns the reasons a university does not fit
  (an empty list means it fits). `match_universities(profile)` applies it to all 202 universities.
- `search_and_sort` (Results table), `chance_details` (hover text), `money` and `after_scholarship` (number formatting).

**`charts.py`** – one function per Plotly chart: `value_map_chart`, `ranking_chart`, `cost_chart`, `english_chart`;
`base_layout` gives every chart the same look and `empty_chart` is shown when nothing is added yet.

**`check_values.py`** – each check compares a number calculated by `data.py` with the same number calculated
directly in SQL, and prints PASS or FAIL.
