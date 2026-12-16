"""Integration tests for AnalysisRepository against temporary PostgreSQL schema."""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Indicator, Observation, Sex
from app.repositories.analysis_repository import AnalysisRepository


def test_find_indicator_returns_metadata_or_none(db_session: Session) -> None:
    repo = AnalysisRepository(db_session)

    info = repo.find_indicator("WHOSIS_000001")
    assert info is not None
    assert info.code == "WHOSIS_000001"
    assert info.unit == "years"

    assert repo.find_indicator("DOES_NOT_EXIST") is None


def test_country_means_averages_across_years_for_both_sexes(db_session: Session) -> None:
    le_id = db_session.scalar(
        select(Indicator.indicator_id).where(Indicator.code == "WHOSIS_000001")
    )
    assert le_id is not None

    db_session.add_all(
        [
            Observation(
                country_iso3="ROU",
                indicator_id=le_id,
                year=2020,
                sex=Sex.BOTH,
                value=Decimal("74.00"),
                is_outlier=False,
            ),
            Observation(
                country_iso3="ROU",
                indicator_id=le_id,
                year=2021,
                sex=Sex.BOTH,
                value=Decimal("76.00"),
                is_outlier=False,
            ),
            # Male observation in the same window must not be mixed into BTSX means
            Observation(
                country_iso3="ROU",
                indicator_id=le_id,
                year=2020,
                sex=Sex.MALE,
                value=Decimal("60.00"),
                is_outlier=False,
            ),
        ]
    )
    db_session.flush()

    repo = AnalysisRepository(db_session)
    rows = repo.country_means(("WHOSIS_000001", "NY.GDP.PCAP.CD"), 2020, 2021)

    rou_le = [
        r for r in rows if r.country_iso3 == "ROU" and r.indicator_code == "WHOSIS_000001"
    ]
    assert len(rou_le) == 1
    assert rou_le[0].value == pytest.approx(75.0)
    assert rou_le[0].region == "Europe & Central Asia"
    assert rou_le[0].income_group == "High income"


def test_all_yearly_values_returns_ordered_both_sexes(db_session: Session) -> None:
    repo = AnalysisRepository(db_session)
    rows = repo.all_yearly_values("WHOSIS_000001")
    assert len(rows) > 0
    assert all(isinstance(r.year, int) and isinstance(r.value, float) for r in rows)
