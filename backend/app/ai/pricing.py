"""Published Gemini paid-tier prices (USD). Used for cost *estimates* only.

Source: Gemini API pricing page, checked 2026-12-12. Free-tier usage costs nothing but is rate limited.
Update this table when prices change (gemini-3.8-flash doubles from 2027-01-01).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Price:
    input_per_m: float
    output_per_m: float
    per_image: float = 0.0


PRICES: dict[str, Price] = {
    "gemini-3.8-flash": Price(0.75, 3.75),
    "gemini-3.6-flash": Price(0.75, 3.75),
    "gemini-3.5-flash-lite": Price(0.30, 2.50),
    "gemini-3.1-flash-image": Price(0.0, 0.0, per_image=0.067),
    "gemini-3.1-flash-lite-image": Price(0.0, 0.0, per_image=0.0336),
}


def estimate_cost(model_id: str, input_tokens: int, output_tokens: int, images: int = 0) -> float | None:
    price = PRICES.get(model_id)
    if price is None:
        return None
    return round(
        input_tokens / 1_000_000 * price.input_per_m
        + output_tokens / 1_000_000 * price.output_per_m
        + images * price.per_image,
        6,
    )
