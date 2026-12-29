"""Sprouts / SPINS store-level view (monthly refresh).

Data comes from two SPINS portal exports, converted by tools/build_spins.py:
  data/spins/weekly.parquet     one row per store / SKU / week (rolling 52+ weeks, no year-ago)
  data/spins/aggregate.parquet  one row per store / SKU / 4-12-24-52 week period, with year-ago
SPINS has no zero-sales rows in the weekly file, so "weeks since last scan" stands in for OOS.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

C_YELLOW, C_DARK, C_GREEN, C_WHITE = "#F5C318", "#1A1A1A", "#2E6B2E", "#FFFFFF"
C_MGRAY, C_RED = "#E0E0E0", "#C62828"
C_BRAND = "#1E5631"    # deep brand green (frame and primary series)
C_UP = "#15803D"       # "up" figures
SKU_COLORS = ["#1E5631", "#1A1A1A", "#F5C318", "#6B7280", "#1D4ED8", "#B45309",
              "#7C3AED", "#0E7490", "#9CA3AF"]   # no red: red is reserved for declines

SPINS_DIR = Path(__file__).parent / "data" / "spins"
PROMO_SHARE = 0.25      # a SKU-week counts as a promo week when >= 25% of units sold on promo
DECLINE_PCT = -20.0     # store flagged "Declining" below this % change vs year ago
STALE_WEEKS = 3         # store flagged "No recent scan" at this many weeks without a sale
CORE_SHARE = 0.25       # a SKU is expected in every store once this share of stores sells it


def _signature():
    return tuple((f.name, f.stat().st_size, f.stat().st_mtime_ns)
                 for f in sorted(SPINS_DIR.glob("*.parquet")))


@st.cache_resource(max_entries=1, show_spinner="Loading SPINS data…")
def _load(sig):
    weekly = pd.read_parquet(SPINS_DIR / "weekly.parquet")
    agg = pd.read_parquet(SPINS_DIR / "aggregate.parquet")
    retailers = (agg[agg["Weeks"] == 52].groupby("Retailer")["Dollars"].sum()
                 .sort_values(ascending=False).index.tolist())
    retailers = [r for r in retailers if r != "All other"] + (
        ["All other"] if "All other" in retailers else [])
    return weekly, agg, retailers


def _filt(df, sel):
    mask = np.ones(len(df), dtype=bool)
    for col, key in [("Retailer", "retailer"), ("Category", "cat"), ("SKU", "sku"),
                     ("State", "state")]:
        if sel[key]:
            mask &= df[col].isin(sel[key]).to_numpy()
    return df if mask.all() else df[mask]


def _pct(cur, base):
    return (cur / base - 1) * 100 if base else np.nan


def _delta_html(p, suffix="vs year ago"):
    if pd.isna(p):
        return f'<div class="kpi-sub">no sales a year ago</div>'
    cls, arrow = ("kpi-pos", "▲") if p >= 0 else ("kpi-neg", "▼")
    return f'<div class="{cls}">{arrow} {abs(p):.1f}% {suffix}</div>'


def _card(label, value, delta_html, sub=""):
    return f"""<div class="kpi-card">
      <div class="kpi-lbl">{label}</div>
      <div class="kpi-val kv-lg">{value}</div>
      {delta_html}
      <div class="kpi-sub">{sub}</div></div>"""


def _action(count, label, detail, tone):
    """One 'needs attention' tile: a count, what it is, and the dollars behind it."""
    color = {"bad": C_RED, "warn": "#B45309", "info": C_BRAND}[tone]
    return (f'<div class="broker-card" style="border-top-color:{color};padding:14px 16px;'
            f'text-align:center;min-height:118px">'
            f'<div class="kpi-val kv-md" style="color:{color}">{count:,}</div>'
            f'<div class="kpi-lbl" style="margin:6px 0 4px">{label}</div>'
            f'<div class="kpi-sub" style="margin-top:0">{detail}</div></div>')


def _layout(fig, height=250, money=False, legend=False, title=None):
    fig.update_layout(
        title=(dict(text=title, font=dict(size=15, color=C_DARK), x=0.5, xanchor="center")
               if title else None),
        plot_bgcolor=C_WHITE, paper_bgcolor=C_WHITE, height=height,
        margin=dict(l=0, r=0, t=42 if title else 10, b=0),
        xaxis=dict(showgrid=False, tickformat="%b %d", tickangle=-35, tickfont=dict(size=13)),
        yaxis=dict(showgrid=False, tickformat="$,.0f" if money else ",.0f",
                   tickfont=dict(size=13)),
        showlegend=legend, bargap=0.25,
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=13)))
    return fig


def _plot(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def _whole(df, cols):
    """Round money / unit columns to whole numbers for display."""
    df = df.copy()
    for c in cols:
        df[c] = df[c].round(0).astype("int64")
    return df


def _download(df, label, name, key):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=name,
                       mime="text/csv", key=key)


PCT = st.column_config.NumberColumn(format="%+.1f%%")
USD = st.column_config.NumberColumn(format="dollar")
USD2 = st.column_config.NumberColumn(format="$%.2f")
NUM = st.column_config.NumberColumn(format="localized")


@st.fragment
def render():
    weekly_all, agg_all, retailers = _load(_signature())
    latest = weekly_all["Week"].max()
    n_hist = weekly_all["Week"].nunique()

    st.markdown(f"""
<div class="vh-hdr">
  <div class="vh-hdr-left"><div>
      <div class="vh-hdr-title">VISTA HERMOSA</div>
      <div class="vh-hdr-sub">Sprouts &amp; Natural Channel · SPINS store-level · refreshed monthly</div>
  </div></div>
  <div class="vh-hdr-badge">Data through: {latest:%b %d, %Y}</div>
</div>""", unsafe_allow_html=True)

    main, panel = st.columns([4, 1.15], gap="medium")

    # ── FILTERS ──────────────────────────────────────────────────────────────
    sel = {}
    with panel:
        st.markdown('<div class="filter-title">FILTERS — THIS PAGE</div>',
                    unsafe_allow_html=True)
        sel["retailer"] = st.multiselect(
            "Retailer", retailers,
            default=["Sprouts"] if "Sprouts" in retailers else retailers[:1],
            key="sp_retailer")
        periods = sorted(agg_all["Weeks"].unique())
        weeks = st.radio("Period", periods, index=periods.index(12) if 12 in periods else 0,
                         format_func=lambda n: f"Latest {n} weeks", key="sp_period")
        sel["cat"] = st.multiselect("Category", sorted(agg_all["Category"].unique()),
                                    key="sp_cat")
        pool = agg_all if not sel["cat"] else agg_all[agg_all["Category"].isin(sel["cat"])]
        sel["sku"] = st.multiselect("Item", sorted(pool["SKU"].unique()), key="sp_sku")
        st_pool = (agg_all if not sel["retailer"]
                   else agg_all[agg_all["Retailer"].isin(sel["retailer"])])
        sel["state"] = st.multiselect("State", sorted(st_pool["State"].unique()),
                                      key="sp_state")
        st.markdown(
            '<div style="font-size:14px;color:#555;font-style:italic;line-height:1.5;'
            'margin-top:14px"><b>How metrics are calculated:</b><br>'
            'Source is SPINS store-level data, refreshed monthly. Period totals and '
            'year-ago comparisons come from the SPINS aggregated file; weekly charts '
            'come from the weekly file, which has no year-ago.<br>'
            'Stores selling = stores with any sales in the period.<br>'
            '$ / store / week = dollars ÷ stores selling ÷ weeks in the period.<br>'
            'SPINS does not report zero-sales weeks, so <b>Wks since scan</b> (weeks '
            'since a store last scanned an item) stands in for out-of-stock.<br>'
            f'Flags: <b>Lost</b> = sold a year ago, nothing this period. '
            f'<b>Declining</b> = dollars down more than {abs(DECLINE_PCT):.0f}% vs year ago. '
            f'<b>No recent scan</b> = {STALE_WEEKS}+ weeks without a sale. '
            f'<b>Missing items</b> = store sells some items but not every item that '
            f'at least {CORE_SHARE:.0%} of stores carry.<br>'
            f'Promo week = {PROMO_SHARE:.0%} or more of an item\'s units sold on promo.'
            '</div>', unsafe_allow_html=True)

    agg = _filt(agg_all, sel)
    a = agg[agg["Weeks"] == weeks]
    wk = _filt(weekly_all, sel)
    period_weeks = sorted(weekly_all["Week"].unique())[-weeks:]
    wp = wk[wk["Week"].isin(period_weeks)]
    scope = ", ".join(sel["retailer"]) if sel["retailer"] else "All retailers"

    with main:
        if a.empty:
            st.info("No SPINS sales match these filters.")
            return

        # ── per store / SKU building blocks ──────────────────────────────────
        store_dims = ["Store", "Retailer", "City", "State"]
        selling = a[a["Dollars"] > 0]
        n_stores = selling["Store"].nunique()
        n_stores_ya = a[a["Dollars_YA"] > 0]["Store"].nunique()
        dollars, dollars_ya = a["Dollars"].sum(), a["Dollars_YA"].sum()
        units, units_ya = a["Units"].sum(), a["Units_YA"].sum()
        dpsw = dollars / n_stores / weeks if n_stores else 0.0
        dpsw_ya = dollars_ya / n_stores_ya / weeks if n_stores_ya else 0.0
        promo_share = a["PromoDollars"].sum() / dollars * 100 if dollars else 0.0

        # core items: carried by at least CORE_SHARE of the selling stores
        sku_stores = selling.groupby("SKU")["Store"].nunique()
        core = sku_stores[sku_stores >= CORE_SHARE * n_stores].index.tolist() if n_stores else []

        last_scan = wk[wk["Units"] > 0].groupby("Store")["Week"].max()
        stores = (a.groupby(store_dims)
                  .agg(Dollars=("Dollars", "sum"), Dollars_YA=("Dollars_YA", "sum"),
                       Units=("Units", "sum"), Units_YA=("Units_YA", "sum"))
                  .reset_index())
        stores["Items selling"] = stores["Store"].map(
            selling.groupby("Store")["SKU"].nunique()).fillna(0).astype(int)
        stores["Core items"] = stores["Store"].map(
            selling[selling["SKU"].isin(core)].groupby("Store")["SKU"].nunique()
        ).fillna(0).astype(int)
        stores["vs YA %"] = np.where(stores["Dollars_YA"] > 0,
                                     (stores["Dollars"] / stores["Dollars_YA"] - 1) * 100, np.nan)
        stores["$ chg"] = stores["Dollars"] - stores["Dollars_YA"]
        stores["$/wk"] = stores["Dollars"] / weeks
        since = ((latest - stores["Store"].map(last_scan)).dt.days / 7)
        stores["_since"] = since.fillna(n_hist)
        stores["Wks since scan"] = np.where(
            since.isna(), f"{n_hist}+", since.fillna(0).astype(int).astype(str))
        stores["Lost"] = (stores["Dollars"] <= 0) & (stores["Dollars_YA"] > 0)
        stores["Declining"] = (stores["Dollars"] > 0) & (stores["vs YA %"] < DECLINE_PCT)
        stores["No recent scan"] = (stores["Dollars"] > 0) & (stores["_since"] >= STALE_WEEKS)
        stores["Missing items"] = (stores["Dollars"] > 0) & (stores["Core items"] < len(core))
        flag_cols = ["Lost", "Declining", "No recent scan", "Missing items"]
        stores["Flags"] = stores[flag_cols].apply(
            lambda r: ", ".join(c for c in flag_cols if r[c]), axis=1)

        # distribution gaps: selling store x core item it does not scan
        sells = set(zip(selling["Store"], selling["SKU"]))
        active = stores[stores["Dollars"] > 0]
        gaps = pd.DataFrame(
            [(s.Store, s.Retailer, s.City, s.State, sku, s.Dollars)
             for s in active.itertuples() for sku in core if (s.Store, sku) not in sells],
            columns=["Store", "Retailer", "City", "State", "Missing item", "Store $ (period)"])
        gaps = gaps.sort_values("Store $ (period)", ascending=False).reset_index(drop=True)

        t_score, t_sku, t_store, t_promo, t_geo = st.tabs(
            ["Scorecard", "SKU Performance", "Store Performance", "Price & Promo", "Geography"])

        # ══ SCORECARD ════════════════════════════════════════════════════════
        with t_score:
            st.markdown(f'<div class="sec-hdr">{scope} · Latest {weeks} Weeks vs Year Ago</div>',
                        unsafe_allow_html=True)
            g_d, g_s, g_v = _pct(dollars, dollars_ya), _pct(n_stores, n_stores_ya), _pct(dpsw, dpsw_ya)
            if not pd.isna(g_d) and not pd.isna(g_s) and not pd.isna(g_v):
                driver = ("mostly from more dollars per store" if abs(g_v) > abs(g_s)
                          else "mostly from store count")
                st.markdown(
                    f'<div class="takeaway"><b>{scope}</b> dollars are '
                    f'<b>{"up" if g_d >= 0 else "down"} {abs(g_d):.1f}%</b> vs a year ago over the '
                    f'latest {weeks} weeks, {driver} ({g_v:+.1f}% per selling store, '
                    f'{g_s:+.1f}% stores selling).</div>', unsafe_allow_html=True)
            # Scorecard: metrics down the side, every SPINS period across, selected one shaded
            def _period(n):
                ap = agg[agg["Weeks"] == n]
                d, dy = ap["Dollars"].sum(), ap["Dollars_YA"].sum()
                u, uy = ap["Units"].sum(), ap["Units_YA"].sum()
                st_now = ap[ap["Dollars"] > 0]["Store"].nunique()
                st_ya = ap[ap["Dollars_YA"] > 0]["Store"].nunique()
                v = d / st_now / n if st_now else 0.0
                vy = dy / st_ya / n if st_ya else 0.0
                return dict(n=n, d=d, dy=dy, u=u, uy=uy, s=st_now, sy=st_ya, v=v, vy=vy,
                            promo=ap["PromoDollars"].sum() / d * 100 if d else 0.0)
            cols = [_period(n) for n in periods]

            def _chg(cur, base):
                p_ = _pct(cur, base)
                if pd.isna(p_):
                    return '<span style="color:#888">n/a</span>'
                color = C_UP if p_ >= 0 else C_RED
                return (f'<span style="color:{color};font-weight:600">'
                        f'{"▲" if p_ >= 0 else "▼"} {abs(p_):.1f}%</span>')

            def _row(label, fn, cls=""):
                return (f'<tr class="{cls}"><td>{label}</td>' + "".join(
                    f'<td class="{"sel" if c["n"] == weeks else ""}">{fn(c)}</td>'
                    for c in cols) + "</tr>")

            st.markdown(
                '<table class="sc"><tr><th></th>' + "".join(
                    f'<th class="{"sel" if c["n"] == weeks else ""}">Latest {c["n"]} wks</th>'
                    for c in cols) + "</tr>"
                + _row("Dollars", lambda c: f'<b>${c["d"]:,.0f}</b>', "v")
                + _row("vs year ago", lambda c: _chg(c["d"], c["dy"]), "d")
                + _row("Units", lambda c: f'<b>{c["u"]:,.0f}</b>', "v")
                + _row("vs year ago", lambda c: _chg(c["u"], c["uy"]), "d")
                + _row("Stores selling", lambda c: f'<b>{c["s"]:,}</b>', "v")
                + _row("vs year ago", lambda c: _chg(c["s"], c["sy"]), "d")
                + _row("$ / store / week", lambda c: f'<b>${c["v"]:,.2f}</b>', "v")
                + _row("vs year ago", lambda c: _chg(c["v"], c["vy"]), "d")
                + _row("Dollars sold on promo", lambda c: f'{c["promo"]:.1f}%')
                + "</table>", unsafe_allow_html=True)
            st.caption("The shaded column is the period selected in the filter; the rest of "
                       "the page follows it.")

            st.markdown('<div class="sec-hdr">Needs Attention</div>', unsafe_allow_html=True)
            lost, decl = stores[stores["Lost"]], stores[stores["Declining"]]
            stale = stores[stores["No recent scan"]]
            def _seg(count, label, detail, color):
                return (f'<div><div class="s-lbl">{label}</div>'
                        f'<div class="s-num" style="color:{color}">{count:,}</div>'
                        f'<div class="s-sub">{detail}</div></div>')
            st.markdown(
                '<div class="strip">'
                + _seg(len(lost), "Lost stores",
                       f"${lost['Dollars_YA'].sum():,.0f} sold a year ago, $0 now", C_RED)
                + _seg(len(decl), "Declining stores",
                       f"${-decl['$ chg'].sum():,.0f} below a year ago", "#B45309")
                + _seg(len(stale), f"No scan in {STALE_WEEKS}+ weeks",
                       f"${stale['Dollars'].sum() / weeks:,.0f} a week before they stopped"
                       if len(stale) else "every selling store scanned recently", "#B45309")
                + _seg(len(gaps), "Store / item gaps",
                       f"across {gaps['Store'].nunique():,} stores" if len(gaps)
                       else "every store sells every core item", C_DARK)
                + '</div>', unsafe_allow_html=True)
            st.caption("Store lists are in Store Performance (tick the matching box); "
                       "the gap list is in SKU Performance.")

            # D. biggest movers - where the dollar change is concentrated
            st.markdown('<div class="sec-hdr">Biggest Store Movers vs Year Ago</div>',
                        unsafe_allow_html=True)
            mv_cols = ["Store", "State", "Dollars", "Dollars_YA", "$ chg"]
            mv_cfg = {"Store": st.column_config.TextColumn(width=250), "Dollars": USD,
                      "Dollars_YA": st.column_config.NumberColumn("Dollars YA", format="dollar"),
                      "$ chg": st.column_config.NumberColumn("$ change", format="dollar")}
            m1, m2 = st.columns(2)
            with m1:
                st.markdown('<div class="kpi-lbl" style="text-align:left">Largest gains</div>',
                            unsafe_allow_html=True)
                st.dataframe(_whole(stores.nlargest(5, "$ chg")[mv_cols],
                                    ["Dollars", "Dollars_YA", "$ chg"]),
                             width="stretch", hide_index=True, column_config=mv_cfg)
            with m2:
                st.markdown('<div class="kpi-lbl" style="text-align:left">Largest declines</div>',
                            unsafe_allow_html=True)
                st.dataframe(_whole(stores.nsmallest(5, "$ chg")[mv_cols],
                                    ["Dollars", "Dollars_YA", "$ chg"]),
                             width="stretch", hide_index=True, column_config=mv_cfg)

            st.markdown('<div class="sec-hdr">Weekly Trend</div>', unsafe_allow_html=True)
            trend = (wk.groupby("Week")
                     .agg(Dollars=("Dollars", "sum"), Units=("Units", "sum"),
                          PromoUnits=("PromoUnits", "sum"), Stores=("Store", "nunique"))
                     .reset_index())
            trend["Promo %"] = np.where(trend["Units"] > 0,
                                        trend["PromoUnits"] / trend["Units"] * 100, 0)
            in_period = trend["Week"].isin(period_weeks)
            c1, c2, c3 = st.columns(3)
            with c1:
                _plot(_layout(go.Figure(go.Bar(
                    x=trend["Week"], y=trend["Dollars"],
                    marker_color=np.where(in_period, C_BRAND, "#BDBDBD"),
                    hovertemplate="<b>%{x|%b %d}</b><br>$%{y:,.0f}<extra></extra>")),
                    money=True, title="Dollars by Week"))
            with c2:
                _plot(_layout(go.Figure(go.Bar(
                    x=trend["Week"], y=trend["Stores"],
                    marker_color=np.where(in_period, C_DARK, "#BDBDBD"),
                    hovertemplate="<b>%{x|%b %d}</b><br>%{y:,.0f} stores<extra></extra>")),
                    title="Stores Selling by Week"))
            with c3:
                fig = go.Figure(go.Bar(
                    x=trend["Week"], y=trend["Promo %"],
                    marker_color=np.where(in_period, C_YELLOW, "#E8D9A0"),
                    hovertemplate="<b>%{x|%b %d}</b><br>%{y:.0f}% of units<extra></extra>"))
                _layout(fig, title="% of Units Sold on Promo")
                fig.update_yaxes(ticksuffix="%")
                _plot(fig)
            st.caption("Darker bars are the selected period.")

        # ══ SKU PERFORMANCE ══════════════════════════════════════════════════
        with t_sku:
            st.markdown(f'<div class="sec-hdr">SKU Performance · Latest {weeks} Weeks</div>',
                        unsafe_allow_html=True)
            sku = (a.groupby("SKU")
                   .agg(Dollars=("Dollars", "sum"), Dollars_YA=("Dollars_YA", "sum"),
                        Units=("Units", "sum"), PromoDollars=("PromoDollars", "sum"),
                        PromoUnits=("PromoUnits", "sum"))
                   .reset_index())
            sku["Stores"] = sku["SKU"].map(sku_stores).fillna(0).astype(int)
            sku["vs YA %"] = np.where(sku["Dollars_YA"] > 0,
                                      (sku["Dollars"] / sku["Dollars_YA"] - 1) * 100, np.nan)
            sku["$ chg"] = sku["Dollars"] - sku["Dollars_YA"]
            sku["% of $"] = sku["Dollars"] / dollars * 100 if dollars else 0.0
            sku["% of stores"] = sku["Stores"] / n_stores * 100 if n_stores else 0.0
            sku["$/store/wk"] = np.where(sku["Stores"] > 0,
                                         sku["Dollars"] / sku["Stores"].clip(lower=1) / weeks, 0)
            sku["Avg price"] = np.where(sku["Units"] > 0, sku["Dollars"] / sku["Units"].replace(0, np.nan), np.nan)
            sku["Promo price"] = np.where(sku["PromoUnits"] > 0,
                                          sku["PromoDollars"] / sku["PromoUnits"].replace(0, np.nan), np.nan)
            sku["% units on promo"] = np.where(sku["Units"] > 0,
                                               sku["PromoUnits"] / sku["Units"].replace(0, np.nan) * 100, 0)
            sku = sku[(sku["Dollars"] > 0) | (sku["Dollars_YA"] > 0)].sort_values(
                "Dollars", ascending=False)
            st.dataframe(
                _whole(sku[["SKU", "Dollars", "% of $", "$ chg", "vs YA %", "Units", "Stores",
                            "% of stores", "$/store/wk", "Avg price", "Promo price",
                            "% units on promo"]], ["Dollars", "$ chg", "Units"]),
                width="stretch", hide_index=True,
                column_config={
                    "SKU": st.column_config.TextColumn("Item", width=210),
                    "Dollars": USD, "vs YA %": PCT, "Units": NUM,
                    "% of $": st.column_config.NumberColumn("% of dollars", format="%.0f%%"),
                    "$ chg": st.column_config.NumberColumn("$ change vs YA", format="dollar"),
                    "Stores": st.column_config.NumberColumn("Stores selling", format="localized"),
                    "% of stores": st.column_config.ProgressColumn(
                        "% of stores selling", format="%.0f%%", min_value=0, max_value=100),
                    "$/store/wk": USD2, "Avg price": USD2, "Promo price": USD2,
                    "% units on promo": st.column_config.NumberColumn(format="%.0f%%")})

            sku_trend = wk.groupby(["Week", "SKU"])["Dollars"].sum().reset_index()
            fig = go.Figure()
            for i, name in enumerate(sku["SKU"]):
                d = sku_trend[sku_trend["SKU"] == name]
                fig.add_trace(go.Scatter(
                    x=d["Week"], y=d["Dollars"], name=name, mode="lines",
                    line=dict(color=SKU_COLORS[i % len(SKU_COLORS)], width=2),
                    hovertemplate=f"<b>{name}</b><br>%{{x|%b %d}}: $%{{y:,.0f}}<extra></extra>"))
            _plot(_layout(fig, height=290, money=True, legend=True))

            st.markdown('<div class="sec-hdr">Distribution Gaps</div>', unsafe_allow_html=True)
            if not core:
                st.info("No items to check for this selection.")
            else:
                n_active = len(active)
                gap_sum = pd.DataFrame({"Item": core})
                gap_sum["Stores selling"] = gap_sum["Item"].map(sku_stores).astype(int)
                gap_sum["Stores not selling"] = n_active - gap_sum["Stores selling"]
                gap_sum["$/store/wk where sold"] = gap_sum["Item"].map(
                    sku.set_index("SKU")["$/store/wk"])
                gap_sum = gap_sum.sort_values("Stores not selling", ascending=False)
                st.caption(f"{n_active:,} stores sold at least one item in the period. "
                           f"A gap is a store that sells Vista Hermosa but did not scan the "
                           f"item in the latest {weeks} weeks - not carried, or out of stock.")
                g1, g2 = st.columns([1, 1.6])
                with g1:
                    st.dataframe(gap_sum, width="stretch", hide_index=True,
                                 column_config={"$/store/wk where sold": USD2})
                with g2:
                    st.dataframe(_whole(gaps, ["Store $ (period)"]), width="stretch",
                                 hide_index=True, height=280,
                                 column_config={"Store $ (period)": USD})
                _download(gaps, f"Download gap list ({len(gaps):,} store / item gaps)",
                          f"vh_spins_distribution_gaps_{latest:%Y-%m-%d}.csv", "sp_dl_gaps")

        # ══ STORE PERFORMANCE ════════════════════════════════════════════════
        with t_store:
            st.markdown(f'<div class="sec-hdr">Store Performance · Latest {weeks} Weeks</div>',
                        unsafe_allow_html=True)
            s1, s2, s3, s4, s5 = st.columns([2.2, 1, 1, 1.2, 1.2])
            search = s1.text_input("Search store or city", "", key="sp_search",
                                   placeholder="Type to filter stores…")
            f_lost = s2.checkbox("Lost", key="sp_f_lost")
            f_decl = s3.checkbox("Declining", key="sp_f_decl")
            f_stale = s4.checkbox("No recent scan", key="sp_f_stale")
            f_miss = s5.checkbox("Missing items", key="sp_f_miss")

            disp = stores
            if search:
                hit = (disp["Store"].str.contains(search, case=False, na=False, regex=False) |
                       disp["City"].str.contains(search, case=False, na=False, regex=False))
                disp = disp[hit]
            picked = [c for c, on in zip(flag_cols, [f_lost, f_decl, f_stale, f_miss]) if on]
            if picked:
                disp = disp[disp[picked].any(axis=1)]
            disp = disp.sort_values("Dollars", ascending=False)

            st.markdown(
                f'<span class="oos-badge">{int(stores["Lost"].sum())} lost</span>&nbsp; '
                f'<span class="warn-badge">{int(stores["Declining"].sum())} declining</span>&nbsp; '
                f'<span class="warn-badge">{int(stores["No recent scan"].sum())} no recent scan</span>&nbsp; '
                f'<span class="promo-badge">{int(stores["Missing items"].sum())} missing items</span>'
                f'&nbsp; <span style="font-size:14px;color:#555">of {len(stores):,} stores · '
                f'showing {len(disp):,}</span>', unsafe_allow_html=True)

            ranked = stores["Dollars"].sort_values(ascending=False)
            top_n = max(1, round(len(ranked) * 0.2))
            if dollars:
                st.caption(f"The top 20% of stores ({top_n:,}) account for "
                           f"{ranked.head(top_n).sum() / dollars:.0%} of dollars in this period.")
            items_lbl = f"Items selling (of {len(core)} core)"
            view = _whole(disp[["Store", "City", "State", "Retailer", "Dollars", "Dollars_YA",
                                "$ chg", "vs YA %", "Units", "$/wk", "Core items",
                                "Wks since scan", "Flags"]],
                          ["Dollars", "Dollars_YA", "$ chg", "Units", "$/wk"])
            st.dataframe(
                view, width="stretch", height=480, hide_index=True,
                column_config={
                    "Store": st.column_config.TextColumn(width=250),
                    "State": st.column_config.TextColumn(width=60),
                    "Dollars": USD, "vs YA %": PCT, "Units": NUM, "$/wk": USD,
                    "$ chg": st.column_config.NumberColumn("$ change", format="dollar"),
                    "Dollars_YA": st.column_config.NumberColumn("Dollars YA", format="dollar"),
                    "Core items": st.column_config.NumberColumn(items_lbl),
                    "Flags": st.column_config.TextColumn(width=200)})
            _download(view, f"Download this store list ({len(view):,} stores)",
                      f"vh_spins_stores_{latest:%Y-%m-%d}.csv", "sp_dl_stores")

            if st.checkbox("Show item detail for these stores", key="sp_items"):
                item = a[a["Store"].isin(disp["Store"])].copy()
                item["vs YA %"] = np.where(item["Dollars_YA"] > 0,
                                           (item["Dollars"] / item["Dollars_YA"] - 1) * 100, np.nan)
                last_item = wk[wk["Units"] > 0].groupby(["Store", "SKU"])["Week"].max()
                idx = pd.MultiIndex.from_frame(item[["Store", "SKU"]])
                s_item = pd.Series(((latest - last_item.reindex(idx)).dt.days / 7).to_numpy(),
                                   index=item.index)
                item["Wks since scan"] = np.where(
                    s_item.isna(), f"{n_hist}+", s_item.fillna(0).astype(int).astype(str))
                item = item.sort_values(["Store", "Dollars"], ascending=[True, False])
                st.dataframe(
                    _whole(item[["Store", "SKU", "State", "Dollars", "Dollars_YA", "vs YA %",
                                 "Units", "Wks since scan"]], ["Dollars", "Dollars_YA", "Units"]),
                    width="stretch", height=420, hide_index=True,
                    column_config={
                        "Store": st.column_config.TextColumn(width=250),
                        "SKU": st.column_config.TextColumn("Item", width=200),
                        "Dollars": USD, "vs YA %": PCT, "Units": NUM,
                        "Dollars_YA": st.column_config.NumberColumn("Dollars YA", format="dollar")})

        # ══ PROMO ════════════════════════════════════════════════════════════
        with t_promo:
            st.markdown(f'<div class="sec-hdr">Promo Events · {scope}</div>',
                        unsafe_allow_html=True)
            pw = (wk.groupby(["SKU", "Week"])
                  .agg(Dollars=("Dollars", "sum"), Units=("Units", "sum"),
                       PromoDollars=("PromoDollars", "sum"), PromoUnits=("PromoUnits", "sum"))
                  .reset_index().sort_values(["SKU", "Week"]))
            pw["Share"] = np.where(pw["Units"] > 0, pw["PromoUnits"] / pw["Units"].replace(0, np.nan), 0)
            pw["Promo"] = pw["Share"] >= PROMO_SHARE
            events = []
            for name, d in pw.groupby("SKU"):
                d = d.reset_index(drop=True)
                run = (d["Promo"] != d["Promo"].shift()).cumsum()
                for _, e in d[d["Promo"]].groupby(run[d["Promo"]]):
                    base = d[(d["Week"] < e["Week"].min()) & (~d["Promo"])].tail(4)
                    n = len(e)
                    u_wk = e["Units"].sum() / n
                    b_wk = base["Units"].mean() if len(base) else np.nan
                    promo_px = (e["PromoDollars"].sum() / e["PromoUnits"].sum()
                                if e["PromoUnits"].sum() else np.nan)
                    base_px = (base["Dollars"].sum() / base["Units"].sum()
                               if len(base) and base["Units"].sum() else np.nan)
                    events.append({
                        "Item": name, "Start": e["Week"].min(), "End": e["Week"].max(),
                        "Weeks": n, "Units/wk on promo": u_wk, "Baseline units/wk": b_wk,
                        "Lift %": _pct(u_wk, b_wk) if b_wk and not pd.isna(b_wk) else np.nan,
                        "Extra units": (u_wk - b_wk) * n if not pd.isna(b_wk) else np.nan,
                        "Base price": base_px, "Promo price": promo_px,
                        "Discount %": ((1 - promo_px / base_px) * 100
                                       if base_px and not pd.isna(promo_px) and not pd.isna(base_px)
                                       else np.nan),
                        "% units on promo": e["PromoUnits"].sum() / e["Units"].sum() * 100})
            ev = pd.DataFrame(events)
            if ev.empty:
                st.info(f"No promo weeks found (no item-week with {PROMO_SHARE:.0%}+ of "
                        "units on promo) for this selection.")
            else:
                ev = ev.sort_values(["Start", "Item"], ascending=[False, True])
                for c in ["Units/wk on promo", "Baseline units/wk", "Extra units"]:
                    ev[c] = ev[c].round(0)
                st.caption(
                    f"A promo event is a run of weeks where {PROMO_SHARE:.0%}+ of an item's "
                    "units sold on promo. Baseline = the 4 non-promo weeks before it. "
                    "Lift compares units per week on promo to that baseline, across all "
                    "stores in the selection (store count growth is not netted out).")
                st.dataframe(
                    ev, width="stretch", hide_index=True,
                    column_config={
                        "Item": st.column_config.TextColumn(width=200),
                        "Start": st.column_config.DateColumn(format="MMM D, YYYY"),
                        "End": st.column_config.DateColumn(format="MMM D, YYYY"),
                        "Units/wk on promo": NUM, "Baseline units/wk": NUM,
                        "Lift %": PCT, "Extra units": NUM, "Base price": USD2,
                        "Promo price": USD2,
                        "Discount %": st.column_config.NumberColumn(format="%.0f%%"),
                        "% units on promo": st.column_config.NumberColumn(format="%.0f%%")})

            st.markdown('<div class="sec-hdr">Weekly Units · Promo Weeks Highlighted</div>',
                        unsafe_allow_html=True)
            names = (pw.groupby("SKU")["Units"].sum().sort_values(ascending=False).index.tolist())
            pick = st.selectbox("Item", names, key="sp_promo_item")
            d = pw[pw["SKU"] == pick]
            fig = go.Figure(go.Bar(
                x=d["Week"], y=d["Units"],
                marker_color=np.where(d["Promo"], C_YELLOW, C_DARK),
                customdata=d["Share"] * 100,
                hovertemplate="<b>%{x|%b %d}</b><br>%{y:,.0f} units<br>"
                              "%{customdata:.0f}% on promo<extra></extra>"))
            _plot(_layout(fig, height=260))
            st.caption("Yellow bars are promo weeks.")

        # ══ GEOGRAPHY ════════════════════════════════════════════════════════
        with t_geo:
            st.markdown(f'<div class="sec-hdr">By State · Latest {weeks} Weeks</div>',
                        unsafe_allow_html=True)
            geo = (stores.groupby("State")
                   .agg(Dollars=("Dollars", "sum"), Dollars_YA=("Dollars_YA", "sum"),
                        Stores=("Dollars", lambda s: int((s > 0).sum())),
                        Lost=("Lost", "sum"), Declining=("Declining", "sum"),
                        No_recent_scan=("No recent scan", "sum"))
                   .reset_index())
            geo["vs YA %"] = np.where(geo["Dollars_YA"] > 0,
                                      (geo["Dollars"] / geo["Dollars_YA"] - 1) * 100, np.nan)
            geo["% of dollars"] = geo["Dollars"] / dollars * 100 if dollars else 0.0
            geo["$/store/wk"] = np.where(geo["Stores"] > 0,
                                         geo["Dollars"] / geo["Stores"].clip(lower=1) / weeks, 0)
            geo["Item gaps"] = geo["State"].map(gaps.groupby("State").size()).fillna(0).astype(int)
            geo = geo.sort_values("Dollars", ascending=False)
            top = geo.head(15).iloc[::-1]
            fig = go.Figure(go.Bar(
                x=top["Dollars"], y=top["State"], orientation="h", marker_color=C_BRAND,
                hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>"))
            fig.update_layout(plot_bgcolor=C_WHITE, paper_bgcolor=C_WHITE, height=380,
                              margin=dict(l=0, r=0, t=10, b=0),
                              xaxis=dict(showgrid=False, tickformat="$,.0f"),
                              yaxis=dict(showgrid=False, tickfont=dict(size=13)))
            gc1, gc2 = st.columns([1, 1.7])
            with gc1:
                _plot(fig)
            with gc2:
                st.dataframe(
                    _whole(geo[["State", "Dollars", "% of dollars", "vs YA %", "Stores",
                                "$/store/wk", "Lost", "Declining", "No_recent_scan",
                                "Item gaps"]], ["Dollars"]),
                    width="stretch", height=380, hide_index=True,
                    column_config={
                        "Dollars": USD, "vs YA %": PCT, "$/store/wk": USD2,
                        "% of dollars": st.column_config.NumberColumn(format="%.1f%%"),
                        "Stores": st.column_config.NumberColumn("Stores selling"),
                        "Lost": st.column_config.NumberColumn("Lost stores"),
                        "Declining": st.column_config.NumberColumn("Declining stores"),
                        "No_recent_scan": st.column_config.NumberColumn("No recent scan")})
