import numpy as np

class DynamicRiskAgent:
    def __init__(self, base_allocation=0.1, base_risk_threshold=0.30):
        self.base_allocation = base_allocation
        self.base_risk_threshold = base_risk_threshold # Max Risk of Reversal (e.g. 30%)

    def analyze_and_adjust(self, atm_iv, rr_25, str_25):
        """
        Analyze market variables and return adjusted trading parameters.
        - atm_iv: ATM Implied Volatility
        - rr_25: 25-delta Risk Reversal (Call IV - Put IV)
        - str_25: 25-delta Strangle (0.5*(Call IV + Put IV) - ATM IV)
        """

        # 1. Start with base parameters
        adjusted_allocation = self.base_allocation
        adjusted_risk_threshold = self.base_risk_threshold

        # 2. Adjust for Volatility Level (ATM IV)
        # If IV is very high (> 50%), reduce allocation to stay safe
        if atm_iv > 0.50:
            adjusted_allocation *= 0.7
        elif atm_iv < 0.20:
            # Low vol, can afford slightly more allocation
            adjusted_allocation *= 1.2

        # 3. Adjust for Skew (RR 25)
        # RR = Call IV - Put IV. Negative RR means Put IV > Call IV (typical in equity)
        # If RR is very negative (e.g. < -0.05), it means market is paying a high premium for puts.
        # We can capitalize by selling puts, but we should be more conservative with the strike.
        if rr_25 < -0.05:
            # High fear. Tighten risk of reversal threshold (sell further OTM)
            adjusted_risk_threshold *= 0.8
            # But maybe keep allocation similar because premium is high
        elif rr_25 > 0.02:
            # Unusual call skew. Market might be overheating.
            adjusted_risk_threshold *= 0.9
            adjusted_allocation *= 0.8

        # 4. Adjust for Kurtosis/Fat Tails (STR 25)
        # High STR relative to ATM means expensive wings.
        # str_ratio = str_25 / atm_iv
        str_ratio = str_25 / atm_iv if atm_iv > 0 else 0
        if str_ratio > 0.1: # Threshold for fat tails
            # Fat tails detected. Reduce allocation and tighten risk threshold significantly.
            adjusted_allocation *= 0.6
            adjusted_risk_threshold *= 0.7

        # 5. Safety Bounds
        adjusted_allocation = max(0.01, min(adjusted_allocation, 0.20))
        adjusted_risk_threshold = max(0.10, min(adjusted_risk_threshold, 0.40))

        return {
            "allocation": adjusted_allocation,
            "risk_threshold": adjusted_risk_threshold,
            "is_market_stable": str_ratio < 0.15
        }

    def evaluate_trade(self, risk_of_reversal, adjusted_params):
        """
        Evaluate if a specific trade fits the current dynamic parameters.
        """
        if risk_of_reversal > adjusted_params['risk_threshold']:
            return False, f"Risk of Reversal {risk_of_reversal:.2%} exceeds dynamic limit {adjusted_params['risk_threshold']:.2%}"

        return True, "Trade within dynamic limits"
