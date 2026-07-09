"""Simple data manipulation functions"""

import pandas as pd


def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    df["cpc_before"] = df["cost_before"] / df["clicks_before"]
    df["cpc_after"] = df["cost_after"] / df["clicks_after"]
    df["cpc_delta"] = df["cpc_after"] - df["cpc_before"]
    df["cpc_perc_diff"] = (df["cpc_after"] / df["cpc_before"] - 1) * 100

    return df


def aggregate_data(df: pd.DataFrame, numeric_only: bool = False) -> pd.DataFrame:
    df_agg = pd.DataFrame(df.sum(numeric_only=numeric_only)).T
    df_agg["clicks_before"] = df_agg["clicks_before"].astype(int)
    df_agg["clicks_after"] = df_agg["clicks_after"].astype(int)

    return df_agg


def compute_rate_mix_effects(df: pd.DataFrame) -> pd.DataFrame:
    # Click share columns
    df["click_share_before"] = df["clicks_before"] / df["clicks_before"].sum()
    df["click_share_after"] = df["clicks_after"] / df["clicks_after"].sum()
    df["click_share_delta"] = df["click_share_after"] - df["click_share_before"]

    # Rate-mix effects columns
    df["rate_effect"] = df["click_share_after"] * df["cpc_delta"]
    df["mix_effect"] = df["click_share_delta"] * df["cpc_before"]
    df["total_effect"] = df["rate_effect"] + df["mix_effect"]

    # Percentual rate-mix effects columns
    total_cpc_before = df["cost_before"].sum() / df["clicks_before"].sum()
    df["rate_perc_effect"] = df["rate_effect"] / total_cpc_before * 100
    df["mix_perc_effect"] = df["mix_effect"] / total_cpc_before * 100
    df["total_perc_effect"] = df["rate_perc_effect"] + df["mix_perc_effect"]

    return df
