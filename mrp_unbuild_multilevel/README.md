# MRP Multi-Level Unbuild (`mrp_unbuild_multilevel`)

Odoo 19 standart **Üretim → Operasyonlar → Parçalama Emirleri** ekranını çok
seviyeli ürün ağaçları (BoM) için genişletir. Standart `mrp.unbuild`
doğrulama akışı (`action_validate` → `action_unbuild` → `stock.move` /
`stock.move.line` → `_action_done`) aynen kullanılır; yalnızca üretilecek
bileşen hareketleri kullanıcının seçimlerine göre uyarlanır.

## Kurulum

1. Repoyu Odoo `addons_path` içine çekin.
2. Uygulamalar → *MRP Multi-Level Unbuild* → Kur (bağımlılık: `mrp`).
3. Güncellemelerde `__manifest__.py` versiyonu artırılır, modül yükseltilir.

## Yapılandırma

- Yarı mamuller için aktif, **normal** tipte bir ürün ağacı tanımlı olmalıdır
  (ürün ağacı bulunamayan ürünler “Sök” seçeneğini kullanamaz). Üretim
  rotası olup ürün ağacı olmayan ürünler de yarı mamul olarak gösterilir,
  fakat “Sök” engellenir ve uyarı verilir.
- **Hurda Konumu**: parçalama formunda (çoklu konum grubu açıkken görünür)
  seçilir; varsayılan olarak şirketin envanter/hurda tipindeki konumu gelir.

## Kullanım

| Bileşen türü | Söküm İşlemi | Stok etkisi |
|---|---|---|
| Hammadde | – | Tam miktar → hedef konum; hurda miktarı ayrıca hurda konumuna çıkar |

| Yarı mamul | Bütün Olarak Geri Al (varsayılan) | Tam miktar hedef konuma girer; hurda miktarı ayrıca hurda konumuna çıkar (kısmi/tam hurda girilebilir); alt bileşenler gösterilmez |
| Yarı mamul | Sök | Yarı mamul stoğa girmez; alt bileşen satırları açılır ve onlar değerlendirilir |

- Yarı mamullerde hurda miktarı da girilebilir: örn. 10 adetlik bir yarı
  mamulün 8'i sağlam konuma, 2'si hurda konumuna ayrılabilir; tamamı da
  doğrudan hurdaya gönderilebilir.
- Hurda miktarlar standart **Hurdaya Ayırma (stock.scrap)** akışıyla
  işlenir: doğrulama sonrası her hurdalı satır için bir hurda emri
  oluşturulup onaylanır. Hurda emirleri parçalama emrine bağlanır,
  kaynak belge olarak emir adını taşır ve formdaki **Hurdalar** akıllı
  butonundan açılır; hurda hareketi Ürün Hareketleri'nde de görünür.
- Alt satırlar yalnızca üst satırda “Sök” seçildiğinde (ihtiyaç anında)
  oluşturulur; üst satır başka bir seçeneğe alınırsa tüm alt seviyeler ve
  seçimleri silinir.
- “Sök” seçili satırlarda ▾/▸ ile alt seviye açılıp kapatılabilir.
- Miktarlar tüm seviyelerde ürün ağacı katsayıları ve birim dönüşümleriyle
  hesaplanır; üst emir miktarı değişince yeniden hesaplanır.
- Satırlar ürün ID'si yerine ürün ağacı yolu (`key`) ile eşleşir; aynı
  ürün farklı dallarda farklı kararlar alabilir.
- Hurda miktarı negatif veya toplam miktardan büyük olamaz.
- Dairesel ürün ağaçları “Sök” sırasında anlaşılır bir hata ile engellenir.
- Üretim emrine bağlı parçalamada kök bileşenler üretim emrinin tüketim
  hareketlerinden alınır (standart davranış).
- Tamamlanmış emir tekrar doğrulanamaz ve bileşenleri değiştirilemez.

## Kısıtlar

- Lot/seri takipli bileşenler, sökülen bir yarı mamulün altından (2. seviye
  ve altı) geri alınamaz; 1. seviyede standart Odoo kuralları geçerlidir.

## Testler

```
odoo-bin -d <db> -i mrp_unbuild_multilevel --test-tags /mrp_unbuild_multilevel --stop-after-init
```

`tests/test_unbuild_multilevel.py` BRD kabul senaryolarının tamamını
(hiç sökmeme, tek seviye/tüm seviyeler, kısmi/tam hurda, seçim değiştirme,
miktar katsayıları, BoM bulunamaması, mükerrer hareket, farklı dallarda
aynı ürün) ve form onchange, dairesel BoM, üretim emrinden parçalama
senaryolarını kapsar.
