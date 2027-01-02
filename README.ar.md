<div dir="rtl">

# odoo-addons — Odoo 18 (`18.0`)

**موديلات Odoo 18 مفتوحة المصدر**

المطوّر: إبراهيم الجهني · [English](README.md) · الموقع: [odoo.ia.sa/modules](https://odoo.ia.sa/modules/) · التواصل: odoo@ia.sa

التعريف بالمشروع وبقية الإصدارات في [الفرع الرئيسي](../../tree/main/README.ar.md).

## الموديلات

| الموديل | ماذا يفعل | الإصدار |
|---|---|---|
| [currency_sar_symbol](currency_sar_symbol/README.ar.md) | يعرض رمز الريال السعودي الجديد (U+20C1) لمبالغ الريال في كل مكان: الواجهة ونقطة البيع وتقارير PDF والموقع والبوابة | `18.0.1.0.2` |
| [ia_account_reports](ia_account_reports/README.ar.md) | ميزان المراجعة ودفتر الأستاذ العام على الشاشة وفي PDF وExcel، بأرصدة افتتاحية صحيحة؛ موجه للسوق السعودي | `18.0.1.0.1` |
| [ia_accounting](ia_accounting/README.ar.md) | للنسخة المجتمعية فقط: تطبيق المحاسبة بقوائم المحاسبة الكاملة في Odoo، ومستويا الصلاحية «محاسب» و«للقراءة فقط»؛ موجه للسوق السعودي | `18.0.1.0.0` |
| [ia_financial_statements](ia_financial_statements/README.ar.md) | القوائم المالية الخمس للمنشأة الصغيرة، مع فحوص قبل الإيداع، على الشاشة وفي PDF وExcel؛ موجه للسوق السعودي | `18.0.1.0.0` |
| [ia_assets](ia_assets/README.ar.md) | الأصول الثابتة: إهلاك بالقسط الثابت يرحله Odoo، وأصول من فواتير الموردين، وبيع واستبعاد، وجدول الإهلاك في PDF وExcel؛ للمجتمعي فقط، موجه للسوق السعودي | `18.0.1.0.0` |
| [ia_zakat](ia_zakat/README.ar.md) | إقرار الزكاة لشركة تمسك حسابات: الوعاء من القوائم المالية بترتيب إقرار الهيئة، والحدان، والنسبة بالأيام، والملكية المختلطة، والاستثمارات، وقيد المخصص، وورقة العمل في PDF وExcel؛ موجه للسوق السعودي | `18.0.1.0.0` |
| [ia_fiscal_year](ia_fiscal_year/README.ar.md) | للنسخة المجتمعية فقط: السنوات المالية، وقيد إقفال السنة (صافي الدخل إلى الأرباح المحتجزة)، وإعادة الفتح، وشاشة تواريخ الإقفال؛ موجه للسوق السعودي | `18.0.1.0.1` |
| [pos_pager_number](pos_pager_number/README.ar.md) | نقطة البيع: يسجّل رقم جهاز نداء العميل في الطلب ويطبعه بخط كبير على الفاتورة | `18.0.1.2.2` |
| [sa_vat_return](sa_vat_return/README.ar.md) | السعودية: إقرار ضريبة القيمة المضافة من القيود المرحلة كما تطلبه الهيئة: النموذج الرسمي، وتصحيحات البند 14، وفحوص قبل التقديم، وملفا PDF وExcel | `18.0.1.2.2` |
| [sa_wht_return](sa_wht_return/README.ar.md) | السعودية: إقرار ضريبة الاستقطاع الشهري كما تطلبه الهيئة، محسوبا في شهر الدفع: نموذج الهيئة بأنواعه الثلاثة عشر وجداولها، وبنود Odoo الثمانية، وملحق الدفعات، وفحوص قبل التقديم، وملفا PDF وExcel | `18.0.1.1.0` |
| [web_modern_ui](web_modern_ui/README.ar.md) | للنسخة المجتمعية فقط: شاشة تطبيقات كاملة ببحث فوري وترتيب بالسحب، وشريط علوي بهوية واضحة، ووضع داكن، وزر لتبديل اللغة، وخط موحّد للعربية والإنجليزية | `18.0.1.1.2` |

رقم إصدار الموديل يبدأ بإصدار Odoo. مثلاً `18.0.1.2.0` يعني الإصدار 1.2.0 من الموديل لـ Odoo 18.

## التثبيت

1. **انسخ مجلد الموديل** إلى أحد مجلدات `addons_path` في Odoo، ثم أعد تشغيل Odoo.
2. في Odoo فعّل **وضع المطوّر** (`?debug=1`).
3. اذهب إلى **التطبيقات ← تحديث قائمة التطبيقات**.
4. احذف فلتر «التطبيقات»، وابحث عن الموديل وثبّته.

جرّب الموديل على نسخة من قاعدة البيانات قبل تثبيته على قاعدتك الفعلية.

### مع InstallOdooScript

على سيرفر مثبّت بـ [InstallOdooScript](https://github.com/IbrahimAljuhani/InstallOdooScript)
من الإصدار 3.3.0، يكفي أمر واحد: يعرض موديلات إصدارك، ويأخذ نسخة احتياطية من القاعدة،
ويثبّت الموديل، ويرجع كل شيء إن فشل.

</div>

```bash
sudo odoo-manage addons --instance prod                                          # القائمة
sudo odoo-manage addons --instance prod --install MODULE_NAME --db mycompany      # التثبيت
sudo odoo-manage addons --instance prod --update                                 # التحديثات
```

<div dir="rtl">

وهو في القائمة أيضاً: `sudo odoo-manage` ثم **Modules & Updates** ثم **Add modules from odoo-addons**.

في الإصدارات الأقدم، الخطوة 1 هي الأوامر التالية. استبدل `prod` باسم نسختك، و`MODULE_NAME` باسم الموديل:

</div>

```bash
git clone --depth 1 -b 18.0 https://github.com/IbrahimAljuhani/odoo-addons.git /tmp/odoo-addons
sudo cp -r /tmp/odoo-addons/MODULE_NAME /prod/custom/addons/
sudo chown -R prod:prod /prod/custom/addons/MODULE_NAME
sudo systemctl restart prod-server
rm -rf /tmp/odoo-addons
```

<div dir="rtl">

للتحديث لاحقاً: انسخ المجلد الجديد بالطريقة نفسها، ثم شغّل
`sudo odoo-manage update-modules --instance prod --modules MODULE_NAME`. يأخذ هذا الأمر نسخة
احتياطية قبل التحديث، ويرجع كل شيء كما كان إذا فشل.

## الأمان والترخيص

- **الثغرات:** أبلغ عنها بشكل خاص على odoo@ia.sa، وليس في Issue عام.
- **الترخيص:** [LGPL-3.0](LICENSE).
- **الاستقلالية:** مشروع مستقل، غير تابع لشركة Odoo S.A.

</div>
