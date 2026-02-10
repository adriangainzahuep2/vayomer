import unittest
import numpy as np
from src.finance_math.black_scholes import black_scholes_price
from src.finance_math.greeks import calculate_greeks

class TestMath(unittest.TestCase):
    def test_black_scholes_call(self):
        # S=100, K=100, T=1, r=0.05, sigma=0.2
        # Expected price ~ 10.45
        price = black_scholes_price('call', 100, 100, 1, 0.05, 0.2)
        self.assertAlmostEqual(price, 10.45, places=2)

    def test_black_scholes_put(self):
        # Put price parity: C - P = S - K * exp(-rT)
        # 10.45 - P = 100 - 100 * exp(-0.05) ~ 100 - 95.12 = 4.88
        # P ~ 10.45 - 4.88 = 5.57
        price = black_scholes_price('put', 100, 100, 1, 0.05, 0.2)
        self.assertAlmostEqual(price, 5.57, places=2)

    def test_greeks(self):
        greeks = calculate_greeks('call', 100, 100, 1, 0.05, 0.2)
        # Delta for ATM call should be around 0.5 (slightly higher due to r)
        self.assertTrue(0.5 < greeks['delta'] < 0.7)

if __name__ == '__main__':
    unittest.main()
