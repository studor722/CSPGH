"""Deterministic synthetic country dataset (~180 countries) for ML service tests."""

from collections.abc import Sequence

import numpy as np

from app.domain import CountryValue
from app.models import Sex
from app.services.classification_service import END_PERIOD, LIFE_EXPECTANCY_CODE, START_PERIOD


class SyntheticCountryRepository:
    """In-memory repository yielding ~180 learnable (non-trivial) synthetic countries."""

    def __init__(self, n_countries: int = 180, seed: int = 12345) -> None:
        rng = np.random.default_rng(seed)
        self._start_rows: list[CountryValue] = []
        self._end_rows: list[CountryValue] = []

        for idx in range(n_countries):
            iso3 = f"S{idx:02d}" if idx < 100 else f"T{idx - 100:02d}"
            name = f"Synthetic Country {idx}"
            # ~55% negative class (majority) and ~45% positive class
            gained_much = idx < int(n_countries * 0.45)

            if gained_much:
                # Lower starting GDP, higher starting infant mortality, lower tobacco/alcohol
                log_gdp = rng.normal(3.0, 0.35)
                infant_mort = rng.normal(52.0, 14.0)
                health_exp = rng.normal(5.0, 1.5)
                tobacco = rng.normal(14.0, 6.0)
                alcohol = rng.normal(3.5, 2.0)
                le_start = rng.normal(59.0, 5.0)
                gain = rng.normal(6.0, 1.4)
            else:
                # Higher starting GDP, lower infant mortality, higher tobacco/alcohol
                log_gdp = rng.normal(4.1, 0.4)
                infant_mort = rng.normal(14.0, 9.0)
                health_exp = rng.normal(8.0, 2.2)
                tobacco = rng.normal(26.0, 7.0)
                alcohol = rng.normal(8.5, 3.0)
                le_start = rng.normal(74.0, 4.5)
                gain = rng.normal(2.2, 1.2)

            le_end = le_start + gain
            region = "Sub-Saharan Africa" if gained_much else "Europe & Central Asia"
            income = "Low income" if gained_much else "High income"

            features = [
                ("NY.GDP.PCAP.CD", float(10.0 ** np.clip(log_gdp, 2.0, 5.2))),
                ("SP.DYN.IMRT.IN", float(np.clip(infant_mort, 2.0, 120.0))),
                ("SH.XPD.CHEX.GD.ZS", float(np.clip(health_exp, 1.5, 18.0))),
                ("M_Est_tob_curr_std", float(np.clip(tobacco, 2.0, 55.0))),
                ("SA_0000001400", float(np.clip(alcohol, 0.1, 18.0))),
            ]

            for f_idx, (code, val) in enumerate(features):
                # Sprinkle ~5% missingness on non-target features to exercise pipeline imputer
                if (idx + f_idx) % 23 == 0:
                    continue
                self._start_rows.append(
                    CountryValue(iso3, name, region, income, code, val)
                )

            self._start_rows.append(
                CountryValue(iso3, name, region, income, LIFE_EXPECTANCY_CODE, float(le_start))
            )
            self._end_rows.append(
                CountryValue(iso3, name, region, income, LIFE_EXPECTANCY_CODE, float(le_end))
            )

    def country_means(
        self,
        indicator_codes: Sequence[str],
        first_year: int,
        last_year: int,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[CountryValue]:
        wanted = set(indicator_codes)
        if (first_year, last_year) == START_PERIOD:
            source = self._start_rows
        elif (first_year, last_year) == END_PERIOD:
            source = self._end_rows
        else:
            source = []
        return [row for row in source if row.indicator_code in wanted]
