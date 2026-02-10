import numpy as np

def calculate_historical_volatility(prices, window=None):
    """
    Calculate annualized historical volatility from a list of prices.
    Assumes daily prices.

    :param prices: List or array of prices (close).
    :param window: Optional window size. If None, uses all prices.
    :return: Annualized volatility (percentage as float, e.g., 0.20 for 20%)
    """
    if not prices or len(prices) < 2:
        return 0.0

    prices_arr = np.array(prices)
    log_returns = np.log(prices_arr[1:] / prices_arr[:-1])

    # Calculate standard deviation of log returns
    if window:
        # If we had a rolling window requirement, we'd use pandas here, but for "last 7 days"
        # provided as a list, we just calc std of the whole provided series.
        pass

    daily_std = np.std(log_returns)

    # Annualize (assuming 252 trading days)
    annualized_vol = daily_std * np.sqrt(252)

    return annualized_vol
