import unittest
from src.api import ROUTES


class RoutesRegistryTest(unittest.TestCase):
    def test_closed_route_surface(self):
        expected_routes = {"/stock", "/reserve", "/dispense", "/override-expiry"}
        self.assertEqual(set(ROUTES), expected_routes)


if __name__ == "__main__":
    unittest.main()
