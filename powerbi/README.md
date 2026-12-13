# Power BI implementation guide

The included `../data/states.csv` and `../data/districts.csv` are import-ready. The running application is `../app.py`; use this guide if the brief is evaluated specifically in Power BI Desktop. Power BI Desktop is needed to create and save a `.pbix` report.

1. In Power BI Desktop, **Get data → Text/CSV**; import `states.csv` and `districts.csv`. Set Year/Quarter to Whole Number; amount_inr to Decimal Number; all counts to Whole Number. Load both tables.
2. Create `PeriodKey = states[year] * 4 + states[quarter]` (and the equivalent in `districts`). Create a state dimension `States = DISTINCT(states[state])`. Relate `States[state]` one-to-many to each fact table's `state`. Keep the fact tables disconnected from each other to prevent duplicating rows across districts.
3. Create a quarter dimension with a row for each available Year+Quarter; relate its unique PeriodKey to both tables. Use Year and Quarter from this dimension for slicers, with **single selection** on Quarter to avoid summing end-of-quarter registrations.
4. Set `States[state]` data category to **State or Province** and use a state shape map or Azure Maps. Country must be fixed to India in the location data. Names in the CSV are English lower case; test the map matches all 36 state/UT names. For exact filled regions, import `../assets/indian-states.geojson` through a supported shape-map conversion tool and check its map names against `States`.
5. Create a map colored by a selected measure, five KPI cards, a quarterly trend line, a top states bar chart, a district bar/table page with a drill-through `States[state]` field, and Year/Quarter/State slicers. District amounts and transaction counts are flows, registered counts are snapshots.
6. Power BI's **Modeling → New parameter → Fields** can hold at least these 17 choices: transaction count/value, average ticket, users, merchants, transactions/user, value/user, transactions/merchant, P2P, Retail, Utility, transaction count QoQ/YoY, transaction value QoQ/YoY, users YoY, merchants YoY. Put the parameter in a dropdown slicer and the map/bar values.

Example measures (rename the generated tables if Power BI changes their case):

```DAX
Transactions = SUM(states[transactions])
Payment Value = SUM(states[amount_inr])
Registered Users = SUM(states[registered_users])
Registered Merchants = SUM(states[registered_merchants])
Average Ticket = DIVIDE([Payment Value], [Transactions])
Transactions per User = DIVIDE([Transactions], [Registered Users])
Value per User = DIVIDE([Payment Value], [Registered Users])
Transactions per Merchant = DIVIDE([Transactions], [Registered Merchants])
P2P Transactions = SUM(states[p2p])
Retail Transactions = SUM(states[retail])
Utility Transactions = SUM(states[utility])
```

For growth measures, use a contiguous quarter dimension and previous-period lookup on PeriodKey:

```DAX
Transactions QoQ % =
VAR Previous = CALCULATE([Transactions], FILTER(ALL('Quarter'), 'Quarter'[PeriodKey] = SELECTEDVALUE('Quarter'[PeriodKey]) - 1))
RETURN DIVIDE([Transactions] - Previous, Previous)

Transactions YoY % =
VAR Previous = CALCULATE([Transactions], FILTER(ALL('Quarter'), 'Quarter'[PeriodKey] = SELECTEDVALUE('Quarter'[PeriodKey]) - 4))
RETURN DIVIDE([Transactions] - Previous, Previous)
```

Repeat these two formulas for Payment Value, Registered Users, and Registered Merchants as needed. Format growth as percentages. A missing prior year should be blank. For a national total, remove the State filter; on the state map, keep a single quarter selected. Do not sum user or merchant snapshots across quarters.
