"""
charts.py  -  every Plotly chart in the dashboard
===================================================

Each function takes a pandas DataFrame and returns a Plotly figure.
No Dash code here: app.py puts these figures inside dcc.Graph components.

Charts:
  value_map_chart()   Section 02 - every university by monthly cost (x) and QS rank (y)
                      control: "Colour dots by"  (fits me / chance)
  ranking_chart()     Section 03 - QS rank of the shortlisted universities
                      control: "Show"  (shortlist only / + top 10 that fit)
  cost_chart()        Section 03 - rent / food / transport of the shortlist + scholarship mark
                      control: "Period"  (per month / per semester)
  english_chart()     Section 03 - English level each university needs vs. the student's level
                      control: "My English (CEFR)" in the profile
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
        margin=dict(l=10, r=20, t=10, b=40),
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
def value_map_chart(unis, budget, shortlist, picked_id, colour_by="fit"):
    """Scatter plot of all 202 universities.

    unis       : DataFrame from data.match_universities() (has a 'fits' column)
    budget     : the student's budget -> shaded area on the left
    shortlist  : list of uni_id in the shortlist -> black ring
    picked_id  : uni_id the student clicked -> orange ring
    colour_by  : CONTROL "Colour dots by"
                   "fit"    -> purple = fits your profile, grey = does not fit
                   "chance" -> universities that fit are coloured by chance (High / Medium / Low)
    """
    fig = go.Figure()

    # Shaded area = universities within budget
    if budget:
        fig.add_vrect(x0=0, x1=budget, fillcolor=LAVENDER, opacity=0.55, line_width=0, layer="below")

    hover = "<b>%{text}</b><br>QS rank %{y}<br>NTD %{x:,} per month<extra></extra>"

    # Layer 1: grey dots = does not fit
    no_fit = unis[~unis["fits"]]
    fig.add_trace(go.Scatter(
        x=no_fit["monthly_cost"], y=no_fit["qs_rank"], text=no_fit["uni_name"],
        customdata=no_fit["uni_id"], mode="markers", hovertemplate=hover, name="Does not fit",
        marker=dict(size=8, color=GREY, line=dict(width=1, color="white")),
    ))

    # Layer 2: universities that fit the profile
    fit = unis[unis["fits"]]
    if colour_by == "chance":
        # one trace per chance level, so each gets its own colour and legend entry
        for level in ["High", "Medium", "Low"]:
            part = fit[fit["chance"] == level]
            fig.add_trace(go.Scatter(
                x=part["monthly_cost"], y=part["qs_rank"], text=part["uni_name"],
                customdata=part["uni_id"], mode="markers", hovertemplate=hover, name=f"{level} chance",
                marker=dict(size=11, color=CHANCE_COLOUR[level], line=dict(width=1, color="white")),
            ))
    else:
        fig.add_trace(go.Scatter(
            x=fit["monthly_cost"], y=fit["qs_rank"], text=fit["uni_name"],
            customdata=fit["uni_id"], mode="markers", hovertemplate=hover, name="Fits your profile",
            marker=dict(size=11, color=PURPLE, line=dict(width=1, color="white")),
        ))

    # Layer 3: rings on top for shortlisted (black) and clicked (orange) universities
    ringed = unis[unis["uni_id"].isin(shortlist) | (unis["uni_id"] == picked_id)]
    ring_colour = [INK if uid in shortlist else ORANGE for uid in ringed["uni_id"]]
    fig.add_trace(go.Scatter(
        x=ringed["monthly_cost"], y=ringed["qs_rank"], text=ringed["uni_name"],
        customdata=ringed["uni_id"], mode="markers", hovertemplate=hover, showlegend=False,
        marker=dict(size=15, color="rgba(0,0,0,0)", line=dict(width=3, color=ring_colour)),
    ))

    # Y axis: QS rank on a log scale, best (rank 1) at the TOP
    ticks = [10, 50, 100, 300, 600, 1400]
    fig.update_yaxes(type="log", autorange="reversed", tickvals=ticks,
                     ticktext=[f"#{t}" for t in ticks], title_text="QS rank (log scale)",
                     gridcolor="#f3f2f6", zeroline=False)
    fig.update_xaxes(range=[0, 100000], tickformat=",", title_text="Monthly cost in the university's city (NTD)",
                     gridcolor="#f3f2f6", zeroline=False)
    base_layout(fig, 480)
    fig.update_layout(clickmode="event", showlegend=True,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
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
        x=mine["qs_rank"], y=mine["uni_name"], mode="markers+text", name="Your shortlist",
        text=mine["rank_text"], textposition="middle right", textfont=dict(size=12, color=INK),
        marker=dict(size=14, color=[CHANCE_COLOUR[c] for c in mine["chance"]]),
        customdata=mine["chance"],
        hovertemplate="<b>%{y}</b><br>QS rank %{x}<br>%{customdata} chance<extra></extra>",
    ))

    # other universities that fit (only when the control asks for them): small grey dots
    extra = df[~df["in_shortlist"]]
    if len(extra):
        fig.add_trace(go.Scatter(
            x=extra["qs_rank"], y=extra["uni_name"], mode="markers+text", name="Not in your shortlist",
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
    """Stacked bars: rent + food + transport. Orange mark = NTHU scholarship.

    months : CONTROL "Period" -> 1 = per month, 5 = one semester (about 5 months)
             Every amount (and the scholarship) is multiplied by this number.
    """
    df = shortlist_df
    names = df["uni_name"].tolist()
    period = "per month" if months == 1 else f"per semester ({months} months)"
    fig = go.Figure()

    for column, label, colour in [("rent", "Rent", PURPLE_DARK),
                                  ("food", "Food", PURPLE_MID),
                                  ("transport", "Transport", LAVENDER_PALE)]:
        fig.add_trace(go.Bar(
            x=df[column] * months, y=names, orientation="h", name=label, marker_color=colour,
            hovertemplate="<b>%{y}</b><br>" + label + ": NTD %{x:,} " + period + "<extra></extra>",
        ))

    # scholarship = an orange vertical tick on each bar
    fig.add_trace(go.Scatter(
        x=df["scholarship_amount"] * months, y=names, mode="markers", name="Scholarship",
        marker=dict(symbol="line-ns", size=26, line=dict(width=3, color=ORANGE)),
        hovertemplate="<b>%{y}</b><br>Scholarship: NTD %{x:,} " + period + "<extra></extra>",
    ))

    fig.update_layout(barmode="stack")
    fig.update_xaxes(tickformat=",", title_text=f"NTD {period}", gridcolor="#f3f2f6", zeroline=False)
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], automargin=True)
    base_layout(fig, 110 + 46 * len(df))
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
    return fig


def english_chart(shortlist_df, my_level):
    """Required English level (dot) against the student's own level (shaded area)."""
    df = shortlist_df
    names = df["uni_name"].tolist()
    my_index = ENGLISH_LEVELS.index(my_level)
    fig = go.Figure()

    # invisible points so every university gets a row, even without a dot
    fig.add_trace(go.Scatter(x=[0] * len(names), y=names, mode="markers",
                             marker=dict(opacity=0), hoverinfo="skip"))

    # shaded area = every level up to the student's level
    fig.add_vrect(x0=-0.5, x1=my_index + 0.5, fillcolor=LAVENDER, opacity=0.8, line_width=0, layer="below")

    # dots only for universities that list a required level
    has_level = df[df["english_requirement"].notna() & (df["eng_program"] == "YES")]
    fig.add_trace(go.Scatter(
        x=[ENGLISH_LEVELS.index(level) for level in has_level["english_requirement"]],
        y=has_level["uni_name"], mode="markers",
        marker=dict(size=14, color=PURPLE_DARK),
        customdata=has_level["english_requirement"],
        hovertemplate="<b>%{y}</b><br>Needs English %{customdata}<extra></extra>",
    ))

    # text label for the others ("Not English-taught" / "level not listed")
    for _, uni in df[~df.index.isin(has_level.index)].iterrows():
        fig.add_annotation(x=0, y=uni["uni_name"], xanchor="left", showarrow=False,
                           text=uni["english_text"], font=dict(size=12, color=MUTED))

    fig.update_xaxes(range=[-0.5, 5.5], tickvals=list(range(6)), ticktext=ENGLISH_LEVELS,
                     title_text=f"CEFR level (shaded = up to your level, {my_level})", gridcolor="#f3f2f6")
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], automargin=True)
    return base_layout(fig, 90 + 46 * len(df))
