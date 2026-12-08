# Teklif Banka Bilgileri (sale_quotation_banks)

Satış teklif ve proforma PDF çıktılarında seçimli banka hesap bilgileri.

## Özellikler

- `res.partner.bank` hesabında **Teklifte Kullanılabilir** onayı ve **Şube**
  alanı (banka hesabı formunda Para Birimi'nin altında).
- Teklif formunda **Banka Bilgileri** sekmesi (Diğer Bilgiler'den önce):
  "Teklifte Kullanılabilir" işaretli ve teklifin para birimiyle eşleşen
  banka hesapları tabloya otomatik dolar; para birimi değişince tablo
  yeniden filtrelenir. Satır ekleyip hesap seçmek de mümkün (aynı
  filtrelerle). Banka Adı, Şube, Hesap Adı (para birimi), IBAN ve SWIFT
  seçilen hesaptan ilişkili gelir.
- Her satırdaki **Çıktıda Göster** onay kutusu PDF'te görünürlüğü belirler.
- Teklif (`sale.report_saleorder`) ve proforma
  (`sale.report_saleorder_pro_forma`) çıktılarında, işaretli satırlar sayfa
  altında tek satır/banka olacak şekilde basılır. Değişiklikler standart
  görünümler üzerinde değil, `sale.report_saleorder_document`'ı devralan
  şablonla yapılır. Rapor başlıkları müşterinin dilinde basılır.

## Modeller

- `res.partner.bank` — `quotation_ok`, `branch`
- `sale.order` — `bank_line_ids` (para birimi filtreli otomatik dolum)
- `sale.order.bank.line` — teklifteki banka satırı (`bank_account_id` m2o
  + related/compute alanlar, `show_on_report` onayı)

## Yetkiler

- Satış kullanıcısı: şablonları okur, teklif banka satırlarında tam yetki
- Satış yöneticisi: şablonlarda tam yetki
