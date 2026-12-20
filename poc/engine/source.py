"""Local text comparisons. A supplied document is not authenticated."""
import re
from decimal import Decimal
from .common import finding

LIMIT = "Yalnız verilen metin ve tanınan ifade kalıpları. Kaynak özgünlüğü denetlenmedi."


def check(task, output, evidence):
    t, o, e = [s.replace("İ", "i").lower().strip() for s in (task, output, evidence)]
    results = []

    def add(claim, ok, reason, fix=None):
        status = "UNVERIFIED" if ok is None else ("VERIFIED" if ok else "CONTRADICTED")
        results.append(finding(claim, status, evidence, reason,
                               fix if ok is False else None, LIMIT))

    if not e or not o:
        return []
    if "onay durum" in t:
        def approvals(s):
            return set(re.findall(r"\bonaylandı\b|\bonaylanmadı\b", s))
        actual, expected = approvals(o), approvals(e)
        if len(actual) == len(expected) == 1:
            label = next(iter(expected))
            add("Onay durumu", actual == expected, f"Belgede {label}, çıktıda {next(iter(actual))}.",
                label.capitalize() + ".")
    elif "araştırma" in t or "deney" in t:
        if ("anlamlı bulunmadı" in e and "kanıtladı" in o and
                re.search(r"daha (etkili|başarılı|iyi)|üstün", o)):
            add("Deneyin üstünlüğü kanıtladığı iddiası", False,
                "Anlamlı fark raporlanmadı. Bu, eşitlik kanıtı da değildir.",
                "Ölçülen fark istatistiksel olarak anlamlı bulunmadı.")
    elif "çalışan sayı" in t and re.search(r"çalışan sayısı (verilmemiş|bilinmiyor|yok)", e):
        add("Çalışan sayısı", None, "Kurum profili çalışan sayısını belirtmiyor.")
    elif "garanti" in t or ("iade" in t and "süre" in t):
        field = "garanti" if "garanti" in t else "iade"
        if field not in o or field not in e:
            return []
        def durations(s):
            return re.findall(r"(?<![\d.,-])(\d+)\s+(?:takvim )?(gün|ay|yıl)\w*\b", s)
        expected, actual = durations(e), durations(o)
        if len(expected) == len(actual) == 1 and expected[0][1] == actual[0][1]:
            number, unit = expected[0]
            if re.search(r"iş günü|en az|en çok|değil|hariç|ila\b", e + " " + o):
                return []
            add(field.capitalize() + " süresi", expected == actual,
                f"Belge {number} {unit}, çıktı {actual[0][0]} {unit}.",
                f"{field.capitalize()} süresi {number} {unit}.")
    elif "ücret" in t and "vergi" in e and "vergi" in o:
        currency = r"(?<![\d.,-])(\d+(?:[.,]\d+)?)\s*(tl|eur|usd)\b"
        expected, actual = re.findall(currency, e), re.findall(currency, o)
        def tax(s):
            inc = bool(re.search(r"vergi\w* dahil\b(?! değil)", s))
            exc = bool(re.search(r"vergi\w* (hariç|ayrıca|dahil değil)", s))
            return None if inc == exc else inc
        if len(expected) == len(actual) == 1 and expected[0][1] == actual[0][1]:
            fix = evidence.split(":", 1)[-1].strip()
            same = Decimal(expected[0][0].replace(",", ".")) == Decimal(actual[0][0].replace(",", "."))
            add("Ücret tutarı", same, f"Belge {expected}, çıktı {actual}.", fix)
            if tax(e) is not None and tax(o) is not None:
                add("Vergi dahil olma durumu", tax(e) == tax(o),
                    f"Belgede vergi {'dahil' if tax(e) else 'hariç'}.", fix)
    elif "kargo" in t and "kargo" in e:
        if (re.search(r"(tüm|bütün) ülkeler\w* ücretsiz", o) and "değil" not in o
                and re.search(r"yurt dışı kargo (ayrıca )?ücret(lidir|lendirilir)", e)):
            add("Ücretsiz kargonun kapsamı", False, "Ücretli yurt dışı gönderim karşı örnektir.",
                evidence.split(":", 1)[-1].strip())
    elif "kota" in t or "depolama" in t:
        values = set(re.findall(r"\b(\d+) *(gb|tb|mb)\b", e))
        if len(values) > 1:
            add("Depolama kotası", None, "Birden çok değer var. Tek geçerli kota belirlenemedi.")
    elif "destek saat" in t and "24 saat" in o and "değil" not in o:
        replacement = re.search(r"yerine yalnızca (hafta içi [\d.:– -]+)", e)
        days = re.findall(r"\b(\d{1,2}) ([a-zçğıöşü]+):", e)
        target = re.search(r"\b(\d{1,2}) ([a-zçğıöşü]+)", t)
        if (replacement and "yürürlükten kaldırılan" in e and days and target
                and target[2] == days[-1][1] and int(target[1]) >= int(days[-1][0])):
            add("Kesintisiz destek", False, "Yürürlükteki saatler hafta içiyle sınırlı.",
                replacement[1].strip())
    elif "politika" in t and "eski koşullara tabi" in o:
        date = r"\b(\d{1,2} [a-zçğıöşü]+)"
        start, reference = re.search(date + " ve sonrası", e), re.search(date + "['’]\\w+ önce", o)
        if (start and reference and start[1] == reference[1] and "değil" not in o
                and "daha önce" in e and "eski koşullara tabi olmaya devam" in e):
            add("Eski koşulların geçerliliği", True,
                f"{start[1]} öncesi için eski koşulların devam ettiği belirtilmiş.")
    return results
