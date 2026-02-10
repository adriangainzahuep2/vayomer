import unittest
import numpy as np
from src.finance_math.rnd import RNDModel, malz_vol_smile, mixture_log_normal_cdf

class TestRND(unittest.TestCase):
    def test_malz_smile(self):
        # Case where RR and STR are zero (flat smile)
        vol = malz_vol_smile(0.25, 0.20, 0.0, 0.0)
        self.assertAlmostEqual(vol, 0.20)

        # Case with skew
        vol_call = malz_vol_smile(0.75, 0.20, 0.02, 0.0) # 25D Call
        vol_put = malz_vol_smile(0.25, 0.20, 0.02, 0.0)  # 25D Put
        self.assertAlmostEqual(vol_call - vol_put, -0.02) # RR = Call - Put, but Malz uses RR in formula differently?
        # Malz: vol = atm - 2*rr*(d-0.5)
        # d=0.75: vol = atm - 2*rr*0.25 = atm - 0.5rr
        # d=0.25: vol = atm - 2*rr*-0.25 = atm + 0.5rr
        # vol(0.75) - vol(0.25) = -rr. Correct.

    def test_rnd_fitting(self):
        spot = 100.0
        T = 7/365.0
        r = 0.05
        atm_vol = 0.20
        rr_25 = 0.02
        str_25 = 0.01

        model = RNDModel(spot, T, r, atm_vol, rr_25, str_25)

        # Check if params are found
        self.assertEqual(len(model.params), 5)

        # Check risk of reversal for OTM put
        prob = model.calculate_risk_of_reversal(95.0, 'put')
        self.assertTrue(0 < prob < 1)

        # ITM put should have higher probability than OTM put
        prob_itm = model.calculate_risk_of_reversal(105.0, 'put')
        self.assertTrue(prob_itm > prob)

    def test_mixture_cdf_extreme(self):
        # alpha=log(100), beta=0.1 (approx 10% vol for T=1)
        # alpha1=log(100), beta1=0.1, alpha2=log(100), beta2=0.1, theta=0.5
        alpha = np.log(100.0)
        prob = mixture_log_normal_cdf(100.0, alpha, 0.1, alpha, 0.1, 0.5)
        self.assertAlmostEqual(prob, 0.5, places=5)

if __name__ == '__main__':
    unittest.main()
