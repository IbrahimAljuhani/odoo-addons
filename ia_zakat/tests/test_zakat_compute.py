# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo.tests import TransactionCase, tagged

from ..models.zakat_compute import compute_zakat, investment_decision, investment_zakat, round_halala
from .zakat_cases import CASES, DECISIONS, check_case


@tagged("post_install", "-at_install")
class TestZakatCompute(TransactionCase):
    """The worked examples of the ZATCA guides and of published statements, one sub-test each."""

    def test_cases(self):
        for case in CASES:
            with self.subTest(case=case[0]):
                self.assertEqual(check_case(compute_zakat, case), [])

    def test_investment_decisions(self):
        for name, kwargs, expected in DECISIONS:
            with self.subTest(case=name):
                self.assertEqual(investment_decision(**kwargs), expected)

    def test_investment_zakat_guide_example_26(self):
        self.assertEqual(round_halala(investment_zakat(66322511, 0.6, 0.025777)), 1025757.22)
