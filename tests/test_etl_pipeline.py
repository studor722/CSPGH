"""Tests for ETL raw provenance files, database load helpers, and mocked extractors."""

import json
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ImportLog, Observation, Sex
from etl import extract_owid, extract_who, extract_worldbank, import_runner
from etl.import_runner import (
    IndicatorSpec,
    SourceSpec,
    import_for_loaded_countries,
    import_worldbank_source,
    report_and_exit_on_failure,
)
from etl.step_result import StepResult, StepStatus
from etl.load import (
    get_or_create_indicator,
    get_or_create_source,
    log_import,
    upsert_countries,
    upsert_observations,
)
from etl.raw_files import read_source_url, save_raw


def test_raw_files_sidecar_round_trip_and_missing(tmp_path: Path):
    saved = save_raw(tmp_path, "sample.json", b"[]", "https://example.org/sample.json")
    assert saved.read_bytes() == b"[]"
    assert read_source_url(saved) == "https://example.org/sample.json"

    plain = tmp_path / "legacy.json"
    plain.write_text("[]", encoding="utf-8")
    assert read_source_url(plain) == str(plain)

    broken = tmp_path / "broken.json"
    broken.write_text("[]", encoding="utf-8")
    (tmp_path / "broken.json.source.json").write_text('{"bad": 1}', encoding="utf-8")
    with pytest.raises(ValueError):
        read_source_url(broken)


def test_load_helpers_upsert_into_postgres(db_session: Session):
    src_id = get_or_create_source(db_session, "TestSource", "https://example.org")
    assert get_or_create_source(db_session, "TestSource", "https://example.org") == src_id

    ind_id = get_or_create_indicator(db_session, "TEST_IND", "Test Ind", "units", src_id)
    assert get_or_create_indicator(db_session, "TEST_IND", "Test Ind", "units", src_id) == ind_id

    upsert_countries(db_session, pd.DataFrame())
    upsert_countries(
        db_session,
        pd.DataFrame(
            [
                {
                    "iso3": "ZZZ",
                    "iso2": "ZZ",
                    "name": "Zedland",
                    "region": "Test Region",
                    "income_group": "High income",
                }
            ]
        ),
    )

    assert upsert_observations(db_session, pd.DataFrame(), ind_id) == 0
    obs_df = pd.DataFrame(
        [
            {
                "country_iso3": "ZZZ",
                "indicator_code": "TEST_IND",
                "year": 2022,
                "sex": Sex.BOTH.value,
                "value": 42.5,
                "is_outlier": False,
            }
        ]
    )
    assert upsert_observations(db_session, obs_df, ind_id) == 1
    log_import(db_session, "TestSource", "TEST_IND", "https://example.org", 1)
    db_session.flush()

    obs = db_session.scalar(
        select(Observation).where(
            Observation.country_iso3 == "ZZZ",
            Observation.indicator_id == ind_id,
        )
    )
    assert obs is not None and float(obs.value) == pytest.approx(42.5)
    log_row = db_session.scalar(
        select(ImportLog).where(ImportLog.indicator_code == "TEST_IND")
    )
    assert log_row is not None and log_row.rows_loaded == 1


class _FakeResponse:
    def __init__(self, *, content: bytes = b"", json_data=None, url: str = "https://example.org"):
        self.content = content
        self._json = json_data
        self.url = url

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self._json


def test_extract_owid_full_and_year_subset(monkeypatch, tmp_path: Path):
    csv_bytes = b"entity,code,year,val\nRomania,ROU,2022,75.1\nRomania,ROU,2023,75.5\n"
    monkeypatch.setattr(
        extract_owid.requests,
        "get",
        lambda url, headers=None, timeout=None: _FakeResponse(content=csv_bytes, url=url),
    )

    full_path, _ = extract_owid.download_owid_chart("life-expectancy", output_dir=tmp_path)
    assert full_path.read_bytes() == csv_bytes

    sub_path, _ = extract_owid.download_owid_chart_for_year(
        "life-expectancy", 2023, output_dir=tmp_path
    )
    sub_text = sub_path.read_text(encoding="utf-8")
    assert "2023" in sub_text and "2022" not in sub_text


def test_extract_who_pagination_and_year(monkeypatch, tmp_path: Path):
    pages = iter(
        [
            _FakeResponse(
                json_data={"value": [{"SpatialDim": "ROU", "TimeDim": 2022, "NumericValue": 75.0}], "@odata.nextLink": "https://ghoapi.azureedge.net/api/next"},
                url="https://ghoapi.azureedge.net/api/WHOSIS_000001",
            ),
            _FakeResponse(
                json_data={"value": [{"SpatialDim": "FRA", "TimeDim": 2022, "NumericValue": 82.0}]},
                url="https://ghoapi.azureedge.net/api/next",
            ),
        ]
    )
    monkeypatch.setattr(extract_who.requests, "get", lambda *args, **kwargs: next(pages))

    path, _ = extract_who.download_who_indicator("WHOSIS_000001", output_dir=tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert len(rows) == 2

    monkeypatch.setattr(
        extract_who.requests,
        "get",
        lambda *args, **kwargs: _FakeResponse(json_data={"value": []}, url="https://ghoapi.azureedge.net/api/WHOSIS_000001"),
    )
    yr_path, _ = extract_who.download_who_indicator_for_year(
        "WHOSIS_000001", 2023, output_dir=tmp_path
    )
    assert json.loads(yr_path.read_text(encoding="utf-8")) == []


def test_extract_worldbank_pages_and_errors(monkeypatch, tmp_path: Path):
    def fake_get(url, params=None, timeout=None):
        page = params["page"]
        if page == 1:
            return _FakeResponse(json_data=[{"pages": 2}, [{"id": "ROU"}]])
        return _FakeResponse(json_data=[{"pages": 2}, [{"id": "FRA"}]])

    monkeypatch.setattr(extract_worldbank.requests, "get", fake_get)
    c_path, _ = extract_worldbank.download_worldbank_countries(output_dir=tmp_path)
    assert len(json.loads(c_path.read_text(encoding="utf-8"))) == 2

    ind_path, _ = extract_worldbank.download_worldbank_indicator(
        "NY.GDP.PCAP.CD", years="2020:2023", output_dir=tmp_path
    )
    assert ind_path.exists()

    yr_path, _ = extract_worldbank.download_worldbank_indicator_for_year(
        "NY.GDP.PCAP.CD", 2023, output_dir=tmp_path
    )
    assert yr_path.exists()

    monkeypatch.setattr(
        extract_worldbank.requests,
        "get",
        lambda *args, **kwargs: _FakeResponse(json_data=[{"message": [{"id": "120"}]}]),
    )
    with pytest.raises(extract_worldbank.WorldBankApiError):
        extract_worldbank.download_worldbank_countries(output_dir=tmp_path)


def test_import_runner_for_loaded_countries_and_worldbank(
    monkeypatch, db_session: Session, tmp_path: Path
):
    monkeypatch.setattr(import_runner, "get_engine", lambda: db_session.get_bind())
    db_session.commit()

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    src = SourceSpec(name="DemoSrc", url="https://example.org", raw_dir=raw_dir)
    ok_spec = IndicatorSpec(code="WHOSIS_000001", name="LE", unit="years", remote_id="WHOSIS_000001", raw_filename="ok.csv")
    missing_spec = IndicatorSpec(code="MISSING_IND", name="Miss", unit="u", remote_id="MISSING_IND", raw_filename="missing.csv")
    bad_spec = IndicatorSpec(code="BAD_IND", name="Bad", unit="u", remote_id="BAD_IND", raw_filename="bad.csv")

    (raw_dir / "ok.csv").write_text("x", encoding="utf-8")
    (raw_dir / "bad.csv").write_text("x", encoding="utf-8")

    def fake_transform(path: Path, code: str) -> pd.DataFrame:
        if path.name == "bad.csv":
            raise ValueError("corrupt file")
        return pd.DataFrame(
            [
                {
                    "country_iso3": "ROU",
                    "indicator_code": code,
                    "year": 2023,
                    "sex": "BTSX",
                    "value": 76.0,
                }
            ]
        )

    results = import_for_loaded_countries(
        src,
        (ok_spec, missing_spec, bad_spec),
        fake_transform,
        missing_countries_hint="load wb first",
    )
    assert [r.status for r in results] == [
        StepStatus.OK,
        StepStatus.SKIPPED,
        StepStatus.FAILED,
    ]

    wb_missing = import_worldbank_source(
        src,
        (ok_spec,),
        lambda p: pd.DataFrame(),
        fake_transform,
        countries_filename="no_countries.json",
    )
    assert wb_missing[0].status == StepStatus.FAILED

    (raw_dir / "countries.json").write_text("[]", encoding="utf-8")
    wb_ok = import_worldbank_source(
        src,
        (ok_spec,),
        lambda p: pd.DataFrame(
            [
                {
                    "iso3": "ROU",
                    "iso2": "RO",
                    "name": "Romania",
                    "region": "Europe & Central Asia",
                    "income_group": "High income",
                }
            ]
        ),
        fake_transform,
    )
    assert [r.status for r in wb_ok] == [StepStatus.OK, StepStatus.OK]

    report_and_exit_on_failure([StepResult("S", "x", StepStatus.OK, "ok")])
    with pytest.raises(SystemExit):
        report_and_exit_on_failure([StepResult("S", "x", StepStatus.FAILED, "boom")])
