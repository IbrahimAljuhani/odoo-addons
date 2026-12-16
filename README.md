# odoo-addons — Odoo 19 (`19.0`)

Modules for **Odoo 19**, by Ibrahim Aljuhani. About the project and the other
versions: [main branch](../../tree/main).

[العربية](#العربية) · Website: [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · Contact: info@ia.sa

## Modules

| Module | What it does | Version |
|---|---|---|
| *(coming soon)* | | |

Module versions start with the Odoo version: `19.0.1.2.0` is module version 1.2.0
for Odoo 19.

## Install

On a server installed with
[InstallOdooScript](https://github.com/IbrahimAljuhani/InstallOdooScript). Replace
`prod` with your instance and `MODULE_NAME` with the module:

```bash
git clone --depth 1 -b 19.0 https://github.com/IbrahimAljuhani/odoo-addons.git /tmp/odoo-addons
sudo cp -r /tmp/odoo-addons/MODULE_NAME /prod/custom/addons/
sudo chown -R prod:prod /prod/custom/addons/MODULE_NAME
sudo systemctl restart prod-server
rm -rf /tmp/odoo-addons
```

Then in Odoo:
1. Turn on developer mode (`?debug=1`).
2. Go to **Apps → Update Apps List**.
3. Remove the "Apps" filter, search for the module and install it.

**Update** a module later: copy the new folder the same way, then run
`sudo odoo-manage update-modules --instance prod --modules MODULE_NAME`. It takes a
backup first and rolls back if the update fails.

Try a module on a copy of your database first:
`sudo odoo-manage duplicate --instance prod --db mydb --to mydb_test --neutralize`.

## Security and license

- **Vulnerabilities:** report them privately to info@ia.sa, not in a public issue.
- **License:** [LGPL-3.0](LICENSE).
- **Independence:** an independent project, not affiliated with Odoo S.A.

---

## العربية

موديلات **Odoo 19** من إعداد إبراهيم الجهني. التعريف بالمشروع وبقية الإصدارات في
[الفرع الرئيسي](../../tree/main).

### التثبيت

الأوامر في قسم Install أعلاه. استبدل `prod` باسم نسختك، و`MODULE_NAME` باسم الموديل. ثم في Odoo:
1. فعّل وضع المطوّر (`?debug=1`).
2. اذهب إلى **التطبيقات ← تحديث قائمة التطبيقات**.
3. احذف فلتر «التطبيقات»، وابحث عن الموديل وثبّته.

**جرّب أولاً على نسخة من قاعدة البيانات.** وللتحديث لاحقاً استخدم
`odoo-manage update-modules`: يأخذ نسخة احتياطية قبل التحديث، ويرجع كل شيء كما كان إذا فشل.

الثغرات: أبلغ عنها بشكل خاص على info@ia.sa. مشروع مستقل، غير تابع لشركة Odoo S.A.
