"""Synthetic multi-country yearly panel data for database-free forecast tests."""

from app.domain import IndicatorInfo, YearlyValue

N_COUNTRIES = 60
FIRST_YEAR = 1995
LAST_YEAR = 2023
LAGS = 3
FIRST_COMPLETE_YEAR = FIRST_YEAR + LAGS  # 1998
GAP_COUNTRY = "C01"
GAP_YEAR = 2010
# Dropping GAP_YEAR removes that row as target plus LAGS following rows whose lags need GAP_YEAR.
ROWS_LOST_TO_THE_GAP = 1 + LAGS


def synthetic_yearly_values() -> list[YearlyValue]:
    """Generate 60 synthetic countries over 1995-2023 with one intentional year gap."""
    rows: list[YearlyValue] = []
    for idx in range(1, N_COUNTRIES + 1):
        iso3 = f"C{idx:02d}"
        name = f"Country {idx:02d}"
        base = 60.0 + (idx % 20) * 1.1
        slope = 0.25 + (idx % 5) * 0.04
        for year in range(FIRST_YEAR, LAST_YEAR + 1):
            if iso3 == GAP_COUNTRY and year == GAP_YEAR:
                continue
            noise = ((idx * 7 + year * 3) % 5 - 2) * 0.05
            value = base + slope * (year - FIRST_YEAR) + noise
            rows.append(
                YearlyValue(
                    country_iso3=iso3,
                    country_name=name,
                    year=year,
                    value=round(value, 4),
                )
            )
    return rows


class FakeYearlyRepository:
    """In-memory AnalysisRepository stand-in for forecast service tests."""

    def __init__(self, values: list[YearlyValue] | None = None) -> None:
        self._values = values if values is not None else synthetic_yearly_values()

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        if code == "OWID_LIFE_EXPECTANCY":
            return IndicatorInfo(
                code="OWID_LIFE_EXPECTANCY",
                name="Life expectancy",
                unit="years",
            )
        return None

    def all_yearly_values(self, indicator_code: str, *, sex=None) -> list[YearlyValue]:
        if indicator_code != "OWID_LIFE_EXPECTANCY":
            return []
        return list(self._values)
