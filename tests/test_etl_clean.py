"""Unit tests for ETL observation cleaning, bounds, deduplication, and IQR outliers."""

import pandas as pd
import pytest

from etl.clean import clean_observations

COUNTRIES = {"ROU", "FRA", "DEU", "USA"}


def observations(overrides: dict | None = None) -> pd.DataFrame:
    base = {
        "country_iso3": "ROU",
        "indicator_code": "WHOSIS_000001",
        "year": 2020,
        "sex": "SEX_BTSX",
        "value": 75.5,
    }
    if overrides:
        base.update(overrides)
    return pd.DataFrame([base])


def test_empty_input_returns_empty_dataframe():
    empty = pd.DataFrame(
        columns=["country_iso3", "indicator_code", "year", "sex", "value"]
    )
    result = clean_observations(empty, COUNTRIES)
    assert result.empty
    assert list(result.columns) == [
        "country_iso3",
        "indicator_code",
        "year",
        "sex",
        "value",
        "is_outlier",
    ]


@pytest.mark.parametrize(
    "row",
    [
        {"country_iso3": "WLD"},  # aggregate, not a country
        {"country_iso3": None},  # missing code
        {"value": "n/a"},  # non-numeric value
        {"year": None},  # missing year
        {"year": 2010.5},  # fractional year
        {"year": 1990},  # outside 2000-2024 window
        {"sex": "SEX_XYZ"},  # unknown sex code
        {"value": 0},  # life expectancy 0 is exclusive
        {"value": 130},  # above plausible bound 120
        {"indicator_code": "SH.IMM.MEAS", "value": 101},  # percentage > 100
        {"indicator_code": "NY.GDP.PCAP.CD", "value": 0},  # GDP 0 is exclusive
    ],
)
def test_implausible_rows_are_dropped(row: dict):
    assert clean_observations(observations(row), COUNTRIES).empty


def test_deduplication_keeps_last_and_iqr_flags_outliers():
    df = pd.DataFrame(
        [
            {"country_iso3": "ROU", "indicator_code": "WHOSIS_000001", "year": 2020, "sex": None, "value": 74.0},
            {"country_iso3": "ROU", "indicator_code": "WHOSIS_000001", "year": 2020, "sex": "BTSX", "value": 75.0},
            {"country_iso3": "FRA", "indicator_code": "WHOSIS_000001", "year": 2020, "sex": "BTSX", "value": 82.0},
            {"country_iso3": "DEU", "indicator_code": "WHOSIS_000001", "year": 2020, "sex": "BTSX", "value": 81.0},
            {"country_iso3": "USA", "indicator_code": "WHOSIS_000001", "year": 2020, "sex": "BTSX", "value": 10.0},
        ]
    )
    cleaned = clean_observations(df, COUNTRIES)
    assert len(cleaned) == 4
    rou = cleaned[cleaned["country_iso3"] == "ROU"].iloc[0]
    assert rou["value"] == 75.0
    assert rou["sex"] == "BTSX"
    usa = cleaned[cleaned["country_iso3"] == "USA"].iloc[0]
    assert bool(usa["is_outlier"]) is True
