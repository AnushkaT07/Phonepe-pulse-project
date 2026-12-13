# PhonePe Pulse · India explorer

An interactive dashboard for the PhonePe Pulse project brief. The ZIP includes prepared **official PhonePe Pulse data**, state boundaries, the source-to-CSV pipeline, a runnable Streamlit/Plotly application, validation checks, and a Power BI import guide. No account, API key, or database is needed to run the dashboard locally.

## Run

Requires Python 3.10+ and an internet connection once to install packages.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit (usually http://localhost:8501). Choose a year, quarter, region, and one of **17 map/ranking metrics**. Select a state to see its district rankings, table, and CSV export. Both national and state views show KPIs, trends, and a narrative summary.

## Update from PhonePe

The packaged CSVs come from [PhonePe/pulse](https://github.com/PhonePe/pulse), commit `1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c`, collected on 2026-12-04. To refresh:

```bash
git clone --depth 1 https://github.com/PhonePe/pulse.git pulse
python scripts/prepare_data.py --source pulse/data
streamlit run app.py
```

The importer merges country-level state maps, state-level district maps, and state payment categories. It writes `data/states.csv` and `data/districts.csv`. A release can change column semantics; inspect its README and rerun the checks before comparing with older releases.

## Metrics and interpretation

| Measure | Meaning |
| --- | --- |
| Transactions, payment value | Quarterly activity; sums across regions are valid for the same quarter. Payment value is **not revenue**. |
| Registered users, merchants | Cumulative registered counts at quarter end; sum across states within the same quarter, never across quarters. These are not active users. |
| Average transaction value | Payment value / transactions. |
| Transactions per user/merchant | Transactions divided by cumulative registered population, not active population. |
| QoQ / YoY | `(current / prior - 1) × 100`, matching the same region to the prior quarter or same quarter last year. Missing prior or zero denominator yields N/A. |
| P2P, Retail, Utility | Transaction counts from the source categories; use counts only. The source release has no category payment value here. |

District figures are for drill down. Avoid adding district and state rows together. The map is state level; the district drill down uses source district labels and bars. Old quarters can have missing merchant data; blanks indicate unavailable data.

## Source and boundaries

- Payment data: [PhonePe Pulse repository](https://github.com/PhonePe/pulse). License text is included as `PHONEPE_DATA_LICENSE.txt` (CDLA-Permissive-2.0).
- Illustrative map geometry: [iamaanahmad/GeoJson-of-Indian-States](https://github.com/iamaanahmad/GeoJson-of-Indian-States), `indian-states.geojson`, retrieved 2026-12-04. Its repository describes the data as intended for educational/development use and recommends verifying official boundaries for production.
- The imported data is anonymised and aggregated. The dashboard is a local application; deploy behind your organization's access controls if sharing it.

## Validation

```bash
python -m unittest discover -s tests -v
```

The checks verify unique geographic-period keys, complete map state name coverage, a known published source row, matching-period YoY calculation, and that country totals equal state aggregates. Latest Q3 2026 country totals also reconcile to source country files: 40,371,005,013 transactions, 729,384,169 registered users, and 51,599,984 registered merchants.

## Power BI

The PDF body requests Power BI or Tableau; its document title also says Streamlit and Plotly. This archive supplies a fully working Streamlit/Plotly dashboard and clean CSVs for Power BI. See [the Power BI build guide](powerbi/README.md) for the model, DAX, map, 17 metric options, and drill down. **No `.pbix` or `.twb` file is claimed or included.**
