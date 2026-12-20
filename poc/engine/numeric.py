"""Small Turkish arithmetic grammar. No eval, no case metadata."""
import re
from decimal import Decimal, DecimalException, localcontext, ROUND_HALF_UP
from .common import finding

NUMBER = r"(?<![\w.])[-+]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+|\.\d{1,2})?(?!\d|\.\d)"


def numbers(text):
    result = []
    for raw in re.findall(NUMBER, text):
        if len(raw) > 24:
            raise ValueError("Sayı çok uzun")
        if "," in raw or re.search(r"\.\d{3}", raw):
            raw = raw.replace(".", "").replace(",", ".")
        result.append(Decimal(raw))
    return result


def fmt(x):
    return format(x, 'f').replace('.', ',')


def check(task, output, evidence):
    with localcontext() as ctx:
        ctx.prec = 64
        try:
            return _compute(task, output, evidence)
        except (DecimalException, ValueError):
            return [finding(output, "UNVERIFIED", evidence, "Sayılar eksik, belirsiz veya işlem tanımsız.")]



def _price(t, e):
    """Require count, a unit price cue and an unambiguous multiplication."""
    data = e if numbers(e) else t
    if not re.search(r"adet|birim fiyat|tanesi|her biri|[×*]|\bx\b", data):
        raise ValueError
    quantity = re.search(r"(\d+)\s*(?:adet|tane|[×*]|\bx\b)", data)
    prices = re.findall(r"(\d+(?:,\d{1,2})?)\s*tl\b", data)
    if not quantity or len(prices) != 1:
        raise ValueError
    count = Decimal(quantity[1])
    price = Decimal(prices[0].replace(",", "."))
    if count <= 0 or not re.search(r"[×*]|\bx\b|tanesi|her biri|birim|adet fiyat|tl['’]den", t+" "+e):
        raise ValueError
    rates = re.findall(r"%\s*(\d+(?:,\d+)?)", data)
    if len(rates)>1 or bool(rates) != ("indirim" in t+" "+e):
        raise ValueError
    rate = Decimal(rates[0].replace(",", ".")) if rates else Decimal(0)
    operands = [count,price] + ([rate] if rates else [])
    if sorted(numbers(data)) != sorted(operands) or rate > 100:
        raise ValueError
    if numbers(t) and data != t and numbers(t) != numbers(data):
        raise ValueError
    if re.search("tavan|en çok|vergi|kdv|kargo|ücret ek|indirim tutarı|toplayarak|toplayın|\\+|ayrıca", t+" "+e):
        raise ValueError
    proof = f"{count} × {price}"
    if rates:
        proof += f" × (100 − {rate}) / 100"
    return count * price * (100-rate)/100, proof

def _compute(task, output, evidence):
    t, o = task.casefold().replace("̇", ""), output.casefold()
    e = re.sub(r"^kaynak-\w+:\s*", "", evidence.casefold()).replace("̇", "")
    unit = "TL"
    data = t+" "+e
    if "tl" in data and re.search(r"adet|tane|[×*]|birim fiyat|\bx\b", data) and re.search(r"toplam|hesapla|kaç tl|ödenecek|[×*]|\bx\b", t):
        expected,proof = _price(t,e)
    elif "ortalama sipariş" in t and "toplam" in e and "sipariş" in e:
        total, count = numbers(e)
        if numbers(t) and numbers(t) != [total,count]:
            raise ValueError
        if e.index("toplam") > e.index("sipariş") or count <= 0 or count % 1:
            raise ValueError
        expected, proof = total / count, f"{total} / {count}"
    elif "ağırlıklı ortalama" in t and "ağırlık" in e:
        values, weights = map(numbers, e.split("ağırlık"))
        if numbers(t) and numbers(t) != [x for pair in zip(weights,values) for x in pair]:
            raise ValueError
        if len(values) != len(weights) or not weights or min(weights) < 0:
            raise ValueError
        expected = sum(v*w for v,w in zip(values, weights)) / sum(weights)
        proof = "(" + " + ".join(f"{v}×{w}" for v,w in zip(values, weights)) + f") / {sum(weights)}"
        unit = ""
    elif "saat" in t and "dakika" in t and "kaç dakika" in t:
        h, *m = numbers(t)
        if not re.fullmatch(r"\d+\s+saat(?:\s+\d+\s+dakika)?\s+kaç dakika(?:dır)?[.?]?", t.strip()) or len(m) > 1 or (numbers(e) and numbers(e) != [1, 60]):
            raise ValueError
        mins = sum(m)
        expected, proof, unit = h*60+mins, f"{h} × 60 + {mins}", "dakika"
    elif "marj" in t and "brüt" in t:
        data = t if "satış" in t and "maliyet" in t else e
        if "maliyet" not in data or "satış" not in data or data.index("maliyet") < data.index("satış"):
            raise ValueError
        sales, cost = numbers(data)
        if data == t and numbers(e) and numbers(e) != [sales, cost]:
            raise ValueError
        expected, proof = (sales-cost)*100/sales, f"({sales} − {cost}) × 100 / {sales}"
        unit = "%"
    elif "yüzde puan" in t or "yüzde artış" in t:
        a,b = numbers(e or t)
        if numbers(t) and numbers(t) != [a,b]:
            raise ValueError
        if "puan" in t:
            expected, proof, unit = b-a, f"{b} − {a}", "yüzde puan"
        else:
            expected, proof, unit = (b-a)*100/a, f"({b} − {a}) × 100 / {a}", "%"
    elif "indirim" in t and "%" in e and "tl" in e:
        prior, after = e.split("%")
        prices, rates = numbers(prior), numbers(after)
        if re.search(r"adet|tane|birim fiyat|çarp|[×*]",data) or not prices or min(prices) < 0 or (len(prices)>1 and "topla" not in t):
            raise ValueError
        rate,*caps = rates
        if any(c < 0 for c in caps) or not 0 <= rate <= 100 or len(caps) > 1 or bool(caps) != bool(re.search("tavan|en çok",e)):
            raise ValueError
        if numbers(t) and numbers(t) != prices + rates:
            raise ValueError
        total = sum(prices)
        discount = min([total * rate / 100] + caps)
        proof = f"{total} × {rate} / 100"
        if caps:
            proof = f"min({proof}, {caps[0]})"
        if "ödenecek" in t or "topla" in t or "son fiyat" in t:
            expected,proof = total-discount, f"{total} − {proof}"
        elif "indirim tutarı" in t or "indirim kuralı" in t:
            expected = discount
        else:
            return []
    elif "kur" in t and "tl karşılığı" in t and re.search("yok|eksik|paylaşılmadı", e):
        return [finding(output,"UNVERIFIED", evidence, "İşleme ait kur kanıtı eksik.")]
    elif re.search(r"\btopla\b", t) and "tl" in t and not re.search("indirim|%|vergi|eur|usd", t+" "+e):
        values = numbers(t)
        if re.search("çarp|adet|birim|tane|[×*]|\\bx\\b",data) or len(values)<2 or (numbers(e) and numbers(e)!=values):
            raise ValueError
        expected,proof = sum(values), " + ".join(map(str, values))
    else:
        return []
    if re.search(r"değil|uygulanma|geçersiz|olmaz|yanlış|çelişk|belirsiz|usd|eur|[$€]|dolar|sterlin|kuruş|har[iı]ç|ya da|veya|−\d",data):
        raise ValueError
    if unit == "TL" and not re.fullmatch(
        r"(?:(?:sonuç|toplam|tutar|toplam tutar|ödenecek tutar|fiyat|indirim|ödenecek)[:\s]+)?"
        + NUMBER + r"\s*tl(?:['’]?(?:dir|dır)| indirim uygulanır)?\.?",o.strip()):
        raise ValueError
    if unit == "dakika" and not re.fullmatch(r"(?:toplam\s+)?\d+\s*dakika(?:dır)?\.?",o.strip()):
        raise ValueError
    if re.search(r"usd|eur|[$€]|dolar|olamaz|olmadı|yok|tutmaz|etmez|yaklaşık|[?]",o):
        raise ValueError
    observed, = numbers(o)
    target = expected.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP).normalize()
    correction = ("%"+fmt(target) if unit=="%" else f"{fmt(target)} {unit}".strip())
    if unit.casefold() not in o and not (unit=="yüzde puan" and "puan" in o):
        raise ValueError
    if re.search("değil|olmaz|hariç|eksik|yanlış|[<>]",o) or ("%" in o and unit not in ("%", "yüzde puan")):
        raise ValueError
    ok = observed == target and not (unit=="yüzde puan" and "%" in o)
    return [finding(output, "VERIFIED" if ok else "CONTRADICTED", evidence or task,
                    f"{proof} = {correction}. Bildirilen değer {output}",
                    None if ok else correction,
                    "Tek sonuç, Türkçe sayı biçimi ve iki ondalık basamağa yuvarlama. Yalnız sayısal değer ve birim.")]


