import unittest
from src.risk.dynamic_agent import DynamicRiskAgent

class TestDynamicRiskAgent(unittest.TestCase):
    def setUp(self):
        self.agent = DynamicRiskAgent(base_allocation=0.1, base_risk_threshold=0.30)

    def test_stable_market(self):
        # Stable market: 20% IV, 0 skew, 0 kurtosis
        params = self.agent.analyze_and_adjust(0.20, 0.0, 0.0)
        self.assertTrue(params['is_market_stable'])
        self.assertAlmostEqual(params['allocation'], 0.1)
        self.assertAlmostEqual(params['risk_threshold'], 0.30)

    def test_high_volatility(self):
        # High vol: 60% IV
        params = self.agent.analyze_and_adjust(0.60, 0.0, 0.0)
        self.assertLess(params['allocation'], 0.1)

    def test_high_fear_skew(self):
        # High fear: Put IV >> Call IV -> Negative RR
        params = self.agent.analyze_and_adjust(0.20, -0.06, 0.0)
        self.assertLess(params['risk_threshold'], 0.30)

    def test_fat_tails(self):
        # Fat tails: High STR relative to ATM
        params = self.agent.analyze_and_adjust(0.20, 0.0, 0.03) # 0.03 / 0.20 = 0.15 ratio
        self.assertFalse(params['is_market_stable'])
        self.assertLess(params['allocation'], 0.1)
        self.assertLess(params['risk_threshold'], 0.30)

    def test_evaluate_trade(self):
        params = {"risk_threshold": 0.25}
        ok, msg = self.agent.evaluate_trade(0.20, params)
        self.assertTrue(ok)

        ok, msg = self.agent.evaluate_trade(0.30, params)
        self.assertFalse(ok)

if __name__ == '__main__':
    unittest.main()
