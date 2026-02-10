import threading
import time
import datetime
import queue
import numpy as np
from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.contract import Contract
from ibapi.order import Order
from ibapi.common import TickerId, BarData

class IBClient(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.next_valid_order_id = None
        self.connected_event = threading.Event()

        # Data queues and events for synchronous calls
        self._historical_data_queue = {} # reqId -> list of bars
        self._historical_data_events = {} # reqId -> threading.Event

        self._sec_def_opt_params_queue = {} # reqId -> list of params
        self._sec_def_opt_params_events = {} # reqId -> threading.Event

        self._contract_details_queue = {} # reqId -> list of details
        self._contract_details_events = {} # reqId -> threading.Event

        self.market_data = {} # reqId -> price
        self.market_data_events = {} # reqId -> threading.Event

        self.positions = [] # list of (account, contract, pos, avgCost)
        self.position_event = threading.Event()

    def error(self, reqId: TickerId, errorCode: int, errorString: str, advancedOrderRejectJson = ""):
        print(f"Error: {reqId}, {errorCode}, {errorString}")

    def nextValidId(self, orderId: int):
        super().nextValidId(orderId)
        self.next_valid_order_id = orderId
        self.connected_event.set()
        print(f"Connected. Next Valid Id: {self.next_valid_order_id}")

    # Historical Data Wrappers
    def historicalData(self, reqId: int, bar: BarData):
        if reqId not in self._historical_data_queue:
            self._historical_data_queue[reqId] = []
        self._historical_data_queue[reqId].append(bar)

    def historicalDataEnd(self, reqId: int, start: str, end: str):
        if reqId in self._historical_data_events:
            self._historical_data_events[reqId].set()

    # Security Definition Option Parameter Wrappers
    def securityDefinitionOptionParameter(self, reqId: int, exchange: str, underlyingConId: int, tradingClass: str, multiplier: str, expirations: set, strikes: set):
        if reqId not in self._sec_def_opt_params_queue:
            self._sec_def_opt_params_queue[reqId] = []
        self._sec_def_opt_params_queue[reqId].append({
            "exchange": exchange,
            "underlyingConId": underlyingConId,
            "tradingClass": tradingClass,
            "multiplier": multiplier,
            "expirations": sorted(list(expirations)),
            "strikes": sorted(list(strikes))
        })

    def securityDefinitionOptionParameterEnd(self, reqId: int):
        if reqId in self._sec_def_opt_params_events:
            self._sec_def_opt_params_events[reqId].set()

    def contractDetails(self, reqId: int, contractDetails: 'ContractDetails'):
        if reqId not in self._contract_details_queue:
            self._contract_details_queue[reqId] = []
        self._contract_details_queue[reqId].append(contractDetails)

    def contractDetailsEnd(self, reqId: int):
        if reqId in self._contract_details_events:
            self._contract_details_events[reqId].set()

    def tickPrice(self, reqId: TickerId, tickType: int, price: float, attrib):
        # tickType 4 is Last, 9 is Close.
        if reqId not in self.market_data:
            self.market_data[reqId] = {}
        self.market_data[reqId][tickType] = price

        # Only signal if we have a useful price (Last or Close)
        if reqId in self.market_data_events:
            if tickType == 4 or tickType == 9:
                self.market_data_events[reqId].set()
            # If we don't get Last/Close, the sync method will timeout and fall back to whatever we have.

    def tickOptionComputation(self, reqId: TickerId, tickType: int, tickAttrib: int,
                               impliedVol: float, delta: float, optPrice: float, pvDividend: float,
                               gamma: float, vega: float, theta: float, undPrice: float):
        if reqId not in self.market_data:
            self.market_data[reqId] = {}

        # tickType 13 is MODEL_OPTION
        self.market_data[reqId][tickType] = {
            'iv': impliedVol,
            'delta': delta,
            'price': optPrice
        }
        if reqId in self.market_data_events:
            self.market_data_events[reqId].set()

    def position(self, account: str, contract: Contract, position: float, avgCost: float):
        self.positions.append((account, contract, position, avgCost))

    def positionEnd(self):
        self.position_event.set()
        print("Position download finished")

    def connect_and_run(self, host='127.0.0.1', port=7497, clientId=1):
        self.connect(host, port, clientId)
        thread = threading.Thread(target=self.run)
        thread.start()
        self.connected_event.wait()

    def get_historical_data_sync(self, reqId: int, contract: Contract, endDateTime: str, durationStr: str, barSizeSetting: str, whatToShow: str, useRTH: int, formatDate: int):
        """
        Synchronous wrapper for reqHistoricalData
        """
        self._historical_data_queue[reqId] = []
        self._historical_data_events[reqId] = threading.Event()

        self.reqHistoricalData(reqId, contract, endDateTime, durationStr, barSizeSetting, whatToShow, useRTH, formatDate, False, [])

        # Wait for data (timeout 10s)
        self._historical_data_events[reqId].wait(timeout=10)
        return self._historical_data_queue[reqId]

    def get_sec_def_opt_params_sync(self, reqId: int, underlyingSymbol: str, futFopExchange: str, underlyingSecType: str, underlyingConId: int):
        """
        Synchronous wrapper for reqSecDefOptParams.
        If underlyingConId is 0, it attempts to resolve it first.
        """
        if underlyingConId == 0:
            from src.ibkr.contract import create_stock_contract
            stock = create_stock_contract(underlyingSymbol)
            details = self.get_contract_details_sync(reqId + 10000, stock)
            if details:
                underlyingConId = details[0].contract.conId
                print(f"Resolved {underlyingSymbol} conId to {underlyingConId}")

        self._sec_def_opt_params_queue[reqId] = []
        self._sec_def_opt_params_events[reqId] = threading.Event()

        self.reqSecDefOptParams(reqId, underlyingSymbol, futFopExchange, underlyingSecType, underlyingConId)

        self._sec_def_opt_params_events[reqId].wait(timeout=10)
        return self._sec_def_opt_params_queue.get(reqId, [])

    def get_contract_details_sync(self, reqId: int, contract: Contract):
        """
        Synchronous wrapper for reqContractDetails.
        """
        self._contract_details_queue[reqId] = []
        self._contract_details_events[reqId] = threading.Event()

        self.reqContractDetails(reqId, contract)

        self._contract_details_events[reqId].wait(timeout=10)
        return self._contract_details_queue.get(reqId, [])

    def get_market_price_sync(self, reqId: int, contract: Contract, retries=1):
        """
        Synchronous wrapper to get current market price (LAST or CLOSE).
        """
        for attempt in range(retries + 1):
            self.market_data_events[reqId] = threading.Event()
            self.market_data[reqId] = {}
            self.reqMarketDataType(3) # Delayed Frozen if necessary, or 1 for live
            self.reqMktData(reqId, contract, "", False, False, [])

            # Wait for meaningful data (Last/Close)
            got_data = self.market_data_events[reqId].wait(timeout=5)

            ticks = self.market_data.get(reqId, {})
            price = ticks.get(4) # Last
            if price is None:
                price = ticks.get(9) # Close

            if price is not None:
                self.cancelMktData(reqId)
                return price

            # fallback to any available if we timed out but got something else (e.g. Bid/Ask midpoint?)
            if ticks:
                price = ticks.get(1) or ticks.get(2) # Bid or Ask
                if price:
                    self.cancelMktData(reqId)
                    return price

            self.cancelMktData(reqId)
            if attempt < retries:
                time.sleep(1)

        return None

    def get_option_market_data_sync(self, reqId: int, contract: Contract, retries=1):
        """
        Synchronous wrapper for option market data including IV and Delta.
        """
        for attempt in range(retries + 1):
            self.market_data_events[reqId] = threading.Event()
            self.market_data[reqId] = {}
            self.reqMarketDataType(3)
            self.reqMktData(reqId, contract, "", False, False, [])

            # Wait for data (timeout 5s)
            self.market_data_events[reqId].wait(timeout=5)

            res = self.market_data.get(reqId, {}).get(13) # tickType 13 is MODEL_OPTION
            if res is None:
                # Try tickType 10, 11, 12 if 13 is missing (Bid/Ask/Last IV)
                for tt in [10, 11, 12]:
                    val = self.market_data.get(reqId, {}).get(tt)
                    if val is not None:
                        res = {'iv': val, 'delta': 0, 'price': 0}
                        break

            if res is not None:
                self.cancelMktData(reqId)
                return res

            self.cancelMktData(reqId)
            if attempt < retries:
                time.sleep(1)

        return None

    def get_smile_data_sync(self, reqId_base: int, symbol: str, expiry: str, strikes: list, spot_price: float):
        """
        Fetch IVs for ATM, 25-Delta Call, and 25-Delta Put.
        """
        from src.ibkr.contract import create_option_contract

        # 1. ATM strike (closest to spot)
        atm_strike = min(strikes, key=lambda x: abs(x - spot_price))

        # 2. Estimate 25D strikes using ATM IV as a proxy if we don't have them
        # For simplicity, we'll fetch a few strikes and pick the ones closest to target deltas
        # or just fetch ATM first to get a better estimate.

        atm_contract = create_option_contract(symbol, expiry, atm_strike, "C")
        atm_data = self.get_option_market_data_sync(reqId_base, atm_contract)

        if not atm_data or not atm_data.get('iv'):
            return None

        atm_iv = atm_data['iv']

        # 3. Find 25D Call and 25D Put
        # We search strikes for delta closest to 0.25 and -0.25
        best_call_strike = None
        best_call_delta_diff = float('inf')
        best_call_iv = None
        best_put_strike = None
        best_put_delta_diff = float('inf')
        best_put_iv = None

        # To avoid fetching all strikes, use BS to estimate which strikes are near 25-delta
        # d1 = (ln(S/K) + (r + sigma^2/2)t) / (sigma * sqrt(t))
        # Delta = N(d1) for calls. For 0.25 delta, d1 approx -0.67
        # ln(S/K) approx -0.67 * sigma * sqrt(t) - (r + sigma^2/2)t
        # K approx S * exp(0.67 * sigma * sqrt(t) + (r + sigma^2/2)t)

        t = max(1/365, (datetime.datetime.strptime(expiry, "%Y%m%d").date() - datetime.date.today()).days / 365)
        r = 0.045
        sigma = atm_iv

        # Call 25D estimate strike
        k_call_est = spot_price * np.exp(0.67 * sigma * np.sqrt(t) + (r + sigma**2/2)*t)
        # Put 25D estimate strike
        k_put_est = spot_price * np.exp(-0.67 * sigma * np.sqrt(t) + (r + sigma**2/2)*t)

        # Pick 3 closest strikes for each
        relevant_call_strikes = sorted(strikes, key=lambda x: abs(x - k_call_est))[:3]
        relevant_put_strikes = sorted(strikes, key=lambda x: abs(x - k_put_est))[:3]

        for i, s in enumerate(relevant_call_strikes):
            c = create_option_contract(symbol, expiry, s, "C")
            data = self.get_option_market_data_sync(reqId_base + 1 + i, c)
            if data and data.get('delta'):
                d = data['delta']
                if abs(d - 0.25) < best_call_delta_diff:
                    best_call_delta_diff = abs(d - 0.25)
                    best_call_iv = data['iv']

        for i, s in enumerate(relevant_put_strikes):
            p = create_option_contract(symbol, expiry, s, "P")
            data = self.get_option_market_data_sync(reqId_base + 10 + i, p)
            if data and data.get('delta'):
                d = data['delta']
                if abs(d - (-0.25)) < best_put_delta_diff:
                    best_put_delta_diff = abs(d - (-0.25))
                    best_put_iv = data['iv']

        if best_call_iv and best_put_iv:
            rr_25 = best_call_iv - best_put_iv
            str_25 = 0.5 * (best_call_iv + best_put_iv) - atm_iv
            return {
                'atm_iv': atm_iv,
                'rr_25': rr_25,
                'str_25': str_25
            }
        return None

    def refresh_positions(self):
        self.positions = []
        self.position_event.clear()
        self.reqPositions()
        self.position_event.wait(timeout=5)
        return self.positions

    def place_order(self, contract: Contract, order: Order):
        if self.next_valid_order_id is None:
            print("Not connected")
            return
        self.placeOrder(self.next_valid_order_id, contract, order)
        self.next_valid_order_id += 1

    def get_account_summary(self):
        # Simplified
        pass
