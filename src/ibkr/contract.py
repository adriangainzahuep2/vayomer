from ibapi.contract import Contract

def create_stock_contract(symbol, exchange="SMART", currency="USD"):
    contract = Contract()
    contract.symbol = symbol
    contract.secType = "STK"
    contract.exchange = exchange
    contract.currency = currency
    return contract

def create_option_contract(symbol, expiry, strike, right, multiplier="100", exchange="SMART", currency="USD"):
    contract = Contract()
    contract.symbol = symbol
    contract.secType = "OPT"
    contract.lastTradeDateOrContractMonth = expiry
    contract.strike = strike
    contract.right = right # "C" or "P"
    contract.multiplier = multiplier
    contract.exchange = exchange
    contract.currency = currency
    return contract
