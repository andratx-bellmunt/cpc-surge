"""Display tables utils."""

import pandas as pd
from IPython.display import HTML, display


def display_long_table(df: pd.DataFrame, format: str) -> None:
    """Display long tables in scrollable format"""
    assert format in ["jupyter", "html"], "Valid formats are 'jupyter' and 'html'"

    if format == "jupyter":
        tbl_style = "style='display:inline-block; max-height:300px; overflow-y:scroll;'"
        display(df.set_table_attributes(tbl_style))

    if format == "html":
        tbl_style = '<div style="overflow-y: auto; max-height: 300px;">{0}</div>'
        display(HTML(tbl_style.format(df.to_html())))


def display_mix_rate_effects(df: pd.DataFrame) -> None:
    """Create a long table with mix and rate effects"""
    default_fmt = "{:.2f}"
    overrides = {
        "click_share_before": "{:.6f}",
        "click_share_after": "{:.6f}",
        "click_share_delta": "{:.6f}",
        "rate_effect": "{:.6f}",
        "mix_effect": "{:.6f}",
        "total_effect": "{:.6f}",
        "rate_perc_effect": "{:.6f}",
        "mix_perc_effect": "{:.6f}",
        "total_perc_effect": "{:.6f}",
    }

    fmt = {col: overrides.get(col, default_fmt) for col in df.select_dtypes("float").columns}

    display_long_table(df.sort_values(by="total_effect", ascending=False).style.hide().format(fmt), format="html")
