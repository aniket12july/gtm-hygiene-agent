"""Altair charts for the dashboard: ledger style, one accent, values printed on the marks."""
import altair as alt
import pandas as pd

TEXT, MUTED, GRID = "#e8ede9", "#8d9a97", "#223032"
SEVERITY = ["High", "Medium", "Low"]
SHADES = ["#e5715f", "#d9a94f", "#5f7672"]
ACCENT = "#5fbf9f"


def flagged_deals(flags: pd.DataFrame) -> pd.DataFrame:
    """One row per deal, keeping its most severe flag, so amounts are not counted twice."""
    deals = flags.sort_values("severity").drop_duplicates("deal_id").copy()
    deals["value"] = pd.to_numeric(deals["amount"], errors="coerce").fillna(0)
    deals["level"] = deals["severity"].astype(int).map(dict(enumerate(SEVERITY, 1)))
    return deals


def _style(chart):
    return (chart.configure(background="transparent", font="Manrope")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID,
                            domain=False, ticks=False, labelPadding=10, labelFontSize=12)
            .configure_legend(labelColor=MUTED, title=None, orient="top", symbolType="square"))


def exposure_by_owner(flags: pd.DataFrame):
    data = flagged_deals(flags).groupby(["owner", "level"], as_index=False)["value"].sum()
    data["rank"] = data["level"].map({name: i for i, name in enumerate(SEVERITY)})
    totals = data.groupby("owner", as_index=False)["value"].sum()
    order = totals.sort_values("value", ascending=False)["owner"].tolist()
    y = alt.Y("owner:N", sort=order, title=None)
    x = alt.X("value:Q", title=None, axis=alt.Axis(format="~s", tickCount=5),
              scale=alt.Scale(domainMax=max(totals["value"].max(), 1) * 1.18))
    bars = alt.Chart(data).mark_bar(size=18).encode(
        y=y, x=x, order="rank:Q",
        color=alt.Color("level:N", scale=alt.Scale(domain=SEVERITY, range=SHADES)),
        tooltip=[alt.Tooltip("owner:N", title="Owner"), alt.Tooltip("level:N", title="Severity"),
                 alt.Tooltip("value:Q", title="EUR", format=",.0f")])
    labels = alt.Chart(totals).mark_text(align="left", dx=8, color=TEXT, fontSize=12).encode(
        y=y, x="value:Q", text=alt.Text("value:Q", format=",.0f"))
    return _style((bars + labels).properties(height=alt.Step(40)))


def _ranked(data: pd.DataFrame, label: str, value: str, color: str):
    order = data[label].tolist()
    top = max(data[value].max(), 1) * 1.15
    base = alt.Chart(data).encode(
        y=alt.Y(f"{label}:N", sort=order, title=None, axis=alt.Axis(labelLimit=220)),
        x=alt.X(f"{value}:Q", axis=None, scale=alt.Scale(domain=[0, top])))
    bars = base.mark_bar(size=12, color=color, cornerRadiusEnd=2)
    labels = base.mark_text(align="left", dx=8, color=TEXT, fontSize=12).encode(text=f"{value}:Q")
    return _style((bars + labels).properties(height=alt.Step(32)))


def issues(flags: pd.DataFrame):
    data = flags["issue"].value_counts().rename_axis("issue").reset_index(name="flags")
    data["issue"] = data["issue"].str.replace("_", " ").str.capitalize()
    return _ranked(data, "issue", "flags", ACCENT)


def top_accounts(scores: pd.DataFrame, n: int = 10):
    data = scores.sort_values(["points", "name"], ascending=[False, True]).head(n).copy()
    data["account"] = data["name"]
    repeated = data["account"].duplicated(keep=False)
    data.loc[repeated, "account"] += " (" + data.loc[repeated, "account_id"].astype(str) + ")"
    return _ranked(data[["account", "points"]], "account", "points", ACCENT)
