"""PhonePe Pulse interactive India payments dashboard."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from metrics import METRICS, display, enrich, national_series

BASE = Path(__file__).resolve().parent
st.set_page_config(page_title="PhonePe Pulse Explorer", page_icon="🇮🇳", layout="wide")
st.markdown("""<style>.block-container {padding-top:1.5rem} h1 {color:#5f259f} [data-testid='stMetricValue'] {font-size:1.45rem}</style>""", unsafe_allow_html=True)


@st.cache_data
def load():
    states = pd.read_csv(BASE / "data/states.csv")
    districts = pd.read_csv(BASE / "data/districts.csv")
    with (BASE / "assets/indian-states.geojson").open(encoding="utf-8") as file:
        shapes = json.load(file)
    return enrich(states), districts, shapes


def normalize(name):
    return name.casefold().replace(" and ", " & ").replace("-", " ").strip()


try:
    states, districts, shapes = load()
except FileNotFoundError:
    st.error("Prepared data is missing. Run `python scripts/prepare_data.py --source /path/to/pulse/data` first.")
    st.stop()

last_year, last_quarter = states[["year", "quarter"]].sort_values(["year", "quarter"]).iloc[-1]
st.title("PhonePe Pulse · India explorer")
st.caption("Quarterly anonymised payments data · transaction value is payment value, not PhonePe revenue")

with st.sidebar:
    st.header("Explore")
    year = st.selectbox("Year", sorted(states.year.unique(), reverse=True), index=0)
    available = sorted(states.loc[states.year.eq(year), "quarter"].unique(), reverse=True)
    quarter = st.selectbox("Quarter", available, format_func=lambda q: f"Q{q}")
    state = st.selectbox("Region", ["India"] + sorted(states.state.unique(), key=str.casefold))
    metric_name = st.selectbox("Map and ranking metric", list(METRICS))
    top_n = st.slider("Ranking size", 5, 20, 10)
    st.caption("Select a state to drill into its districts. The map always compares states for the chosen quarter.")

column, _ = METRICS[metric_name]
current = states.loc[states.year.eq(year) & states.quarter.eq(quarter)].copy()
chosen = current.loc[current.state.eq(state)] if state != "India" else current
national = national_series(states)
historical = national if state == "India" else states.loc[states.state.eq(state)].sort_values("period")
latest = historical.loc[historical.year.eq(year) & historical.quarter.eq(quarter)]

if chosen.empty or latest.empty:
    st.warning("No data is available for this period and region.")
    st.stop()

headline = latest.iloc[0]
st.subheader(f"{state} · Q{quarter} {year}")
kpis = [
    ("Transactions", "Transaction volume", "transactions"),
    ("Payment value", "Transaction value (₹)", "amount_inr"),
    ("Registered users", "Registered users", "registered_users"),
    ("Registered merchants", "Registered merchants", "registered_merchants"),
    ("Volume YoY", "Transaction volume YoY growth (%)", "transactions_yoy"),
]
for box, (label, label_metric, field) in zip(st.columns(5), kpis):
    box.metric(label, display(headline[field], label_metric))

map_column, rank_column = st.columns([1.5, 1])
with map_column:
    st.markdown(f"#### State map · {metric_name}")
    current["map_name"] = current.state.map(normalize)
    for feature in shapes["features"]:
        feature["id"] = normalize(feature["properties"]["name"])
    fig = px.choropleth(
        current, geojson=shapes, locations="map_name", featureidkey="id", color=column,
        hover_name="state", hover_data={"map_name": False, column: ":,.2f"},
        color_continuous_scale=["#f4eafb", "#b17bd4", "#5f259f"],
        labels={column: metric_name},
    )
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=520, coloraxis_colorbar=dict(title=metric_name[:24]))
    st.plotly_chart(fig, width="stretch")
    shape_names = {feature["id"] for feature in shapes["features"]}
    missing = sorted(set(current.map_name) - shape_names)
    if missing:
        st.warning("Regions without map geometry: " + ", ".join(missing))

with rank_column:
    st.markdown(f"#### Top {top_n} states")
    ranked = current.dropna(subset=[column]).sort_values(column, ascending=False).head(top_n)
    bar = px.bar(ranked.sort_values(column), x=column, y="state", orientation="h", color_discrete_sequence=["#5f259f"], labels={"state": "", column: metric_name})
    bar.update_layout(height=520, margin=dict(l=0, r=8, t=0, b=0), showlegend=False)
    st.plotly_chart(bar, width="stretch")

left, right = st.columns([1.6, 1])
with left:
    st.markdown(f"#### Trend · {metric_name}")
    trend = historical.copy()
    trend["label"] = trend.year.astype(str) + " Q" + trend.quarter.astype(str)
    chart = px.line(trend, x="label", y=column, markers=True, color_discrete_sequence=["#5f259f"], labels={"label": "Quarter", column: metric_name})
    chart.update_layout(height=350, margin=dict(l=0, r=5, t=5, b=5))
    st.plotly_chart(chart, width="stretch")
with right:
    st.markdown("#### What stands out")
    leader = current.nlargest(1, "transactions").iloc[0]
    st.write(f"**{leader.state.title()}** leads transaction volume this quarter, with **{display(leader.transactions, 'Transaction volume')}** payments.")
    st.write(f"{state.title()} recorded **{display(headline.amount_inr, 'Transaction value (₹)')}** in payment value.")
    if pd.notna(headline.transactions_yoy):
        st.write(f"Transaction volume changed **{headline.transactions_yoy:+.1f}% year over year** in {state.title()}.")
    else:
        st.write("A year over year comparison is unavailable for this quarter.")
    st.caption("These statements describe the selected source period; they do not imply revenue or unique active users.")

if state != "India":
    st.markdown("#### District drill down")
    local = districts.loc[districts.year.eq(year) & districts.quarter.eq(quarter) & districts.state.eq(state)].copy()
    if local.empty:
        st.info("District figures are unavailable for this state and period.")
    else:
        district_metric = st.selectbox("District measure", ["transactions", "amount_inr", "registered_users", "registered_merchants"], format_func=lambda x: x.replace("_", " ").title())
        top_districts = local.dropna(subset=[district_metric]).nlargest(15, district_metric)
        chart = px.bar(top_districts.sort_values(district_metric), x=district_metric, y="district", orientation="h", color_discrete_sequence=["#8d52bd"])
        chart.update_layout(height=480, margin=dict(l=0, r=0, t=5, b=0))
        st.plotly_chart(chart, width="stretch")
        st.dataframe(local.sort_values(district_metric, ascending=False), hide_index=True, width="stretch")
        st.download_button("Download selected districts CSV", local.to_csv(index=False).encode("utf-8"), file_name=f"pulse_{state.replace(' ', '_')}_{year}_q{quarter}.csv", mime="text/csv")

with st.expander("Data definitions, provenance and limitations"):
    st.markdown("""Source: [PhonePe Pulse public data](https://github.com/PhonePe/pulse). Data refresh: rerun the import against a new checkout. Quarterly transactions and payment value are flows. Registered users and merchants are end-of-quarter cumulative counts and should not be summed over time. Ratios use registered counts as denominators, not active users. QoQ and YoY compare matching state/period records; unavailable comparisons are shown as N/A. Category labels follow the source release; Retail may be described as Business in other releases. District bars use source district names, while the choropleth shows states only. Boundaries are illustrative and may not represent authoritative administrative claims.""")
    st.dataframe(current.drop(columns=["map_name"]), hide_index=True, width="stretch")
    st.download_button("Download selected states CSV", current.drop(columns=["map_name"]).to_csv(index=False).encode("utf-8"), file_name=f"pulse_states_{year}_q{quarter}.csv", mime="text/csv")
