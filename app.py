"""
app.py  -  the NTHU Exchange Uni Finder dashboard (Dash + Plotly + Bootstrap)
=====================================================================

HOW TO RUN
    python app.py            then open  http://127.0.0.1:8050

HOW THIS FILE IS ORGANISED
    PART 1  setup (create the Dash app)
    PART 2  small helper functions that build pieces of the page
    PART 3  the LAYOUT  (what the page looks like) - three tabs:
                Tab 1 "Set your profile"  -> the filters + Set profile / Reset profile buttons
                Tab 2 "Explore options"   -> 3 KPI cards, Results table + Value map
                Tab 3 "Compare unis"      -> 3 charts for the added unis (each with its control) + summary cards
    PART 4  the CALLBACKS (what happens when the student clicks or types)

WHERE THE DATA COMES FROM
    data.py    -> SQL joins on database/exchange_finder.db + the matching rules
    charts.py  -> every Plotly figure
    assets/style.css -> colours and spacing (loaded by Dash automatically)
"""

import dash_bootstrap_components as dbc
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html, no_update

import charts
import data

# =============================================================================
# PART 1  -  SETUP
# =============================================================================
app = Dash(
    __name__,
    title="NTHU Exchange Uni Finder",
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,   # Bootstrap: grid (Row/Col), cards, tabs, checkboxes
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap",
    ],
)
server = app.server   # Render (gunicorn app:server) needs this line

ROWS_PER_PAGE = 15

# The 10 profile controls.  key = name used in data.py,  value = component id on the page
PROFILE_FIELDS = {
    "dept": "dept", "degree": "degree", "term": "term", "english": "english", "lang": "lang",
    "country": "country", "budget": "budget", "chance": "chance",
    "eng_only": "eng-only", "covered": "covered",
}
# One Input per control. Many callbacks listen to ALL of them, so we build the list once.
PROFILE_INPUTS = [Input(component_id, "value") for component_id in PROFILE_FIELDS.values()]


def read_profile(values):
    """Turn the 10 control values into a dict like data.DEFAULT_PROFILE."""
    profile = dict(zip(PROFILE_FIELDS.keys(), values))
    for key, default in data.DEFAULT_PROFILE.items():
        if profile[key] is None:                 # a cleared dropdown gives None
            profile[key] = 0 if key == "budget" else default   # empty budget = no limit
    profile["budget"] = int(profile["budget"])                 # 50000.0 -> 50000
    return profile


# =============================================================================
# PART 2  -  HELPERS THAT BUILD PIECES OF THE PAGE
# =============================================================================
def label(text, for_id):
    return html.Label(text, className="lbl", htmlFor=for_id)


def dropdown(component_id, options, value, searchable=False):
    """A dropdown that cannot be emptied (so the profile is always complete)."""
    return dcc.Dropdown(id=component_id, options=options, value=value,
                        clearable=False, searchable=searchable)


def department_options():
    """All departments, grouped by college. College names are grey headings (disabled)."""
    options = [{"label": "All departments", "value": "All"}]
    for college, departments in data.COLLEGES.items():
        options.append({"label": f"— {college} —", "value": f"heading:{college}", "disabled": True})
        options += [{"label": dept, "value": dept} for dept in departments]
    return options


def country_options():
    """'Any country', then for each continent: 'All of Asia' + its countries."""
    options = [{"label": "Any country", "value": "All"}]
    for continent, countries in data.CONTINENTS.items():
        options.append({"label": f"— {continent} —", "value": f"heading:{continent}", "disabled": True})
        options.append({"label": f"All of {continent}", "value": f"C:{continent}"})
        options += [{"label": country, "value": country} for country in countries]
    return options


def kpi_card(title, value_id, sub_id):
    """One of the three summary numbers at the top of the Explore tab."""
    return html.Div([
        html.Div(title, className="t"),
        html.Div("–", id=value_id, className="v"),
        html.Div("", id=sub_id, className="s"),
    ], className="kpi")


def section_head(number, title, hint=""):
    return html.Div([html.Span(number, className="section-num"), html.H3(title),
                     html.Span(hint, className="hint")], className="section-head")


def chance_pill(uni):
    """Coloured label High / Medium / Low. Hovering over it shows the details behind it
    (survey popularity, spots, applications, applicants per spot)."""
    return html.Span(uni["chance"], className=f"pill pill-{uni['chance'].lower()}", title=data.chance_details(uni))


def results_table(page_df, shortlist):
    """Build the Results table for one page of universities."""
    full = len(shortlist) >= data.MAX_SHORTLIST
    header = html.Thead(html.Tr([
        html.Th("Compare"), html.Th("University"), html.Th("City"), html.Th("QS rank", className="num"),
        html.Th("Chance"), html.Th("English"), html.Th("Other language"), html.Th("Terms"),
        html.Th("Monthly cost", className="num"), html.Th("After scholarship", className="num"),
        html.Th("Degrees"),
    ]))
    rows = []
    for _, uni in page_df.iterrows():
        added = uni["uni_id"] in shortlist
        rows.append(html.Tr([
            # The button id is a DICT so one callback can listen to every row's button (pattern matching)
            html.Td(html.Button("✓ Added" if added else "+ Add",
                                id={"type": "add-btn", "index": int(uni["uni_id"])},
                                className="add-btn added" if added else "add-btn",
                                disabled=(full and not added))),
            html.Td(uni["uni_name"], className="name"),
            html.Td([uni["city_name"], html.Span(" · " + uni["country_name"], className="hint")]),
            html.Td(uni["rank_text"], className="num"),
            html.Td(chance_pill(uni)),      # hover for the details
            html.Td(uni["english_text"]),
            html.Td(uni["other_language"] if isinstance(uni["other_language"], str) else "Not listed"),
            html.Td(uni["terms_offered"]),
            html.Td(data.money(uni["monthly_cost"]), className="num"),
            html.Td(data.after_scholarship(uni),
                    className="num covered" if uni["net_cost"] <= 0 else "num"),
            html.Td(uni["degrees_text"]),
        ]))
    return html.Table([header, html.Tbody(rows)], className="results")


def facts_grid(pairs):
    """Two-column list of  label / value  pairs (used in detail and summary cards)."""
    return html.Div([html.Div([html.Div(k, className="k"), html.Div(v, className="v")]) for k, v in pairs],
                    className="facts")


def summary_card(uni):
    """Summary card of one added uni (bottom of the Compare tab)."""
    return dbc.Col(html.Div([
        html.Div([
            html.Div([html.Div(uni["uni_name"], style={"fontWeight": 600, "fontSize": "15px"}),
                      html.Div(f"{uni['city_name']}, {uni['country_name']} · QS {uni['rank_text']}",
                               className="hint")]),
            html.Button("×", id={"type": "remove-btn", "index": int(uni["uni_id"])},
                        className="x-btn", title="Remove from compare"),
        ], style={"display": "flex", "justifyContent": "space-between", "gap": "8px"}),
        html.Div(style={"height": "12px"}),
        facts_grid([
            ("Monthly cost", data.money(uni["monthly_cost"])),
            ("After scholarship", data.after_scholarship(uni)),
            ("Chance", f"{uni['chance']} · {uni['applications_per_spot']:.1f} applicants/spot"),
            ("Spots per term", str(uni["quota"])),
            ("English", uni["english_text"]),
            ("Terms", uni["terms_offered"]),
            ("Other language", uni["other_language"] if isinstance(uni["other_language"], str) else "Not listed"),
            ("Degrees", uni["degrees_text"]),
        ]),
        html.Div([html.Div(f"Fields offered ({len(uni['fields'])})", className="hint", style={"marginTop": "12px"}),
                  html.Div(", ".join(uni["fields"]), style={"fontSize": "13px", "lineHeight": 1.5})]),
    ], className="box", style={"padding": "20px", "height": "100%"}), lg=3, md=6, className="mb-3")


def switch(component_id, label_text, options, value):
    """A small row of radio buttons (the control that belongs to one chart)."""
    return html.Div([
        html.Span(label_text, className="lbl", style={"display": "inline", "marginRight": "10px"}),
        dbc.RadioItems(id=component_id, options=options, value=value, inline=True,
                       style={"display": "inline-block"}),
    ], style={"marginBottom": "6px"})


def chart_box(title, subtitle, graph_id, control=None):
    """A white card holding one chart (and its own control, if it has one).
    Each card takes the full page width, so the 3 compare charts are stacked one under another
    and long university names are not cut off."""
    return dbc.Col(html.Div([
        html.H4(title), html.P(subtitle, className="sub"),
        control,
        dcc.Graph(id=graph_id, config={"displayModeBar": False}),
    ], className="box", style={"padding": "22px"}), width=12, className="mb-3")   # full width: charts stacked vertically


# =============================================================================
# PART 3  -  LAYOUT
# =============================================================================
D = data.DEFAULT_PROFILE   # short name, used for starting values

# ---------- HEADER: title + one-line description ----------
header = html.Div(html.Div([
    html.Div([
        html.Div("NTHU Exchange Uni Finder", className="app-title"),
        # The DECISION this dashboard supports (the brief starts from User -> Goal -> Decision)
        html.Div("Set your profile, discover matching partner universities, compare up to four, and choose "
                 "your preferred destinations for your NTHU exchange application.", className="app-desc"),
    ], className="title-block"),
    html.Div([html.Span("202 partner universities", className="chip"),
              html.Span("159 cities", className="chip"), html.Span("48 countries", className="chip")]),
], className="inner"), className="top-bar")

# ---------- TAB 1: SET YOUR PROFILE ----------
profile_tab = html.Div([
    html.Div([
        html.Div("About you", className="group-title"),
        dbc.Row([
            dbc.Col([label("NTHU department", "dept"),
                     dropdown("dept", department_options(), D["dept"], searchable=True)], lg=4, md=6, className="mb-3"),
            dbc.Col([label("Degree level", "degree"),
                     dropdown("degree", [{"label": "Any level", "value": "All"}, {"label": "Undergraduate", "value": "ug"},
                                         {"label": "Master", "value": "ms"}, {"label": "Doctoral", "value": "phd"}],
                              D["degree"])], lg=2, md=6, className="mb-3"),
            dbc.Col([label("Term I want to go", "term"),
                     dropdown("term", [{"label": "Either term", "value": "All"}, {"label": "Fall", "value": "F"},
                                       {"label": "Spring", "value": "S"}], D["term"])], lg=2, md=4, className="mb-3"),
            dbc.Col([label("My English (CEFR)", "english"),
                     # "All levels" (the default) = do not filter by English level
                     dropdown("english", [{"label": "All levels", "value": data.NO_ENGLISH_FILTER}] +
                              [{"label": level, "value": level} for level in data.ENGLISH_LEVELS],
                              D["english"])], lg=2, md=4, className="mb-3"),
            dbc.Col([label("Other language I speak", "lang"),
                     dropdown("lang", [{"label": "No preference", "value": "All"}] +
                              [{"label": l, "value": l} for l in data.OTHER_LANGUAGES], D["lang"], searchable=True)],
                    lg=2, md=4, className="mb-3"),
        ]),
        html.Div(id="dept-note"),      # "Computer Science students can study ..." (filled by a callback)
        html.Hr(style={"borderColor": "#ebe9f0", "margin": "22px 0 20px"}),
        html.Div("Your preferences", className="group-title"),
        dbc.Row([
            dbc.Col([label("Country", "country"),
                     dropdown("country", country_options(), D["country"], searchable=True)], lg=6, md=12, className="mb-3"),
            dbc.Col([label("Max monthly budget (NTD)", "budget"),
                     dcc.Input(id="budget", type="number", min=0, step=1000, value=D["budget"],
                               debounce=True, className="text-input")], lg=3, md=6, className="mb-3"),
            dbc.Col([label("Chance of getting in", "chance"),
                     dropdown("chance", [{"label": "Any chance", "value": "All"},
                                         {"label": "Medium or high", "value": "M"},
                                         {"label": "High only", "value": "H"}], D["chance"])], lg=3, md=6, className="mb-3"),
        ]),
        html.Div([
            dbc.Checkbox(id="eng-only", label="English-taught programs only", value=D["eng_only"]),
            dbc.Checkbox(id="covered", label="Scholarship covers full monthly cost", value=D["covered"]),
            html.Div(style={"flex": 1}),
            # "Set profile" opens Tab 2 (the filters already apply as soon as they change)
            html.Button("Set profile", id="set-btn", className="btn-purple"),
            html.Button("Reset profile", id="reset-btn", className="btn-purple"),
        ], style={"display": "flex", "flexWrap": "wrap", "gap": "16px", "alignItems": "center"}),
    ], className="box"),
], className="tab-body")

# ---------- TAB 2: EXPLORE OPTIONS ----------
kpi_row = dbc.Row([
    dbc.Col(kpi_card("Universities that fit", "kpi-fit", "kpi-fit-sub"), md=4, className="mb-3"),
    dbc.Col(kpi_card("Best QS rank", "kpi-rank", "kpi-rank-sub"), md=4, className="mb-3"),
    dbc.Col(kpi_card("Lowest monthly cost", "kpi-cost", "kpi-cost-sub"), md=4, className="mb-3"),
])

results_view = html.Div([
    dbc.Row([
        dbc.Col([label("Search", "search"),
                 dcc.Input(id="search", type="text", placeholder="University, city or country",
                           className="text-input")], md=6, className="mb-3"),
        dbc.Col([label("Sort by", "sort"),
                 dropdown("sort", [{"label": "QS rank (best first)", "value": "rank"},
                                   {"label": "Chance (best first)", "value": "chance"},
                                   {"label": "Monthly cost (lowest)", "value": "cost"},
                                   {"label": "Cost after scholarship", "value": "net"},
                                   {"label": "Name (A–Z)", "value": "name"}], "rank")], md=6, className="mb-3"),
    ]),
    html.Div([
        html.Div(id="results-table", className="table-scroll"),
        html.Div([
            html.Span(id="page-text", className="hint"),
            html.Div([html.Button("Previous", id="prev-btn", className="btn-soft"),
                      html.Button("Next", id="next-btn", className="btn-soft", style={"marginLeft": "8px"})]),
        ], className="pager"),
    ], className="table-box"),
    html.P("Hover over a High / Medium / Low label to see the details behind it.",
           className="hint", style={"marginTop": "10px", "fontSize": "12px"}),
])

value_map_view = dbc.Row([
    dbc.Col(html.Div([
        html.H4("Where do I get the best ranking for my money?"),
        html.P("All 202 partner universities are shown. Universities that match your filters are highlighted, "
               "and the unis you added are outlined in black.", className="sub"),
        html.P("Up = better QS rank (log scale) · Left = cheaper · Shaded = within your budget · "
               "Click a dot for details.", className="sub"),
        # this chart responds to every profile filter (Tab 1) and to clicks on its dots
        dcc.Graph(id="value-map", config={"displayModeBar": False}),
    ], className="box"), lg=8, className="mb-3"),
    dbc.Col(html.Div([
        html.Div("Selected university", className="hint"),
        html.Div(id="map-detail", style={"margin": "8px 0 12px"}),
        html.Button("Add to compare", id="map-add", className="btn-main", style={"display": "none", "width": "100%"}),
        html.Hr(style={"borderColor": "#f3f2f6"}),
        html.Div("Best ranked within your profile", className="hint", style={"marginBottom": "6px"}),
        html.Div(id="best-list"),
    ], className="box"), lg=4, className="mb-3"),
])

explore_tab = html.Div([
    kpi_row,
    html.Div([
        html.Span(f"All unis that fit your profile. Add max {data.MAX_SHORTLIST} to compare in Tab 3.", className="hint"),
        html.Div([
            html.Span(["Unis added", html.Span("0", id="shortlist-count", className="badge-count"),
                       f"of {data.MAX_SHORTLIST}"], className="hint"),
            html.Button("Clear uni added", id="clear-btn", className="btn-purple", style={"marginLeft": "12px"}),
        ], style={"display": "flex", "alignItems": "center"}),
    ], style={"display": "flex", "flexWrap": "wrap", "justifyContent": "space-between", "alignItems": "center",
              "gap": "12px", "margin": "8px 0 16px"}),
    html.Div(id="limit-msg", className="hint", style={"color": "#9a3412", "marginBottom": "8px"}),
    dbc.Tabs([dbc.Tab(results_view, label="Results", tab_id="results"),
              dbc.Tab(value_map_view, label="Value map", tab_id="map")],
             id="tabs", active_tab="results", className="explore-tabs"),
], className="tab-body")

# ---------- TAB 3: COMPARE UNIS ----------
compare_tab = html.Div([
    # shown when no uni has been added yet
    html.Div("Add up to 4 universities in Tab 2 (Explore options) to compare ranking, cost and "
             "English requirement side by side.", id="compare-empty", className="empty-box"),
    # shown when at least one uni has been added
    html.Div([
        dbc.Row([
            chart_box("QS world ranking", "Further left is better · colour = chance (dark = high, orange = low)",
                      "rank-graph",
                      # CONTROL: compare the added unis with the best other options
                      switch("rank-mode", "Show", [{"label": "My added unis", "value": "mine"},
                                                   {"label": "+ top 10 that fit", "value": "more"}], "mine")),
            chart_box("How much would I need to pay?",
                      "Compare living costs in each city with your NTHU scholarship (orange mark) · total at the end of each bar",
                      "cost-graph",
                      # CONTROL: one month or a whole semester
                      switch("cost-period", "Period", [{"label": "Per month", "value": 1},
                                                       {"label": "Per semester", "value": 5}], 1)),
            chart_box("English requirement vs. your level",
                      "Dot = required CEFR level · right column = other language programs · "
                      "change your levels in Tab 1",
                      "english-graph"),   # its controls are "My English (CEFR)" and "Other language" in Tab 1
        ]),
        html.H4("Summary of added unis", style={"fontSize": "15px", "fontWeight": 600, "margin": "8px 0 12px"}),
        html.Div(id="summary-cards"),
    ], id="compare-content", style={"display": "none"}),
], className="tab-body")

footer = html.Footer(
    "Source: exchange_finder.db, built from full_list.xlsx (202 partner universities) and the team's student and "
    "exchange records. City costs are estimates: country food, transport and rent adjusted by city size. Chance of "
    "getting in is based on the NTHU student survey grade (A–D) and spots per term; the quota, terms offered and "
    "2023–2026 application history behind it are demo data generated for this course project. Department-to-field "
    "matching is the team's mapping. Confirm eligibility, courses and costs with the NTHU Global Affairs office."
)

app.layout = html.Div([
    # Stores = invisible memory on the page
    dcc.Store(id="shortlist", data=[]),   # list of uni_id the student added to compare
    dcc.Store(id="picked", data=None),    # uni_id clicked on the value map
    dcc.Store(id="page", data=1),         # current page of the Results table
    header,
    html.Div([
        # The three main tabs. All three stay loaded; only the active one is visible.
        dbc.Tabs([
            dbc.Tab(profile_tab, label="1  Set your profile", tab_id="profile"),
            dbc.Tab(explore_tab, label="2  Explore options", tab_id="explore"),
            dbc.Tab(compare_tab, label="3  Compare unis", tab_id="compare"),
        ], id="main-tabs", active_tab="profile", className="main-tabs"),
        footer,
    ], className="page"),
])


# =============================================================================
# PART 4  -  CALLBACKS  (each one says: when THIS changes, update THAT)
# =============================================================================

# ---- 1. "Reset profile" puts every control back to its starting value -------
@app.callback(
    [Output(component_id, "value") for component_id in PROFILE_FIELDS.values()],
    Input("reset-btn", "n_clicks"),
    prevent_initial_call=True,
)
def reset_profile(_clicks):
    return [data.DEFAULT_PROFILE[key] for key in PROFILE_FIELDS]


# ---- 2. Department note: which fields this department can study ------------
@app.callback(Output("dept-note", "children"), Input("dept", "value"))
def show_department_fields(dept):
    if not dept or dept == "All":
        return None
    fields = ", ".join(data.DEPT_FIELDS.get(dept, []))
    return html.Div([f"{dept} students can study ", html.B(fields), " abroad."], className="note")


# ---- 3. Page number: Previous / Next, and back to page 1 when filters change -
@app.callback(
    Output("page", "data"),
    Input("prev-btn", "n_clicks"), Input("next-btn", "n_clicks"),
    Input("search", "value"), Input("sort", "value"), *PROFILE_INPUTS,
    State("page", "data"),
    prevent_initial_call=True,
)
def change_page(*args):
    page = args[-1]
    if ctx.triggered_id == "prev-btn":
        return max(1, page - 1)
    if ctx.triggered_id == "next-btn":
        return page + 1
    return 1   # any filter changed -> start again at page 1


# ---- 4. MAIN UPDATE: KPI cards, Results table, Value map ---------------------
@app.callback(
    Output("kpi-fit", "children"), Output("kpi-fit-sub", "children"),
    Output("kpi-rank", "children"), Output("kpi-rank-sub", "children"),
    Output("kpi-cost", "children"), Output("kpi-cost-sub", "children"),
    Output("results-table", "children"), Output("page-text", "children"),
    Output("prev-btn", "disabled"), Output("next-btn", "disabled"),
    Output("value-map", "figure"), Output("best-list", "children"),
    Input("search", "value"), Input("sort", "value"), Input("page", "data"),
    Input("shortlist", "data"), Input("picked", "data"), *PROFILE_INPUTS,
)
def update_explore(search, sort_by, page, shortlist, picked, *profile_values):
    profile = read_profile(profile_values)

    # Step 1: apply the matching rules to all 202 universities
    unis = data.match_universities(profile)
    fits = unis[unis["fits"]]

    # Step 2: KPI cards
    if len(fits):
        best = fits.sort_values(["qs_rank", "uni_name"]).iloc[0]
        cheap = fits.sort_values(["monthly_cost", "uni_name"]).iloc[0]
        kpis = [len(fits), "of 202 partners",
                best["rank_text"], best["uni_name"],
                data.money(cheap["monthly_cost"]), f"{cheap['uni_name']}, {cheap['city_name']}"]
    else:
        kpis = [0, "of 202 partners", "–", "No match", "–", "No match"]

    # Step 3: Results table (search + sort + one page)
    listed = data.search_and_sort(fits, search, sort_by)
    pages = max(1, -(-len(listed) // ROWS_PER_PAGE))          # ceiling division
    page = min(max(1, page or 1), pages)
    start = (page - 1) * ROWS_PER_PAGE
    page_df = listed.iloc[start:start + ROWS_PER_PAGE]
    if len(listed):
        table = results_table(page_df, shortlist)
        page_text = f"Showing {start + 1}–{start + len(page_df)} of {len(listed)}"
    else:
        table = html.Div("No universities fit this profile. Try a higher budget, another department or "
                         "turn off a filter. The Value map shows why each one is excluded.",
                         className="hint", style={"padding": "40px", "textAlign": "center"})
        page_text = "0 results"

    # Step 4: Value map + "best ranked" list next to it
    figure = charts.value_map_chart(unis, profile["budget"], shortlist, picked)
    best_five = fits.sort_values(["qs_rank", "uni_name"]).head(5)
    best_list = [html.Div([html.Span(u["uni_name"], style={"fontSize": "13px", "overflow": "hidden",
                                                           "textOverflow": "ellipsis", "whiteSpace": "nowrap"}),
                           html.B(f"{u['rank_text']} · {u['chance']}", style={"fontSize": "13px", "whiteSpace": "nowrap"})],
                          style={"display": "flex", "justifyContent": "space-between", "gap": "8px", "padding": "5px 0"})
                 for _, u in best_five.iterrows()] or html.Div("Nothing fits yet.", className="hint")

    return (*kpis, table, page_text, page <= 1, page >= pages, figure, best_list)


# ---- 5. Click a dot on the value map -> remember which university ------------
@app.callback(Output("picked", "data"), Input("value-map", "clickData"), prevent_initial_call=True)
def pick_from_map(click):
    if not click:
        return no_update
    uni_id = click["points"][0]["customdata"]
    return int(uni_id[0] if isinstance(uni_id, list) else uni_id)


# ---- 6. Detail card for the clicked university (fits? why not?) --------------
@app.callback(
    Output("map-detail", "children"), Output("map-add", "children"),
    Output("map-add", "disabled"), Output("map-add", "style"),
    Input("picked", "data"), Input("shortlist", "data"), *PROFILE_INPUTS,
)
def show_detail(picked, shortlist, *profile_values):
    hidden = {"display": "none"}
    if picked is None:
        return html.P("Click any dot to see whether it fits you and why.", className="hint"), "", True, hidden

    profile = read_profile(profile_values)
    uni = data.UNIS[data.UNIS["uni_id"] == picked].iloc[0]
    reasons = data.reasons_not_a_fit(uni, profile)
    verdict = (html.Div("Not a fit: it " + ", ".join(reasons) + ".", className="why-no") if reasons
               else html.Div("Fits your profile.", className="why-ok"))

    detail = [
        html.Div(uni["uni_name"], style={"fontWeight": 600, "fontSize": "16px"}),
        html.Div(f"{uni['city_name']}, {uni['country_name']}", className="hint", style={"marginBottom": "10px"}),
        facts_grid([("QS rank", uni["rank_text"]),
                    ("Chance", f"{uni['chance']} ({uni['applications_per_spot']:.1f} per spot)"),
                    ("Monthly cost", data.money(uni["monthly_cost"])),
                    ("After scholarship", data.after_scholarship(uni)),
                    ("English", uni["english_text"]), ("Terms", uni["terms_offered"])]),
        html.Div(verdict, style={"marginTop": "12px"}),
    ]
    added = picked in shortlist
    full = len(shortlist) >= data.MAX_SHORTLIST
    button_text = "Remove from compare" if added else "Add to compare"
    return detail, button_text, (full and not added), {"width": "100%"}


# ---- 7. ADDED UNIS (the shortlist): add / remove / clear ----------------------
@app.callback(
    Output("shortlist", "data"), Output("limit-msg", "children"),
    Input({"type": "add-btn", "index": ALL}, "n_clicks"),      # "+ Add" buttons in the table
    Input({"type": "remove-btn", "index": ALL}, "n_clicks"),   # "×" on the summary cards
    Input("map-add", "n_clicks"),                               # button under the value map detail
    Input("clear-btn", "n_clicks"),                             # "Clear uni added"
    State("shortlist", "data"), State("picked", "data"),
    prevent_initial_call=True,
)
def update_shortlist(_add, _remove, _map, _clear, shortlist, picked):
    # When the table is redrawn, new buttons appear with n_clicks = None. Ignore those.
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return no_update, no_update

    clicked = ctx.triggered_id
    if clicked == "clear-btn":
        return [], ""
    uni_id = picked if clicked == "map-add" else clicked["index"]
    if uni_id is None:
        return no_update, no_update

    if uni_id in shortlist:                                   # already there -> remove it
        return [u for u in shortlist if u != uni_id], ""
    if len(shortlist) >= data.MAX_SHORTLIST:                  # full -> explain
        return no_update, f"You can compare up to {data.MAX_SHORTLIST} universities. Remove one first."
    return shortlist + [uni_id], ""                           # add it


# ---- 8. COMPARE tab: show/hide it, summary cards, "Unis added" counter --------
def shortlisted(shortlist):
    """The shortlisted universities as a DataFrame, in the order they were added."""
    return data.UNIS.set_index("uni_id").loc[shortlist].reset_index()


@app.callback(
    Output("compare-empty", "style"), Output("compare-content", "style"),
    Output("summary-cards", "children"), Output("shortlist-count", "children"), Output("clear-btn", "disabled"),
    Input("shortlist", "data"),
)
def update_compare(shortlist):
    if not shortlist:
        return {}, {"display": "none"}, None, "0", True
    cards = dbc.Row([summary_card(uni) for _, uni in shortlisted(shortlist).iterrows()])
    return {"display": "none"}, {}, cards, str(len(shortlist)), False


# ---- 9. Ranking chart  (control: "Show" my shortlist / + top 10 that fit) -----
@app.callback(
    Output("rank-graph", "figure"),
    Input("shortlist", "data"), Input("rank-mode", "value"), *PROFILE_INPUTS,
)
def update_ranking_chart(shortlist, mode, *profile_values):
    if not shortlist:
        return charts.empty_chart("No universities added yet")
    others = None
    if mode == "more":
        # the 10 best-ranked universities that fit the profile but are NOT shortlisted
        unis = data.match_universities(read_profile(profile_values))
        others = (unis[unis["fits"] & ~unis["uni_id"].isin(shortlist)]
                  .sort_values(["qs_rank", "uni_name"]).head(10))
    return charts.ranking_chart(shortlisted(shortlist), others)


# ---- 10. Cost chart  (control: "Period" per month / per semester) -------------
@app.callback(Output("cost-graph", "figure"), Input("shortlist", "data"), Input("cost-period", "value"))
def update_cost_chart(shortlist, months):
    if not shortlist:
        return charts.empty_chart("No universities added yet")
    return charts.cost_chart(shortlisted(shortlist), int(months))


# ---- 11. English chart  (controls: "My English (CEFR)" and "Other language" in Tab 1)
@app.callback(Output("english-graph", "figure"),
              Input("shortlist", "data"), Input("english", "value"), Input("lang", "value"))
def update_english_chart(shortlist, my_english, my_language):
    if not shortlist:
        return charts.empty_chart("No universities added yet")
    return charts.english_chart(shortlisted(shortlist), my_english or data.NO_ENGLISH_FILTER, my_language)


# ---- 12. "Set profile" button -> open Tab 2 (Explore options) ------------------
@app.callback(Output("main-tabs", "active_tab"), Input("set-btn", "n_clicks"), prevent_initial_call=True)
def go_to_explore(_clicks):
    return "explore"


# =============================================================================
if __name__ == "__main__":
    app.run(debug=True)
