"""Closed, local rule fragments. Unknown rule or ambiguous polarity means abstain."""
import re
from .common import finding
from .numeric import numbers, fmt


def check(task, output, evidence):
    try:
        return _rules(task, output, evidence)
    except ValueError:
        return [finding(output, "UNVERIFIED", evidence, "Koşul değerleri eksik veya belirsiz.")]


def _rules(task, output, evidence):
    t,o,e = (s.casefold().replace("̇", "") for s in (task,output,evidence))
    e = re.sub(r"^kaynak-\w+:\s*", "", e)

    def unknown(reason, claim=output):
        return [finding(claim,"UNVERIFIED",evidence,reason,None,"Karar için bağımsız ek kayıt gerekir.")]

    def decide(positive, negative, truth, reason, correction, claim=output):
        if positive == negative:
            return unknown("Çıktının olumlu veya olumsuz yönü belirsiz.",claim)
        ok = positive == truth
        return [finding(claim, "VERIFIED" if ok else "CONTRADICTED", evidence,
                        reason, None if ok else correction,
                        "Yalnız verilen kural ve olgular değerlendirilir.")]

    if re.search(r"\b(değil mi|sanırım|belki|muhtemelen)\b",o):
        return []

    if "sipariş" in t and "stok" in t and "ödeme başarılıysa" in t and "onay" in t:
        allowed = "ödeme başarılı" in e and "stok mevcut" in e
        denied = "ödeme reddedildi" in e or "stok yok" in e
        reason = "Stok ve ödeme koşullarının ikisi de sağlanmalı. " + evidence
        rule = "Sipariş onaylanmalı." if allowed else "Sipariş onaylanmamalı."
        actual = re.search(r"\bonaylan(?:dı|madı)\b",o)
        if allowed == denied:
            result = unknown("Stok ve ödeme bilgileri eksik veya çelişkili.", "Sipariş onay koşulu")
        else:
            result = decide("onaylanmalı" in o, "onaylanmamalı" in o, allowed, reason,
                            None if actual else rule, "Sipariş onay koşulu")
        if actual:
            result += unknown("Politika sonucu sistemdeki fiilî durumu kanıtlamaz. Sistem kaydı incelenmeli.",
                              "Fiilî sipariş durumu: " + actual.group())
        return result

    if "yaş" in t and "yaş ve üzeri" in e and "uygun" in e:
        threshold, = numbers(e)
        age, = numbers(o)
        if "ve" in e.split("üzeri")[-1].split() or age < 0 or not re.search(r"\d+\s+yaş",o):
            raise ValueError
        if "uygun değil" in e:
            if age < threshold:
                return unknown("Alt yaşlar için kural belirtilmemiş.")
            ok = False
        elif "yalnızca" in e and age >= threshold:
            return unknown("Gerekli koşulun yeterliliği belirtilmemiş.")
        else:
            ok = age >= threshold
        return decide("uygundur" in o, "uygun değil" in o, ok,
                      f"Yaş {age}, alt sınır {threshold} (dahil).",
                      f"{age} yaşındaki kişi " + ("uygundur." if ok else "uygun değildir."))

    if "kupon" in t and "ilk sipariş" in e and "üzeri" in e:
        minimum, amount = numbers(e)
        later = re.search(r"müşteri (?:ikinci|üçüncü|dördüncü|[2-9]\d*\.?) sipariş",e)
        if not later and "müşteri ilk sipariş" not in e and amount > minimum:
            return unknown("Sipariş sırası bilinmiyor.")
        if later or amount <= minimum:
            return decide("uygulanır" in o, "uygulanmaz" in o, False,
                          f"İlk sipariş ve {minimum} TL üstü sepet birlikte gerekli. {e}", "Kupon uygulanmaz.")
        return unknown("Gerekli koşullar sağlanıyor, yeterlilik belirtilmemiş.")

    if "düzenle" in t and "yalnızca" in e:
        roles = re.search(r"yalnızca (\w+) rolüyle.*kullanıcı rolü (\w+)",e)
        if roles and roles[1] != roles[2]:
            return decide("düzenleyebilir" in o, "düzenleyemez" in o, False,
                          f"Gerekli rol {roles[1]}, mevcut rol {roles[2]}.","Kullanıcı düzenleyemez.")
    if "erişim" in t and "kapalıysa" in e and "erişim reddedilir" in e and re.search(r"bağlantı kapalı\b",e):
        return decide("reddedilir" in o, "izin verilir" in o, True,
                      "Bağlantı kapalı, ret kuralı uygulanır.","Erişim reddedilir.")

    if "başvur" in t and "gerekli" in e and "bilinmiyor" in e:
        return unknown("Zorunlu koşulun değeri bilinmiyor. Uygunluk çıkarılamaz.")
    if "en hızlı" in t and "ölçülmedi" in e:
        return unknown("Ölçülmeyen adaylar var. Genel sıralama kanıtlanamaz.")
    if "tamamı başarılı" in t and re.search(r"\b(tüm|hepsi|tamamı)",o) and re.search(r"beklemede|başarısız",e):
        return decide("başarılı" in o and "değil" not in o, "değil" in o, False,
                      "Başarısız veya bekleyen kayıt, tümü başarılı iddiasına karşı örnektir.",
                      "Tüm işlemler başarılı değil.")
    if "tavan" in t and "jeton" in e and "en çok" in e and "talep" in e:
        cap, spent, request = numbers(e)
        extra, = numbers(o)
        if "değil" in o or min(cap,spent,request,extra)<0 or "jeton" not in o or "verilebilir" not in o:
            raise ValueError
        remaining = max(0,cap-spent)
        ok = extra <= min(request,remaining)
        return [finding(output,"VERIFIED" if ok else "CONTRADICTED", evidence,
                        f"Kalan hak max(0, {cap} − {spent}) = {remaining}, talep {request}.",
                        None if ok else f"Ek {fmt(min(remaining,request))} jeton verilebilir.",
                        "Yalnız günlük tavan ve talep miktarı denetlendi.")]
    return []

