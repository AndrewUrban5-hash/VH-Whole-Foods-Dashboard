# Vista Hermosa · WFM Sales Dashboard

Streamlit dashboard for Whole Foods Market weekly sales.

## Run locally
```
pip install -r requirements.txt
streamlit run vh_dashboard.py
```

## Data layout
- `data/wfm/week_YYYY-MM-DD.parquet` - one file per week ending date (raw WFM
  export columns, `Week Ending` stored as `MM/DD/YY` text).
- `dim_*.csv` - store, broker and merchandiser lookups.

## Updating the data
Add the new week's parquet file to `data/wfm/` and commit. The app fingerprints
the data files on every run, so it picks up a new week on its own - no reboot.
`VH_WFM_Item_Sales_Combined.csv` is the legacy single-file format; the app only
reads it when `data/wfm/` is empty.
