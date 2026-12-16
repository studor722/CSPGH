"""Data access repository for country-level statistical and ML analyses."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import CountryValue, IndicatorInfo, YearlyValue
from app.models import Country, Indicator, Observation, Sex


class AnalysisRepository:
    """Computes country-level indicator aggregations directly in PostgreSQL."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        """Look up indicator metadata by unique code, or return None."""
        row = self._session.execute(
            select(Indicator.code, Indicator.name, Indicator.unit).where(
                Indicator.code == code
            )
        ).first()
        if row is None:
            return None
        return IndicatorInfo(
            code=row.code,
            name=row.name,
            unit=row.unit or "",
        )

    def country_means(
        self,
        indicator_codes: Sequence[str],
        first_year: int,
        last_year: int,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[CountryValue]:
        """Return one mean value per sovereign country and indicator over [first_year, last_year]."""
        codes = tuple(dict.fromkeys(indicator_codes))
        if not codes:
            return []

        statement = (
            select(
                Country.iso3,
                Country.name,
                Country.region,
                Country.income_group,
                Indicator.code,
                func.avg(Observation.value).label("value"),
            )
            .join(Observation, Observation.country_iso3 == Country.iso3)
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code.in_(codes),
                Observation.year.between(first_year, last_year),
                Observation.sex == sex,
                Observation.value.is_not(None),
            )
            .group_by(
                Country.iso3,
                Country.name,
                Country.region,
                Country.income_group,
                Indicator.code,
            )
            .order_by(Country.name, Indicator.code)
        )
        rows = self._session.execute(statement).all()
        return [
            CountryValue(
                country_iso3=row.iso3,
                country_name=row.name,
                region=row.region,
                income_group=row.income_group,
                indicator_code=row.code,
                value=float(row.value),
            )
            for row in rows
        ]

    def all_yearly_values(
        self,
        indicator_code: str,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[YearlyValue]:
        """Return every yearly observation of one indicator across all countries."""
        statement = (
            select(
                Country.iso3,
                Country.name,
                Observation.year,
                Observation.value,
            )
            .join(Observation, Observation.country_iso3 == Country.iso3)
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code == indicator_code,
                Observation.sex == sex,
                Observation.value.is_not(None),
            )
            .order_by(Country.name, Observation.year)
        )
        rows = self._session.execute(statement).all()
        return [
            YearlyValue(
                country_iso3=row.iso3,
                country_name=row.name,
                year=int(row.year),
                value=float(row.value),
            )
            for row in rows
        ]
