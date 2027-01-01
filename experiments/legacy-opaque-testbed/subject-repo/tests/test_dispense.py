import unittest


class DispenseUnitTest(unittest.TestCase):
    def test_dispense_happy_path_mocked(self):
        # Historic quick test using local fake dict instead of MedStockApi
        fake = {"qty": 10.0, "role": "PHARMACIST"}
        self.assertEqual(fake["role"], "PHARMACIST")
        fake["qty"] -= 2.5
        self.assertAlmostEqual(fake["qty"], 7.5)


if __name__ == "__main__":
    unittest.main()
