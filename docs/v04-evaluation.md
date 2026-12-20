# v0.4 · Anlamsal denetim teknik raporu

**Karar: üretime geçilmemeli.** Gerçek sağlayıcıya bağlı uçtan uca model koşusu yapılmadı. 410 yeni tek iddialı girdi, birbirinin varyantı olan 82 sentetik aileden geliyor. Bunlar 410 bağımsız müşteri olayı olarak değerlendirilemez. İki uzman ajan farklı setler üretti. Girdiler, cevap anahtarı ve Python üreticisi eval04 ve hold04 dizinlerinde. Motor paketinde bu anahtarlar yok.

## Ölçümler
|Sürüm ve set|Kapsanan|Kesin karar|Karar eşleşmesi|Yanlış onay|Tam alıntı|
|---|---:|---:|---:|---:|---:|
|İlk dondurma · initial · 210|210|10|74/210|10/10|14/168|
|Kapsam düzeltmesi · replay · 210|210|50|134/210|0/19|105/168|
|İkinci dondurma · holdout · 200|149|27|70/200|2/13|98/199|
|Teslim · post200 · 200 tekrar|149|25|72/200|0/11|97/199|
|Teslim · post210 · 210 tekrar|210|50|134/210|0/19|105/168|

Kapsama, fallback dışında bulgu üretmektir. UNVERIFIED bu sayıya dahildir. Kesin karar VERIFIED veya CONTRADICTED (bu koşularda INCOMPLETE üretilmedi). Post200'de 51 kapsam dışı, 124 UNVERIFIED, 14 CONTRADICTED, 11 VERIFIED. Yalnız etiket eşleşmesi 72/200. Aynı sette bütün örneklere UNVERIFIED demek 63/200 getirirdi. İkinci kör koşu 70/200 iken onarım sonrası 72/200 elde edildi. İkinci set ilk kez kapsam onarımından sonra açıldı. Teslimde iki set de artık regresyon verisi. Son düzenlemelerden sonra üçüncü, görülmemiş set denenmedi.

## Kök nedenler ve kanıt denetimi
İlk koşuda kapsamın son sözcüğüne göre birleştirme mağaza, satış kanalı, yıl, kota, paket, kullanım, müşteri, taahhüt ve lisans kapsamlarını karıştırdı. Yanlış onayların tümü T150, T100, T161, T173, T006, T028, T186, T057, T125, T187. Konu ifadesi ve alt kapsamlar birlikte karşılaştırıldı. Tam konu eşleşmeyen kanıtlar olumlu karar için kullanılamaz. Bu kontrol serbest dildeki her örtük koşulu çözmez. Tekrarda 12 ücret ve 7 garanti onayının özgün kaynakları uzman ajan tarafından tek tek kontrol edildi. 19/19 alıntı iddiayı destekledi. Sipariş alanında olumlu onay yok.

İkinci kör koşuda 13/13 onay gözden geçirildi. 11/13 kanıt iddiayı destekledi. 46f3d87f1b82 satış adresini destek adresi saydı. 97cb0a9e095a Plus Max ücretini Plus için onayladı. İki hatanın alıntısı da beklenen metinle birebir aynıydı. Bu nedenle tam alıntı oranı anlamsal doğruluk değildir. İletişim rolü ve plan tanımlayıcısı kontrollerinden sonra iki karar UNVERIFIED oldu. Geriye kalan 11/11 kayıt, gözden geçirilmiş doğru onaylarla birebir aynı. Kör sette 14 çelişki kararının 14'ü etiketle eşleşti ancak 4213d3f7f7ab vakasında 5 × 25 yerine birim fiyat 25 TL kullanıldı. Açık çarpım artık 125 TL hesaplanıyor. 27 kesin kararın ilkinde 24'ü gerekçe dahil destekleniyordu. Sonraki tekrardaki küçük paydalar sıfır risk göstermez. Tüm 200 vakada insan hakemli anlamsal kanıt puanı bulunmuyor.

Her koşunun results.md dosyasında sınıf, aile, kaçırılan kararlar, kanıt alıntısı farkları ile onaylar var. approvals.json tüm onayları barındırır. İlk sürümün motoru initial/engine.zip, ikinci kör sürüm holdout/engine.zip içinde. post200 ve post210 teslim kodudur. 50 eski vakada önceki puanlama ölçütlerine göre 51/61 beklenen karar eşleşti. legacy.md eski ölçütlerin karşılaştırması, release50.json teslim çıktısıdır. Bu sette 10 doğru onay ve 1 doğru 165 dakika düzeltmesi vardı. Ayrı 400 çarpım testi aynı kalıbın 200 doğru, 200 yanlış sayısal varyasyonudur. 200 doğru tutar ve 200 düzeltme ayrı aritmetik referansla sınandı. Başarı genel dil performansı olarak yorumlanamaz.

## Mimari ve inceleme
Yapılandırılmış önerme, kanıt karakter aralığı, konu, nitelik, değer, birim, dönem, koşul ve olumsuzluk taşır. Bazı alanlarda bütün kayıt kullanılır. Ödeme kontrolü durum ve bakiye modelini kullanır. Alan ayrıştırma Türkçe kurallarla sınırlıdır. Özellikle birden çok koşul ve çok satırlı hesaplarda aşırı çekimserdir. Yeni semantik katman garanti, ücret ve ödeme odaklıdır. Eski modüllerde tam semantik çıkarım yok. Mimari ve güvenlik incelemelerinde sürüm, kişi, olasılık, yetkisiz veri alanları ve tutarsız bakiyelere yönelik ek regresyonlar yazıldı. Başarı garantisi veya üretim güvenliği sağlanmış değildir.

## Maliyet ve yürütme
Yeni satın alma ve sağlayıcı API tüketimi 0 USD. Yerel makinenin işletim, sohbet ve emek maliyeti ölçülmedi. predictions.timing dosyaları yerel toplu çalıştırma saniyesidir. API gecikmesi değildir. Kullanıcı anahtarına ihtiyaç yok. Canlı sağlayıcı ölçülmedi. SemanticPlanner yalnız simüle JSON planları ile test edildi. 43 yazılım testi, 400 aritmetik varyasyon ve tekrar koşuları tamamlandı. UI JavaScript sözdizimi ve HTTP sınamaları var, görsel tarayıcı doğrulaması yok.

## Tekrar üretim
Motor klasörüne sadece ilgili inputs.json kopyasını farklı bir adla taşıyın. python3 -B benchmark.py yol.json komutunu çalıştırın. predictions.json dosyasını ayrı puanlama dizinine alın. Orada python3 score.py inputs.json predictions.json gold.json > results.md komutunu çalıştırın. Her ölçüm için ayrı klasör kullanın. Cevap anahtarını motor ortamına koymayın.
