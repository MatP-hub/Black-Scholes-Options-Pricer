
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
from math import log, sqrt, exp
import datetime as dt
from typing import Literal, Dict
from dataclasses import dataclass

# Pricing Function
OptionKind = Literal["call", "put"]
PositionKind = Literal["long", "short"]

@dataclass(frozen=True)
class BSParams:
    S: float
    K: float
    T: float
    r: float
    sigma: float
    q: float

def validate_params(p: BSParams) -> None:
    if p.S <= 0:
        raise ValueError("S must be greater than 0")
    if p.K <= 0: 
        raise ValueError("K must be greater than 0")
    if p.T < 0: 
        raise ValueError("T must be greater than or equal to 0")
    if p.sigma < 0: 
        raise ValueError("Volatility must be greater than or equal to 0")
    if p.q < 0:
        raise ValueError("Dividend yield q must be greater than or equal to 0")

def _d1_d2(p: BSParams) -> tuple[float, float]:
    d1 = 1/(p.sigma * sqrt(p.T)) * (log(p.S/p.K)+(p.r - p.q + p.sigma**2 * 0.5) * p.T)
    d2 = d1 - p.sigma * sqrt(p.T)
    return d1, d2

# FIXED PARAMS PRICE COMPUTATION
def bs_price (p: BSParams, kind: OptionKind) -> float:
    validate_params(p)
    # Payoff at maturity
    if p.T == 0:       # d1 and d2 -> + infinite so N(d1) and N(d2) -> 1
        if kind == "call":
            return max(p.S - p.K, 0)
        else:
            return max(p.K - p.S, 0)
    # Payoff when sigma = 0
    if p.sigma == 0:   # d1 and d2 -> + infinite so N(d1) and N(d2) -> 1
        if kind == "call":
            return max(p.S * exp(-p.q * p.T) - p.K * exp(-p.r * p.T), 0)
        else:
            return max(p.K * exp(-p.r * p.T) - p.S * exp(-p.q * p.T), 0)
    d1, d2 = _d1_d2(p)
    if kind == "call":
        return p.S * exp(-p.q * p.T) * norm.cdf(d1) - (p.K * exp(-p.r * p.T)) * norm.cdf(d2)
    else:
        return (p.K * exp(-p.r * p.T)) * norm.cdf(-d2) - p.S * exp(-p.q * p.T) * norm.cdf(-d1)
    
def price_with_position(p:BSParams, kind: OptionKind, pos:PositionKind) -> float:
    val = bs_price(p, kind)
    return val

# VECTOR PAYOFF COMPUTATION
# Vector payoff when T = 0
def payoff_vector(S: np.ndarray, K:float, kind: OptionKind)-> np.ndarray:
    S = np.asarray(S, dtype=float)
    return max(S - K, 0.0) if kind == "call" else max(K - S, 0.0)

def payoff_with_position(S: np.ndarray, K:float, kind: OptionKind, pos: PositionKind)-> np.ndarray:
    S = np.asarray(S, dtype=float)
    pay = payoff_vector(S, K, kind)
    return pay if pos == "long" else -pay

# GREEKS
def bs_greeks(p:BSParams, kind: OptionKind, pos:PositionKind) -> dict[str, float]:
    validate_params(p)
    if p.T == 0 or p.sigma == 0:
        base = {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega":0.0, "rho": 0.0}
    else:
        d1, d2 = _d1_d2(p)
        Nd1 = norm.cdf(d1)
        Nd2 = norm.cdf(d2)
        Nmd1 = norm.cdf(-d1)
        Nmd2 = norm.cdf(-d2)
        pdf_d1 = norm.pdf(d1)
        disc = exp(-p.r * p.T)
        disc_q = exp(-p.q * p.T)

        # Comon greeks
        gamma = disc_q * pdf_d1 / (p.S * p.sigma * sqrt(p.T))
        vega = p.S * disc_q * pdf_d1 * sqrt(p.T)

        # Kind-dependent greeks
        if kind == "call":
            delta = disc_q * Nd1
            theta = -(p.S * disc_q * pdf_d1 * p.sigma) / (2 * sqrt(p.T)) - p.r * p.K * disc * Nd2 + p.q * p.S * disc_q * Nd1
            rho = p.K * p.T * disc * Nd2
        elif kind == "put":
            delta = -disc_q * Nmd1
            theta = -(p.S * disc_q * pdf_d1 * p.sigma) / (2 * sqrt(p.T)) + p.r * p.K * disc * Nmd2 - p.q * p.S * disc_q * Nmd1
            rho = -p.K * p.T * disc * Nmd2
        else: raise ValueError(f"Unknown kind: {kind}")

        base = {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}

    # Position sign
    sign = 1.0 if str(pos).lower() == "long" else -1.0
    return {k: sign * v for k, v in base.items()}


