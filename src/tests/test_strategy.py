import unittest
from src.strategy.wheel import WheelStrategy
from src.ibkr.mock_client import MockIBClient

class TestStrategy(unittest.TestCase):
    def setUp(self):
        self.client = MockIBClient()
        self.strategy = WheelStrategy(self.client)

    def test_scan_opportunities(self):
        # Make sure HV > 10%
        mock_bars = []
        for p in [100.0, 110.0, 100.0, 110.0, 100.0, 110.0, 100.0]:
            import unittest.mock
            b = unittest.mock.MagicMock()
            b.close = p
            mock_bars.append(b)
        self.client.get_historical_data_sync = lambda *args, **kwargs: mock_bars

        # Mock find_best_put to return a fixed opportunity
        import unittest.mock
        with unittest.mock.patch.object(WheelStrategy, 'find_best_put') as mock_find:
            mock_find.return_value = {"symbol": "AAPL", "action": "SELL_PUT"}
            opps = self.strategy.scan_opportunities(["AAPL"])
        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0]['symbol'], "AAPL")

    def test_execute_wheel_sell_put(self):
        # Initial state: no position
        opp = {"symbol": "AAPL", "strike": 100, "expiry": "20231215"}
        self.strategy.execute_wheel(opp)
        # Should place a SELL order (Put)
        self.assertEqual(len(self.client.orders), 1)
        contract, order = self.client.orders[0]
        self.assertEqual(contract.symbol, "AAPL")
        self.assertEqual(contract.right, "P")
        self.assertEqual(order.action, "SELL")

    def test_execute_wheel_covered_call(self):
        # Mock owning the stock
        stock_contract = type('obj', (object,), {'symbol': 'AAPL', 'secType': 'STK'})
        self.client.add_mock_position(stock_contract, 100, 150.0)

        opp = {"symbol": "AAPL", "strike": 100, "expiry": "20231215", "action": "SELL_CALL"}
        self.strategy.execute_wheel(opp)
        # Should place a SELL order (Call)
        self.assertEqual(len(self.client.orders), 1)
        contract, order = self.client.orders[0]
        self.assertEqual(contract.symbol, "AAPL")
        self.assertEqual(contract.right, "C")
        self.assertEqual(order.action, "SELL")

if __name__ == '__main__':
    unittest.main()
