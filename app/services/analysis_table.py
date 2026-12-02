"""Reshape long country-indicator rows into a wide analysis table."""

from collections.abc import Sequence

import numpy as np
import pandas as pd

from app.domain import CountryValue

LOG10_INDICATORS: frozenset[str] = frozenset({"NY.GDP.PCAP.CD"})
NO_REGION = "Other / Unclassified"
NO_INCOME_GROUP = "Unclassified"

_INDEX_COLUMNS = ["country_iso3", "country_name", "region", "income_group"]


def analysis_table(rows: Sequence[CountryValue]) -> pd.DataFrame:
    """Pivot long CountryValue rows into one row per country and one column per indicator.

    A country missing a value for an indicator receives NaN in that column.
    """
    if not rows:
        empty = pd.DataFrame(columns=_INDEX_COLUMNS)
        return empty.set_index(_INDEX_COLUMNS)

    long = pd.DataFrame(
        [
            (
                row.country_iso3,
                row.country_name,
                row.region,
                row.income_group,
                row.indicator_code,
                row.value,
            )
            for row in rows
        ],
        columns=[*_INDEX_COLUMNS, "indicator_code", "value"],
    )
    # pandas drops rows whose MultiIndex contains None, so fill missing groups first.
    long = long.fillna({"region": NO_REGION, "income_group": NO_INCOME_GROUP})
    return long.pivot(
        index=_INDEX_COLUMNS,
        columns="indicator_code",
        values="value",
    )


def log10(series: pd.Series) -> pd.Series:
    """Apply base-10 logarithm, turning non-positive values into NaN."""
    positive = series.where(series > 0)
    return np.log10(positive)
