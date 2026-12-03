# th_project_19

Odoo 19 addon collection.

## `crm_second_currency`

Adds a second (deal) currency to CRM opportunities next to the company
currency: the user picks the deal currency and enters the amount in it
(Revenue Other Currency); the system converts it through the exchange
rate and writes the result into the standard Expected Revenue field in
company currency. Prorated Revenue (Other Currency) shows the
probability-weighted share of the second-currency amount. Both
second-currency amounts are also displayed on the CRM kanban card.

## `mrp_unbuild_multilevel`

Extends Manufacturing → Operations → Unbuild Orders for multi-level BoMs.
A hierarchical **Components** tab lists the level 1 components of the
unbuild order; for every semi-finished component (one having its own
normal BoM) the user chooses *Return as a Whole*, *Disassemble* or *Scrap*.
Disassembling a line loads its sub-components (unlimited depth, BoM and
UoM factors applied), changing the choice back removes the sub-levels and
their previous choices. Raw materials get a scrap quantity (good = total −
scrap). On validation the standard `mrp.unbuild` moves are kept and only
adapted: disassembled semi-finished products never enter the stock, their
components are returned instead; scrapped quantities go to the order's
Scrap Location. Lines are identified by their BoM path (`key`), so the
same product used in different branches keeps independent choices.
See `mrp_unbuild_multilevel/README.md`.

## `mrp_component_alternative`

Defines alternative materials on BOM component lines (priority + active flag),
shows an icon on replenishment lines whose product has alternatives, and lets
users pick & confirm a substitute component on manufacturing orders when the
main component is short (system suggests the first alternative that fully
covers the demand; selection is applied to the component move and reservation).

## `mrp_purchase_need_plan`

Material Need Planning screen (Manufacturing → Planning → Material Need
Planning). Groups open manufacturing component demands by product, shows
each need date on its own row with on-hand stock, chronological forecast
balance, purchase-start and approve-by dates (supplier lead time +
purchase process days from the product card or the Purchase settings
default), and merges the uncovered needs of the selected product groups
into a single `purchase.request` per company. Source moves stay linked
to the request line (`need_move_ids`) for traceability and duplicate
protection.

## `project_critical_path`

Calculates every maximum-duration dependency chain in an Odoo Project using
standard `project.task` dependencies and each task's allocated time.

## `product_extra_fields`

Extends the product card (`product.template`) with extra classification,
responsibility, storage, quality control and purchasing fields: Old Material
No, Material Group, External Material Group, Validity Start date, MIP No +
related MIP responsible, Production Supervisor No + related supervisor,
production / external procurement storage locations, production & purchase
quality-inspection flags, purchase quantity rounding and purchase group
(Direct/Indirect). Ships four central definition models (Material Groups,
External Material Groups, MIP Responsibles, Production Supervisors) managed
under Inventory → Configuration → Products; changing the responsible on a
definition record automatically updates every linked product card.

## `purchase_expected_loading`

Adds a **Sevk Türü** (Shipping Type: Denizyolu, Havayolu, Karayolu,
Demiryolu) field on the purchase order's Other Information tab and an
**Expected Loading** (Beklenen Yükleme) date right above Expected Arrival —
both on the order header and on each order line, behaving like Expected
Arrival (header value cascades to lines, a line-level edit wins). Vendor
pricelist lines (`product.supplierinfo`) get a per-shipping-type transit-days
table; when a shipping type is selected on the order, each line's expected
loading date is computed as `expected arrival − transit days`. The expected
loading date is also carried onto transfer (stock move) lines like the
scheduled date.

## `purchase_request_line_paste`

Adds a **Satır Yapıştır** (Paste Lines) button on draft purchase requests.
A wizard accepts an Excel-pasted "product code + quantity" list
(tab-separated), resolves each product by `default_code`, parses the
quantity using the user's Odoo number format, and shows a validation
preview. Confirming creates `purchase.request.line` records for the valid
rows only — with the same `name`/`product_uom_id` values the standard
product onchange would produce — while invalid rows are skipped, flagged
in the preview, and summarized on the request's chatter.

## `sale_order_forecast`

Adds an Order Nature (Sipariş Niteliği) selection on sale orders: Kesin
or Öngörü. The field stays empty on quotations; pressing Confirm opens a
selection dialog (Kesin / Öngörü) and orders cannot reach the `sale` state
without a nature. Öngörü orders confirm to Sales Order without creating
delivery orders, stock moves or reservations. A confirmed Öngörü order can be
transferred to a NEW Kesin order: on the confirmed Öngörü order each line
has an Aktar checkbox and Aktarım quantity (defaults to the line
quantity), and pressing Kesin Siparişe Dönüştür creates a new confirmed
sale order with the selected lines/quantities and launches the standard
delivery flow. Transferred quantities are deducted from the Öngörü lines
— a fully transferred line is removed from the source order — so
transfers are partial and repeatable; a smart button on the Öngörü
order lists the created Kesin orders and both sides keep chatter logs.
Öngörü orders cannot be invoiced (`qty_to_invoice` forced to
zero plus a `_create_invoices` guard) until transferred. Works independently
of the Sale Order Type field and does not touch stock forecast, reservation
or MRP mechanics.

## `sale_tender`

İhale Yönetimi: adds an **İhaleler** menu under Sales → Orders with a
standalone `sale.tender` model (tender number, name, customer, dates,
clickable-statusbar state Hazırlık → Teklif Verildi → Kazanıldı, İptal,
responsible, competitor tags, description, chatter attachments).
Marking a tender **Kaybedildi** opens a dialog for a required loss
reason (İhale Kayıt Nedenleri managed under Sales → Configuration). A
**Teklifler** smart button lists linked sale orders including archived
revisions; **Teklif Oluştur** opens the standard quotation form with
customer, Sale Type (İhale), tender and responsible pre-filled.
`sale.order` gains an **İhale** many2one filtered to the customer's
tenders; the existing Sale Order Type (`so_type_id`) mechanism is
reused via a shipped "İhale" type record, and a tender is required
whenever the type is İhale. The link copies on revision, tenders with
linked orders cannot be deleted, and two groups (İhale Kullanıcısı
read-only, İhale Yöneticisi full) govern access.
