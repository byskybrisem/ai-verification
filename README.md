# AI Verification

AI çıktılarındaki iddiaları sunulan kanıtla karşılaştıran yerel doğrulama prototipi.

- `poc/`: Codex'in tamamladığı v0.4 prototipi ve testleri.
- `docs/v04-evaluation.md`: v0.4 ölçümlerinin teknik özeti.
- `experiments/v05/`: Ayrı, tamamlanmamış hibrit doğrulama deneyi. Model çıktıları sabit örneklerdir; canlı sağlayıcı bağlantısı varsayılan olarak yoktur.

## Çalıştırma

Python 3.10 veya üzeriyle `cd poc`, ardından `python3 server.py`. Arayüz: http://127.0.0.1:8765. Windows'ta `python3` yerine `py -3` kullanılabilir.

Testler: `cd poc && python3 -B -m unittest discover -v`. Deney testleri: `cd experiments/v05 && python3 -B -m unittest discover -v`.

Üretim için hazır değil. v0.4'ün ikinci kör testindeki karar doğruluğu %35. Gerçek modelle uçtan uca doğrulama yapılmadı.
