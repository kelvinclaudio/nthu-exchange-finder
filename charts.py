"""
charts.py  -  every Plotly chart in the dashboard
===================================================

Each function takes a pandas DataFrame and returns a Plotly figure.
No Dash code here: app.py puts these figures inside dcc.Graph components.

Charts:
  value_map_chart()   Section 02 - every university by monthly cost (x) and QS rank (y)
                      controls: every profile filter in Tab 1 + clicking a dot
  ranking_chart()     Section 03 - QS rank of the shortlisted universities
                      control: "Show"  (my added unis / + top 10 that fit)
  cost_chart()        Section 03 - "How much would I need to pay?" rent / food / transport,
                      total at the end of each bar, scholarship mark with its amount
                      control: "Period"  (per month / per semester)
  english_chart()     Section 03 - English level each university needs vs. the student's level
                      controls: "My English (CEFR)" and "Other language I speak" in Tab 1
"""

import pandas as pd
import plotly.graph_objects as go

from data import ENGLISH_LEVELS

# ---------------------------------------------------------------------------
# Colours (purple theme, no blue). Change them here and every chart follows.
# ---------------------------------------------------------------------------
PURPLE_DARK = "#4c1d95"
PURPLE = "#6d28d9"
PURPLE_MID = "#a78bfa"
PURPLE_LIGHT = "#c4b5fd"
LAVENDER = "#ede9fe"
LAVENDER_PALE = "#e4e0ee"
TRANSPORT_GREY = "#a8a4b3"    # transport segment: grey so it stands out from food
GREY = "#d9d6e0"
ORANGE = "#ea580c"
INK = "#16141f"
MUTED = "#6b6779"

# Chance of getting in -> dot colour
CHANCE_COLOUR = {"High": PURPLE_DARK, "Medium": PURPLE_LIGHT, "Low": "#f97316"}


def base_layout(fig, height):
    """Shared look for every chart: white background, Inter font, small margins."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family="Inter, system-ui, sans-serif", size=12, color=INK),
        margin=dict(l=10, r=40, t=10, b=50),
        plot_bgcolor="white",
        paper_bgcolor="white",
        hoverlabel=dict(bgcolor="white", font_size=12),
        showlegend=False,
    )
    return fig


def empty_chart(message, height=260):
    """A blank chart with a short message (used when there is nothing to show)."""
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return base_layout(fig, height)


# ---------------------------------------------------------------------------
# Section 02: VALUE MAP (scatter plot)
# ---------------------------------------------------------------------------
def value_map_chart(unis, budget, shortlist, picked_id):
    """Scatter plot of all 202 universities.

    unis       : DataFrame from data.match_universities() (has a 'fits' column)
    budget     : the student's budget -> shaded area + dashed line with a label (0 = no limit, no line)
    shortlist  : list of uni_id the student added to compare -> black ring
    picked_id  : uni_id the student clicked -> orange ring
    Colours: purple = fits your profile, grey = does not fit, black ring = added to compare.
    """
    fig = go.Figure()

    # x axis goes to 100,000, or further if the budget is higher (so the budget line is always visible)
    x_max = max(100000, budget * 1.08) if budget else 100000

    # Shaded area + dashed line = universities within budget
    if budget:
        fig.add_vrect(x0=0, x1=budget, fillcolor=LAVENDER, opacity=0.55, line_width=0, layer="below")
        fig.add_vline(x=budget, line_width=1.5, line_dash="dash", line_color=PURPLE_MID)
        fig.add_annotation(x=budget, y=1, xref="x", yref="paper", yanchor="bottom", showarrow=False,
                           text=f"Budget: NTD {budget:,}/month", font=dict(size=13, color=PURPLE))

    hover = "<b>%{text}</b><br>QS rank %{y}<br>NTD %{x:,} per month<extra></extra>"

    # Layer 1: grey dots = does not fit
    no_fit = unis[~unis["fits"]]
    fig.add_trace(go.Scatter(
        x=no_fit["monthly_cost"], y=no_fit["qs_rank"], text=no_fit["uni_name"],
        customdata=no_fit["uni_id"], mode="markers", hovertemplate=hover, name="Does not fit",
        marker=dict(size=8, color=GREY, line=dict(width=1, color="white")),
    ))

    # Layer 2: purple dots = fits the profile
    fit = unis[unis["fits"]]
    fig.add_trace(go.Scatter(
        x=fit["monthly_cost"], y=fit["qs_rank"], text=fit["uni_name"],
        customdata=fit["uni_id"], mode="markers", hovertemplate=hover, name="Fits your profile",
        marker=dict(size=11, color=PURPLE, line=dict(width=1, color="white")),
    ))

    # Layer 3: black rings = unis added to compare (legend entry only when there are some)
    mine = unis[unis["uni_id"].isin(shortlist)]
    if len(mine):
        fig.add_trace(go.Scatter(
            x=mine["monthly_cost"], y=mine["qs_rank"], text=mine["uni_name"],
            customdata=mine["uni_id"], mode="markers", hovertemplate=hover,
            name=f"Added unis ({len(mine)})",
            marker=dict(size=16, color="rgba(0,0,0,0)", line=dict(width=3, color=INK)),
        ))

    # Layer 4: orange ring = the university the student clicked (if it is not added)
    clicked = unis[(unis["uni_id"] == picked_id) & ~unis["uni_id"].isin(shortlist)]
    if len(clicked):
        fig.add_trace(go.Scatter(
            x=clicked["monthly_cost"], y=clicked["qs_rank"], text=clicked["uni_name"],
            customdata=clicked["uni_id"], mode="markers", hovertemplate=hover, showlegend=False,
            marker=dict(size=16, color="rgba(0,0,0,0)", line=dict(width=3, color=ORANGE)),
        ))

    # Y axis: QS rank on a log scale, best (rank 1) at the TOP
    ticks = [10, 50, 100, 300, 600, 1400]
    fig.update_yaxes(type="log", autorange="reversed", tickvals=ticks,
                     ticktext=[f"#{t}" for t in ticks], title_text="QS rank (log scale)",
                     gridcolor="#f3f2f6", zeroline=False)
    fig.update_xaxes(range=[0, x_max], tickformat=",", title_text="Monthly cost in the university's city (NTD)",
                     gridcolor="#f3f2f6", zeroline=False)
    base_layout(fig, 520)
    # legend sits above the budget label, so the two never overlap
    fig.update_layout(clickmode="event", showlegend=True, margin=dict(l=10, r=40, t=80, b=50),
                      legend=dict(orientation="h", y=1.1, yanchor="bottom", x=0))
    return fig


# ---------------------------------------------------------------------------
# Section 03: COMPARE CHARTS (only the shortlisted universities)
# ---------------------------------------------------------------------------
def ranking_chart(shortlist_df, others_df=None):
    """Dot plot of QS rank. Further left = better. Dot colour = chance of getting in.

    others_df : CONTROL "Show" -> "My shortlist + top 10 that fit"
                Extra universities drawn as small grey dots, so the student can see
                whether better-ranked options exist that are not in the shortlist yet.
    """
    df = shortlist_df.assign(in_shortlist=True)
    if others_df is not None and len(others_df):
        df = pd.concat([df, others_df.assign(in_shortlist=False)])
    df = df.sort_values("qs_rank")                       # best rank at the top
    names = df["uni_name"].tolist()
    fig = go.Figure()

    # thin grey line from 0 to each dot (a "lollipop")
    for _, uni in df.iterrows():
        fig.add_trace(go.Scatter(x=[0, uni["qs_rank"]], y=[uni["uni_name"]] * 2, mode="lines",
                                 line=dict(color=GREY, width=2), hoverinfo="skip", showlegend=False))

    # shortlisted universities: big dots coloured by chance
    mine = df[df["in_shortlist"]]
    fig.add_trace(go.Scatter(
        x=mine["qs_rank"], y=mine["uni_name"], mode="markers+text", name="Your added unis",
        text=mine["rank_text"], textposition="middle right", textfont=dict(size=12, color=INK),
        marker=dict(size=14, color=[CHANCE_COLOUR[c] for c in mine["chance"]]),
        customdata=mine["chance"],
        hovertemplate="<b>%{y}</b><br>QS rank %{x}<br>%{customdata} chance<extra></extra>",
    ))

    # other universities that fit (only when the control asks for them): small grey dots
    extra = df[~df["in_shortlist"]]
    if len(extra):
        fig.add_trace(go.Scatter(
            x=extra["qs_rank"], y=extra["uni_name"], mode="markers+text", name="Not added",
            text=extra["rank_text"], textposition="middle right", textfont=dict(size=11, color=MUTED),
            marker=dict(size=10, color=GREY), customdata=extra["chance"],
            hovertemplate="<b>%{y}</b><br>QS rank %{x}<br>%{customdata} chance<extra></extra>",
        ))

    biggest = max(100, int(df["qs_rank"].max() * 1.25))
    fig.update_xaxes(range=[0, biggest], title_text="QS rank (further left is better)",
                     gridcolor="#f3f2f6", zeroline=False)
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], automargin=True)
    return base_layout(fig, 90 + 40 * len(df))


def cost_chart(shortlist_df, months=1):
    """"How much would I need to pay?"  Stacked bars: rent + food + transport.

    - the total is written at the end of each bar
    - the orange mark is the NTHU scholarship, with its amount written above it
    months : CONTROL "Period" -> 1 = per month, 5 = one semester (about 5 months)
             Every amount (and the scholarship) is multiplied by this number.
    """
    df = shortlist_df.copy()
    for column in ["rent", "food", "transport", "scholarship_amount"]:
        df[column] = df[column] * months
    df["total"] = df["rent"] + df["food"] + df["transport"]
    names = df["uni_name"].tolist()
    period = "per month" if months == 1 else f"per semester ({months} months)"
    fig = go.Figure()

    # 1) the three stacked segments, in the same order as the legend (left to right)
    for column, label, colour in [("rent", "Rent", PURPLE_DARK),
                                  ("food", "Food", PURPLE_MID),
                                  ("transport", "Transport", TRANSPORT_GREY)]:
        fig.add_trace(go.Bar(
            x=df[column], y=names, orientation="h", name=label, marker_color=colour,
            hovertemplate="<b>%{y}</b><br>" + label + ": NTD %{x:,} " + period + "<extra></extra>",
        ))

    # 2) scholarship = an orange vertical tick on each bar
    fig.add_trace(go.Scatter(
        x=df["scholarship_amount"], y=names, mode="markers", name="Scholarship",
        marker=dict(symbol="line-ns", size=34, line=dict(width=3, color=ORANGE)),
        hovertemplate="<b>%{y}</b><br>Scholarship: NTD %{x:,} " + period + "<extra></extra>",
    ))

    # 3) total at the end of each bar (text only, no legend entry)
    fig.add_trace(go.Scatter(
        x=df["total"], y=names, mode="text", text=[f"  {t:,}" for t in df["total"]],
        textposition="middle right", textfont=dict(size=13, color=INK, family="Inter, sans-serif"),
        showlegend=False, hoverinfo="skip",
    ))

    # 4) "Scholarship 25,000" written just above each orange mark
    for _, uni in df.iterrows():
        fig.add_annotation(x=uni["scholarship_amount"], y=uni["uni_name"], yshift=30, yanchor="bottom", showarrow=False,
                           text=f"Scholarship {int(uni['scholarship_amount']):,}",
                           font=dict(size=11, color=ORANGE))

    # leave room on the right for the totals
    x_max = float(max(df["total"].max(), df["scholarship_amount"].max()) * 1.18)
    axis_title = ("Estimated monthly living cost (NTD)" if months == 1
                  else f"Estimated living cost per semester, {months} months (NTD)")
    fig.update_layout(barmode="stack", bargap=0.45)
    fig.update_xaxes(range=[0, x_max], tickformat=",", title_text=axis_title, gridcolor="#f3f2f6", zeroline=False)
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], automargin=True)
    base_layout(fig, 150 + 80 * len(df))
    # traceorder="normal" keeps the legend as Rent -> Food -> Transport -> Scholarship
    fig.update_layout(showlegend=True, margin=dict(l=10, r=40, t=40, b=50),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"))
    return fig


def english_chart(shortlist_df, my_level, my_language=None):
    """English level each university needs (dot) vs. the student's level (shaded area),
    plus a right-hand column "Other language programs" (German, Japanese, ...).

    my_level    : "A1" ... "C2", or "Any" (= "All levels": no shading)
    my_language : the "Other language I speak" choice; a matching language pill turns green
    """
    df = shortlist_df
    names = df["uni_name"].tolist()
    has_my_level = my_level in ENGLISH_LEVELS          # False when "All levels" is chosen
    LANG_X = 7.2                                        # x position of the "Other language" column
    fig = go.Figure()

    # invisible points so every university gets a row, even without a dot
    fig.add_trace(go.Scatter(x=[0] * len(names), y=names, mode="markers",
                             marker=dict(opacity=0), hoverinfo="skip", showlegend=False))

    # shaded area = every level up to the student's level (skipped for "All levels")
    if has_my_level:
        fig.add_vrect(x0=-0.5, x1=ENGLISH_LEVELS.index(my_level) + 0.5,
                      fillcolor=LAVENDER, opacity=0.8, line_width=0, layer="below")
        # legend entry for the shaded area (a square, drawn off-screen)
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=f"Your level ({my_level})",
                                 marker=dict(symbol="square", size=14, color=LAVENDER)))

    # dots only for universities that list a required level
    has_level = df[df["english_requirement"].notna() & (df["eng_program"] == "YES")]
    fig.add_trace(go.Scatter(
        x=[ENGLISH_LEVELS.index(level) for level in has_level["english_requirement"]],
        y=has_level["uni_name"], mode="markers", name="Required English level",
        marker=dict(size=14, color=PURPLE_DARK),
        customdata=has_level["english_requirement"],
        hovertemplate="<b>%{y}</b><br>Needs English %{customdata}<extra></extra>",
    ))

    # text label for the others ("Not English-taught" / "level not listed")
    for _, uni in df[~df.index.isin(has_level.index)].iterrows():
        fig.add_annotation(x=0, y=uni["uni_name"], xanchor="left", showarrow=False,
                           text=uni["english_text"], font=dict(size=12, color=MUTED))

    # right-hand column: other language programs (pill per university)
    fig.add_vline(x=6.0, line_width=1, line_color="#ebe9f0")
    fig.add_annotation(x=LANG_X, y=1, xref="x", yref="paper", yanchor="bottom", showarrow=False,
                       text="<b>Other language programs</b>", font=dict(size=12, color=INK))
    for _, uni in df.iterrows():
        language = uni["other_language"] if isinstance(uni["other_language"], str) else "Not listed"
        matches = isinstance(my_language, str) and language == my_language
        fig.add_annotation(x=LANG_X, y=uni["uni_name"], showarrow=False, text=f"<b>{language}</b>",
                           font=dict(size=12, color=INK),
                           bgcolor="#dcfce7" if matches else LAVENDER,      # green = the language you speak
                           bordercolor="#dcfce7" if matches else LAVENDER, borderpad=5)

    axis_title = (f"CEFR level (shaded = up to your level, {my_level})" if has_my_level
                  else "CEFR level (all levels shown: choose your level in Tab 1 to compare)")
    fig.update_xaxes(range=[-0.5, 8.4], tickvals=list(range(6)), ticktext=ENGLISH_LEVELS,
                     title_text=axis_title, gridcolor="#f3f2f6", zeroline=False)
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], automargin=True)
    base_layout(fig, 130 + 46 * len(df))
    fig.update_layout(showlegend=True, margin=dict(l=10, r=40, t=50, b=50),
                      # legend on the left, "Other language programs" heading on the right: no overlap
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, xanchor="left"))
    return fig
