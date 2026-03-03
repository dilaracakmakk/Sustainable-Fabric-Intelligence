from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreResult:
    score_0_100: float
    n_co2: float
    n_water: float
    n_micro: float


def _minmax(value: float, vmin: float, vmax: float) -> float:
    if vmax <= vmin:
        return 0.0
    x = (value - vmin) / (vmax - vmin)
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


def compute_score(
    co2: float,
    water: float,
    micro: float,
    *,
    co2_range=(2.0, 14.0),
    water_range=(50.0, 12000.0),
    micro_range=(0.0, 100.0),
    w_co2=0.4,
    w_water=0.4,
    w_micro=0.2,
) -> ScoreResult:
    n_co2 = _minmax(co2, *co2_range)
    n_water = _minmax(water, *water_range)
    n_micro = _minmax(micro, *micro_range)

    penalty = (n_co2 * w_co2) + (n_water * w_water) + (n_micro * w_micro)
    score = 100.0 - (penalty * 100.0)
    score = 0.0 if score < 0 else 100.0 if score > 100 else score

    return ScoreResult(score_0_100=score, n_co2=n_co2, n_water=n_water, n_micro=n_micro)