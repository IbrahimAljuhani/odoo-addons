# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .boxes import CHECK_DEFAULT_LEVEL, CHECK_SELECTION, CORRECTION_LIMIT, LEVEL_SELECTION

SETTINGS_GROUP = "sa_vat_return.group_sa_vat_settings"
# The company settings of the return and their default (Restore defaults).
COMPANY_DEFAULTS = {
    "sa_vat_correction_limit": CORRECTION_LIMIT,
    "sa_vat_correction_basis": "direction",
    "sa_vat_carry_forward": "auto",
    "sa_vat_negative_style": "minus",
}
LEVEL_RANK = {"off": 0, "warning": 1, "block": 2}


def _check_settings_right(env):
    if not env.su and not env.user.has_group(SETTINGS_GROUP):
        self = env["res.users"]  # Odoo 17 has no env._: _() reads the language from self.env
        raise AccessError(_("Only members of the group “Saudi VAT Return: manage settings” can change "
                        "the settings of the VAT return."))


class ResCompany(models.Model):
    _inherit = "res.company"

    sa_vat_correction_limit = fields.Float(
        string="Correction limit", default=CORRECTION_LIMIT,
        help="Article 63: corrections of a filed return below this amount go in box 14 of the next "
             "return; from it, the original return is amended. SAR 15,000 by default.")
    sa_vat_correction_basis = fields.Selection(
        [("direction", "Per direction"), ("net", "Net")],
        string="Limit applies to", default="direction", required=True,
        help="Per direction: underpaid and overpaid corrections are each compared with the limit. "
             "Net: their difference is.")
    sa_vat_carry_forward = fields.Selection(
        [("auto", "From the previous return"), ("manual", "Entered by hand")],
        string="VAT credit carried forward (box 15)", default="auto", required=True,
        help="From the previous return: a new return starts with the previous one's net VAT "
             "claimed (negative box 16). By hand: box 15 starts at zero, e.g. when credits are "
             "refunded rather than carried forward.")
    sa_vat_negative_style = fields.Selection(
        [("minus", "-1,200.00"), ("parentheses", "(1,200.00)")],
        string="Negative amounts", default="minus", required=True,
        help="How negative amounts are written in the PDF and the Excel file of the return.")
    sa_vat_check_level_ids = fields.One2many(
        "sa.vat.return.check.level", "company_id", string="Check levels")

    def write(self, vals):
        """Only the settings group changes the return's settings; every change is logged."""
        changes = []
        for name in set(COMPANY_DEFAULTS) & set(vals):
            field = self._fields[name]
            new = field.convert_to_cache(vals[name], self)
            for company in self:
                old = company[name]
                if old != new:
                    changes.append((company, name, old, new))
        if changes:
            _check_settings_right(self.env)
        res = super().write(vals)
        Log = self.env["sa.vat.return.settings.log"].sudo()
        for company, name, old, new in changes:
            Log.create({"company_id": company.id, "setting": name, "old_value": str(old),
                        "new_value": str(new), "reason": self.env.context.get("sa_vat_settings_reason")})
        return res

    def _sa_vat_check_levels(self):
        """{check code: level} of the company; checks without a record keep their default."""
        self.ensure_one()
        levels = dict(CHECK_DEFAULT_LEVEL)
        levels.update({rec.code: rec.level for rec in self.sudo().sa_vat_check_level_ids})
        return levels

    def _sa_vat_ensure_check_levels(self):
        """One record per check, so all of them show in the list (created at their default)."""
        Level = self.env["sa.vat.return.check.level"].sudo()
        for company in self:
            have = set(company.sudo().sa_vat_check_level_ids.mapped("code"))
            Level.create([
                {"company_id": company.id, "code": code, "level": CHECK_DEFAULT_LEVEL[code]}
                for code, _label in CHECK_SELECTION if code not in have
            ])

    def _sa_vat_restore_defaults(self):
        """Settings and check levels back to their defaults (logged, reason "Defaults restored")."""
        _check_settings_right(self.env)
        reason = _("Defaults restored")
        ctx = dict(self.env.context, sa_vat_settings_reason=reason)
        for company in self:
            company.with_context(ctx).write(dict(COMPANY_DEFAULTS))
            for rec in company.sa_vat_check_level_ids:
                if rec.level != rec.default_level:
                    rec.with_context(ctx).write({"level": rec.default_level, "reason": reason})


class SaVatReturnCheckLevel(models.Model):
    _name = "sa.vat.return.check.level"
    _description = "Saudi VAT Return Check Level"
    _order = "sequence, id"

    company_id = fields.Many2one(
        "res.company", string="Company", required=True, ondelete="cascade", index=True, readonly=True)
    code = fields.Selection(CHECK_SELECTION, string="Check", required=True, readonly=True)
    sequence = fields.Integer(string="Sequence", compute="_compute_sequence", store=True)
    level = fields.Selection(LEVEL_SELECTION, string="Level", required=True)
    default_level = fields.Selection(LEVEL_SELECTION, string="Default", compute="_compute_default_level")
    reason = fields.Char(
        string="Reason", help="Required when a check is made weaker (blocking to warning, or to off).")

    _sql_constraints = [
        ("company_code_unique", "UNIQUE (company_id, code)", "Each check has one level per company."),
    ]

    @api.depends("code")
    def _compute_sequence(self):
        order = [code for code, _label in CHECK_SELECTION]
        for rec in self:
            rec.sequence = order.index(rec.code) if rec.code in order else 0

    @api.depends("code")
    def _compute_default_level(self):
        for rec in self:
            rec.default_level = CHECK_DEFAULT_LEVEL.get(rec.code)

    def write(self, vals):
        if "level" not in vals:
            return super().write(vals)
        _check_settings_right(self.env)
        changes = [(rec, rec.level) for rec in self if rec.level != vals["level"]]
        reason = (vals.get("reason") or "").strip()
        weaker = [rec for rec, old in changes if LEVEL_RANK[vals["level"]] < LEVEL_RANK[old]]
        if weaker and not reason:
            raise UserError(_("Give the reason for making these checks weaker: %s.",
                              ", ".join(rec._fields["code"].convert_to_export(rec.code, rec) for rec in weaker)))
        res = super().write(vals)
        Log = self.env["sa.vat.return.settings.log"].sudo()
        for rec, old in changes:
            Log.create({"company_id": rec.company_id.id, "setting": f"check:{rec.code}",
                        "old_value": old, "new_value": vals["level"], "reason": reason or False})
        # the reason column explains why a check is weaker than its default: once it is not, clear it
        # (the log keeps it)
        back = self.filtered(lambda r: r.reason and LEVEL_RANK[r.level] >= LEVEL_RANK[r.default_level])
        if back:
            super(SaVatReturnCheckLevel, back).write({"reason": False})
        return res


class SaVatReturnSettingsLog(models.Model):
    """Who changed which setting of the VAT return, when, and why. Written by the module only."""
    _name = "sa.vat.return.settings.log"
    _description = "Saudi VAT Return Settings Log"
    _order = "id desc"

    company_id = fields.Many2one("res.company", string="Company", required=True, index=True, readonly=True)
    user_id = fields.Many2one(
        "res.users", string="Changed by", default=lambda self: self.env.user, readonly=True)
    date = fields.Datetime(string="Date", default=fields.Datetime.now, readonly=True)
    setting = fields.Char(string="Setting key", readonly=True)
    old_value = fields.Char(string="Old value key", readonly=True)
    new_value = fields.Char(string="New value key", readonly=True)
    setting_name = fields.Char(string="Setting", compute="_compute_display_values")
    old_display = fields.Char(string="Before", compute="_compute_display_values")
    new_display = fields.Char(string="After", compute="_compute_display_values")
    reason = fields.Char(string="Reason", readonly=True)

    @api.depends("setting", "old_value", "new_value")
    @api.depends_context("lang")
    def _compute_display_values(self):
        Company = self.env["res.company"]
        Level = self.env["sa.vat.return.check.level"]
        checks = dict(Level._fields["code"]._description_selection(self.env))
        levels = dict(Level._fields["level"]._description_selection(self.env))
        for rec in self:
            key = rec.setting or ""
            if key.startswith("check:"):
                rec.setting_name = checks.get(key[6:], key)
                rec.old_display = levels.get(rec.old_value, rec.old_value)
                rec.new_display = levels.get(rec.new_value, rec.new_value)
                continue
            field = Company._fields.get(key)
            rec.setting_name = field._description_string(self.env) if field else key
            if field and field.type == "float":
                rec.old_display, rec.new_display = (
                    f"{float(v):,.2f}" if v not in (None, False, "") else "" for v in (rec.old_value, rec.new_value))
                continue
            options = dict(field._description_selection(self.env)) if field and field.type == "selection" else {}
            rec.old_display = options.get(rec.old_value, rec.old_value)
            rec.new_display = options.get(rec.new_value, rec.new_value)


class SaVatReturnAiExport(models.TransientModel):
    """The company's VAT return settings as text, to paste into an AI assistant. No amounts,
    no customer or user names, no VAT numbers: only the settings, levels, reasons and changes."""
    _name = "sa.vat.return.ai.export"
    _description = "Saudi VAT Return settings for an AI assistant"

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True,
                                 default=lambda self: self.env.company)
    content = fields.Text(string="Text to copy", compute="_compute_content")

    @api.depends("company_id")
    @api.depends_context("lang")
    def _compute_content(self):
        for rec in self:
            rec.content = rec.company_id.sudo()._sa_vat_ai_summary()


class ResCompanyAiSummary(models.Model):
    _inherit = "res.company"

    def _sa_vat_ai_summary(self):
        """Markdown text for an AI assistant (see SaVatReturnAiExport)."""
        self.ensure_one()
        from odoo import release
        from .res_config_settings import GUIDE_URL

        env = self.env
        lang = "ar" if (env.lang or "").startswith("ar") else "en"
        self._sa_vat_ensure_check_levels()
        Level = env["sa.vat.return.check.level"]
        levels = dict(Level._fields["level"]._description_selection(env))
        module = env["ir.module.module"].sudo().search([("name", "=", "sa_vat_return")], limit=1)
        edi = env["ir.module.module"].sudo().search([("name", "=", "l10n_sa_edi"), ("state", "=", "installed")], limit=1)

        def label(name):
            return self._fields[name]._description_string(env)

        def value(name):
            field = self._fields[name]
            if field.type == "float":
                return f"{self[name]:,.2f}"
            return dict(field._description_selection(env)).get(self[name], self[name])

        yes, no = _("yes"), _("no")
        out = [
            _("I use the Saudi VAT Return module in Odoo. Below are my company's settings for it. "
              "Help me understand them and whether they suit my business. You assist; my accountant decides. "
              "The settings guide explains each setting and its default:"),
            "",
            f"- {GUIDE_URL[lang]}",
            "- https://odoo.ia.sa/docs/sa-vat-return-settings.md",
            "",
            _("This text holds no amounts, no customer names and no VAT numbers."),
            "",
            "## " + _("Context"),
            "",
            f"- Odoo {release.version_info[0]}, sa_vat_return {module.latest_version or ''}",
            "- " + _("E-invoicing module (l10n_sa_edi) installed: %s", yes if edi else no),
            "",
            "## " + _("Settings"),
            "",
        ]
        for name in COMPANY_DEFAULTS:
            default = self._fields[name].convert_to_cache(COMPANY_DEFAULTS[name], self)
            mark = "" if self[name] == default else " " + _("(changed from the default)")
            out.append(f"- {label(name)}: {value(name)}{mark}")
        out += ["", "## " + _("Checks before filing"), "",
                "| # | %s | %s | %s | %s |" % (_("Check"), _("Level"), _("Default"), _("Reason")),
                "|---|---|---|---|---|"]
        for i, rec in enumerate(self.sa_vat_check_level_ids.sorted("sequence"), 1):
            check = rec._fields["code"].convert_to_export(rec.code, rec)
            reason = (rec.reason or "").replace("|", "/") if rec.level != rec.default_level else ""
            out.append(f"| {i} | {check} | {levels.get(rec.level)} | {levels.get(rec.default_level)} | {reason} |")
        out += ["", "- " + _("Always blocking, cannot be changed: journal items with VAT tags the module does not know.")]
        logs = env["sa.vat.return.settings.log"].sudo().search([("company_id", "=", self.id)], limit=10)
        if logs:
            # oldest first, with the time: an assistant reads a list top to bottom as it happened.
            # "from ... to ..." rather than an arrow, which turns around in right-to-left text.
            out += ["", "## " + _("Recent changes, oldest first"), ""]
            for log in logs.sorted("id"):
                when = fields.Datetime.context_timestamp(self, log.date).strftime("%Y-%m-%d %H:%M")
                line = _("%(when)s: %(setting)s, from %(old)s to %(new)s", when=when, setting=log.setting_name,
                         old=log.old_display, new=log.new_display)
                if log.reason:
                    line += " " + _("(reason: %s)", log.reason)
                out.append("- " + line)
        return "\n".join(out) + "\n"
