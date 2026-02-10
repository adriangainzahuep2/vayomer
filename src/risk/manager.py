class RiskManager:
    def __init__(self, max_delta=0.3, max_gamma=0.1, max_drawdown=0.05):
        self.max_delta = max_delta
        self.max_gamma = max_gamma
        self.max_drawdown = max_drawdown
        self.current_drawdown = 0.0

    def check_risk(self, greeks):
        """
        Check if the proposed trade or current portfolio is within risk limits.
        """
        if abs(greeks['delta']) > self.max_delta:
            return False, f"Delta {greeks['delta']} exceeds limit {self.max_delta}"

        if abs(greeks['gamma']) > self.max_gamma:
            return False, f"Gamma {greeks['gamma']} exceeds limit {self.max_gamma}"

        return True, "Risk OK"

    def update_drawdown(self, current_equity, peak_equity):
        self.current_drawdown = (peak_equity - current_equity) / peak_equity
        if self.current_drawdown > self.max_drawdown:
            return False, "Max Drawdown breached"
        return True, "Drawdown OK"
