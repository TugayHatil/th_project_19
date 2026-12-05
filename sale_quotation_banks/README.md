# Teklif Banka Bilgileri (sale_quotation_banks)

Satış teklif ve proforma PDF çıktılarında seçimli banka hesap bilgileri.

## Özellikler

- **Satış > Yapılandırma > Satış Siparişleri > Teklif Bankaları** menüsü ile
  yeniden kullanılabilir banka bilgi şablonları (Banka Adı, Şube, Hesap Adı,
  IBAN, SWIFT Kodu).
- Şablonda **Ön Tanımlı** işareti: yeni tekliflere otomatik uygulanır.
  Aynı anda yalnızca bir şablon ön tanımlı olabilir (kısıt + onchange uyarısı).
- Teklif formunda **Banka Bilgileri** sekmesi (Diğer Bilgiler'den önce):
  şablon seçimi tabloyu otomatik doldurur; her satırdaki **Çıktıda Göster**
  onay kutusu PDF'te görünürlüğü belirler.
- Teklif (`sale.report_saleorder`) ve proforma
  (`sale.report_saleorder_pro_forma`) çıktılarında, işaretli satırlar sayfa
  altında tek satır/banka olacak şekilde basılır. Değişiklikler standart
  görünümler üzerinde değil, `sale.report_saleorder_document`'ı devralan
  şablonla yapılır.

## Modeller

- `sale.bank.template` + `sale.bank.template.line` — şablon ve satırları
- `sale.order` — `bank_template_id`, `bank_line_ids`
- `sale.order.bank.line` — teklifteki banka satırı (`show_on_report` onayı)

## Yetkiler

- Satış kullanıcısı: şablonları okur, teklif banka satırlarında tam yetki
- Satış yöneticisi: şablonlarda tam yetki
