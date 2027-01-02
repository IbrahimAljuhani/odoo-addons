# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import models

from odoo.addons.ia_financial_statements.models.ia_financial_statement import PL_GROUPS
from odoo.addons.ia_financial_statements.models import statement_lines as sl


class IaFinancialStatement(models.AbstractModel):
    _inherit = "ia.financial.statement"

    def _zakat_book(self, date_from, date_to):
        """The statements of the company of the environment for one zakat year, as the zakat return reads them.

        Returns a dict:
          bs          {line: amount} of the statement of financial position at `date_to`, closing entries
                      included (the profit of the year sits in retained earnings);
          pl          {line: amount} of the statement of profit or loss of the period;
          bs_accounts {line: account ids} behind each line of the statement of financial position (income and
                      expense accounts under retained earnings);
          pl_accounts {line: account ids} behind each line of the statement of profit or loss;
          check       account ids placed by their type only (the accountant should confirm their line);
          balances    {account id: balance at `date_to`} (the investments of the return read their accounts here).
        """
        options = {"posted_only": True, "journal_ids": [], "include_closing": True}
        no_closing = dict(options, include_closing=False)
        raw = {
            "open": self._ia_sums(self._ia_domain(options, date_to=date_from - timedelta(days=1))),
            "close": self._ia_sums(self._ia_domain(options, date_to=date_to)),
            "move": self._ia_sums(self._ia_domain(no_closing, date_from, date_to)),
        }
        account_ids = set()
        for sums in raw.values():
            account_ids |= set(sums)
        accounts = self.env["account.account"].browse(account_ids)
        lines = self._fs_account_lines(accounts)
        values = self._fs_period_values(raw, accounts, lines)
        bs_accounts, pl_accounts, check = {}, {}, []
        for account in accounts:
            line, source = lines.get(account.id, (None, None))
            if line is None:
                continue
            if account.internal_group in PL_GROUPS:
                pl_accounts.setdefault(line, []).append(account.id)
                bs_line = "RetainedEarningsAccumulatedLosses"
            elif line in sl.OCI_LINES:
                bs_line = "OtherComponentsOfEquity"
            elif line == sl.DIVIDENDS:
                bs_line = "RetainedEarningsAccumulatedLosses"
            else:
                bs_line = line
            bs_accounts.setdefault(bs_line, []).append(account.id)
            if source == "check" and raw["close"].get(account.id, (0.0, 0.0, 0.0))[2]:
                check.append(account.id)
        return {"bs": values["bs"], "pl": values["pl"], "bs_accounts": bs_accounts, "pl_accounts": pl_accounts,
                "check": check,
                "balances": {account_id: sums[2] for account_id, sums in raw["close"].items()}}

    def _zakat_label(self, code):
        """The label of a statement line, translated in the language of the environment."""
        for row in sl.BALANCE_SHEET + sl.PROFIT_LOSS:
            if row[0] == code:
                return self.env._(row[2])
        return code
