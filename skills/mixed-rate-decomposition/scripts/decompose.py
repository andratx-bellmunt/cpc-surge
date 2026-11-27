#!/usr/bin/env python3
"""
Mixed-Rate Decomposition for Ratio Metrics (R = N / D) across Two Periods.

Supports both:
  1. Long-format datasets (segment column + period column + numerator + denominator)
  2. Wide-format datasets (segment column + paired before/after numerator & denominator columns)

Implements the centered decomposition convention defined in SKILL.md so that
existing, new (D_A == 0, D_B > 0), and churned (D_A > 0, D_B == 0) segments
reconcile identically to the total blended ratio change (Delta R = R_B - R_A).
"""

import argparse
from typing import Optional
import numpy as np
import pandas as pd


def wide_to_long(
    df: pd.DataFrame,
    segment_col: str,
    num_a_col: str,
    den_a_col: str,
    num_b_col: str,
    den_b_col: str,
    period_a_label: str = "before",
    period_b_label: str = "after",
) -> pd.DataFrame:
    """Reshape wide-format (*_before / *_after) columns into standard long format."""
    part_a = pd.DataFrame(
        {
            segment_col: df[segment_col],
            "__period__": str(period_a_label),
            "__num__": pd.to_numeric(df[num_a_col], errors="raise"),
            "__den__": pd.to_numeric(df[den_a_col], errors="raise"),
        }
    )
    part_b = pd.DataFrame(
        {
            segment_col: df[segment_col],
            "__period__": str(period_b_label),
            "__num__": pd.to_numeric(df[num_b_col], errors="raise"),
            "__den__": pd.to_numeric(df[den_b_col], errors="raise"),
        }
    )
    return pd.concat([part_a, part_b], ignore_index=True)


def decompose_mixed_rate(
    df: pd.DataFrame,
    segment_col: str,
    period_col: Optional[str] = None,
    period_a: str = "before",
    period_b: str = "after",
    num_col: Optional[str] = None,
    den_col: Optional[str] = None,
    num_a_col: Optional[str] = None,
    den_a_col: Optional[str] = None,
    num_b_col: Optional[str] = None,
    den_b_col: Optional[str] = None,
    multiplier: float = 1.0,
    kitagawa_split: bool = False,
    top_n: int = 10,
) -> dict:
    """
    Compute mixed-rate decomposition between baseline (Period A) and comparison (Period B).

    Accepts either long-format arguments (period_col, num_col, den_col) or
    wide-format arguments (num_a_col, den_a_col, num_b_col, den_b_col).
    """
    is_wide = all(c is not None for c in [num_a_col, den_a_col, num_b_col, den_b_col])
    is_long = all(c is not None for c in [period_col, num_col, den_col])

    if not is_wide and not is_long:
        raise ValueError(
            "Provide either long-format columns (period_col, num_col, den_col) "
            "or wide-format columns (num_a_col, den_a_col, num_b_col, den_b_col)."
        )

    if is_wide:
        df_work = wide_to_long(
            df=df,
            segment_col=segment_col,
            num_a_col=num_a_col,
            den_a_col=den_a_col,
            num_b_col=num_b_col,
            den_b_col=den_b_col,
            period_a_label=period_a,
            period_b_label=period_b,
        )
        p_col, n_col, d_col = "__period__", "__num__", "__den__"
    else:
        df_work = df[df[period_col].astype(str).isin([str(period_a), str(period_b)])].copy()
        if df_work.empty:
            raise ValueError(f"No rows found matching periods '{period_a}' or '{period_b}'.")
        p_col, n_col, d_col = period_col, num_col, den_col

    df_work[p_col] = df_work[p_col].astype(str)
    df_work[segment_col] = df_work[segment_col].fillna("(Unassigned)").astype(str)
    df_work[n_col] = pd.to_numeric(df_work[n_col], errors="raise") * multiplier
    df_work[d_col] = pd.to_numeric(df_work[d_col], errors="raise")

    if (df_work[d_col] < 0).any():
        raise ValueError(
            f"Negative values found in denominator column. Clean data before running."
        )

    # Aggregate raw volumes by (segment, period)
    agg = df_work.groupby([segment_col, p_col], as_index=False)[[n_col, d_col]].sum()

    df_a = agg[agg[p_col] == str(period_a)].set_index(segment_col)[[n_col, d_col]]
    df_b = agg[agg[p_col] == str(period_b)].set_index(segment_col)[[n_col, d_col]]

    if df_a.empty or df_b.empty:
        raise ValueError("Both Period A and Period B must contain at least one row.")

    merged = df_a.join(df_b, lsuffix="_a", rsuffix="_b", how="outer").fillna(0.0)

    n_a_tot = merged[f"{n_col}_a"].sum()
    d_a_tot = merged[f"{d_col}_a"].sum()
    n_b_tot = merged[f"{n_col}_b"].sum()
    d_b_tot = merged[f"{d_col}_b"].sum()

    if d_a_tot == 0 or d_b_tot == 0:
        raise ValueError("Total portfolio denominator cannot be zero in Period A or Period B.")

    r_a = n_a_tot / d_a_tot
    r_b = n_b_tot / d_b_tot
    delta_r = r_b - r_a

    merged["w_a"] = merged[f"{d_col}_a"] / d_a_tot
    merged["w_b"] = merged[f"{d_col}_b"] / d_b_tot

    merged["r_a"] = np.where(
        merged[f"{d_col}_a"] > 0,
        merged[f"{n_col}_a"] / merged[f"{d_col}_a"],
        np.nan,
    )
    merged["r_b"] = np.where(
        merged[f"{d_col}_b"] > 0,
        merged[f"{n_col}_b"] / merged[f"{d_col}_b"],
        np.nan,
    )

    def classify_status(row):
        da, db = row[f"{d_col}_a"], row[f"{d_col}_b"]
        if da > 0 and db > 0:
            return "Active"
        elif da == 0 and db > 0:
            return "New"
        elif da > 0 and db == 0:
            return "Churned"
        return "Zero-Volume"

    merged["status"] = merged.apply(classify_status, axis=1)

    rate_effects = []
    mix_effects = []
    interaction_effects = []

    for _, row in merged.iterrows():
        status = row["status"]
        wa, wb = row["w_a"], row["w_b"]
        ra_i, rb_i = row["r_a"], row["r_b"]

        if status == "Active":
            rate_eff = wa * (rb_i - ra_i)
            mix_eff = (wb - wa) * (ra_i - r_a)
            int_eff = (wb - wa) * (rb_i - ra_i)
        elif status == "New":
            rate_eff = 0.0
            mix_eff = wb * (rb_i - r_a)
            int_eff = 0.0
        elif status == "Churned":
            rate_eff = 0.0
            mix_eff = -wa * (ra_i - r_a)
            int_eff = 0.0
        else:
            rate_eff, mix_eff, int_eff = 0.0, 0.0, 0.0

        if kitagawa_split:
            rate_eff += 0.5 * int_eff
            mix_eff += 0.5 * int_eff
            int_eff = 0.0

        rate_effects.append(rate_eff)
        mix_effects.append(mix_eff)
        interaction_effects.append(int_eff)

    merged["rate_effect"] = rate_effects
    merged["mix_effect"] = mix_effects
    merged["interaction_effect"] = interaction_effects
    merged["total_impact"] = (
        merged["rate_effect"] + merged["mix_effect"] + merged["interaction_effect"]
    )
    merged["abs_impact"] = merged["total_impact"].abs()
    merged["share_of_delta_pct"] = np.where(
        abs(delta_r) > 1e-12,
        merged["total_impact"] / delta_r * 100.0,
        np.nan,
    )

    tot_rate = merged["rate_effect"].sum()
    tot_mix = merged["mix_effect"].sum()
    tot_int = merged["interaction_effect"].sum()
    reconciled_delta = tot_rate + tot_mix + tot_int

    if abs(reconciled_delta - delta_r) > 1e-8:
        raise RuntimeError(
            f"Reconciliation mismatch: sum of effects ({reconciled_delta}) != delta_r ({delta_r})"
        )

    # Strict Simpson's paradox & counter-trend checks
    active = merged[merged["status"] == "Active"]
    simpsons_paradox = False
    if not active.empty and delta_r != 0:
        seg_deltas = active["r_b"] - active["r_a"]
        if delta_r > 0 and (seg_deltas <= 0).all():
            simpsons_paradox = True
        elif delta_r < 0 and (seg_deltas >= 0).all():
            simpsons_paradox = True

    counter_trend_rate = (
        (delta_r > 0 and tot_rate < 0) or (delta_r < 0 and tot_rate > 0)
    )

    def pct_share(val: float) -> Optional[float]:
        return (val / delta_r * 100.0) if abs(delta_r) > 1e-12 else np.nan

    reconciliation_rows = [
        {
            "Component": f"Period A Blended Ratio ({period_a})",
            "Value": r_a,
            "Share_of_Delta_Pct": np.nan,
            "Notes": f"N_A={n_a_tot:,.2f}, D_A={d_a_tot:,.2f}",
        },
        {
            "Component": "Rate Effect (Within-Segment)",
            "Value": tot_rate,
            "Share_of_Delta_Pct": pct_share(tot_rate),
            "Notes": "Segment rate shifts at baseline weights",
        },
        {
            "Component": "Mix Effect (Volume Allocation)",
            "Value": tot_mix,
            "Share_of_Delta_Pct": pct_share(tot_mix),
            "Notes": "Denominator share shifts across segments",
        },
    ]
    if not kitagawa_split:
        reconciliation_rows.append(
            {
                "Component": "Interaction Effect (Joint Shift)",
                "Value": tot_int,
                "Share_of_Delta_Pct": pct_share(tot_int),
                "Notes": "Simultaneous mix and rate changes",
            }
        )
    reconciliation_rows.extend(
        [
            {
                "Component": "Total Delta R (R_B - R_A)",
                "Value": delta_r,
                "Share_of_Delta_Pct": 100.0 if abs(delta_r) > 1e-12 else np.nan,
                "Notes": f"Relative change: {(delta_r / r_a * 100.0) if r_a != 0 else np.nan:+.2f}%",
            },
            {
                "Component": f"Period B Blended Ratio ({period_b})",
                "Value": r_b,
                "Share_of_Delta_Pct": np.nan,
                "Notes": f"N_B={n_b_tot:,.2f}, D_B={d_b_tot:,.2f}",
            },
        ]
    )

    reconciliation_df = pd.DataFrame(reconciliation_rows)

    drivers_df = (
        merged.sort_values("abs_impact", ascending=False)
        .reset_index()
        .rename(columns={segment_col: "Segment"})
    )
    top_drivers_df = drivers_df.head(top_n).copy()

    # Concentration summary for long-tail datasets
    total_abs_impact = drivers_df["abs_impact"].sum()
    top_abs_impact = top_drivers_df["abs_impact"].sum()
    top_n_abs_share_pct = (
        (top_abs_impact / total_abs_impact * 100.0) if total_abs_impact > 0 else np.nan
    )
    top_n_net_share_pct = (
        (top_drivers_df["total_impact"].sum() / delta_r * 100.0)
        if abs(delta_r) > 1e-12
        else np.nan
    )

    return {
        "r_a": r_a,
        "r_b": r_b,
        "delta_r": delta_r,
        "rel_change_pct": (delta_r / r_a * 100.0) if r_a != 0 else np.nan,
        "n_segments": len(drivers_df),
        "simpsons_paradox": simpsons_paradox,
        "counter_trend_rate": counter_trend_rate,
        "top_n": min(top_n, len(drivers_df)),
        "top_n_abs_share_pct": top_n_abs_share_pct,
        "top_n_net_share_pct": top_n_net_share_pct,
        "reconciliation": reconciliation_df,
        "drivers": drivers_df,
        "top_drivers": top_drivers_df,
    }


def format_markdown_report(result: dict, decimals: int = 4) -> str:
    """Format decomposition tables and diagnostics as clean Markdown."""
    rec = result["reconciliation"].copy()
    rec["Value"] = rec["Value"].map(lambda x: f"{x:,.{decimals}f}")
    rec["Share_of_Delta_Pct"] = rec["Share_of_Delta_Pct"].map(
        lambda x: f"{x:+.1f}%" if pd.notna(x) else "—"
    )

    drv = result["top_drivers"].copy()
    display_cols = pd.DataFrame(
        {
            "Segment": drv["Segment"],
            "Status": drv["status"],
            "Share A -> B": drv.apply(
                lambda r: f"{r['w_a']*100:.2f}% -> {r['w_b']*100:.2f}%", axis=1
            ),
            "Rate A -> B": drv.apply(
                lambda r: (
                    f"{r['r_a']:,.{decimals}f}" if pd.notna(r["r_a"]) else "—"
                )
                + " -> "
                + (
                    f"{r['r_b']:,.{decimals}f}" if pd.notna(r["r_b"]) else "—"
                ),
                axis=1,
            ),
            "Rate Effect": drv["rate_effect"].map(lambda x: f"{x:+,.{decimals}f}"),
            "Mix Effect": drv["mix_effect"].map(lambda x: f"{x:+,.{decimals}f}"),
            "Interaction": drv["interaction_effect"].map(lambda x: f"{x:+,.{decimals}f}"),
            "Total Impact": drv["total_impact"].map(lambda x: f"{x:+,.{decimals}f}"),
            "Share of Delta": drv["share_of_delta_pct"].map(
                lambda x: f"{x:+.1f}%" if pd.notna(x) else "—"
            ),
        }
    )

    lines = []
    if result["simpsons_paradox"]:
        lines.append(
            "> **Strict Simpson's Paradox Detected:** Blended ratio moved in the opposite direction of every active individual segment.\n"
        )
    elif result["counter_trend_rate"]:
        lines.append(
            "> **Mix-Driven Counter-Trend Detected:** Blended ratio moved in the opposite direction of the portfolio-wide Rate Effect due to volume mix shifts.\n"
        )

    lines.extend(
        [
            "### Decomposition Reconciliation",
            rec.to_markdown(index=False),
            "",
            f"### Top {result['top_n']} Segment Drivers (out of {result['n_segments']:,} total segments)",
            f"*Concentration: Top {result['top_n']} segments account for **{result['top_n_abs_share_pct']:.1f}%** of gross absolute impact and **{result['top_n_net_share_pct']:+.1f}%** of net $\\Delta R$.*",
            "",
            display_cols.to_markdown(index=False),
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Mixed-Rate Decomposition for Ratio Metrics (R = N / D)"
    )
    parser.add_argument("--csv", required=True, help="Path to input CSV file")
    parser.add_argument("--segment", required=True, help="Segment column name")

    # Long-format options
    parser.add_argument("--period", default=None, help="Period column name (long format)")
    parser.add_argument("--numerator", default=None, help="Numerator column (long format)")
    parser.add_argument("--denominator", default=None, help="Denominator column (long format)")

    # Wide-format options
    parser.add_argument("--num-a", default=None, help="Period A numerator column (wide format)")
    parser.add_argument("--den-a", default=None, help="Period A denominator column (wide format)")
    parser.add_argument("--num-b", default=None, help="Period B numerator column (wide format)")
    parser.add_argument("--den-b", default=None, help="Period B denominator column (wide format)")

    # Period labels
    parser.add_argument("--period-a", default="before", help="Baseline period value/label")
    parser.add_argument("--period-b", default="after", help="Comparison period value/label")

    # Calculation & formatting options
    parser.add_argument(
        "--multiplier",
        type=float,
        default=1.0,
        help="Optional scale multiplier (e.g. 1000 for CPM, 100 for %)",
    )
    parser.add_argument(
        "--kitagawa",
        action="store_true",
        help="Split interaction effect 50/50 between Rate and Mix",
    )
    parser.add_argument(
        "--top-n", type=int, default=10, help="Number of top segment drivers to display"
    )
    parser.add_argument(
        "--decimals", type=int, default=4, help="Decimal places for ratio formatting"
    )
    parser.add_argument(
        "--out-csv",
        default=None,
        help="Optional path to export full segment-level decomposition CSV",
    )

    args = parser.parse_args()
    df = pd.read_csv(args.csv)

    res = decompose_mixed_rate(
        df=df,
        segment_col=args.segment,
        period_col=args.period,
        period_a=args.period_a,
        period_b=args.period_b,
        num_col=args.numerator,
        den_col=args.denominator,
        num_a_col=args.num_a,
        den_a_col=args.den_a,
        num_b_col=args.num_b,
        den_b_col=args.den_b,
        multiplier=args.multiplier,
        kitagawa_split=args.kitagawa,
        top_n=args.top_n,
    )

    print(format_markdown_report(res, decimals=args.decimals))

    if args.out_csv:
        res["drivers"].to_csv(args.out_csv, index=False)
        print(f"\nExported full segment decomposition to: {args.out_csv}")


if __name__ == "__main__":
    main()
