"""Unit tests for WHO, World Bank, and OWID ETL transformers and JSON helpers."""

import json
from pathlib import Path

import pandas as pd
import pytest

from etl.json_types import read_json_records, require_keys
from etl.transform_owid import transform_owid_chart, transform_owid_chart_file
from etl.transform_who import transform_who_file, transform_who_rows
from etl.transform_worldbank import (
    transform_worldbank_country_file,
    transform_worldbank_country_records,
    transform_worldbank_indicator_file,
    transform_worldbank_indicator_records,
)


def test_json_types_helpers(tmp_path: Path):
    good = tmp_path / "good.json"
    good.write_text(json.dumps([{"a": 1}]), encoding="utf-8")
    assert read_json_records(good) == [{"a": 1}]

    bad_list = tmp_path / "bad_list.json"
    bad_list.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
    with pytest.raises(ValueError):
        read_json_records(bad_list)

    bad_item = tmp_path / "bad_item.json"
    bad_item.write_text(json.dumps([123]), encoding="utf-8")
    with pytest.raises(ValueError):
        read_json_records(bad_item)

    with pytest.raises(ValueError):
        require_keys({"a": 1}, ("a", "b"), "test")


def test_transform_who_rows_and_file(tmp_path: Path):
    assert transform_who_rows([], "WHOSIS_000001").empty

    rows = [
        {"SpatialDim": "ROU", "TimeDim": 2021, "NumericValue": 72.9, "Dim1": "SEX_BTSX", "Dim1Type": "SEX"},
        {"SpatialDim": "ROU", "TimeDim": 2021, "NumericValue": 10.0, "Dim1": "AGE_0", "Dim1Type": "AGEGROUP"},
    ]
    df = transform_who_rows(rows, "WHOSIS_000001")
    assert len(df) == 1
    assert df.iloc[0]["sex"] == "SEX_BTSX"

    no_dim = transform_who_rows(
        [{"SpatialDim": "FRA", "TimeDim": 2022, "NumericValue": 82.5}],
        "WHOSIS_000001",
    )
    assert no_dim.iloc[0]["sex"] is None

    path = tmp_path / "who.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    assert len(transform_who_file(path, "WHOSIS_000001")) == 1


def test_transform_worldbank_indicators_and_countries(tmp_path: Path):
    assert transform_worldbank_indicator_records([], "NY.GDP.PCAP.CD").empty
    assert transform_worldbank_country_records([]).empty

    ind_rows = [{"countryiso3code": "ROU", "date": "2022", "value": 15000.0}]
    ind_path = tmp_path / "wb_ind.json"
    ind_path.write_text(json.dumps(ind_rows), encoding="utf-8")
    ind_df = transform_worldbank_indicator_file(ind_path, "NY.GDP.PCAP.CD")
    assert len(ind_df) == 1
    assert ind_df.iloc[0]["country_iso3"] == "ROU"

    country_rows = [
        {
            "id": "ROU",
            "iso2Code": "RO",
            "name": "Romania",
            "region": {"value": "Europe & Central Asia"},
            "incomeLevel": {"value": "High income"},
        },
        {
            "id": "WLD",
            "iso2Code": "1W",
            "name": "World",
            "region": {"value": "Aggregates"},
            "incomeLevel": {"value": "Aggregates"},
        },
    ]
    c_path = tmp_path / "wb_countries.json"
    c_path.write_text(json.dumps(country_rows), encoding="utf-8")
    c_df = transform_worldbank_country_file(c_path)
    assert list(c_df["iso3"]) == ["ROU"]

    with pytest.raises(ValueError):
        transform_worldbank_country_records(
            [{"id": 123, "iso2Code": "RO", "name": "Romania", "region": {"value": "X"}, "incomeLevel": {"value": "Y"}}]
        )
    with pytest.raises(ValueError):
        transform_worldbank_country_records(
            [{"id": "ROU", "iso2Code": "RO", "name": "Romania", "region": "bad", "incomeLevel": {"value": "Y"}}]
        )


def test_transform_owid_chart_and_file(tmp_path: Path):
    assert transform_owid_chart(pd.DataFrame(), "OWID_LIFE_EXPECTANCY").empty

    df = pd.DataFrame(
        [{"entity": "Romania", "code": "ROU", "year": 2022, "life_expectancy": 75.3}]
    )
    out = transform_owid_chart(df, "OWID_LIFE_EXPECTANCY")
    assert len(out) == 1
    assert out.iloc[0]["value"] == 75.3

    csv_path = tmp_path / "owid.csv"
    df.to_csv(csv_path, index=False)
    assert len(transform_owid_chart_file(csv_path, "OWID_LIFE_EXPECTANCY")) == 1

    with pytest.raises(ValueError):
        transform_owid_chart(pd.DataFrame([{"entity": "ROU", "year": 2022}]), "X")
