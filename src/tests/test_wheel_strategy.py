import unittest
from unittest.mock import MagicMock, patch
import datetime
from src.strategy.wheel import WheelStrategy
from src.ibkr.client import IBClient
from ibapi.contract import Contract

class TestWheelStrategy(unittest.TestCase):
    def setUp(self):
        self.mock_ib = MagicMock(spec=IBClient)
        self.strategy = WheelStrategy(self.mock_ib)

    def test_scan_opportunities_logic(self):
        # Mock historical data with volatility
        # Alternating prices 100, 105, 100, 105... to create volatility
        prices = [100.0, 105.0, 100.0, 105.0, 100.0, 105.0, 100.0]
        mock_bars = []
        for p in prices:
            b = MagicMock()
            b.close = p
            mock_bars.append(b)

        # 7 days of data
        self.mock_ib.get_historical_data_sync.return_value = mock_bars

        # Mock option params
        self.mock_ib.get_sec_def_opt_params_sync.return_value = [{
            'expirations': {(datetime.datetime.now() + datetime.timedelta(days=2)).strftime("%Y%m%d")},
            'strikes': {90, 95, 100}
        }]

        # Test symbol
        symbols = ['AAPL']

        # Mock smile data
        self.mock_ib.get_smile_data_sync.return_value = {
            'atm_iv': 0.20,
            'rr_25': 0.01,
            'str_25': 0.005
        }

        with patch('src.strategy.wheel.calculate_greeks') as mock_greeks, \
             patch('src.strategy.wheel.black_scholes_price') as mock_bs, \
             patch('src.strategy.wheel.RNDModel') as mock_rnd_cls:

            mock_greeks.return_value = {'delta': -0.30}
            mock_bs.return_value = 2.0

            mock_rnd = MagicMock()
            mock_rnd.calculate_risk_of_reversal.return_value = 0.25
            mock_rnd_cls.return_value = mock_rnd

            opportunities = self.strategy.scan_opportunities(symbols)

            self.assertEqual(len(opportunities), 1)
            self.assertEqual(opportunities[0]['symbol'], 'AAPL')
            self.assertEqual(opportunities[0]['action'], 'SELL_PUT')

    def test_scan_opportunities_covered_call(self):
        # Mock owning stock
        stock_contract = Contract()
        stock_contract.symbol = "AAPL"
        stock_contract.secType = "STK"

        self.mock_ib.refresh_positions.return_value = [
            ("Acct1", stock_contract, 100, 150.0)
        ]

        # Mock historical data with volatility (Price changes)
        mock_bars = []
        for p in [150.0, 160.0, 155.0, 165.0, 160.0, 170.0, 160.0]:
            b = MagicMock()
            b.close = p
            mock_bars.append(b)
        self.mock_ib.get_historical_data_sync.return_value = mock_bars

        # Mock option params
        self.mock_ib.get_sec_def_opt_params_sync.return_value = [{
            'expirations': {(datetime.datetime.now() + datetime.timedelta(days=2)).strftime("%Y%m%d")},
            'strikes': {165, 170, 175}
        }]

        # Mock smile data
        self.mock_ib.get_smile_data_sync.return_value = {
            'atm_iv': 0.20,
            'rr_25': 0.01,
            'str_25': 0.005
        }

        with patch('src.strategy.wheel.calculate_greeks') as mock_greeks, \
             patch('src.strategy.wheel.black_scholes_price') as mock_bs, \
             patch('src.strategy.wheel.RNDModel') as mock_rnd_cls:

            mock_greeks.return_value = {'delta': 0.20}
            mock_bs.return_value = 1.5

            mock_rnd = MagicMock()
            mock_rnd.calculate_risk_of_reversal.return_value = 0.20
            mock_rnd_cls.return_value = mock_rnd

            opportunities = self.strategy.scan_opportunities(['AAPL'])

            self.assertEqual(len(opportunities), 1)
            self.assertEqual(opportunities[0]['action'], 'SELL_CALL')

    def test_check_rollover_itm_expiring(self):
        # Mock position: Short Put, ITM, Expiring tomorrow
        contract = Contract()
        contract.symbol = "TEST"
        contract.secType = "OPT"
        contract.right = "P"
        contract.strike = 105.0
        tomorrow = datetime.datetime.now().date() + datetime.timedelta(days=1)
        contract.lastTradeDateOrContractMonth = tomorrow.strftime("%Y%m%d")

        self.mock_ib.refresh_positions.return_value = [
            ("Acct1", contract, -1, 1.0)
        ]

        # Mock market price (ITM: Price < Strike)
        self.mock_ib.get_market_price_sync.return_value = 100.0

        actions = self.strategy.check_rollover()

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]['action'], 'ROLL')

if __name__ == '__main__':
    unittest.main()
