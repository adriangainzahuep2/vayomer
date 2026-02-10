import math
from scipy.stats import norm
import numpy as np

def d1(S, K, T, r, sigma):
    """
    Calculate d1 component of Black-Scholes.
    S: Spot price
    K: Strike price
    T: Time to maturity (years)
    r: Risk-free rate
    sigma: Volatility
    """
    if T <= 0 or sigma <= 0:
        return 0
    return (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))

def d2(S, K, T, r, sigma):
    """
    Calculate d2 component of Black-Scholes.
    """
    if T <= 0 or sigma <= 0:
        return 0
    return d1(S, K, T, r, sigma) - sigma * np.sqrt(T)

def black_scholes_price(option_type, S, K, T, r, sigma):
    """
    Calculate option price using Black-Scholes model.
    option_type: 'call' or 'put'
    """
    if T <= 0:
        if option_type == 'call':
            return max(0, S - K)
        else:
            return max(0, K - S)

    d_1 = d1(S, K, T, r, sigma)
    d_2 = d2(S, K, T, r, sigma)

    if option_type == 'call':
        price = S * norm.cdf(d_1) - K * np.exp(-r * T) * norm.cdf(d_2)
    elif option_type == 'put':
        price = K * np.exp(-r * T) * norm.cdf(-d_2) - S * norm.cdf(-d_1)
    else:
        raise ValueError("Invalid option type. Use 'call' or 'put'.")

    return price
