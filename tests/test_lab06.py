"""Internal engineering checks for Lab 06 FET Q-point model."""

import unittest

from src.fet_model import CASES, solve_case


class TestLab06(unittest.TestCase):
    def test_all_cases_valid_and_consistent(self):
        expected = {
            "EE01": (2.0, -2.0, 12.0),
            "EE02": (2.0, -2.0, 9.0),
            "EE03": (4.127017, -1.127017, 6.745967),
            "EE04": (12.5, 1.0, 8.75),
            "EE05": (3.055728, -1.527864, 10.416408),
            "EE06": (11.266028, 0.746794, 7.11378),
            "EE07": (4.0, 4.0, 7.0),
            "EE08": (2.0, 4.0, 10.0),
            "EE09": (4.0, 4.0, 4.0),
        }
        self.assertEqual(set(CASES), set(expected))
        for case, (idq, vgsq, vdsq) in expected.items():
            r = solve_case(case, {})
            self.assertEqual(r.status, "valid", case)
            self.assertAlmostEqual(r.idq_ma, idq, places=4, msg=case)
            self.assertAlmostEqual(r.vgsq_v, vgsq, places=4, msg=case)
            self.assertAlmostEqual(r.vdsq_v, vdsq, places=4, msg=case)
            self.assertAlmostEqual(r.vs_v + r.vdsq_v, r.vd_v, places=4, msg=case)
            # Q lies on load line
            qx, qy = r.q_load["vds"], r.q_load["id"]
            ll = r.load_line
            slope = (ll[1]["id"] - ll[0]["id"]) / (ll[1]["vds"] - ll[0]["vds"])
            self.assertAlmostEqual(ll[0]["id"] + slope * (qx - ll[0]["vds"]), qy, places=4, msg=case)
            # Q transfer equals solved values
            self.assertAlmostEqual(r.q_transfer["vgs"], r.vgsq_v, places=4, msg=case)
            self.assertAlmostEqual(r.q_transfer["id"], r.idq_ma, places=4, msg=case)

    def test_low_vdd_region_warning(self):
        r = solve_case("EE02", {"vdd": 6})
        self.assertEqual(r.status, "warning")
        self.assertIn("VDS", r.message)
        self.assertIn("Shockley", r.message)
        self.assertAlmostEqual(r.idq_ma, 2.0)
        self.assertAlmostEqual(r.vdsq_v, 0.0)

    def test_emos_cutoff(self):
        r = solve_case("EE07", {"vgg": 1})
        self.assertEqual(r.status, "cutoff")
        self.assertEqual(r.idq_ma, 0.0)
        self.assertIn("VT", r.message)

    def test_jfet_positive_vgs_invalid(self):
        r = solve_case("EE01", {"vgg": 1})
        self.assertEqual(r.status, "invalid")
        self.assertFalse(r.ok)
        self.assertIsNone(r.idq_ma)

    def test_sensitivity_rs(self):
        a = solve_case("EE02", {"rs": 1})
        b = solve_case("EE02", {"rs": 2})
        self.assertGreater(a.idq_ma, b.idq_ma)
        self.assertGreater(a.vgsq_v, b.vgsq_v)  # less negative -> larger VGS
        self.assertGreater(b.vdsq_v, a.vdsq_v)

    def test_physical_root_selection(self):
        # EE03 quadratic has 2 roots: 4.127 (physical) and 11.873 (VGS<VP)
        r = solve_case("EE03", {})
        self.assertEqual(len(r.checks) >= 1, True)
        self.assertAlmostEqual(r.idq_ma, 4.127017, places=4)
        self.assertGreaterEqual(r.vgsq_v, -4.0)
        self.assertLessEqual(r.vgsq_v, 0.0)


if __name__ == "__main__":
    unittest.main()
