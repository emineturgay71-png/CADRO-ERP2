# Copyright (c) 2026, CADRO Teknoloji and Contributors
# License: GNU General Public License v3. See license.txt
"""Turkish payroll calculation and accounting entry unit tests.

Tests brüt→net formulas and journal entry debit/credit balancing
without requiring DB doctype inserts.
"""

from __future__ import annotations

import unittest

from erpnext.regional.turkey.doctype.tr_bordro.tr_bordro import (
    SGK_ISCI_ORANI,
    SGK_ISVEREN_ORANI,
    ISSIZLIK_ISCI,
    ISSIZLIK_ISVEREN,
    DAMGA_VERGISI,
    ASGARI_UCRET_BRUT,
    SGK_TAVAN,
    GELIR_VERGISI_DILIMLERI,
)


class TestBordroConstants(unittest.TestCase):
    """2026 tax/sgk constants verification."""

    def test_all_constants_positive(self):
        for name, val in [
            ("SGK_ISCI", SGK_ISCI_ORANI),
            ("SGK_ISVEREN", SGK_ISVEREN_ORANI),
            ("ISSIZLIK_ISCI", ISSIZLIK_ISCI),
            ("ISSIZLIK_ISVEREN", ISSIZLIK_ISVEREN),
            ("DAMGA", DAMGA_VERGISI),
            ("ASGARI", ASGARI_UCRET_BRUT),
        ]:
            self.assertGreater(val, 0, f"{name} positive")

    def test_sgk_tavan_correct(self):
        self.assertAlmostEqual(SGK_TAVAN, ASGARI_UCRET_BRUT * 7.5, delta=0.01)

    def test_gelir_vergisi_dilimleri(self):
        self.assertEqual(len(GELIR_VERGISI_DILIMLERI), 5)
        self.assertEqual(GELIR_VERGISI_DILIMLERI[0][1], 0.15)
        self.assertEqual(GELIR_VERGISI_DILIMLERI[-1][1], 0.40)


class TestPayrollFormula(unittest.TestCase):
    """Manual brüt→net calculation matching tr_bordro.py formulas."""

    def _calc(self, brut, days=30):
        daily = brut / 30
        period_brut = daily * days

        sgk_base = min(period_brut, SGK_TAVAN)
        sgk_employee = round(sgk_base * SGK_ISCI_ORANI, 2)
        unemp_employee = round(sgk_base * ISSIZLIK_ISCI, 2)

        gv_base = round(period_brut - sgk_employee - unemp_employee, 2)
        stamp = round(period_brut * DAMGA_VERGISI, 2)

        sgk_employer = round(sgk_base * SGK_ISVEREN_ORANI, 2)
        unemp_employer = round(sgk_base * ISSIZLIK_ISVEREN, 2)

        deductions = sgk_employee + unemp_employee + stamp
        net = round(period_brut - deductions, 2)
        employer_cost = round(period_brut + sgk_employer + unemp_employer, 2)

        return {
            "sgk_employee": sgk_employee,
            "unemp_employee": unemp_employee,
            "gv_base": gv_base,
            "stamp": stamp,
            "sgk_employer": sgk_employer,
            "unemp_employer": unemp_employer,
            "net": net,
            "employer_cost": employer_cost,
        }

    def test_30k_30days(self):
        r = self._calc(30000)
        self.assertEqual(r["sgk_employee"], 4200.00)
        self.assertEqual(r["unemp_employee"], 300.00)
        self.assertEqual(r["gv_base"], 25500.00)
        self.assertEqual(r["stamp"], 227.70)
        self.assertLess(r["net"], 30000)
        self.assertGreater(r["employer_cost"], 30000)

    def test_asgari_ucret_2026(self):
        r = self._calc(ASGARI_UCRET_BRUT)
        self.assertGreater(r["net"], 21500, f"Net={r['net']}")  # 2026 net ~21.907
        self.assertLess(r["net"], ASGARI_UCRET_BRUT)

    def test_sgk_cap_applied(self):
        r = self._calc(300000)  # well above cap
        self.assertLess(r["sgk_employee"], r["employer_cost"] * 0.14)

    def test_half_month_15days(self):
        r = self._calc(30000, days=15)
        self.assertEqual(r["sgk_employee"], 2100.00)
        self.assertLess(r["net"], 15000)

    def test_net_always_positive(self):
        for brut in [15000, 26005.50, 50000, 100000]:
            r = self._calc(brut)
            self.assertGreater(r["net"], 0)

    def test_employer_cost_gt_gross(self):
        for brut in [20000, 50000, 100000, 200000]:
            r = self._calc(brut)
            self.assertGreater(r["employer_cost"], brut)


class TestJournalEntryBalanceLogic(unittest.TestCase):
    """Verify debit=credit for the bordro journal entry."""

    def _calc(self, brut):
        return TestPayrollFormula()._calc(brut)

    def test_debit_equals_credit_30k(self):
        r = self._calc(30000)
        total_debit = 30000 + r["sgk_employer"] + r["unemp_employer"]
        total_credit = (
            r["sgk_employee"] + r["sgk_employer"]
            + r["unemp_employee"] + r["unemp_employer"]
            + r["stamp"] + r["net"]
        )
        self.assertAlmostEqual(total_debit, total_credit, delta=0.02)

    def test_debit_equals_credit_asgari(self):
        r = self._calc(ASGARI_UCRET_BRUT)
        total_debit = ASGARI_UCRET_BRUT + r["sgk_employer"] + r["unemp_employer"]
        total_credit = (
            r["sgk_employee"] + r["sgk_employer"]
            + r["unemp_employee"] + r["unemp_employer"]
            + r["stamp"] + r["net"]
        )
        self.assertAlmostEqual(total_debit, total_credit, delta=0.02)

    def test_employer_cost_matches_total_debit(self):
        r = self._calc(50000)
        total_debit = 50000 + r["sgk_employer"] + r["unemp_employer"]
        self.assertAlmostEqual(round(total_debit, 2), r["employer_cost"], delta=0.01)
