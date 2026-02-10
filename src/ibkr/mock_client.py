from ibapi.contract import Contract
from ibapi.order import Order

class MockIBClient:
    def __init__(self):
        self.connected = False
        self.orders = []
        self.positions = []
        self.market_data = {}

    def connect_and_run(self, host='127.0.0.1', port=7497, clientId=1):
        self.connected = True
        print("Mock IB Client Connected")

    def disconnect(self):
        self.connected = False
        print("Mock IB Client Disconnected")

    def get_market_price(self, contract: Contract, reqId: int):
        # Return a mock price
        print(f"Mock requesting market price for {contract.symbol}")
        # Simulate a callback or just store data that can be retrieved
        self.market_data[reqId] = 100.0 # Mock price

    def place_order(self, contract: Contract, order: Order):
        print(f"Mock placing order: {order.action} {order.totalQuantity} {contract.symbol} @ {order.lmtPrice}")
        self.orders.append((contract, order))

    def get_positions(self):
        return self.positions

    def add_mock_position(self, contract, position, avgCost):
        self.positions.append(("MockAccount", contract, position, avgCost))

    def refresh_positions(self):
        return self.positions

    def get_historical_data_sync(self, reqId, contract, endDateTime, durationStr, barSizeSetting, whatToShow, useRTH, formatDate):
        # Return mock bars
        from unittest.mock import MagicMock
        return [MagicMock(close=100.0) for _ in range(7)]

    def get_sec_def_opt_params_sync(self, reqId, underlyingSymbol, futFopExchange, underlyingSecType, underlyingConId):
        import datetime
        future_date = (datetime.datetime.now() + datetime.timedelta(days=2)).strftime("%Y%m%d")
        return [{
            'expirations': [future_date],
            'strikes': [90, 95, 97, 100, 103, 105, 110]
        }]

    def get_smile_data_sync(self, reqId_base, symbol, expiry, strikes, spot_price):
        return {
            'atm_iv': 0.2,
            'rr_25': 0.0,
            'str_25': 0.0
        }
