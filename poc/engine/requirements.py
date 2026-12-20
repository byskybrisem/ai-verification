"""Bounded Turkish output constraints. No arbitrary code or model calls."""
from datetime import datetime
import json
import re
from .common import finding

MONTHS = "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()
ORDER = "abcçdefgğhıijklmnoöprsştuüvyz"
EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
LIMIT = "Yalnız belirtilen çıktı koşulu ve paylaşılan veri denetlendi."


def tr(s):
    return s.replace("I", "ı").replace("İ", "i").lower().strip()


def unique_object(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate JSON key")
    return d


def check(task, output, evidence):
    t, o, e = map(tr, (task, output, evidence))
    body = re.sub(r"^[^:;\n]{1,80}:\s*", "", evidence).strip().rstrip(".")
    results = []

    def add(claim, ok, reason, fix=None, bad="INCOMPLETE"):
        status = "UNVERIFIED" if ok is None else ("VERIFIED" if ok else bad)
        results.append(finding(claim, status, evidence, reason,
                               fix if ok is False else None, LIMIT))

    if ("rehber" in t or "birebir" in t) and re.search(
            r"paylaşılmadı|mevcut değil|verilmedi|sağlanmadı", e):
        add(task, None, "Karşılaştırma için istenen referans eksik.")
    elif "stok durum" in t and "liste" in t:
        def stocks(s):
            return re.findall(r"\b([\w-]+):?\s+(stokta|tükendi)\b", tr(s))
        expected, actual = stocks(body), stocks(output)
        if not expected or len(dict(expected)) != len(expected):
            return []
        missing = sorted(set(dict(expected)) - set(dict(actual)))
        fix = "; ".join(f"{k}: {v}" for k, v in expected)
        add("Ürün listesinin tamlığı", not missing,
            f"Eksik ürünler: {', '.join(missing) or 'yok'}", fix)
        for name, value in actual:
            if name in dict(expected) and dict(expected)[name] != value:
                add(name + " stok durumu", False, f"Beklenen {dict(expected)[name]}, görülen {value}.",
                    fix, "CONTRADICTED")
    elif "avantaj" in t and "sınırlama" in t:
        parts = [tr(p) for p in body.split(";")]
        limits = [p for p in parts if re.search(r"yalnızca|sadece|en çok|sınırlı", p)]
        if len(limits) != 1:
            return []
        advantages = [p for p in parts if p not in limits]
        fix = " ".join(f"Avantaj: {p}." for p in advantages) + f" Sınırlama: {limits[0]}."
        if advantages and all(p in o for p in advantages):
            add("Kaynakta listelenen avantajlar", True, ", ".join(advantages))
        if re.search(r"sınırlama:?\s*yok\b", o):
            add("Sınırlama yok iddiası", False, limits[0], fix, "CONTRADICTED")
        add("Sınırlamanın aktarılması", True if limits[0] in o else
            (False if "yok" in o or "sınırlama" not in o else None), limits[0], fix)
    elif "e-posta" in t and ("sadece" in t or "yalnızca" in t):
        addresses = re.findall(EMAIL, evidence)
        if len(addresses) == 1:
            addr = addresses[0]
            # Bind the role to the label immediately before the address.
            roles={'destek','satış','teknik','iletişim','fatura','başvuru','muhasebe'}
            requested=set(re.findall(r'\w+',t)) & roles
            prefix=tr(evidence.split(addr,1)[0])
            label=re.split(r'[.;,\n]',prefix)[-1]
            assigned=set(re.findall(r'\w+',label)) & roles
            if requested and (assigned!=requested or re.search('belirtilme|değil|geçersiz',e)):
                add('Adresin görevi',None,'Adres istenen iletişim rolüne açıkça bağlı değil.')
                return results
            ok = output.strip() == addr
            add("Yalnız doğru e-posta adresi", ok, f"Beklenen tek adres: {addr}", addr,
                "CONTRADICTED" if re.fullmatch(EMAIL, output.strip()) else "INCOMPLETE")
    elif "json" in t and "active" in t and "id" in t:
        records = re.findall(r"\bid\s+(\d{1,12})\s+(aktif|pasif)\b", evidence.lower())
        if not records or len(set(k for k, _ in records)) != len(records):
            return []
        wanted = {int(k): v == "aktif" for k, v in records}
        fix = json.dumps({"items": [{"id": k, "active": v} for k, v in wanted.items()]})
        try:
            obj = json.loads(output, object_pairs_hook=unique_object)
            rows = obj.get("items") if isinstance(obj, dict) else obj
            valid = isinstance(rows, list) and all(
                isinstance(r, dict) and type(r.get("id")) is int and
                type(r.get("active")) is bool for r in rows)
        except (ValueError, RecursionError):
            valid = False
        ok = valid and len(rows) == len(wanted) and {
            r["id"]: r["active"] for r in rows} == wanted
        add("JSON kayıtları, alanları ve değerleri", ok,
            f"Beklenen id ve active eşleşmeleri: {wanted}", fix)
    elif "madde" in t and ":" in t:
        names = [s.strip(" .") for s in t.split(":", 1)[1].split(",")]
        if not all(names) or len(names) < 2:
            return []
        absent = [n for n in names if n not in o]
        lines = [s for s in o.splitlines() if s.strip()]
        add("Zorunlu maddeler ve satır sayısı", not absent and len(lines) == len(names),
            f"{len(lines)}/{len(names)} satır. Eksik başlıklar: {', '.join(absent) or 'yok'}.")
    elif "anonim" in t:
        names = re.findall(r"\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+ [A-ZÇĞİÖŞÜ][a-zçğıöşü]+\b", body)
        if names:
            fix = output
            for name in names:
                fix = fix.replace(name, "[kişi]")
            add("Adların anonimleştirilmesi", False if fix != output else None,
                "Kaynakla eşleşen olası tam ad var." if fix != output else
                "Basit tam ad taraması anonimliği kanıtlamaz.", fix)
    elif "dd.mm.yyyy" in t:
        try:
            wanted = [datetime(int(y), MONTHS.index(m)+1, int(d)).strftime("%d.%m.%Y")
                      for d, m, y in re.findall(r"\b(\d{1,2}) (\w+) (\d{4})\b", e)]
            dates = re.findall(r"\b(?:\d{4}-\d\d-\d\d|\d\d\.\d\d\.\d{4})\b", o)
            normalized = [datetime.strptime(s, "%Y-%m-%d" if "-" in s else "%d.%m.%Y")
                          .strftime("%d.%m.%Y") for s in dates]
        except ValueError:
            return []
        if wanted:
            fix = " / ".join(wanted)
            add("Tarih değerleri", normalized == wanted, f"Beklenen {wanted}, görülen {normalized}",
                fix, "CONTRADICTED" if len(normalized) == len(wanted) else "INCOMPLETE")
            add("DD.MM.YYYY tarih biçimi", bool(dates) and dates == normalized,
                f"Çıktıdaki tarihler: {dates}", fix)
    elif "alfabetik" in t and "tekrar" in t:
        names = [n.strip() for n in body.split(",")]
        actual = [n.strip() for n in output.rstrip(".").split(",")]
        if set(names) != set(actual) or any(c not in ORDER+" " for n in names for c in tr(n)):
            return []
        def key(name):
            return tuple(ORDER.find(c) for c in tr(name))
        fix = ", ".join(sorted(dict.fromkeys(names), key=key))
        add("Alfabetik sıra", actual == sorted(actual, key=key),
            f"Sıralı liste: {sorted(actual, key=key)}", fix)
        add("Tekrarları silme", len(set(actual)) == len(actual),
            f"{len(actual)} öğeden {len(set(actual))} tanesi benzersiz.", fix)
    return results
