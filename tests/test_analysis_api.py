"""API tests for /api/analysis/relationship JSON shape, Plotly figure, and status codes."""

from fastapi.testclient import TestClient
import pytest

from app.dependencies import get_analysis_service
from app.domain import CountryValue, IndicatorInfo
from app.main import create_app
from app.services.analysis_service import AnalysisService
from tests.test_analysis_service import FakeAnalysisRepository

RELATIONSHIP_URL = "/api/analysis/relationship"
GROUP_COMPARISON_URL = "/api/analysis/group-comparison"


@pytest.fixture()
def analysis_client() -> TestClient:
    rows: list[CountryValue] = []
    for i in range(1, 16):
        z = float(i)
        rows.extend(
            [
                CountryValue(
                    f"C{i:02d}",
                    f"Country {i}",
                    "Europe & Central Asia" if i % 2 == 0 else "Sub-Saharan Africa",
                    "High income" if i % 2 == 0 else "Low income",
                    "M_Est_tob_curr_std",
                    10.0 + z * 1.2 + (i % 3) * 0.4,
                ),
                CountryValue(
                    f"C{i:02d}",
                    f"Country {i}",
                    "Europe & Central Asia" if i % 2 == 0 else "Sub-Saharan Africa",
                    "High income" if i % 2 == 0 else "Low income",
                    "WHOSIS_000001",
                    60.0 + z * 1.1 + ((i * 5) % 4) * 0.2,
                ),
                CountryValue(
                    f"C{i:02d}",
                    f"Country {i}",
                    "Europe & Central Asia" if i % 2 == 0 else "Sub-Saharan Africa",
                    "High income" if i % 2 == 0 else "Low income",
                    "NY.GDP.PCAP.CD",
                    10.0 ** (2.5 + z * 0.15),
                ),
            ]
        )
    indicators = {
        "M_Est_tob_curr_std": IndicatorInfo("M_Est_tob_curr_std", "Tobacco prevalence", "%"),
        "WHOSIS_000001": IndicatorInfo("WHOSIS_000001", "Life expectancy", "years"),
        "NY.GDP.PCAP.CD": IndicatorInfo("NY.GDP.PCAP.CD", "GDP per capita", "current US$"),
    }
    service = AnalysisService(FakeAnalysisRepository(rows, indicators))
    app = create_app()
    app.dependency_overrides[get_analysis_service] = lambda: service
    return TestClient(app)


def test_relationship_returns_stats_and_plotly_figure(analysis_client: TestClient) -> None:
    response = analysis_client.get(
        RELATIONSHIP_URL,
        params={
            "x": "M_Est_tob_curr_std",
            "y": "WHOSIS_000001",
            "control": "NY.GDP.PCAP.CD",
            "first_year": 2015,
            "last_year": 2019,
        },
    )
    assert response.status_code == 200
    body = response.json()

    assert body["n"] == 15
    assert body["x_indicator"]["code"] == "M_Est_tob_curr_std"
    assert body["y_indicator"]["code"] == "WHOSIS_000001"
    assert body["control_indicator"]["code"] == "NY.GDP.PCAP.CD"
    assert body["control_log10"] is True
    assert set(body["slope"].keys()) == {"value", "ci_low", "ci_high"}
    assert body["controlled_slope"] is not None
    assert "data" in body["figure"]
    assert "layout" in body["figure"]
    # 2 regions + 1 OLS line trace
    assert len(body["figure"]["data"]) == 3


@pytest.mark.parametrize(
    ("params", "expected_status"),
    [
        ({"x": "UNKNOWN", "y": "WHOSIS_000001"}, 404),
        ({"x": "WHOSIS_000001", "y": "UNKNOWN"}, 404),
        ({"x": "WHOSIS_000001", "y": "WHOSIS_000001"}, 422),
        (
            {
                "x": "M_Est_tob_curr_std",
                "y": "WHOSIS_000001",
                "first_year": 2022,
                "last_year": 2015,
            },
            422,
        ),
    ],
)
def test_relationship_rejects_bad_queries(
    analysis_client: TestClient, params: dict, expected_status: int
) -> None:
    response = analysis_client.get(RELATIONSHIP_URL, params=params)
    assert response.status_code == expected_status


def test_group_comparison_returns_box_plot_and_test(analysis_client: TestClient) -> None:
    response = analysis_client.get(
        GROUP_COMPARISON_URL,
        params={
            "indicator": "WHOSIS_000001",
            "group_by": "income_group",
            "first_year": 2015,
            "last_year": 2019,
        },
    )
    assert response.status_code == 200
    body = response.json()

    assert body["indicator"]["code"] == "WHOSIS_000001"
    assert body["group_by"] == "income_group"
    assert body["test"]["name"] == "Mann-Whitney U"
    assert len(body["groups"]) == 2
    assert len(body["figure"]["data"]) == 2


@pytest.mark.parametrize(
    ("params", "expected_status"),
    [
        ({"indicator": "UNKNOWN"}, 404),
        ({"indicator": "WHOSIS_000001", "group_by": "invalid"}, 422),
        ({"indicator": "WHOSIS_000001", "group": ["High income"]}, 422),
    ],
)
def test_group_comparison_rejects_bad_queries(
    analysis_client: TestClient, params: dict, expected_status: int
) -> None:
    response = analysis_client.get(GROUP_COMPARISON_URL, params=params)
    assert response.status_code == expected_status
