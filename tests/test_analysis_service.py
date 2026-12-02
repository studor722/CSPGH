"""Unit tests for analysis_table and AnalysisService.relationship()."""

from collections.abc import Sequence

import numpy as np
import pytest

from app.domain import CountryValue, GroupComparisonQuery, IndicatorInfo, RelationshipQuery
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.models import Sex
from app.services.analysis_service import AnalysisService
from app.services.analysis_table import NO_INCOME_GROUP, NO_REGION, analysis_table, log10


class FakeAnalysisRepository:
    """In-memory fake repository returning synthetic country means."""

    def __init__(
        self,
        rows: Sequence[CountryValue],
        indicators: dict[str, IndicatorInfo] | None = None,
    ) -> None:
        self._rows = list(rows)
        if indicators is not None:
            self._indicators = indicators
        else:
            codes = {row.indicator_code for row in rows}
            self._indicators = {
                code: IndicatorInfo(code=code, name=code, unit="unit")
                for code in codes
            }

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        return self._indicators.get(code)

    def country_means(
        self,
        indicator_codes: Sequence[str],
        first_year: int,
        last_year: int,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[CountryValue]:
        wanted = set(indicator_codes)
        return [row for row in self._rows if row.indicator_code in wanted]


def test_analysis_table_pivots_and_preserves_missing_groups() -> None:
    rows = [
        CountryValue("ROU", "Romania", "Europe", "High income", "X", 10.0),
        CountryValue("ROU", "Romania", "Europe", "High income", "Y", 75.0),
        CountryValue("XXX", "NoRegionLand", None, None, "X", 20.0),
    ]
    wide = analysis_table(rows)

    assert len(wide) == 2
    assert ("XXX", "NoRegionLand", NO_REGION, NO_INCOME_GROUP) in wide.index
    assert np.isnan(wide.loc[("XXX", "NoRegionLand", NO_REGION, NO_INCOME_GROUP), "Y"])


def test_log10_handles_non_positive_values_as_nan() -> None:
    rows = [
        CountryValue("A", "A", "R", "I", "NY.GDP.PCAP.CD", 100.0),
        CountryValue("B", "B", "R", "I", "NY.GDP.PCAP.CD", 10000.0),
        CountryValue("C", "C", "R", "I", "NY.GDP.PCAP.CD", 0.0),
    ]
    wide = analysis_table(rows)
    transformed = log10(wide["NY.GDP.PCAP.CD"])

    assert transformed.iloc[0] == pytest.approx(2.0)
    assert transformed.iloc[1] == pytest.approx(4.0)
    assert np.isnan(transformed.iloc[2])


def test_relationship_recovers_known_linear_slope() -> None:
    rows: list[CountryValue] = []
    for i in range(1, 21):
        x = float(i)
        y = 50.0 + 1.5 * x + ((i % 3) - 1) * 0.05
        rows.extend(
            [
                CountryValue(f"C{i:02d}", f"Country {i}", "Region A", "High", "X", x),
                CountryValue(f"C{i:02d}", f"Country {i}", "Region A", "High", "Y", y),
            ]
        )

    service = AnalysisService(FakeAnalysisRepository(rows))
    result = service.relationship(RelationshipQuery("X", "Y", 2015, 2019))

    assert result.n == 20
    assert result.pearson_r > 0.99
    assert result.spearman_rho > 0.99
    assert result.slope.value == pytest.approx(1.5, abs=0.05)
    assert result.slope.ci_low < result.slope.value < result.slope.ci_high
    assert result.controlled_slope is None


def test_control_removes_confounded_slope() -> None:
    # y depends only on z; x also follows z -> simple slope is large, controlled slope ~ 0.
    rows: list[CountryValue] = []
    for i in range(30):
        z = i / 3.0
        rows.extend(
            [
                CountryValue(f"C{i:02d}", f"Country {i}", "R", "I", "X", z + (i % 3) * 0.5),
                CountryValue(
                    f"C{i:02d}", f"Country {i}", "R", "I", "Y", 2.0 * z + ((i * 7) % 5) * 0.1
                ),
                CountryValue(f"C{i:02d}", f"Country {i}", "R", "I", "Z", z),
            ]
        )

    service = AnalysisService(FakeAnalysisRepository(rows))
    result = service.relationship(RelationshipQuery("X", "Y", 2015, 2019, control_code="Z"))

    assert result.slope.value > 1.5
    assert result.controlled_slope is not None
    assert abs(result.controlled_slope.value) < 0.2


def test_relationship_applies_log10_to_gdp() -> None:
    rows: list[CountryValue] = []
    for i in range(1, 16):
        gdp = 10.0 ** (2.0 + i * 0.2)
        y = 40.0 + 10.0 * np.log10(gdp)
        rows.extend(
            [
                CountryValue(f"C{i:02d}", f"Country {i}", "R", "I", "NY.GDP.PCAP.CD", gdp),
                CountryValue(f"C{i:02d}", f"Country {i}", "R", "I", "Y", y),
            ]
        )

    service = AnalysisService(FakeAnalysisRepository(rows))
    result = service.relationship(RelationshipQuery("NY.GDP.PCAP.CD", "Y", 2015, 2019))

    assert result.x_log10 is True
    assert result.y_log10 is False
    assert result.slope.value == pytest.approx(10.0, abs=1e-6)


def test_relationship_validation_errors() -> None:
    rows = [
        CountryValue(f"C{i}", f"Country {i}", "R", "I", "X", float(i))
        for i in range(3)
    ] + [
        CountryValue(f"C{i}", f"Country {i}", "R", "I", "Y", float(i * 2))
        for i in range(3)
    ]
    service = AnalysisService(FakeAnalysisRepository(rows))

    with pytest.raises(UnknownIndicatorError):
        service.relationship(RelationshipQuery("UNKNOWN", "Y", 2015, 2019))

    with pytest.raises(InvalidQueryError, match="different"):
        service.relationship(RelationshipQuery("X", "X", 2015, 2019))

    with pytest.raises(InvalidQueryError, match="control"):
        service.relationship(RelationshipQuery("X", "Y", 2015, 2019, control_code="X"))

    with pytest.raises(InvalidQueryError, match="after"):
        service.relationship(RelationshipQuery("X", "Y", 2020, 2015))

    with pytest.raises(InvalidQueryError, match="At least"):
        service.relationship(RelationshipQuery("X", "Y", 2015, 2019))


def _group_values(group: str, values: list[float], *, by: str = "income_group") -> list[CountryValue]:
    return [
        CountryValue(
            country_iso3=f"{group[:2].upper()}{idx}",
            country_name=f"{group} {idx}",
            region=group if by == "region" else "Region",
            income_group=group if by == "income_group" else "High income",
            indicator_code="LE",
            value=val,
        )
        for idx, val in enumerate(values)
    ]


def test_compare_two_clearly_different_groups_uses_mann_whitney() -> None:
    means = _group_values("High income", [80, 81, 82, 83, 84]) + _group_values(
        "Low income", [60, 61, 62, 63, 64]
    )
    service = AnalysisService(FakeAnalysisRepository(means))
    result = service.compare_groups(
        GroupComparisonQuery("LE", "income_group", ("High income", "Low income"), 2015, 2019)
    )

    assert result.test.name == "Mann-Whitney U"
    assert result.test.p_value < 0.05
    high = result.groups[0]
    assert (high.group, high.n, high.mean, high.median) == ("High income", 5, 82.0, 82.0)


def test_compare_three_groups_uses_kruskal_wallis() -> None:
    means = (
        _group_values("High income", [80, 81, 82, 83])
        + _group_values("Upper middle income", [72, 73, 74, 75])
        + _group_values("Low income", [58, 59, 60, 61])
    )
    service = AnalysisService(FakeAnalysisRepository(means))
    result = service.compare_groups(
        GroupComparisonQuery("LE", "income_group", (), 2015, 2019)
    )

    assert result.test.name == "Kruskal-Wallis H"
    assert result.test.p_value < 0.05
    assert [g.group for g in result.groups] == [
        "High income",
        "Upper middle income",
        "Low income",
    ]


def test_compare_groups_validation_errors() -> None:
    means = _group_values("High income", [80, 81]) + _group_values("Low income", [60, 61, 62])
    service = AnalysisService(FakeAnalysisRepository(means))

    with pytest.raises(UnknownIndicatorError):
        service.compare_groups(GroupComparisonQuery("MISSING", "income_group", (), 2015, 2019))

    with pytest.raises(InvalidQueryError, match="group_by"):
        service.compare_groups(GroupComparisonQuery("LE", "continent", (), 2015, 2019))

    with pytest.raises(InvalidQueryError, match="at least 2"):
        service.compare_groups(
            GroupComparisonQuery("LE", "income_group", ("High income",), 2015, 2019)
        )

    with pytest.raises(InvalidQueryError, match="fewer than 3"):
        service.compare_groups(
            GroupComparisonQuery("LE", "income_group", ("High income", "Low income"), 2015, 2019)
        )
