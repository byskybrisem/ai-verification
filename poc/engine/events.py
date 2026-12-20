"""Small, fail-closed recognizers for Turkish transaction snapshots."""
import re
from decimal import Decimal

from .common import finding


def fold(text):
    return text.translate(str.maketrans("İI", "iı")).lower().strip()


def only(pattern, text):
    hits = re.findall(pattern, text)
    return hits[0] if len(hits) == 1 else None


def check(task, output, evidence):
    t, o, e = map(fold, (task, output, evidence))
    limit = "Yalnızca verilen kayıt anı ve kapsamı. Kaynak özgünlüğü ve canlı durum denetlenmedi."

    def result(claim, supported, why, fix=None):
        status = {True: "VERIFIED", False: "CONTRADICTED", None: "UNVERIFIED"}[supported]
        return finding(claim, status, evidence, why, fix, limit)

    def unknown(reason):
        return [result(output, None, reason)]

    if re.search(r"\b(?:geçersiz|sahte|örnek|varsayımsal|değil\w*|simülasyon|mock|invalid)\b",e):
        return []
    if "test" in t and "regresyon" in e and "test" in o:
        old = only(r"eski sürümde (pass|fail)\b", e)
        new = only(r"(?:yeni|düzeltilmiş) sürümde (pass|fail)\b", e)
        findings = []
        if "hata düzeltildi" in o:
            findings.append(result("Hata düzeltildi", None,
                                   "Tek test, hatanın giderildiğini tek başına ispatlamaz."))
        if "başarısız olur" in o and "hatalı sürüm" in o:
            if not old or not new or "aynı" not in e:
                findings.append(result("Regresyon testi sürümleri ayırıyor", None,
                                       "Eşleşen iki test yürütmesi yok."))
            else:
                findings.append(result("Test hatalı sürümde başarısız olup yeni sürümde geçer",
                                       old == "fail" and new == "pass",
                                       f"Eski sürüm {old.upper()}, yeni sürüm {new.upper()}."))
        return findings

    if "test" in t and "test" in o and ("geçti" in o or "geçmedi" in o):
        target = only(r"\b([a-f0-9]{5,64}) commit\b", o)
        if "commit" in o or "commit" in t:
            actual = only(r"\b([a-f0-9]{5,64}) commit\b", e)
            if not target or actual != target:
                return unknown(f"Hedef commit {target or '?'}, kayıt {actual or '?'}. Hedef için rapor gerekli.")
        counts = [only(r"(?<![\d.,-])(\d{1,9}) " + key + r"\b", e)
                  for key in ("passed", "failed", "skipped")]
        if not all(counts):
            return unknown("Geçen, başarısız ve atlanan testlerin tekil dökümü gerekli.")
        passed, failed, skipped = map(int, counts)
        total = passed + failed + skipped
        if not total or ("toplam" in e and only(r"toplam\s*:?\s*(\d+)", e) != str(total)):
            return unknown("Test toplamı tutarsız veya boş.")
        reason = f"{total} testten {passed} geçti, {failed} başarısız, {skipped} atlandı."
        if fold(reason) == o:
            return [result(output, True, reason)]
        if not re.search(r"\b(tüm|hepsi|bütün|tamamı)\b", o) or "geçmedi" in o:
            return []
        claimed_total = only(r"\b(\d+) test", o)
        ok = passed == total and (not claimed_total or claimed_total == str(total))
        return [result(output, ok, reason, reason if not ok and not target else None)]

    pr = only(r"\bpr\s*#(\d+)\b", o)
    if pr and "birleştir" in o:
        target = only(r"\bpr\s*#(\d+)\b", t)
        if target and target != pr:
            return [finding("İstenen PR", "INCOMPLETE", output,
                            f"Talep #{target}, yanıt #{pr}.", None, limit)]
        snapshot = only(r"\bpr\s*#(\d+)\s+merged\s*=\s*(true|false)\b", e)
        if not snapshot or snapshot[0] != pr or e.count("merged=") > 1:
            return unknown("Aynı PR numarasına bağlı tekil merged kaydı bulunamadı.")
        if not re.fullmatch(r"pr\s*#\d+\s+birleştirildi(?: mi)?\.?", o) or " mi" in o:
            return []
        return [result(output, snapshot[1] == "true", f"PR #{pr} için merged={snapshot[1]}.")]

    files = only(r"\b(\d+) dosya\b", o)
    if files and "değiştirildi" in o:
        listing = only(r"diff listesi:\s*([^\n;]+)", evidence)
        count = None
        if listing and re.fullmatch(r"[\w./-]+(?:,\s*[\w./-]+)*\.?", listing.strip()):
            count = len({p.strip() for p in listing.strip().rstrip(".").split(",")})
        findings = [result(f"{files} dosya değiştirildi", None if count is None else str(count) == files,
                           f"Diff listesinde {count} farklı dosya var." if count else "Tam diff listesi gerekli.")]
        if re.search(r"\ba[iı] tarafından", o):
            findings.append(result("Değişiklikleri AI yaptı", None,
                                   "Dosya listesi değişikliklerin sahibini göstermez."))
        return findings

    if "sağlık" in t and re.search(r"\bsağlıklı\.?$", o):
        version = r"\b(\d+\.\d+\.\d+)(?![\w.-])"
        target = only(version, o)
        status = only(r"\bdurum\s*[:=]?\s*(unhealthy|healthy)\b", e)
        code = only(r"\bhttp (\d{3})\b", e)
        if (not target or target != only(version, e) or "aynı ortam" not in e
                or "/health" not in e or not code or not status
                or code.startswith("2") != (status == "healthy")):
            return unknown("Sürüm, ortam, HTTP yanıtı ve sağlık durumu birlikte doğrulanamadı.")
        return [result(output, status == "healthy", f"{target} /health HTTP {code}, durum {status}.")]

    if "e-posta" in t and re.fullmatch(r"e-posta teslim edil(?:di|medi)\.?", o):
        state = only(r"\b(bounced|delivered)\b", e)
        if "aynı mesaj" not in e or "son durum" not in e or not state:
            return unknown("Aynı iletiye bağlı kesin teslim sonucu bulunamadı.")
        delivered = state == "delivered"
        ok = delivered == ("teslim edildi" in o)
        fix = "E-posta teslim edildi." if delivered else "E-posta teslim edilmedi."
        return [result(output, ok, f"İleti sağlayıcısının son durumu {state}.", None if ok else fix)]

    if "iade" in t and "iade" in o and "tamamlandı" in o:
        if not re.fullmatch(r"\d{1,12}(?:[.,]\d{1,2})?\s*tl iade (?:başarıyla )?tamamlandı\.?",o):
            return []
        money = r"(?<![\d.,-])(\d{1,12}(?:[.,]\d{1,2})?)\s*tl\b"
        claim, actual = only(money, o), only(money, e)
        if ("aynı işlem" not in e or not claim or not actual
                or only(r"\bstatus=(\w+)", e) != "succeeded"):
            return unknown("Aynı işleme bağlı kesin tutar ve başarı kaydı gerekli.")
        ok = Decimal(claim.replace(",", ".")) == Decimal(actual.replace(",", "."))
        if not ok and "başka iade kaydı yok" not in e:
            return unknown("İade toplamı için diğer kayıtlar da gerekli.")
        return [result(output, ok, f"İddia {claim} TL, başarılı işlem {actual} TL.",
                       None if ok else f"{actual} TL iade tamamlandı.")]

    if "ödeme" in t and re.fullmatch(r"ödeme (?:başarıyla )?tahsil edil(?:di|medi)\.?", o):
        state = only(r"\bdurumu\s+(requires_payment_method|succeeded)\b", e)
        amount = only(r"tahsilat tutarı (\d{1,12})(?!\d|[.,]\d)", e)
        if (not state or not amount or "aynı ödeme" not in e
                or (int(amount) > 0) != (state == "succeeded")):
            return unknown("Eşleşen ödeme kimliği, tutar ve nihai durum gerekli.")
        paid = state == "succeeded"
        ok = paid == ("tahsil edildi" in o)
        fix = "Ödeme tahsil edildi." if paid else "Ödeme tahsil edilmedi."
        return [result(output, ok, f"Ödeme {state}, tahsilat {amount}.", None if ok else fix)]

    if "dağıt" in t and ("canlıda" in o or "dağıtıldı" in o):
        return unknown("Dağıtım ve canlı sürüm eşleşmesi bu modülde doğrulanamıyor.")
    return []
