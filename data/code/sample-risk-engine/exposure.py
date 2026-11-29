"""Counterparty exposure calculation (sample engine for practice)."""
from dataclasses import dataclass
from datetime import date

CONFIDENCE_LEVEL = 0.95
MIN_NOTIONAL = 1_000
EXCLUDED_STATUSES = {"CANCELLED", "PENDING_APPROVAL"}
SUPPORTED_CURRENCIES = {"USD", "EUR", "GBP"}


@dataclass
class Trade:
    trade_id: str
    cpty_id: str
    netting_set_id: str
    notional: float
    currency: str
    status: str
    maturity_date: date
    mtm: float


def is_eligible(trade: Trade, as_of: date) -> bool:
    """A trade counts toward exposure only if it passes every filter below."""
    if trade.status in EXCLUDED_STATUSES:
        return False
    if trade.maturity_date <= as_of:
        return False
    if trade.currency not in SUPPORTED_CURRENCIES:
        return False
    return trade.notional >= MIN_NOTIONAL


def net_by_set(trades: list[Trade]) -> dict[str, float]:
    """Net mark-to-market within each netting set; a negative net value is floored at zero."""
    totals: dict[str, float] = {}
    for t in trades:
        totals[t.netting_set_id] = totals.get(t.netting_set_id, 0.0) + t.mtm
    return {k: max(v, 0.0) for k, v in totals.items()}


def potential_future_exposure(net_exposure: float, volatility: float, horizon_days: int) -> float:
    """PFE = net exposure x (1 + z x volatility x sqrt(horizon / 365)); z is 1.645 at 95% confidence."""
    z = 1.645 if CONFIDENCE_LEVEL == 0.95 else 2.326
    return net_exposure * (1 + z * volatility * (horizon_days / 365) ** 0.5)


def calculate_exposure(trades: list[Trade], as_of: date, volatility: float = 0.2,
                       horizon_days: int = 365) -> dict[str, float]:
    """Return PFE per counterparty for the as-of date, using only eligible trades."""
    by_cpty: dict[str, list[Trade]] = {}
    for t in trades:
        if is_eligible(t, as_of):
            by_cpty.setdefault(t.cpty_id, []).append(t)
    return {
        cpty_id: potential_future_exposure(sum(net_by_set(ts).values()), volatility, horizon_days)
        for cpty_id, ts in by_cpty.items()
    }
