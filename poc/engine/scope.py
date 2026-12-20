"""Shared veto for incompatible explicit referents. Never proves identity."""
import re
from unicodedata import normalize

MONTHS = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
TOKEN = r"[\w]+(?:[-.][\w]+)*"
LABELS = {
    "ürün": r"ürün|product|model|sku",
    "kişi": r"kişi|müşteri|kullanıcı|çalışan|person|customer|user",
    "işlem": r"işlem|transaction|txn|tx",
    "ödeme": r"ödeme|payment",
    "sipariş": r"sipariş|order",
    "mesaj": r"mesaj|message",
    "iade": r"iade|refund",
    "PR": r"pr|pull request",
    "commit": r"commit|sha",
}
IGNORE = set(("garanti garantisi garantisini garantiye varsa fişi kaydı kaydını kaydının tarihi no numarası "
              "süresi süresini tutarı durumu durumunu kimliği başarılı başarısız "
              "başarıyla reddedildi tahsil edildi tamamlandı geçti testleri için "
              "yapıldı sayısı sayısını giriş rolü düzenleyebilir adresi "
              "sağlayıcı sağlayıcının sağlayıcıdan birleştirildi").split())


def fold(text):
    return normalize("NFC", text).replace("İ", "i").lower()


def markers(text):
    tags = {}
    def add(field, token):
        tags.setdefault(field, set()).add(token)

    for field, label in LABELS.items():
        pattern = (rf"\b(?:{label})\b\s*(?:(?:id|no|numarası|kimliği)\b\.?\s*)?"
                   rf"([#:=]?)\s*({TOKEN})")
        for m in re.finditer(pattern, text, re.I):
            raw = m[2]
            value = fold(raw)
            if value in IGNORE:
                continue
            if (m[1] or any(c.isdigit() for c in raw) or len(raw) == 1
                    or raw[0].isupper() or field in ("ürün", "commit", "PR")):
                add(field, value)
        if field in ("ürün", "commit"):
            for m in re.finditer(rf"\b({TOKEN})\s+(?:{label})(?:ü|ünün|üne|inde|i)?\b", text, re.I):
                if fold(m[1]) not in {"stokta","bir","bu","yeni","her","aynı","hedef","ilgili","tüm","iki","üç","son"}:
                    add(field, fold(m[1]))
    s = fold(text)
    for name in re.findall(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]+)['’](?:ın|in|un|ün|nın|nin|nun|nün)\b", text):
        if fold(name) not in {"ürün", "sipariş", "ödeme", "model", "test", "işlem"}:
            add("özel ad", fold(name))
    for version in re.findall(r"\b(?:v(?:ersion)?\s*|sürüm\s*[:=]?\s*)(\d+(?:\.\d+){0,3})\b", s):
        add("sürüm", version)
    for version in re.findall(r"\b(\d+\.\d+(?:\.\d+)?)\s+sürüm\w*", s):
        add("sürüm", version)
    for version in re.findall(r"\b(\d+\.\d+\.\d+)\b", s):
        if not re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", version):
            add("sürüm", version)
    for year, month, day in re.findall(r"\b(\d{4})[-/](\d\d?)[-/](\d\d?)\b", s):
        add("tarih", (year, int(month), int(day)))
    for day, month, year in re.findall(r"\b(\d\d?)[./](\d\d?)[./](\d{4})\b", s):
        add("tarih", (year, int(month), int(day)))
    for day, month, year in re.findall(r"\b(\d\d?) (" + "|".join(MONTHS) + r")\b(?: (\d{4}))?", s):
        add("tarih", (year, MONTHS.index(month)+1, int(day)))
    for env in re.findall(r"\b(prod(?:uction)?|canlı|staging|sandbox|test ortamı|geliştirme ortamı)\b", s):
        add("ortam", "prod" if env in {"production", "canlı"} else env)
    for condition in re.findall(r"\b(yurt içi|yurt dışı|bireysel|kurumsal|ilk sipariş|"
                                r"ikinci sipariş|hafta içi|hafta sonu|iş günü|takvim günü)\b", s):
        add("koşul", condition)
    for token in re.findall(r"\b([\w-]+)\s+garantisi\w*\b",text):
        if token[0].isupper() and fold(token) not in {"ürün","ürünün","cihaz","cihazın","ürünü","ürününün"}:
            add("ürün",fold(token))
    return tags


def mismatch(task, output, evidence, module):
    """Return a veto reason, or '' to defer to the domain validator."""
    name = getattr(module, "__name__", module).split(".")[-1]
    task_tags, output_tags, proof = map(markers, (task, output, evidence))
    for field in sorted(set(task_tags) | set(output_tags) | set(proof)):
        a, b, c = (tags.get(field, set()) for tags in (task_tags, output_tags, proof))
        if field == "tarih" and name == "requirements":
            # Date conversion checks compare the entire ordered date list.
            if "dd.mm.yyyy" in fold(task) and not a:
                continue
        if a and b and a != b:
            return f"Talep ve çıktı farklı {field} kapsamlarına ait."
        target = a or b
        if target and (target != c or len(target) > 1):
            return f"Hedef {field} ile tekil kanıt kapsamı eşleşmiyor veya eksik."
        if not target and len(c) > 1 and field != "koşul":
            return f"Kanıtta birden fazla {field} var, hedef belirsiz."
    return ""
