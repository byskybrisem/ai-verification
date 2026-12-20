"""Independent integer cross-check. Strict subset of the calculator grammar."""
import re


def confirm(task, output, evidence, fix) -> bool:
    if not all(isinstance(x, str) and 0 < len(x.strip()) <= 3000
               for x in (task, output, evidence, fix)):
        return False
    if "?" in output + fix + evidence:
        return False
    t, old, e, new = [x.casefold().strip().rstrip(".?").strip()
                      for x in (task, output, evidence, fix)]
    e = re.sub(r"^kaynak-\w+:\s*", "", e)
    hours = re.fullmatch(r"(\d{1,6}) saat(?: (\d{1,6}) dakika)? kaç dakika(?:dır)?",t)
    if hours:
        if not re.fullmatch(r"1 saat\s*=\s*60 dakika",e):
            return False
        expected = int(hours[1])*60 + int(hours[2] or 0)
        unit = "dakika"
    else:
        expr = r"(\d{1,6})\s*(?:adet\s*)?[×x*]\s*(\d{1,7})\s*tl"
        mult = re.fullmatch(expr,e)
        if not mult:
            return False
        task_match = re.fullmatch(expr+r"(?:\s+(?:kaç tl|toplamı nedir|hesapla))?",t)
        if task_match:
            if task_match.groups() != mult.groups():
                return False
        elif not re.fullmatch(r"(?:toplamı|toplam tutarı|tutarı|toplam fiyatı) hesapla", t):
            return False
        expected = int(mult[1])*int(mult[2])
        unit = "tl"
    pattern = r"(?:toplam |sonuç )?(\d{1,16})\s*" + unit
    original = re.fullmatch(pattern,old)
    corrected = re.fullmatch(pattern,new)
    return bool(original and corrected and int(original[1]) != expected and int(corrected[1]) == expected)

