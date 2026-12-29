import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
import re
from pathlib import Path

# ── COLORS (Vista Hermosa brand palette) ──────────────────────────────────────
C_YELLOW = "#F5C318"
C_DARK   = "#1A1A1A"
C_GREEN  = "#2E6B2E"
C_WHITE  = "#FFFFFF"
C_LGRAY  = "#F7F7F7"
C_MGRAY  = "#E0E0E0"
C_RED    = "#C62828"
C_BRAND  = "#1E5631"   # deep brand green: header, accents, selected states
C_UP     = "#15803D"   # brighter green reserved for "up" figures
C_SAGE   = "#7FA98A"   # soft green for secondary chart series

PROMO_SHEET_CSV = ("https://docs.google.com/spreadsheets/d/"
                   "11JOMw6xMH1eC6w-MO4RkWvcxWj_BYbQlJylxnvuZbYM/export?format=csv&gid=0")

# ── PAGE CONFIG ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="Vista Hermosa · Sales Dashboard",
                   layout="wide", initial_sidebar_state="collapsed")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
  [data-testid="stAppViewContainer"] {{ background-color:{C_LGRAY}; }}
  [data-testid="stHeader"] {{ background:transparent; }}
  .block-container {{ padding:2.6rem 1.5rem 2rem; max-width:100%; }}
  div[data-testid="stVerticalBlock"] > div {{ gap:0.5rem; }}

  .vh-hdr {{ background:{C_BRAND}; border-bottom:4px solid {C_YELLOW};
    padding:14px 28px; margin:0 -1.5rem 0.5rem;
    display:flex; align-items:center; justify-content:space-between; min-height:64px; }}
  .vh-hdr-left  {{ display:flex; align-items:center; gap:18px; }}
  .vh-hdr-title {{ color:{C_WHITE}; font-size:22px; font-weight:800;
                   letter-spacing:2px; margin:0; line-height:1.1; }}
  .vh-hdr-sub   {{ color:#DCEFE0; font-size:14px; margin:4px 0 0;
                   letter-spacing:.5px; font-weight:600; }}
  .vh-hdr-badge {{ background:{C_YELLOW}; color:{C_DARK}; font-size:14px;
                   font-weight:700; padding:6px 14px; border-radius:4px; }}

  .filter-panel {{ background:{C_WHITE}; border:1px solid {C_MGRAY}; border-radius:8px;
                   padding:14px 14px 6px; }}
  .filter-title {{ font-size:13px; font-weight:700; color:#666; text-transform:uppercase;
                   letter-spacing:.6px; margin-bottom:10px;
                   border-left:3px solid {C_BRAND}; padding-left:8px; }}

  .kpi-card {{ background:{C_WHITE}; border-radius:4px; padding:20px 16px;
               border:1px solid {C_MGRAY};
               height:100%; min-height:130px; text-align:center;
               container-type:inline-size;
               display:flex; flex-direction:column; justify-content:center; }}
  .kpi-row  {{ background:{C_LGRAY}; border-radius:10px; padding:16px 12px; margin-bottom:1rem; }}
  .kpi-card2 {{ background:{C_WHITE}; border-radius:8px; padding:18px 14px;
                border-top:4px solid {C_BRAND}; box-shadow:0 2px 6px rgba(0,0,0,.09);
                height:100%; min-height:205px; text-align:center;
                container-type:inline-size;
                display:flex; flex-direction:column; justify-content:center; }}
  .kpi-blk-lbl {{ font-size:13px; font-weight:800; color:{C_DARK}; letter-spacing:.9px;
                  text-transform:uppercase; }}
  .kpi-blk-sub {{ font-size:13px; color:#666; margin-bottom:8px; line-height:1.3; }}
  .kpi-blk-cmp {{ font-size:14px; color:#666; margin-top:8px; }}
  .kpi-foot {{ font-size:14px; color:#555; border-top:1px solid {C_MGRAY};
               margin-top:12px; padding-top:9px; }}
  .kpi-div  {{ height:1px; background:{C_MGRAY}; margin:14px 2px 12px; }}
  .kpi-lbl  {{ font-size:14px; font-weight:700; color:#666; text-transform:uppercase;
               letter-spacing:.5px; margin-bottom:10px; }}
  .kpi-val  {{ font-size:36px; font-weight:800; color:{C_DARK}; line-height:1;
               white-space:nowrap; }}
  /* big numbers scale with the card so they never wrap mid-number */
  [data-testid="stWidgetLabel"] p {{ font-size:15px; }}
  .takeaway {{ border-left:4px solid {C_BRAND}; padding:4px 0 4px 14px; margin:0 0 14px;
               font-size:17px; color:{C_DARK}; line-height:1.45; }}
  /* flat KPI strip: one band, thin dividers, no boxes */
  .strip {{ display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); background:{C_WHITE};
            border:1px solid {C_MGRAY}; border-radius:4px; padding:16px 0; margin:0 0 14px; }}
  .strip > div {{ padding:0 18px; border-left:1px solid {C_MGRAY}; container-type:inline-size;
                  min-width:0; overflow:hidden; }}
  .strip > div:first-child {{ border-left:none; }}
  .s-lbl {{ font-size:15px; font-weight:600; color:#555; margin-bottom:4px; }}
  .s-num {{ font-size:clamp(20px, 13cqw, 30px); font-weight:800; color:{C_DARK}; line-height:1.2;
            white-space:nowrap; }}
  .s-sub {{ font-size:14px; color:#666; margin-top:4px; }}
  .s-up  {{ font-size:14px; font-weight:600; color:{C_UP}; white-space:nowrap; }}
  .s-dn  {{ font-size:14px; font-weight:600; color:{C_RED}; white-space:nowrap; }}
  .s-pair {{ display:flex; align-items:baseline; flex-wrap:wrap; column-gap:8px; margin:2px 0; }}
  .s-pair .k {{ font-size:14px; color:#555; min-width:62px; }}
  .s-pair .v {{ font-size:clamp(17px, 9cqw, 22px); font-weight:800; color:{C_DARK}; }}
  .s-foot {{ font-size:14px; color:#555; border-top:1px solid {C_MGRAY}; margin-top:10px;
             padding-top:8px; }}
  /* scorecard table: metrics down the side, periods or groups across */
  .sc {{ width:100%; border-collapse:collapse; background:{C_WHITE}; border:1px solid {C_MGRAY};
         font-size:16px; margin:0 0 14px; }}
  .sc th {{ text-align:right; font-weight:600; color:#555; font-size:14px; padding:10px 18px;
            border-bottom:2px solid {C_DARK}; }}
  .sc td {{ text-align:right; padding:9px 18px; border-bottom:1px solid {C_MGRAY}; color:{C_DARK}; }}
  .sc th:first-child, .sc td:first-child {{ text-align:left; }}
  .sc tr:last-child td {{ border-bottom:none; }}
  .sc td.m {{ font-weight:700; }}
  .sc tr.d td {{ font-size:14px; padding-top:2px; color:#666; }}
  .sc tr.v td {{ border-bottom:none; padding-bottom:2px; }}
  .sc .sel {{ background:#F1F6F2; }}
  .kv-lg    {{ font-size:clamp(20px, 16cqw, 32px); }}
  .kv-md    {{ font-size:clamp(15px, 11cqw, 24px); }}
  /* selected filter chips and the view switch in brand colors */
  span[data-baseweb="tag"] {{ background-color:{C_BRAND} !important; color:{C_WHITE} !important; }}
  span[data-baseweb="tag"] svg {{ fill:{C_WHITE} !important; }}
  .kpi-sub  {{ font-size:15px; color:#555; margin-top:6px; }}
  .kpi-pos  {{ font-size:14px; font-weight:600; color:{C_UP}; margin-top:6px; }}
  .kpi-neg  {{ font-size:14px; font-weight:600; color:{C_RED}; margin-top:6px; }}

  .sec-hdr {{ font-size:18px; font-weight:800; color:{C_DARK}; letter-spacing:.5px;
              border-bottom:3px solid {C_BRAND}; padding-bottom:8px;
              margin:0.6rem 0 0.75rem; text-align:center; }}

  .broker-card {{ background:{C_WHITE}; border-radius:4px; padding:20px;
                  border:1px solid {C_MGRAY}; }}
  .broker-name {{ font-size:14px; font-weight:800; color:{C_DARK}; margin-bottom:14px;
                  text-transform:uppercase; letter-spacing:1px; }}
  .broker-row  {{ display:flex; justify-content:space-between;
                  border-bottom:1px solid {C_MGRAY}; padding:7px 0; }}
  .broker-key  {{ font-size:14px; color:#666; }}
  .broker-val  {{ font-size:14px; font-weight:700; color:{C_DARK}; }}
  .broker-trend-pos {{ color:{C_UP}; font-weight:700; }}
  .broker-trend-neg {{ color:{C_RED}; font-weight:700; }}

  /* tabs: plain text, selected one in brand green with an underline (no filled block) */
  .stTabs [data-baseweb="tab-list"] {{ gap:1.75rem; border-bottom:1px solid {C_MGRAY}; }}
  .stTabs button[role="tab"] {{ background:transparent !important; padding:10px 2px;
                                 color:#555; }}
  .stTabs button[role="tab"] p {{ font-size:17px !important; font-weight:600; }}
  .stTabs button[role="tab"][aria-selected="true"] {{ color:{C_BRAND} !important; }}
  .stTabs button[role="tab"][aria-selected="true"] p {{ color:{C_BRAND} !important;
                                                         font-weight:800; }}
  .stTabs [data-baseweb="tab-highlight"] {{ background-color:{C_BRAND} !important; height:3px; }}
  .stTabs [data-baseweb="tab-panel"] {{ padding:0.75rem 0 0; }}

  .oos-badge  {{ background:#FFEBEE; color:{C_RED}; font-size:14px;
                 font-weight:700; padding:4px 9px; border-radius:4px; }}
  .warn-badge {{ background:#FFF8E1; color:#F57F17; font-size:14px;
                 font-weight:700; padding:4px 9px; border-radius:4px; }}
  .ok-badge   {{ background:#E8F5E9; color:{C_GREEN}; font-size:14px;
                 font-weight:700; padding:4px 9px; border-radius:4px; }}
  .promo-badge {{ background:{C_YELLOW}; color:{C_DARK}; font-size:14px;
                  font-weight:700; padding:4px 9px; border-radius:4px; }}
</style>
""", unsafe_allow_html=True)

# ── RETAILER SWITCH ───────────────────────────────────────────────────────────
# One site, one view per retailer. Whole Foods (weekly) is the code below; other
# views live in their own modules and are only shown once their data exists.
VIEWS = ["Whole Foods"]
if (Path(__file__).parent / "data" / "spins" / "weekly.parquet").exists():
    VIEWS.append("Sprouts / SPINS")
if len(VIEWS) > 1:
    view = st.segmented_control("Dashboard", VIEWS, default=VIEWS[0], key="view",
                                label_visibility="collapsed")
    if view == "Sprouts / SPINS":
        import spins_view
        spins_view.render()
        st.stop()

# ── DATA LOADING ──────────────────────────────────────────────────────────────
DATA = Path(__file__).parent
WFM_WEEKS  = DATA / "data" / "wfm"      # one parquet per week: week_YYYY-MM-DD.parquet
LEGACY_CSV = DATA / "VH_WFM_Item_Sales_Combined.csv"
DIM_FILES  = ["dim_stores.csv", "dim_broker_coverage.csv", "dim_basemaker_coverage.csv"]

def data_signature():
    """Fingerprint of every data file. It changes the moment a new week lands in
    the repo, which invalidates the cache - no manual reboot after a data push."""
    files = sorted(WFM_WEEKS.glob("week_*.parquet")) or [LEGACY_CSV]
    files = files + [DATA / f for f in DIM_FILES]
    return tuple((f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in files)

# cache_resource hands every rerun the same in-memory frame (cache_data would
# re-copy ~230k rows on each interaction). Treat `sales` as read-only.
@st.cache_resource(max_entries=1, show_spinner="Loading sales data…")
def load_data(sig):
    week_files = sorted(WFM_WEEKS.glob("week_*.parquet"))
    if week_files:
        sales = pd.concat([pd.read_parquet(f) for f in week_files], ignore_index=True)
    else:
        sales = pd.read_csv(LEGACY_CSV, encoding="utf-8-sig")
    stores = pd.read_csv(DATA / "dim_stores.csv", encoding="utf-8-sig")
    broker = pd.read_csv(DATA / "dim_broker_coverage.csv", encoding="utf-8-sig")
    bm     = pd.read_csv(DATA / "dim_basemaker_coverage.csv", encoding="utf-8-sig")

    sales["Week Ending"] = pd.to_datetime(sales["Week Ending"], format="%m/%d/%y")
    sales["Month_Year"]  = sales["Week Ending"].dt.strftime("%b %Y")

    for c in ["Net Sales", "Unit Sales", "Net Sales LY", "Unit Sales LY",
              "Gross Sales", "Return Sales", "Gross Units", "Return Units"]:
        sales[c] = pd.to_numeric(sales[c], errors="coerce").fillna(0)
    sales["Avg Net Retail Price"] = pd.to_numeric(sales["Avg Net Retail Price"], errors="coerce")

    # Store dims (rebuilt from WFM master store list + UNFI DC mapping)
    stores_sub = stores[["Store_Number", "WFM_Region", "UNFI_DC", "UNFI_Region",
                         "Status", "State", "City", "Wire_Rack"]].drop_duplicates("Store_Number")
    sales["Store Number"] = pd.to_numeric(sales["Store Number"], errors="coerce")
    sales = sales.merge(stores_sub, left_on="Store Number",
                        right_on="Store_Number", how="left")
    sales["UNFI_DC"] = sales["UNFI_DC"].fillna("Unmapped")
    sales["Wire_Rack"] = sales["Wire_Rack"].fillna("No")
    sales["State"] = sales["State"].fillna("N/A")  # new stores not yet in dim_stores

    # Merchandiser flags — Final Touch by store name, Basemakers by store number / name
    ft_names = set(broker[broker["Broker"] == "Final Touch"]["Location_Name"]
                   .astype(str).str.strip().str.lower())
    bm_wfm = bm[bm["Account"] == "WFM"].copy()
    bm_wfm["_store_num"] = (bm_wfm["Store_Name"].str.extract(r"#(\d+)")[0].astype(float))
    bm_wfm_nums = set(bm_wfm["_store_num"].dropna())
    bm_names = set(bm[bm["Account"] != "WFM"]["Store_Name"].astype(str).str.strip().str.lower())

    sname = sales["Store Name"].astype(str).str.strip().str.lower()
    sales["Merchandiser"] = "Uncovered"
    sales.loc[sname.isin(ft_names), "Merchandiser"] = "Final Touch"
    sales.loc[sname.isin(bm_names), "Merchandiser"] = "Basemakers"
    sales.loc[sales["Store Number"].isin(bm_wfm_nums), "Merchandiser"] = "Basemakers"

    # Remove burritos (no meaningful sales in 2026)
    sales = sales[~sales["Item Description"].str.upper().str.startswith("BURRITO")]

    # Remove discontinued Blue Corn Lime Totopos (replaced by Blue Corn Sea Salt, Apr 2026);
    # its sell-down tail at ~1 unit/store/wk drags Totopos U/S/W and $/S/W
    sales = sales[sales["Scan Code"] != 85002589503]

    # WFM category names → VH names
    sales["Category"] = sales["Category"].replace(
        {"Flatbreads": "Tortillas", "Salty Snacks": "Totopos"})

    # Distributor rollup from DC
    dc = sales["UNFI_DC"].astype(str)
    is_west = dc.str.lower().str.contains("aurora|moreno|gilroy|rocklin|ridgefield")
    sales["Distributor"] = np.where(
        is_west, "Rainforest/West",
        np.where((dc != "") & (dc != "Unmapped"), "UNFI East", "Unknown"))

    # Integer ids for store/item and store/item/week. Velocity denominators count
    # distinct ids instead of re-grouping three text columns on every call.
    sales = sales.reset_index(drop=True)
    sales["_si"]  = sales.groupby(["Store Name", "Item Description"], sort=False).ngroup()
    sales["_siw"] = sales.groupby(["Store Name", "Item Description", "Week Ending"],
                                  sort=False).ngroup()

    # Weeks since last recorded sale per store/item (all-string column for Arrow;
    # pairs that never sold are absent here and become "OOS" after the merge)
    max_wk = sales["Week Ending"].max()
    last = (sales[sales["Unit Sales"] > 0]
            .groupby(["Store Name", "Item Description"])["Week Ending"].max()
            .reset_index())
    n_wks = ((max_wk - last["Week Ending"]).dt.days / 7).round(0).astype(int)
    last["Weeks Since Sale"] = n_wks.astype(str)
    last["_stale"] = n_wks > 2
    wks_since = last[["Store Name", "Item Description", "Weeks Since Sale", "_stale"]]

    # Filter option lists (built once, not on every rerun)
    def _uniq(col):
        return sorted(sales[col].dropna().unique().tolist())
    items_by_cat = {c: set(g.dropna().unique())
                    for c, g in sales.groupby("Category")["Item Description"]}
    opts = dict(
        weeks=sorted(sales["Week Ending"].unique(), reverse=True),
        months=sorted(sales["Month_Year"].unique(),
                      key=lambda x: pd.to_datetime(x, format="%b %Y"), reverse=True),
        cats=_uniq("Category"), regions=_uniq("Region"), dcs=_uniq("UNFI_DC"),
        items=_uniq("Item Description"), items_by_cat=items_by_cat)

    open_store_count = int((stores["Status"] == "Open").sum())
    return sales, broker, bm, open_store_count, wks_since, opts

sales, broker_df, bm_df, OPEN_STORES, wks_since, OPTS = load_data(data_signature())

@st.cache_data(ttl=300, show_spinner=False)
def load_promo_calendar():
    """Manual promo calendar maintained in the shared Google Sheet.
    Falls back to a local dim_promo_periods.csv if the sheet is unreachable."""
    df = None
    try:
        df = pd.read_csv(PROMO_SHEET_CSV)
    except Exception:
        local = DATA / "dim_promo_periods.csv"
        if local.exists():
            df = pd.read_csv(local, encoding="utf-8-sig")
    if df is None:
        return pd.DataFrame()
    df.columns = [str(c).strip() for c in df.columns]
    need = {"Promo_Name", "Start_Date", "End_Date", "UPC", "Status"}
    if not need.issubset(df.columns):
        return pd.DataFrame()
    df = df[df["Promo_Name"].notna()]
    df = df[~df["Promo_Name"].astype(str).str.upper().str.startswith("EXAMPLE")]
    df = df[~df["Promo_Name"].astype(str).str.startswith(("HOW THIS", "1.", "2.", "3.",
                                                          "4.", "5.", "6."))]
    df = df[df["Status"].isin(["Confirmed", "Live", "Completed"])]
    df["Start_Date"] = pd.to_datetime(df["Start_Date"], errors="coerce")
    df["End_Date"]   = pd.to_datetime(df["End_Date"], errors="coerce")
    df = df.dropna(subset=["Start_Date", "End_Date"])
    df["UPC"] = pd.to_numeric(df["UPC"], errors="coerce").astype("Int64")
    return df

promo_cal = load_promo_calendar()

# ── SHARED HELPERS ────────────────────────────────────────────────────────────
def _vel(df, col):
    """Total of `col` per selling store-SKU-week (rows where `col` > 0)."""
    selling = df[col].to_numpy() > 0
    if not selling.any():
        return 0.0
    denom = pd.unique(df["_siw"].to_numpy()[selling]).size
    return df[col].sum() / denom

def velocity(df):
    """Avg units per selling store-SKU-week (units/store/SKU/wk)."""
    return _vel(df, "Unit Sales")

def dollar_velocity(df):
    """Avg $ per selling store-SKU-week."""
    return _vel(df, "Net Sales")

def velocity_ly(df):
    """Prior-year unit velocity for the same weeks, from LY columns."""
    return _vel(df, "Unit Sales LY")

def dollar_velocity_ly(df):
    return _vel(df, "Net Sales LY")

def velocity_by(df, keys):
    """velocity() for every group of `keys` in one pass (0.0 where nothing sold)."""
    units = df.groupby(keys)["Unit Sales"].sum()
    denom = df[df["Unit Sales"] > 0].groupby(keys)["_siw"].nunique()
    return (units / denom.reindex(units.index)).fillna(0.0)

def delta_class(v): return "kpi-pos" if v >= 0 else "kpi-neg"
def arrow(v):       return "▲" if v >= 0 else "▼"

def render_filter_panel(container, prefix, show_comparison=False):
    """Render this page's filters in a right-hand panel. Returns dict of selections."""
    sel = {}
    with container:
        st.markdown('<div class="filter-title">FILTERS — THIS PAGE</div>',
                    unsafe_allow_html=True)
        week_opts = [pd.Timestamp(w).strftime("%m/%d/%y") for w in ALL_WEEKS]
        sel["weeks"] = st.multiselect("Week Ending", week_opts,
                                      default=week_opts[:4], key=f"{prefix}_weeks")
        sel["months"] = st.multiselect("Month / Year", OPTS["months"],
                                       key=f"{prefix}_months")
        sel["cat"] = st.multiselect("Category", OPTS["cats"], key=f"{prefix}_cat")
        sel["region"] = st.multiselect("Region", OPTS["regions"], key=f"{prefix}_region")
        sel["dc"] = st.multiselect("UNFI DC", OPTS["dcs"], key=f"{prefix}_dc")
        item_opts = (OPTS["items"] if not sel["cat"] else
                     sorted(set().union(*(OPTS["items_by_cat"].get(c, set())
                                          for c in sel["cat"]))))
        sel["item"] = st.multiselect("Item", item_opts, key=f"{prefix}_item")
        sel["merch"] = st.multiselect(
            "Merchandiser", ["Final Touch", "Basemakers", "Uncovered"],
            key=f"{prefix}_merch")
        sel["chan"] = st.multiselect("Channel", ["In-Store", "Online"],
                                     key=f"{prefix}_chan")
        sel["rack"] = st.selectbox("Rack Placement", ["All", "Yes", "No"],
                                   key=f"{prefix}_rack")
        if show_comparison:
            st.markdown("---")
            sel["compare"] = st.radio("Compare vs", ["Prior Period", "Prior Year"],
                                      key=f"{prefix}_compare", horizontal=False)
        st.markdown(
            '<div style="font-size:14px;color:#555;font-style:italic;'
            'line-height:1.5;margin-top:14px">'
            '<b>How metrics are calculated:</b><br>'
            'KPI cards follow the Week Ending / Month filter. When your selection '
            'differs from the latest 4 weeks, each card also shows the fixed '
            '<b>Latest 4 wks</b> figure on a line underneath. All other filters '
            '(category, region, DC, item, merchandiser, channel, rack) apply to both.<br>'
            'OOS Rate = % of store/item combinations with 0 units sold in the '
            'selected period.<br>'
            'Weeks Since Sale = weeks since the last recorded unit sale for that '
            'store/item (shown as "OOS" if it never sold in the data).<br>'
            '&gt; 2 Wks Since Sale flags an item as stale.<br>'
            'Unit / Dollar Velocity = units (or net $) per selling store / SKU / '
            'week.<br>'
            'YoY % = current units vs. the same weeks last year (LY columns).'
            '</div>', unsafe_allow_html=True)
    return sel

def apply_filters(df, sel, include_weeks=True):
    """One combined mask instead of a chain of intermediate copies."""
    mask = np.ones(len(df), dtype=bool)
    def keep(col, values):
        nonlocal mask
        mask &= df[col].isin(values).to_numpy()
    if include_weeks:
        if sel["weeks"]:
            keep("Week Ending", pd.to_datetime(sel["weeks"], format="%m/%d/%y"))
        if sel["months"]:
            keep("Month_Year", sel["months"])
    for col, key in [("Category", "cat"), ("Region", "region"), ("UNFI_DC", "dc"),
                     ("Item Description", "item"), ("Merchandiser", "merch"),
                     ("Channel Type", "chan")]:
        if sel[key]:
            keep(col, sel[key])
    if sel.get("rack", "All") != "All":
        keep("Wire_Rack", [sel["rack"]])
    return df if mask.all() else df[mask]

# ── HEADER ────────────────────────────────────────────────────────────────────
ALL_WEEKS = OPTS["weeks"]
latest_wk = pd.Timestamp(ALL_WEEKS[0]).strftime("%b %d, %Y")

st.markdown(f"""
<div class="vh-hdr">
  <div class="vh-hdr-left">
    <div>
      <div class="vh-hdr-title">VISTA HERMOSA</div>
      <div class="vh-hdr-sub">Whole Foods Market · Sales Intelligence · {OPEN_STORES} open stores</div>
    </div>
  </div>
  <div class="vh-hdr-badge">Latest week: {latest_wk}</div>
</div>""", unsafe_allow_html=True)

# ── TABS ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["Performance Dashboard", "Broker Performance",
                            "Promo Comparisons"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — PERFORMANCE DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment
def render_performance_tab():
    main1, panel1 = st.columns([4, 1.15], gap="medium")
    sel1 = render_filter_panel(panel1, "perf", show_comparison=True)
    compare_mode = sel1["compare"]

    with main1:
        filt = apply_filters(sales, sel1)                      # full filters (display)
        nfilt = apply_filters(sales, sel1, include_weeks=False)  # everything except weeks
        # Period windows always come from the full week list — never from the
        # week filter selection (fixes the broken L4 vs P4 comparison).
        cur4_wks  = ALL_WEEKS[:4]
        prev4_wks = ALL_WEEKS[4:8]
        cur4  = nfilt[nfilt["Week Ending"].isin(cur4_wks)]
        prev4 = nfilt[nfilt["Week Ending"].isin(prev4_wks)]

        cur4_units, cur4_sales_ = cur4["Unit Sales"].sum(), cur4["Net Sales"].sum()

        # Every card carries TWO blocks:
        #   STATIC   — fixed latest-4-weeks window; ignores the week/month filter
        #   SELECTED — driven by whatever Week Ending / Month filter is set
        # Non-time filters (category, region, DC, item, merchandiser, channel,
        # rack placement) apply to BOTH blocks.
        def vcat(df, c): return df[df["Category"] == c]
        _wk   = lambda n: f"{n} wk{'s' if n != 1 else ''}"
        _pct  = lambda d, b: (d / b * 100) if b else 0.0

        # ── STATIC block — latest 4 weeks vs prior 4 (or the same 4 weeks LY) ─
        stat_units, stat_sales = cur4_units, cur4_sales_
        stat_tort_vel,  stat_tot_vel  = velocity(vcat(cur4, "Tortillas")), velocity(vcat(cur4, "Totopos"))
        stat_tort_dvel, stat_tot_dvel = (dollar_velocity(vcat(cur4, "Tortillas")),
                                         dollar_velocity(vcat(cur4, "Totopos")))
        if compare_mode == "Prior Period":
            b_units, b_sales = prev4["Unit Sales"].sum(), prev4["Net Sales"].sum()
            b_tort_vel,  b_tot_vel  = velocity(vcat(prev4, "Tortillas")), velocity(vcat(prev4, "Totopos"))
            b_tort_dvel, b_tot_dvel = (dollar_velocity(vcat(prev4, "Tortillas")),
                                       dollar_velocity(vcat(prev4, "Totopos")))
            stat_cmp = "vs prior 4 wks"
        else:  # Prior Year — same 4 weeks, LY columns
            b_units, b_sales = cur4["Unit Sales LY"].sum(), cur4["Net Sales LY"].sum()
            b_tort_vel,  b_tot_vel  = velocity_ly(vcat(cur4, "Tortillas")), velocity_ly(vcat(cur4, "Totopos"))
            b_tort_dvel, b_tot_dvel = (dollar_velocity_ly(vcat(cur4, "Tortillas")),
                                       dollar_velocity_ly(vcat(cur4, "Totopos")))
            stat_cmp = "vs same 4 wks LY"

        d_su, d_ss = stat_units - b_units, stat_sales - b_sales
        p_su, p_ss = _pct(d_su, b_units), _pct(d_ss, b_sales)
        d_s_tort_u, d_s_tot_u = stat_tort_vel - b_tort_vel,   stat_tot_vel - b_tot_vel
        d_s_tort_d, d_s_tot_d = stat_tort_dvel - b_tort_dvel, stat_tot_dvel - b_tot_dvel

        # ── SELECTED block — follows the Week Ending / Month filter ───────────
        vsel = filt
        vsel_weeks = sorted(pd.to_datetime(vsel["Week Ending"].unique()))
        n_vsel = len(vsel_weeks)

        sel_units, sel_sales = vsel["Unit Sales"].sum(), vsel["Net Sales"].sum()
        sel_tort_vel,  sel_tot_vel  = velocity(vcat(vsel, "Tortillas")), velocity(vcat(vsel, "Totopos"))
        sel_tort_dvel, sel_tot_dvel = (dollar_velocity(vcat(vsel, "Tortillas")),
                                       dollar_velocity(vcat(vsel, "Totopos")))
        if compare_mode == "Prior Period":
            # equal-length block of weeks immediately preceding the selection
            prior_weeks = ([w for w in ALL_WEEKS if w < min(vsel_weeks)][:n_vsel]
                           if vsel_weeks else [])
            vprev = nfilt[nfilt["Week Ending"].isin(prior_weeks)]
            sb_units, sb_sales = vprev["Unit Sales"].sum(), vprev["Net Sales"].sum()
            sb_tort_vel,  sb_tot_vel  = velocity(vcat(vprev, "Tortillas")), velocity(vcat(vprev, "Totopos"))
            sb_tort_dvel, sb_tot_dvel = (dollar_velocity(vcat(vprev, "Tortillas")),
                                         dollar_velocity(vcat(vprev, "Totopos")))
            sel_cmp = f"vs prior {_wk(n_vsel)}"
        else:  # Prior Year — same selected weeks, LY columns
            sb_units, sb_sales = vsel["Unit Sales LY"].sum(), vsel["Net Sales LY"].sum()
            sb_tort_vel,  sb_tot_vel  = velocity_ly(vcat(vsel, "Tortillas")), velocity_ly(vcat(vsel, "Totopos"))
            sb_tort_dvel, sb_tot_dvel = (dollar_velocity_ly(vcat(vsel, "Tortillas")),
                                         dollar_velocity_ly(vcat(vsel, "Totopos")))
            sel_cmp = f"vs same {_wk(n_vsel)} LY"

        d_lu, d_ls = sel_units - sb_units, sel_sales - sb_sales
        p_lu, p_ls = _pct(d_lu, sb_units), _pct(d_ls, sb_sales)
        d_l_tort_u, d_l_tot_u = sel_tort_vel - sb_tort_vel,   sel_tot_vel - sb_tot_vel
        d_l_tort_d, d_l_tot_d = sel_tort_dvel - sb_tort_dvel, sel_tot_dvel - sb_tot_dvel

        if vsel_weeks:
            sel_rng = (f"{min(vsel_weeks):%m/%d/%y} – {max(vsel_weeks):%m/%d/%y} · {_wk(n_vsel)}"
                       if n_vsel > 1 else f"week ending {vsel_weeks[0]:%m/%d/%y}")
        else:
            sel_rng = "no weeks match the filter"
        stat_rng = f"{cur4_wks[-1]:%m/%d/%y} – {cur4_wks[0]:%m/%d/%y} · fixed"

        # ── KPI cards ─────────────────────────────────────────────────────────
        # One read per card: the selected period, big. The fixed latest-4-weeks
        # figure only appears (as one footer line) when the selection differs from it.
        same_window = (set(pd.to_datetime(vsel_weeks)) == set(pd.to_datetime(cur4_wks)))

        def _chg(d, txt):
            color = C_UP if d >= 0 else C_RED
            return f'<span style="color:{color};font-weight:600">{arrow(d)} {txt}</span>'

        def _d(d, txt):
            return f'<span class="{"s-up" if d >= 0 else "s-dn"}">{arrow(d)} {txt}</span>'

        def _total_seg(label, val, d, p, s_val, s_d, s_p, money):
            f_ = (lambda x: f"${x:,.0f}") if money else (lambda x: f"{x:,.0f}")
            unit = "" if money else " units"
            foot = "" if same_window else (
                f'<div class="s-foot">Latest 4 wks: <b>{f_(s_val)}</b> '
                f'{_d(s_d, f"{abs(s_p):.1f}%")}</div>')
            return (f'<div><div class="s-lbl">{label}</div><div class="s-num">{f_(val)}</div>'
                    f'<div>{_d(d, f"{f_(abs(d))}{unit} ({abs(p):.1f}%)")}</div>'
                    f'<div class="s-sub">{sel_cmp}<br>{sel_rng}</div>{foot}</div>')

        def _vel_seg(label, unit_lbl, tort, tot, d_tort, d_tot, s_tort, s_tot, money):
            f_ = (lambda x: f"${x:,.2f}") if money else (lambda x: f"{x:.2f}")
            foot = "" if same_window else (
                f'<div class="s-foot">Latest 4 wks: Tortillas <b>{f_(s_tort)}</b> · '
                f'Totopos <b>{f_(s_tot)}</b></div>')
            pair = lambda k, v, d: (f'<div class="s-pair"><span class="k">{k}</span>'
                                    f'<span class="v">{f_(v)}</span>{_d(d, f_(abs(d)))}</div>')
            return (f'<div><div class="s-lbl">{label}</div>{pair("Tortillas", tort, d_tort)}'
                    f'{pair("Totopos", tot, d_tot)}'
                    f'<div class="s-sub">{sel_cmp} · {unit_lbl}</div>{foot}</div>')

        st.markdown(f'<div class="sec-hdr">Key Metrics · {compare_mode} comparison</div>',
                    unsafe_allow_html=True)
        _dir = lambda v: "up" if v >= 0 else "down"
        st.markdown(
            f'<div class="takeaway">Latest 4 weeks: net sales are <b>{_dir(d_ss)} '
            f'{abs(p_ss):.1f}%</b> and units <b>{_dir(d_su)} {abs(p_su):.1f}%</b> {stat_cmp}. '
            f'Tortilla velocity is {_dir(d_s_tort_u)} {abs(d_s_tort_u):.2f} and Totopos '
            f'{_dir(d_s_tot_u)} {abs(d_s_tot_u):.2f} units per store / SKU / week.</div>',
            unsafe_allow_html=True)
        st.markdown(
            '<div class="strip">'
            + _total_seg("Unit sales", sel_units, d_lu, p_lu, stat_units, d_su, p_su, False)
            + _total_seg("Net sales", sel_sales, d_ls, p_ls, stat_sales, d_ss, p_ss, True)
            + _vel_seg("Avg unit velocity", "units / store / SKU / wk",
                       sel_tort_vel, sel_tot_vel, d_l_tort_u, d_l_tot_u,
                       stat_tort_vel, stat_tot_vel, False)
            + _vel_seg("Avg dollar velocity", "net $ / store / SKU / wk",
                       sel_tort_dvel, sel_tot_dvel, d_l_tort_d, d_l_tot_d,
                       stat_tort_dvel, stat_tot_dvel, True)
            + '</div>', unsafe_allow_html=True)

        # ── CHARTS — current vs comparison overlay ────────────────────────────
        st.markdown('<div class="sec-hdr">Trends Over Time · Last 4 Months</div>',
                    unsafe_allow_html=True)

        # Trend charts always show the last 4 months, whatever weeks are selected;
        # the selected weeks are drawn in full color and the rest in a lighter tint.
        trend_start = pd.Timestamp(ALL_WEEKS[0]) - pd.DateOffset(months=4)
        trend = nfilt[nfilt["Week Ending"] > trend_start]
        sel_week_set = set(pd.to_datetime(vsel_weeks))
        chart_df = (trend.groupby("Week Ending")
                    .agg(Units=("Unit Sales", "sum"), Dollars=("Net Sales", "sum"),
                         Units_LY=("Unit Sales LY", "sum"), Dollars_LY=("Net Sales LY", "sum"))
                    .reset_index().sort_values("Week Ending"))

        # units per selling store/SKU, week by week
        wk_units = trend.groupby("Week Ending")["Unit Sales"].sum()
        wk_pairs = trend[trend["Unit Sales"] > 0].groupby("Week Ending")["_si"].nunique()
        vel_df = ((wk_units / wk_pairs.reindex(wk_units.index)).fillna(0.0)
                  .reset_index(name="Velocity").sort_values("Week Ending"))

        c1, c2, c3 = st.columns(3)

        def bar_fig(df, x, y, title, color, tint, prefix="", ly_col=None):
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df[x], y=df[y], name="This Year",
                marker_color=[color if pd.Timestamp(w) in sel_week_set else tint
                              for w in df[x]],
                hovertemplate=f"<b>%{{x|%b %d}}</b><br>{prefix}%{{y:,.0f}}<extra></extra>"))
            if ly_col is not None and compare_mode == "Prior Year":
                fig.add_trace(go.Scatter(
                    x=df[x], y=df[ly_col], name="Prior Year", mode="lines+markers",
                    line=dict(color=C_RED, width=2, dash="dot"),
                    hovertemplate=f"<b>%{{x|%b %d}} LY</b><br>{prefix}%{{y:,.0f}}<extra></extra>"))
            fig.update_layout(
                title=dict(text=title, font=dict(size=15, color=C_DARK), x=0.5,
                           xanchor="center"),
                plot_bgcolor=C_WHITE, paper_bgcolor=C_WHITE,
                margin=dict(l=0, r=0, t=42, b=0), height=230,
                xaxis=dict(showgrid=False, tickformat="%b %d", tickangle=-35,
                           tickfont=dict(size=13)),
                yaxis=dict(showgrid=False,
                           tickformat=("$,.0f" if prefix == "$" else ",.0f"),
                           tickfont=dict(size=13)),
                bargap=0.25, showlegend=(ly_col is not None and compare_mode == "Prior Year"),
                legend=dict(orientation="h", y=1.15, x=0, font=dict(size=13)))
            return fig

        with c1:
            st.plotly_chart(bar_fig(chart_df, "Week Ending", "Units",
                                    "Units Sold by Week", C_BRAND, "#A9C5B1",
                                    ly_col="Units_LY"),
                            width="stretch", config={"displayModeBar": False})
        with c2:
            st.plotly_chart(bar_fig(chart_df, "Week Ending", "Dollars",
                                    "Net Sales ($) by Week", C_DARK, "#BDBDBD", prefix="$",
                                    ly_col="Dollars_LY"),
                            width="stretch", config={"displayModeBar": False})
        with c3:
            st.plotly_chart(bar_fig(vel_df, "Week Ending", "Velocity",
                                    "Avg Unit Velocity by Week", "#4E8A62", "#C9DDCF"),
                            width="stretch", config={"displayModeBar": False})

        st.caption("Always the last 4 months. Darker bars are the weeks selected in the "
                   "Week Ending / Month filter; every other filter applies to all bars.")

        # ── STORE PERFORMANCE ─────────────────────────────────────────────────
        st.markdown('<div class="sec-hdr">Store Performance</div>', unsafe_allow_html=True)

        pivot_raw = (filt.groupby(["Store Name", "Item Description", "Region", "State",
                                   "Merchandiser", "UNFI_DC", "Wire_Rack"])
                     .agg(Units=("Unit Sales", "sum"), Dollars=("Net Sales", "sum"),
                          Units_LY=("Unit Sales LY", "sum"), Dollars_LY=("Net Sales LY", "sum"))
                     .reset_index())

        sell_counts = (filt[filt["Unit Sales"] > 0].drop_duplicates("_siw")
                       .groupby(["Store Name", "Item Description"])
                       .size().reset_index(name="Selling_Wks"))
        pivot_raw = pivot_raw.merge(sell_counts, on=["Store Name", "Item Description"],
                                    how="left")
        pivot_raw["Selling_Wks"] = pivot_raw["Selling_Wks"].fillna(0)
        pivot_raw["Avg Unit Vel."] = np.where(
            pivot_raw["Selling_Wks"] > 0,
            pivot_raw["Units"] / pivot_raw["Selling_Wks"], 0)
        pivot_raw["PY Units"] = pivot_raw["Units_LY"]
        pivot_raw["YoY %"] = np.where(pivot_raw["Units_LY"] > 0,
                                      (pivot_raw["Units"] / pivot_raw["Units_LY"] - 1) * 100,
                                      np.nan)

        pivot_raw = pivot_raw.merge(wks_since, on=["Store Name", "Item Description"],
                                    how="left")
        pivot_raw["_stale"] = pivot_raw["_stale"].isna() | pivot_raw["_stale"].eq(True)
        pivot_raw["Weeks Since Sale"] = pivot_raw["Weeks Since Sale"].fillna("OOS")  # all-string column (Arrow)
        pivot_raw["OOS"] = pivot_raw["Units"] == 0

        store_summary = (pivot_raw.groupby(["Store Name", "Region", "State", "Merchandiser",
                                            "UNFI_DC", "Wire_Rack"])
                         .agg(Units=("Units", "sum"), Dollars=("Dollars", "sum"),
                              Units_LY=("Units_LY", "sum"),
                              OOS_Count=("OOS", "sum"), Total_Items=("OOS", "count"))
                         .reset_index())
        store_summary["OOS Rate"] = (store_summary["OOS_Count"] /
                                     store_summary["Total_Items"] * 100).round(1)
        store_summary["YoY %"] = np.where(
            store_summary["Units_LY"] > 0,
            (store_summary["Units"] / store_summary["Units_LY"] - 1) * 100, np.nan)
        vel_lookup = pivot_raw.groupby("Store Name")["Avg Unit Vel."].mean()
        store_summary["Avg Unit Vel."] = store_summary["Store Name"].map(vel_lookup)

        tc1, tc2, tc3 = st.columns([3, 1, 1])
        with tc1:
            store_search = st.text_input("Search store", "", key="store_search",
                                         placeholder="Type to filter stores…")
        with tc2:
            oos_only = st.checkbox("Show OOS only", key="oos_only")
        with tc3:
            stale_only = st.checkbox("> 2 Wks Since Sale", key="stale_only")

        disp = store_summary.copy()
        if store_search:
            disp = disp[disp["Store Name"].str.contains(store_search, case=False, na=False)]
        if oos_only:
            disp = disp[disp["Store Name"].isin(
                pivot_raw[pivot_raw["OOS"]]["Store Name"].unique())]
        if stale_only:
            disp = disp[disp["Store Name"].isin(
                pivot_raw[pivot_raw["_stale"]]["Store Name"].unique())]
        disp = disp.sort_values("Dollars", ascending=False).reset_index(drop=True)

        oos_total = pivot_raw["OOS"].sum()
        if oos_total:
            st.markdown(f'<span class="oos-badge">{oos_total} store/item combos with 0 '
                        f'units in selected period</span>', unsafe_allow_html=True)

        show_items = st.checkbox("Expand to show item detail", key="show_items")

        def fmt_yoy(x):
            return f"{x:+.1f}%" if pd.notna(x) else "n/a"

        if show_items:
            store_tot = disp[["Store Name", "Region", "State", "Merchandiser", "UNFI_DC", "Wire_Rack",
                              "Units", "Units_LY", "YoY %", "Dollars",
                              "Avg Unit Vel.", "OOS Rate"]].copy()
            store_tot["Item"] = store_tot["Store Name"]
            store_tot["Row Type"] = "STORE"
            store_tot["Weeks Since Sale"] = ""
            store_tot["OOS"] = ""
            # item rows for every displayed store, in display order (one merge, no loops)
            items = disp[["Store Name"]].merge(pivot_raw, on="Store Name", how="inner")
            if oos_only:
                items = items[items["OOS"]]
            if stale_only:
                items = items[items["_stale"]]
            if len(items):
                item_df = pd.DataFrame({
                    "Store Name": items["Store Name"], "Region": items["Region"],
                    "State": items["State"], "Merchandiser": items["Merchandiser"],
                    "UNFI_DC": items["UNFI_DC"], "Wire_Rack": items["Wire_Rack"],
                    "Item": "    " + items["Item Description"].astype(str),
                    "Units": items["Units"], "Units_LY": items["PY Units"],
                    "YoY %": items["YoY %"], "Dollars": items["Dollars"],
                    "Avg Unit Vel.": items["Avg Unit Vel."], "OOS Rate": None,
                    "Weeks Since Sale": items["Weeks Since Sale"],
                    "OOS": np.where(items["OOS"], "Yes", ""), "Row Type": "ITEM"})
            else:
                item_df = pd.DataFrame()
            combined = pd.concat([store_tot, item_df], ignore_index=True)
            combined["_sk"] = combined["Store Name"].astype(str) + np.where(
                combined["Row Type"] == "STORE", "0", "1" + combined["Item"].astype(str))
            combined = combined.sort_values("_sk").drop("_sk", axis=1).reset_index(drop=True)
            combined["Net Sales ($)"] = combined["Dollars"].apply(
                lambda x: f"${x:,.0f}" if isinstance(x, (int, float)) else "")
            combined["Units"] = combined["Units"].apply(
                lambda x: f"{x:,.0f}" if isinstance(x, (int, float)) else x)
            combined["PY Units"] = combined["Units_LY"].apply(
                lambda x: f"{x:,.0f}" if isinstance(x, (int, float)) else "")
            combined["YoY %"] = combined["YoY %"].apply(fmt_yoy)
            combined["Avg Unit Vel."] = combined["Avg Unit Vel."].apply(
                lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else "")
            combined["OOS Rate"] = combined["OOS Rate"].apply(
                lambda x: f"{x:.1f}%" if isinstance(x, (int, float)) else "")
            st.dataframe(
                combined[["Item", "Region", "State", "UNFI_DC", "Wire_Rack", "Merchandiser", "Units",
                          "PY Units", "YoY %", "Net Sales ($)", "Avg Unit Vel.",
                          "Weeks Since Sale", "OOS", "OOS Rate"]],
                width="stretch", height=520, hide_index=True,
                column_config={
                    "Item": st.column_config.TextColumn("Store / Item", width=240),
                    "UNFI_DC": st.column_config.TextColumn("UNFI DC", width=130),
                    "State": st.column_config.TextColumn("State", width=65),
                    "Wire_Rack": st.column_config.TextColumn("Rack Placement", width=110),
                    "Avg Unit Vel.": st.column_config.TextColumn(
                        "Units/Store/SKU/Wk", width=130),
                    "Weeks Since Sale": st.column_config.TextColumn(
                        "Wks Since Sale", width=105)})
        else:
            sd = disp.copy()
            sd["Net Sales ($)"] = sd["Dollars"].apply(lambda x: f"${x:,.0f}")
            sd["Units"] = sd["Units"].apply(lambda x: f"{x:,.0f}")
            sd["PY Units"] = sd["Units_LY"].apply(lambda x: f"{x:,.0f}")
            sd["YoY %"] = sd["YoY %"].apply(fmt_yoy)
            sd["Avg Unit Vel."] = sd["Avg Unit Vel."].apply(lambda x: f"{x:.2f}")
            sd["OOS Rate"] = sd["OOS Rate"].apply(lambda x: f"{x:.1f}%")
            st.dataframe(
                sd[["Store Name", "Region", "State", "UNFI_DC", "Wire_Rack", "Merchandiser", "Units",
                    "PY Units", "YoY %", "Net Sales ($)", "Avg Unit Vel.", "OOS Rate"]],
                width="stretch", height=480, hide_index=True,
                column_config={
                    "UNFI_DC": st.column_config.TextColumn("UNFI DC", width=130),
                    "State": st.column_config.TextColumn("State", width=65),
                    "Wire_Rack": st.column_config.TextColumn("Rack Placement", width=110),
                    "Avg Unit Vel.": st.column_config.TextColumn(
                        "Units/Store/SKU/Wk", width=130)})

with tab1:
    render_performance_tab()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — BROKER PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment
def render_broker_tab():
    main2, panel2 = st.columns([4, 1.15], gap="medium")
    sel2 = render_filter_panel(panel2, "brok", show_comparison=True)
    b_compare = sel2["compare"]

    with main2:
        st.markdown('<div class="sec-hdr">Broker Coverage Performance</div>',
                    unsafe_allow_html=True)
        bfilt = apply_filters(sales, sel2)
        bn = apply_filters(sales, sel2, include_weeks=False)
        cur4_wks, prev4_wks = ALL_WEEKS[:4], ALL_WEEKS[4:8]

        def broker_metrics(merch_label):
            s = bn[(bn["Merchandiser"] == merch_label) &
                   (bn["Week Ending"].isin(cur4_wks))]
            stores = s["Store Name"].nunique()
            units, dollars = s["Unit Sales"].sum(), s["Net Sales"].sum()
            vel_u, vel_d = velocity(s), dollar_velocity(s)
            if b_compare == "Prior Period":
                sp = bn[(bn["Merchandiser"] == merch_label) &
                        (bn["Week Ending"].isin(prev4_wks))]
                pvu, pvd = velocity(sp), dollar_velocity(sp)
            else:
                pvu, pvd = velocity_ly(s), dollar_velocity_ly(s)
            oos = s.groupby(["Store Name", "Item Description"])["Unit Sales"].sum()
            oos_pct = (oos == 0).mean() * 100 if len(oos) else 0
            return dict(stores=stores, units=units, dollars=dollars,
                        vel_u=vel_u, vel_d=vel_d, oos_pct=oos_pct,
                        du=vel_u - pvu, dd=vel_d - pvd)

        cmp_short = "vs P4" if b_compare == "Prior Period" else "vs LY"

        groups = [("Final Touch", "Final Touch"), ("Basemakers", "Basemakers"),
                  ("Uncovered / Direct", "Uncovered")]
        bm_ = [broker_metrics(key) for _, key in groups]

        def _bd(d, txt):
            color = C_UP if d >= 0 else C_RED
            return (f'<span style="color:{color};font-weight:600;font-size:14px">'
                    f'{"▲" if d >= 0 else "▼"} {txt} {cmp_short}</span>')

        def _brow(label, cells, cls=""):
            return (f'<tr class="{cls}"><td>{label}</td>'
                    + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")

        vel_u_cells, vel_d_cells, oos_cells = [], [], []
        for m in bm_:
            du_txt, dd_txt = "{:.2f}".format(abs(m["du"])), "${:.2f}".format(abs(m["dd"]))
            vel_u_cells.append("<b>{:.2f}</b>&nbsp; {}".format(m["vel_u"], _bd(m["du"], du_txt)))
            vel_d_cells.append("<b>${:.2f}</b>&nbsp; {}".format(m["vel_d"], _bd(m["dd"], dd_txt)))
            badge = ("oos-badge" if m["oos_pct"] > 15
                     else ("warn-badge" if m["oos_pct"] > 5 else "ok-badge"))
            oos_cells.append('<span class="{}">{:.1f}%</span>'.format(badge, m["oos_pct"]))
        st.markdown(
            '<table class="sc"><tr><th></th>'
            + "".join(f"<th>{name}</th>" for name, _ in groups) + "</tr>"
            + _brow("Stores covered", [f"<b>{m['stores']:,}</b>" for m in bm_])
            + _brow("4-wk units", [f"<b>{m['units']:,.0f}</b>" for m in bm_])
            + _brow("4-wk net sales", [f"<b>${m['dollars']:,.0f}</b>" for m in bm_])
            + _brow("Units / store / SKU / wk", vel_u_cells)
            + _brow("$ / store / SKU / wk", vel_d_cells)
            + _brow("OOS rate", oos_cells)
            + "</table>", unsafe_allow_html=True)

        st.markdown('<div class="sec-hdr">Unit Velocity Trend by Merchandiser</div>',
                    unsafe_allow_html=True)
        trend_df = (velocity_by(bfilt, ["Merchandiser", "Week Ending"])
                    .reset_index(name="Velocity").sort_values("Week Ending"))

        colors_map = {"Final Touch": C_YELLOW, "Basemakers": C_GREEN,
                      "Uncovered": C_MGRAY}
        fig_t = go.Figure()
        for merch in ["Final Touch", "Basemakers", "Uncovered"]:
            td = trend_df[trend_df["Merchandiser"] == merch]
            fig_t.add_trace(go.Bar(
                name=merch, x=td["Week Ending"], y=td["Velocity"],
                marker_color=colors_map[merch],
                hovertemplate="<b>%{x|%b %d}</b><br>Velocity: %{y:.2f}<extra></extra>"))
        fig_t.update_layout(
            barmode="group", plot_bgcolor=C_WHITE, paper_bgcolor=C_WHITE,
            margin=dict(l=0, r=0, t=10, b=0), height=260,
            xaxis=dict(showgrid=False, tickformat="%b %d", tickangle=-35,
                       tickfont=dict(size=13)),
            yaxis=dict(showgrid=False, tickfont=dict(size=13)),
            legend=dict(font=dict(size=13), orientation="h", yanchor="bottom",
                        y=1.02, xanchor="left", x=0),
            bargap=0.2, bargroupgap=0.05)
        st.plotly_chart(fig_t, width="stretch",
                        config={"displayModeBar": False})

        st.markdown('<div class="sec-hdr">Store-Level Broker Detail</div>',
                    unsafe_allow_html=True)
        bchk1, bchk2 = st.columns([1, 1])
        with bchk1:
            b_oos_only = st.checkbox("Show OOS only", key="b_oos_only")
        with bchk2:
            b_stale_only = st.checkbox("> 2 Wks Since Sale", key="b_stale_only")

        broker_item = (bfilt.groupby(["Store Name", "Item Description", "Region", "State",
                                      "Merchandiser", "UNFI_DC"])
                       .agg(Units=("Unit Sales", "sum"), Dollars=("Net Sales", "sum"),
                            Units_LY=("Unit Sales LY", "sum"))
                       .reset_index())
        broker_item["OOS"] = broker_item["Units"] == 0
        broker_item["YoY %"] = np.where(
            broker_item["Units_LY"] > 0,
            (broker_item["Units"] / broker_item["Units_LY"] - 1) * 100, np.nan)
        broker_item = broker_item.merge(wks_since,
                                        on=["Store Name", "Item Description"], how="left")
        broker_item["_stale"] = broker_item["_stale"].isna() | broker_item["_stale"].eq(True)
        broker_item["Weeks Since Sale"] = broker_item["Weeks Since Sale"].fillna("OOS")  # all-string column (Arrow)
        if b_oos_only:
            broker_item = broker_item[broker_item["OOS"]]
        if b_stale_only:
            broker_item = broker_item[broker_item["_stale"]]
        broker_item = broker_item.sort_values(
            ["Store Name", "Item Description"]).reset_index(drop=True)
        broker_item["Net Sales ($)"] = broker_item["Dollars"].apply(lambda x: f"${x:,.0f}")
        broker_item["Units"] = broker_item["Units"].apply(lambda x: f"{x:,.0f}")
        broker_item["PY Units"] = broker_item["Units_LY"].apply(lambda x: f"{x:,.0f}")
        broker_item["YoY %"] = broker_item["YoY %"].apply(
            lambda x: f"{x:+.1f}%" if pd.notna(x) else "n/a")
        broker_item["OOS"] = broker_item["OOS"].apply(lambda x: "Yes" if x else "")
        st.dataframe(
            broker_item[["Store Name", "Item Description", "Region", "State", "UNFI_DC",
                         "Merchandiser", "Units", "PY Units", "YoY %",
                         "Net Sales ($)", "Weeks Since Sale", "OOS"]],
            width="stretch", height=420, hide_index=True,
            column_config={
                "Item Description": st.column_config.TextColumn("Item", width=190),
                "UNFI_DC": st.column_config.TextColumn("UNFI DC", width=125),
                "Weeks Since Sale": st.column_config.TextColumn("Wks Since Sale",
                                                                width=105)})

with tab2:
    render_broker_tab()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — PROMO COMPARISONS
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment
def render_promo_tab():
    main3, panel3 = st.columns([4, 1.15], gap="medium")

    with panel3:
        st.markdown('<div class="filter-title">FILTERS — THIS PAGE</div>',
                    unsafe_allow_html=True)
        p_region = st.multiselect("Region", OPTS["regions"], key="promo_region")
        p_dc = st.multiselect("UNFI DC", OPTS["dcs"], key="promo_dc")
        p_chan = st.multiselect("Channel", ["In-Store", "Online"], key="promo_chan")
        st.markdown("---")
        st.caption("Promo periods come from the shared **VH x WFM Promo Calendar** "
                   "Google Sheet. Only Confirmed / Live / Completed promos appear.")

    with main3:
        st.markdown('<div class="sec-hdr">Promo Comparisons</div>',
                    unsafe_allow_html=True)

        if promo_cal.empty:
            st.warning("No promo periods found. Add promos to the VH x WFM Promo "
                       "Calendar Google Sheet (Status = Confirmed/Live/Completed), "
                       "or place a dim_promo_periods.csv next to the app. "
                       "The sheet must be link-viewable for the app to read it.")
        else:
            # Build promo period registry
            periods = (promo_cal.groupby("Promo_Name")
                       .agg(Start=("Start_Date", "min"), End=("End_Date", "max"))
                       .reset_index().sort_values("Start", ascending=False))
            period_names = periods["Promo_Name"].tolist()

            p_sales = sales   # filters below return new frames; never mutated
            if p_region:
                p_sales = p_sales[p_sales["Region"].isin(p_region)]
            if p_dc:
                p_sales = p_sales[p_sales["UNFI_DC"].isin(p_dc)]
            if p_chan:
                p_sales = p_sales[p_sales["Channel Type"].isin(p_chan)]

            def promo_slice(name):
                row = periods[periods["Promo_Name"] == name].iloc[0]
                upcs = set(promo_cal[promo_cal["Promo_Name"] == name]["UPC"].dropna())
                d = p_sales[(p_sales["Week Ending"] >= row["Start"]) &
                            (p_sales["Week Ending"] <= row["End"] + pd.Timedelta(days=6))]
                if upcs:
                    d = d[d["Scan Code"].isin(upcs)]
                n_wks = max(d["Week Ending"].nunique(), 1)
                return d, row["Start"], row["End"], n_wks

            def baseline_slice(name, upcs_of):
                """4 weeks immediately before the promo start, same items."""
                row = periods[periods["Promo_Name"] == name].iloc[0]
                pre_end = row["Start"] - pd.Timedelta(days=1)
                pre_start = pre_end - pd.Timedelta(weeks=4)
                d = p_sales[(p_sales["Week Ending"] > pre_start) &
                            (p_sales["Week Ending"] <= pre_end)]
                if upcs_of:
                    d = d[d["Scan Code"].isin(upcs_of)]
                n_wks = max(d["Week Ending"].nunique(), 1)
                return d, n_wks

            # ── Promo A / Promo B cards, each with its own period dropdown ─────
            ca, cb = st.columns(2)

            def promo_card(container, key, default_idx):
                with container:
                    name = st.selectbox("Promotional period", period_names,
                                        index=min(default_idx, len(period_names) - 1),
                                        key=key)
                    d, s, e, n_wks = promo_slice(name)
                    units, dollars = d["Unit Sales"].sum(), d["Net Sales"].sum()
                    vel = velocity(d)
                    st.markdown(f"""
                    <div class="kpi-card">
                      <div class="kpi-lbl">{name}</div>
                      <div class="kpi-sub">{s:%b %d} – {e:%b %d, %Y} · {n_wks} wks in data</div>
                      <div style="display:flex;gap:26px;margin-top:12px">
                        <div><div class="kpi-sub">UNITS</div>
                             <div class="kpi-val kv-md">{units:,.0f}</div></div>
                        <div><div class="kpi-sub">NET SALES</div>
                             <div class="kpi-val kv-md">${dollars:,.0f}</div></div>
                        <div><div class="kpi-sub">U/STORE/SKU/WK</div>
                             <div class="kpi-val kv-md">{vel:.2f}</div></div>
                      </div>
                    </div>""", unsafe_allow_html=True)
                    return name, d, n_wks

            name_a, da, wks_a = promo_card(ca, "promo_a", 0)
            name_b, db, wks_b = promo_card(cb, "promo_b",
                                           1 if len(period_names) > 1 else 0)

            # ── Promo vs Promo — item-level growth table ───────────────────────
            st.markdown(f'<div class="sec-hdr">Promo vs Promo by Item — '
                        f'{name_a} vs {name_b}</div>', unsafe_allow_html=True)

            def item_agg(d, n_wks, suffix):
                g = (d.groupby("Item Description")
                     .agg(**{f"Units {suffix}": ("Unit Sales", "sum"),
                             f"$ {suffix}": ("Net Sales", "sum")})
                     .reset_index())
                g[f"Vel {suffix}"] = g["Item Description"].map(
                    velocity_by(d, "Item Description"))
                g[f"Units/Wk {suffix}"] = g[f"Units {suffix}"] / n_wks
                return g

            ia = item_agg(da, wks_a, "A")
            ib = item_agg(db, wks_b, "B")
            comp = ia.merge(ib, on="Item Description", how="outer").fillna(0)
            comp["Unit Growth"] = comp["Units A"] - comp["Units B"]
            comp["Unit Growth %"] = np.where(
                comp["Units B"] > 0,
                (comp["Units A"] / comp["Units B"] - 1) * 100, np.nan)
            comp["$ Growth"] = comp["$ A"] - comp["$ B"]
            comp["$ Growth %"] = np.where(
                comp["$ B"] > 0, (comp["$ A"] / comp["$ B"] - 1) * 100, np.nan)
            comp = comp.sort_values("$ A", ascending=False)

            show = comp.copy()
            for c in ["Units A", "Units B", "Unit Growth"]:
                show[c] = show[c].apply(lambda x: f"{x:,.0f}")
            for c in ["$ A", "$ B", "$ Growth"]:
                show[c] = show[c].apply(lambda x: f"${x:,.0f}")
            for c in ["Vel A", "Vel B"]:
                show[c] = show[c].apply(lambda x: f"{x:.2f}")
            for c in ["Unit Growth %", "$ Growth %"]:
                show[c] = show[c].apply(lambda x: f"{x:+.1f}%" if pd.notna(x) else "n/a")
            st.caption(f"A = {name_a} ({wks_a} wks) · B = {name_b} ({wks_b} wks). "
                       "Growth = A vs B. Vel = units/store/SKU/wk (length-neutral).")
            st.dataframe(
                show[["Item Description", "Units A", "Units B", "Unit Growth",
                      "Unit Growth %", "$ A", "$ B", "$ Growth", "$ Growth %",
                      "Vel A", "Vel B"]],
                width="stretch", hide_index=True,
                column_config={"Item Description":
                               st.column_config.TextColumn("Item", width=210)})

            # ── Promo lift vs pre-promo baseline ───────────────────────────────
            st.markdown('<div class="sec-hdr">Promo Lift vs 4-Week Pre-Promo '
                        'Baseline</div>', unsafe_allow_html=True)
            lift_name = st.selectbox("Promotional period", period_names,
                                     key="promo_lift")
            dl, sL, eL, wksL = promo_slice(lift_name)
            upcs_l = set(promo_cal[promo_cal["Promo_Name"] == lift_name]["UPC"].dropna())
            dbase, wks_base = baseline_slice(lift_name, upcs_l)

            lift_rows = []
            items_all = sorted(set(dl["Item Description"]) | set(dbase["Item Description"]))
            for item in items_all:
                pi = dl[dl["Item Description"] == item]
                bi = dbase[dbase["Item Description"] == item]
                pv, bv = velocity(pi), velocity(bi)
                pu_wk = pi["Unit Sales"].sum() / wksL
                bu_wk = bi["Unit Sales"].sum() / wks_base if len(bi) else 0
                lift_rows.append({
                    "Item": item,
                    "Baseline Units/Wk": bu_wk, "Promo Units/Wk": pu_wk,
                    "Baseline Vel": bv, "Promo Vel": pv,
                    "Vel Lift %": (pv / bv - 1) * 100 if bv else np.nan,
                    "Units/Wk Lift %": (pu_wk / bu_wk - 1) * 100 if bu_wk else np.nan})
            lift_df = pd.DataFrame(lift_rows)
            if not lift_df.empty:
                ls = lift_df.copy()
                for c in ["Baseline Units/Wk", "Promo Units/Wk"]:
                    ls[c] = ls[c].apply(lambda x: f"{x:,.0f}")
                for c in ["Baseline Vel", "Promo Vel"]:
                    ls[c] = ls[c].apply(lambda x: f"{x:.2f}")
                for c in ["Vel Lift %", "Units/Wk Lift %"]:
                    ls[c] = ls[c].apply(
                        lambda x: f"{x:+.1f}%" if pd.notna(x) else "n/a")
                st.caption(f"{lift_name}: {sL:%b %d} – {eL:%b %d, %Y} vs the 4 weeks "
                           "immediately prior. Vel = units/store/SKU/wk.")
                st.dataframe(ls, width="stretch", hide_index=True,
                             column_config={"Item":
                                            st.column_config.TextColumn(width=210)})
            else:
                st.info("No sales rows found in this promo window for the selected filters.")

with tab3:
    render_promo_tab()
