import numpy as np
from scipy.stats import norm
from src.finance_math.black_scholes import d1, d2

def calculate_greeks(option_type, S, K, T, r, sigma):
    """
    Calculate Greeks: Delta, Gamma, Vega, Theta, Rho.
    """
    if T <= 0:
        return {
            "delta": 0, "gamma": 0, "vega": 0, "theta": 0, "rho": 0
        }

    d_1 = d1(S, K, T, r, sigma)
    d_2 = d2(S, K, T, r, sigma)

    # Delta
    if option_type == 'call':
        delta = norm.cdf(d_1)
    else:
        delta = norm.cdf(d_1) - 1

    # Gamma (Same for call and put)
    gamma = norm.pdf(d_1) / (S * sigma * np.sqrt(T))

    # Vega (Same for call and put)
    # Vega is typically expressed as change in price per 1% change in volatility, so divide by 100
    vega = S * norm.pdf(d_1) * np.sqrt(T) / 100

    # Theta
    if option_type == 'call':
        theta = (-S * norm.pdf(d_1) * sigma / (2 * np.sqrt(T))
                 - r * K * np.exp(-r * T) * norm.cdf(d_2))
    else:
        theta = (-S * norm.pdf(d_1) * sigma / (2 * np.sqrt(T))
                 + r * K * np.exp(-r * T) * norm.cdf(-d_2))
    # Theta is typically expressed per day, so divide by 365
    theta = theta / 365

    # Rho
    if option_type == 'call':
        rho = K * T * np.exp(-r * T) * norm.cdf(d_2)
    else:
        rho = -K * T * np.exp(-r * T) * norm.cdf(-d_2)
    # Rho is typically expressed per 1% change in interest rate
    rho = rho / 100

    return {
        "delta": delta,
        "gamma": gamma,
        "vega": vega,
        "theta": theta,
        "rho": rho
    }
