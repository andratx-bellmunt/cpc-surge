"""Plotting functions supporting CPC surge notebook."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go


def plot_cpc_comparison(df: pd.DataFrame) -> None:
    """Compares CPC before and after."""
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["cpc_before"],
            y=df["cpc_after"],
            mode="markers",
            marker_size=df["clicks_after"].apply(lambda x: 2 * np.log(x)),
            marker_color="#009AD7",
            text=df["campaign_id"],
            name="CPC before/after",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[0, 80],
            y=[0, 80],
            mode="lines",
            line=dict(color="red", dash="dash", width=1),
            name="Same CPC before/after",
        )
    )

    fig.update_layout(
        title="CPC comparison",
        width=600,
        height=600,
        xaxis_title="CPC before",
        yaxis_title="CPC after",
        yaxis_scaleanchor="x",
        yaxis_scaleratio=1,
        template="plotly_dark",
    )

    fig.show()


def plot_rate_mix_effect_comparison(df: pd.DataFrame) -> None:
    """Compares Rate vs Mix effects in CPC change."""
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["rate_effect"],
            y=df["mix_effect"],
            mode="markers",
            marker_size=4,
            marker_color="#009AD7",
            text=df["campaign_id"],
            name="Rate-mix effect",
        )
    )

    for i in range(-1, 6):
        fig.add_trace(
            go.Scatter(
                x=[-0.02, 0.02],
                y=[0.01 * i + 0.02, 0.01 * i - 0.02],
                mode="lines",
                line=dict(color="red", dash="dash", width=1),
                name="Total effect level",
                showlegend=i == -1,
            )
        )

        fig.add_annotation(
            x=0.02, y=0.01 * i - 0.02, text=f"{round(0.01 * i, 2)}", xshift=20, font=dict(color="red"), showarrow=False
        )

    fig.update_layout(
        title="Rate vs Mix effect on CPC change",
        width=600,
        height=600,
        xaxis_title="Rate effect",
        yaxis_title="Mix effect",
        # yaxis_scaleanchor="x",
        # yaxis_scaleratio=1,
        xaxis_range=[-0.021, 0.021],
        # showlegend=False,
        template="plotly_dark",
    )

    fig.show()


def plot_rate_effect_factors(df: pd.DataFrame) -> None:
    """Compare rate effect factors: CPC delta vs Click share after."""
    max_abs = np.abs(df["rate_effect"]).max()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["cpc_delta"],
            y=df["click_share_after"],
            mode="markers",
            marker=dict(
                size=5,
                color=df["rate_effect"],
                colorscale="RdBu_r",
                cmin=-max_abs,
                cmax=max_abs,
                colorbar=dict(title="Rate effect"),
            ),
            text=df.apply(lambda row: f"{row['campaign_id']} rate effect = {round(row['rate_effect'], 6)}", axis=1),
        )
    )

    fig.update_layout(
        title="Rate effect factors",
        width=600,
        height=600,
        xaxis_title="CPC delta",
        yaxis_title="Click share after",
        showlegend=False,
        template="plotly_dark",
    )

    fig.show()


def plot_mix_effect_factors(df: pd.DataFrame) -> None:
    """Compare mix effect factors: Click share delta vs CPC before."""
    max_abs = np.abs(df["mix_effect"]).max()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["click_share_delta"],
            y=df["cpc_before"],
            mode="markers",
            marker=dict(
                size=5,
                color=df["mix_effect"],
                colorscale="RdBu_r",
                cmin=-max_abs,
                cmax=max_abs,
                colorbar=dict(title="Mix effect"),
            ),
            text=df.apply(lambda row: f"{row['campaign_id']} mix effect = {round(row['mix_effect'], 6)}", axis=1),
        )
    )

    fig.update_layout(
        title="Mix effect factors",
        width=600,
        height=600,
        xaxis_title="Click share delta",
        yaxis_title="CPC before",
        showlegend=False,
        template="plotly_dark",
    )

    fig.show()
