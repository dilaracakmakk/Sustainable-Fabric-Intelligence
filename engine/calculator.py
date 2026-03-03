from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd


@dataclass(frozen=True)
class Metrics:
    co2_kg_per_kg: float
    water_l_per_kg: float
    microplastic_risk: float  # 0-100


def load_fiber_factors(csv_path: str | Path) -> pd.DataFrame:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"fiber_factors.csv not found at: {path.resolve()}")

    df = pd.read_csv(path)
    required = {"fiber", "co2_kg_per_kg", "water_l_per_kg", "microplastic_risk"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in fiber_factors.csv: {sorted(missing)}")

    df["fiber"] = df["fiber"].astype(str).str.strip().str.lower()
    return df


def compute_base_metrics(
    blend_percent: Dict[str, float],
    fiber_df: pd.DataFrame,
) -> Tuple[Metrics, Dict[str, float]]:
    """
    blend_percent example: {"cotton": 60, "polyester": 40}
    returns (Metrics, co2_breakdown)
    """
    if not blend_percent:
        raise ValueError("Blend is empty.")

    total = sum(blend_percent.values())
    if total <= 0:
        raise ValueError("Blend percentages must sum to > 0.")

    fractions = {k.strip().lower(): v / total for k, v in blend_percent.items()}
    table = fiber_df.set_index("fiber")

    co2 = 0.0
    water = 0.0
    micro = 0.0
    co2_breakdown: Dict[str, float] = {}

    for fiber, frac in fractions.items():
        if fiber not in table.index:
            raise ValueError(f"Fiber '{fiber}' not found in fiber_factors.csv")

        row = table.loc[fiber]
        fiber_co2 = float(row["co2_kg_per_kg"]) * frac
        co2 += fiber_co2
        water += float(row["water_l_per_kg"]) * frac
        micro += float(row["microplastic_risk"]) * frac
        co2_breakdown[fiber] = fiber_co2

    return Metrics(co2, water, micro), co2_breakdown