# Yerel denetim motoru 0.4
Python 3.10+ standart kitaplık. Uygulama klasöründe çalıştırın. Windows'ta python3 yerine py -3 kullanılabilir.

    python3 server.py

Tarayıcıda http://127.0.0.1:8765 açın. Ctrl+C ile durdurun. Varsayılan çalışma tamamen yereldir. API anahtarı gerekmez. Tek kullanıcılı sunucuyu ağa açmayın. Özel belge veya kimlik bilgisi girmeyin.

## Örnek
Görev: Garanti ve ücret
Çıktı: Garanti 12 ay. Aylık ücret 50 TL.
Kanıt: Garanti 12 ay. Aylık ücret 80 TL.

İki bulgu beklenir. Garanti doğrulanır, ücret çürütülür. Durum yalnızca sunulan metnin kapsamını ifade eder.

## Tekrar üretim
    python3 -B -m unittest discover -v
    python3 -B stress.py
    python3 -B benchmark.py
    python3 -B benchmark.py /girdi/inputs.json

Çalıştırıcı her seferinde predictions.json dosyasını yeniler. Varsayılan inputs.json, v0.2'deki 50 geliştirme vakasıdır. Diğer ölçümler için yalnız ilgili inputs.json dosyasını aktarın. Cevap anahtarlarını ve puanlamayı ayrı ortamda tutun. Çalıştırıcı yeni bir Python sürecine yalnız task, ai_output, evidence gönderir. Kimliği sonradan ekler. Süreç ayrımı işletim sistemi sandbox'ı değildir.

## Sözleşme
POST /verify JSON, task, ai_output, evidence ve isteğe bağlı modules. Her metin için 3000 karakter sınırı. Modüller semantic, numeric, source, requirements, logic, events. engine.AuditRequest ve register API'si korunmuştur. Ülke, pazar, faaliyet, yürürlük, mevzuat ve URL alanları Python tarafında gelecekteki modüller için ayrılmıştır. Bu sürüm URL açmaz, kod çalıştırmaz ve hukuki uygunluk değerlendirmez.

semantic.py, ifadeleri kaynak konumlarıyla böler, Frame alanlarını çıkarır, kanıtı tam konu ifadesiyle eşler ve karşılaştırır. payable.py ödeme yükümlülüğü için durum ve bakiye hesabı tutar. Kapsam uyuşmazlığı onayı durdurur. Anlamsal alanda sayısal veya kaynak modülünü tek başına seçmek anlamsal korumayı kaldırmaz. refs ve claim_ref başlangıç dahil, bitiş hariç Unicode konumlarıdır. Yeni alanlarda cümle düzeyi referanslar, eski denetleyicilerde full_context ile tüm girdi kullanılır. Eşleşmeyen kanıtta refs boş olabilir. Tam kaynak kaydı gerçek dünyada belge doğrulaması değildir.

## Planlayıcı
Varsayılan motor yerel ve deterministiktir. engine.SemanticPlanner(complete,allow_export=True) yalnız yetkili, sunucu tarafında kullanılan bir metin tamamlama işleviyle çalışır. complete(system,user_json) JSON dizisi döndürür. Python'da audit(request,planner) kullanın veya yerel HTTPServer nesnesinin planner alanına atayın. Gelen istekten anahtar ya da sağlayıcı seçilmez. Otomatik dış aktarım kapalıdır. Basit gizli bilgi filtresi anonimleştirme garantisi vermez. Yetki ve veri politikası olmadan açmayın.

Plan claim_ref, frame, refs ve facts alanlarını kapsar. Frame varlık, nitelik, değer, birim, dönem, koşul, olumsuzluk ve varsa vergi bilgisini tutar. Alıntı ve tür kontrollerinin ardından yerel motor aynı iddiayı, koşulları ve tüm olguları yeniden çıkarır. Uyuşmayan plan onay alamaz. Sağlayıcı tek başına yeni bir anlamsal sınıfı doğrulayamaz. tests/test_semantic.py çevrimdışı sabit plan kontrollerini, tests/test_v03.py eski ManagedPlanner arayüzünü içerir. Sağlayıcı uçtan uca ölçülmedi.

## Sınırlar
Türkçe ifade bölme, özne, olumsuzluk ve koşul tanıma sezgiseldir. Bir kayıtta birden çok tutar, belirsiz zamirler, istisnalar veya karmaşık dönemler hata üretebilir. UNVERIFIED ve kapsam dışı durumlar ayrı tutulur. Bir bulgunun üretilmesi yeterli kanıt olduğu anlamına gelmez. Düzeltme onayı yalnız ayrı referans fonksiyonunun desteklediği dar hesaplarda mümkündür. Üretim, hukuki karar ve otomatik işlem için kullanmayın.
