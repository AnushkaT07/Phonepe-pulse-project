"""Metric definitions kept separate from the Streamlit interface for verification."""
import pandas as pd

METRICS = {
    "Transaction volume": ("transactions", "sum"),
    "Transaction value (₹)": ("amount_inr", "sum"),
    "Average transaction value (₹)": ("average_ticket", "ratio"),
    "Registered users": ("registered_users", "sum"),
    "Registered merchants": ("registered_merchants", "sum"),
    "Transactions per registered user": ("transactions_per_user", "ratio"),
    "Value per registered user (₹)": ("value_per_user", "ratio"),
    "Transactions per registered merchant": ("transactions_per_merchant", "ratio"),
    "P2P transaction volume": ("p2p", "sum"),
    "Retail transaction volume": ("retail", "sum"),
    "Utility transaction volume": ("utility", "sum"),
    "Transaction volume QoQ growth (%)": ("transactions_qoq", "growth"),
    "Transaction volume YoY growth (%)": ("transactions_yoy", "growth"),
    "Transaction value QoQ growth (%)": ("amount_inr_qoq", "growth"),
    "Transaction value YoY growth (%)": ("amount_inr_yoy", "growth"),
    "Registered users YoY growth (%)": ("registered_users_yoy", "growth"),
    "Registered merchants YoY growth (%)": ("registered_merchants_yoy", "growth"),
}


def safe_ratio(numerator, denominator):
    return numerator.div(denominator.where(denominator.ne(0)))


def enrich(frame):
    """Compare a state with its own prior quarter/year, never a neighboring row."""
    frame = frame.copy().sort_values(["state", "year", "quarter"])
    frame["period"] = frame.year * 4 + frame.quarter
    frame["average_ticket"] = safe_ratio(frame.amount_inr, frame.transactions)
    frame["transactions_per_user"] = safe_ratio(frame.transactions, frame.registered_users)
    frame["value_per_user"] = safe_ratio(frame.amount_inr, frame.registered_users)
    frame["transactions_per_merchant"] = safe_ratio(frame.transactions, frame.registered_merchants)
    previous = frame.set_index(["state", "period"])
    for base in ("transactions", "amount_inr", "registered_users", "registered_merchants"):
        for offset, suffix in ((1, "qoq"), (4, "yoy")):
            prior_index = pd.MultiIndex.from_arrays([frame.state, frame.period - offset])
            prior = previous[base].reindex(prior_index).to_numpy()
            frame[f"{base}_{suffix}"] = safe_ratio(frame[base] - prior, pd.Series(prior, index=frame.index)) * 100
    return frame


def national_series(frame):
    """Aggregate one snapshot per quarter; never sum registrations across periods."""
    fields = ["transactions", "amount_inr", "registered_users", "registered_merchants", "p2p", "retail", "utility"]
    series = frame.groupby(["year", "quarter"], as_index=False)[fields].sum(min_count=1)
    series["period"] = series.year * 4 + series.quarter
    series = series.sort_values("period")
    series["average_ticket"] = safe_ratio(series.amount_inr, series.transactions)
    series["transactions_per_user"] = safe_ratio(series.transactions, series.registered_users)
    series["value_per_user"] = safe_ratio(series.amount_inr, series.registered_users)
    series["transactions_per_merchant"] = safe_ratio(series.transactions, series.registered_merchants)
    indexed = series.set_index("period")
    for base in ("transactions", "amount_inr", "registered_users", "registered_merchants"):
        for offset, suffix in ((1, "qoq"), (4, "yoy")):
            prior = indexed[base].reindex(series.period - offset).to_numpy()
            series[f"{base}_{suffix}"] = safe_ratio(series[base] - prior, pd.Series(prior, index=series.index)) * 100
    return series


def display(value, metric):
    if pd.isna(value):
        return "N/A"
    if "(₹)" in metric or "value" in metric.lower() and "growth" not in metric.lower():
        return f"₹{value / 1e7:,.2f} Cr" if value >= 1e7 else f"₹{value:,.2f}"
    if "(%)" in metric:
        return f"{value:+,.1f}%"
    if "per registered" in metric or "Average" in metric:
        return f"{value:,.2f}"
    return f"{value:,.0f}"
