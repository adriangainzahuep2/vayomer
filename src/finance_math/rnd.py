import numpy as np
from scipy.stats import norm
from scipy.optimize import minimize
from src.finance_math.black_scholes import black_scholes_price

def malz_vol_smile(delta, atm_vol, rr_25, str_25):
    """
    Interpolate volatility smile using Malz (1997) quadratic formula.
    delta: Call delta (0.0 to 1.0)
    """
    return atm_vol - 2 * rr_25 * (delta - 0.5) + 16 * str_25 * (delta - 0.5)**2

def mixture_log_normal_call_price(K, T, r, alpha1, beta1, alpha2, beta2, theta):
    """
    Call price under a mixture of two log-normal distributions.
    As per Melick and Thomas (1997) / Image 4.2 Equation 12.12.
    """
    def ln_call(K, alpha, beta):
        if beta <= 0:
            return max(0, np.exp(alpha) - K)
        d1 = (-np.log(K) + alpha + beta**2) / beta
        d2 = (-np.log(K) + alpha) / beta
        return np.exp(alpha + 0.5 * beta**2) * norm.cdf(d1) - K * norm.cdf(d2)

    c1 = ln_call(K, alpha1, beta1)
    c2 = ln_call(K, alpha2, beta2)

    return np.exp(-r * T) * (theta * c1 + (1 - theta) * c2)

def mixture_log_normal_cdf(K, alpha1, beta1, alpha2, beta2, theta):
    """
    CDF P(S_T < K) under a mixture of two log-normal distributions.
    Used for "Risk of Reversal" (Probability of assignment).
    """
    p1 = norm.cdf((np.log(K) - alpha1) / beta1) if beta1 > 0 else (1.0 if np.log(K) > alpha1 else 0.0)
    p2 = norm.cdf((np.log(K) - alpha2) / beta2) if beta2 > 0 else (1.0 if np.log(K) > alpha2 else 0.0)

    return theta * p1 + (1 - theta) * p2

def fit_mixture_model(spot, T, r, atm_vol, rr_25, str_25):
    """
    Fit Melick & Thomas mixture model to the Malz volatility smile.
    """
    # 1. Generate a set of (Strike, Price) pairs from the Malz smile
    deltas = np.linspace(0.1, 0.9, 9)
    market_prices = []
    strikes = []

    for d in deltas:
        vol = malz_vol_smile(d, atm_vol, rr_25, str_25)
        # To get strike from delta: delta = N(d1)
        # d1 = (ln(S/K) + (r + 0.5*sigma^2)*T) / (sigma*sqrt(T))
        # ln(S/K) = d1*sigma*sqrt(T) - (r + 0.5*sigma^2)*T
        # K = S * exp(-d1*sigma*sqrt(T) + (r + 0.5*sigma^2)*T)
        d1_val = norm.ppf(d)
        K = spot * np.exp(-d1_val * vol * np.sqrt(T) + (r + 0.5 * vol**2) * T)

        price = black_scholes_price('call', spot, K, T, r, vol)
        strikes.append(K)
        market_prices.append(price)

    # 2. Optimization
    # Parameters: alpha1, beta1, alpha2, beta2, theta
    # Constraint: theta*exp(alpha1 + beta1^2/2) + (1-theta)*exp(alpha2 + beta2^2/2) = spot*exp(r*T)

    # Initial guess based on single log-normal (Black-Scholes)
    # alpha = ln(S0) + (r - sigma^2/2)T, beta = sigma*sqrt(T)
    alpha_init = np.log(spot) + (r - 0.5 * atm_vol**2) * T
    beta_init = atm_vol * np.sqrt(T)

    x0 = [alpha_init - 0.01, beta_init, alpha_init + 0.01, beta_init, 0.5]

    def objective(params):
        a1, b1, a2, b2, t = params
        if b1 <= 0 or b2 <= 0 or t < 0 or t > 1:
            return 1e10

        model_prices = [mixture_log_normal_call_price(K, T, r, a1, b1, a2, b2, t) for K in strikes]
        return np.sum((np.array(model_prices) - np.array(market_prices))**2)

    def constraint(params):
        a1, b1, a2, b2, t = params
        return t * np.exp(a1 + 0.5 * b1**2) + (1 - t) * np.exp(a2 + 0.5 * b2**2) - spot * np.exp(r * T)

    cons = {'type': 'eq', 'fun': constraint}
    bounds = [(None, None), (1e-6, None), (None, None), (1e-6, None), (0, 1)]

    res = minimize(objective, x0, method='SLSQP', constraints=cons, bounds=bounds)

    return res.x if res.success else x0

class RNDModel:
    def __init__(self, spot, T, r, atm_vol, rr_25, str_25):
        self.spot = spot
        self.T = T
        self.r = r
        self.atm_iv = atm_vol
        self.params = fit_mixture_model(spot, T, r, atm_vol, rr_25, str_25)

    def calculate_risk_of_reversal(self, strike, option_type='put'):
        """
        Calculate probability of being ITM at expiry.
        """
        a1, b1, a2, b2, t = self.params
        prob_under = mixture_log_normal_cdf(strike, a1, b1, a2, b2, t)

        if option_type == 'put':
            return prob_under
        else:
            return 1.0 - prob_under
