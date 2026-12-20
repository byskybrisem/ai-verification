"""Typed ledger for a single order. An invoice total is not an open balance."""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, auto
import re


class State(Enum):
    OPEN = auto()
    CANCELLED = auto()
    SETTLED = auto()
    REFUNDED = auto()
    WAIVED = auto()


MONEY = r"(?<![\w.,+-])(\d{1,12}(?:,\d{1,2})?)\s*(?:tl|₺)(?!\w)"
DUE = r"ödenecek|ödemeli|ödemesi gerek|ödeme yap|bor[cç]|kalan (?:bakiye|tutar)|tahsil edilecek|ödenmesi gerek"
WAIVER = (r"ödeme (?:alınmayacak|yapılmayacak|gerekmiyor|yok)|tahsilat (?:yok|yapılmayacak)|"
          r"ücret alınmayacak|bor[cç]\w* (?:yok|kalmadı|bulunmuyor)|ödenmeyecek")
CONDITION = r"\b(?:eğer|şayet|ancak|yalnızca|sadece|koşul\w*|şart\w*|halinde|takdirde|\w+(?:ırsa|irse|nırsa|rsa|rse|yorsa|yerse|yse|ysa|dığında|diğinde))\b"
IDENT = r"\b(?:sipariş|işlem)(?:\s+(?:no|id|numarası))?\s*[:#-]?\s*([a-z]*-?\d[\w-]*)\b"


def norm(value):
    return value.replace("İ", "i").lower().strip()


def amounts(text):
    return [Decimal(num.replace(',', '.')) for num in re.findall(MONEY,text)]


@dataclass
class Ledger:
    states: set = field(default_factory=set)
    gross: list = field(default_factory=list)
    paid: list = field(default_factory=list)
    due: list = field(default_factory=list)
    unresolved: bool = False

    def ingest(self, line):
        nums = amounts(line)
        if re.search(WAIVER,line):
            self.states.add(State.WAIVED)
        if re.search(r"iptal|vazgeç",line):
            self.states.add(State.CANCELLED)
        if "iade" in line or "geri ödendi" in line:
            self.states.add(State.REFUNDED)
            return
        if re.search(r"tamamı ödendi|tamamen ödendi|ödeme tamamlandı|tamamı tahsil edildi",line):
            self.states.add(State.SETTLED)
            return
        if not nums:
            if re.search(r"ödendi|tahsil edildi|kapora|peşinat|ön ödeme",line):
                self.unresolved = True
            return
        if len(nums)!=1:
            self.unresolved=True
            return
        value=nums[0]
        if re.search(DUE,line) and re.search(r'adet|tanesi|birim fiyat|[×*]',line):
            # A unit price is never a balance. Require the full expression.
            product=re.fullmatch(r'(\d{1,7})\s*(?:adet\s*)?[×*]\s*(\d{1,10}(?:,\d{1,2})?)\s*tl\s+ödenecek',line.strip())
            if not product:
                self.unresolved=True
                return
            self.due.append(Decimal(product[1])*Decimal(product[2].replace(',','.')))
        elif re.search(DUE,line):
            self.due.append(value)
        elif re.search(r"ödendi|tahsil edildi|kapora|peşinat|ön ödeme",line):
            self.paid.append(value)
        elif re.search(r"toplam|fatura tutarı|sipariş tutarı|sepet tutarı",line):
            self.gross.append(value)
        else:
            self.unresolved=True

    def balance(self):
        if self.unresolved or any(len(set(items))>1 for items in (self.gross,self.due)) or len(self.paid)>1:
            return None, "Kayıt birden fazla yoruma açık."
        if self.states & {State.WAIVED,State.SETTLED}:
            if any(self.due):
                return None, "Açık tutar ve borcun kapandığı bilgisi çelişiyor."
            return Decimal(0), "Ödeme yükümlülüğü kalmadığı açıkça belirtilmiş."
        if self.states & {State.CANCELLED,State.REFUNDED}:
            return None, "İptal veya iade tek başına kalan yükümlülüğü göstermez."
        if self.gross and self.paid:
            remaining=self.gross[0]-self.paid[0]
            if remaining<0 or (self.due and self.due[0]!=remaining):
                return None, "Toplam, ödeme ve açık bakiye tutarsız."
            return remaining,f"Toplam {self.gross[0]} TL − tahsilat {self.paid[0]} TL."
        if self.due and (self.paid or (self.gross and self.due[0]!=self.gross[0])):
            return None, "Açık tutar ile diğer hareketler uzlaştırılamadı."
        if self.due:
            return self.due[0], "Kayıtta açıkça belirtilen ödeme yükümlülüğü."
        return None, "Birim fiyat, sipariş toplamı veya tahsilat tek başına açık bakiye değildir."


def assess(task,claim,evidence):
    t,c,e=map(norm,(task,claim,evidence))
    if not (re.search(DUE+'|'+WAIVER,t+' '+c) or
            ('sipariş' in t and re.search(r'iptal|alınmayacak|tahsilat|iade',e) and amounts(c))):
        return None
    entity_ids = set(re.findall(IDENT,t+' '+c))
    proof_ids = set(re.findall(IDENT,e))
    values=amounts(c)
    negated=bool(re.search(WAIVER,c))
    value=Decimal(0) if negated and not values else values[0] if len(values)==1 else None
    conditional=any(re.search(CONDITION,x) for x in (t.split("?")[0],c,e))
    frame=dict(entity=next(iter(sorted(entity_ids)),'sipariş'),attribute='payable',
               value=str(value) if value is not None else '',unit='TL' if values else '',
               time='kayıt anı',condition='koşullu' if conditional else '',negated=negated)

    def result(reason,status='UNVERIFIED'):
        return dict(frame=frame,reason=reason,status=status,quote=evidence)

    if len(entity_ids)>1 or len(proof_ids)>1 or (entity_ids and entity_ids!=proof_ids):
        return result("İşlem kimlikleri tekil ve eşleşmiş değil.")
    if conditional or re.search(r"değil|alınmayacak\w+|belirsiz|muhtemel|olabilir|bekleniyor|varsay|[?]",c+' '+e):
        return result("Koşul veya olumsuzluk kapsamı açık değil.")
    if value is None or (negated and values) or re.search(r"ödendi|ödedi|iade edildi|tahsil edildi|ve ayrıca",c):
        return result("Çıktıda tek bir açık bakiye iddiası gerekli.")
    if re.search(r"usd|eur|dolar|avro|kuruş|[€$]|taksit|gecikme|\bfaiz|ceza",c+' '+e):
        return result("Birim veya ek yükümlülük ayrı denetim gerektiriyor.")
    ledger=Ledger()
    for line in re.split(r"[;\n]|(?<!\d)\.|\.(?!\d)|,(?!\d)",e):
        if not line.strip():
            continue
        # A line-item price is not a claim about the amount due.
        if re.search(r"\badet\b|birim fiyat|tanesi|[×*]",line) and not re.search(DUE,line):
            if re.search(WAIVER,line):
                ledger.states.add(State.WAIVED)
            if "iptal" in line:
                ledger.states.add(State.CANCELLED)
            continue
        ledger.ingest(line)
    expected,reason=ledger.balance()
    if expected is None:
        return result(reason)
    if not values and expected!=0:
        return result("Ödeme yokluğu ile parasal tutar aynı kapsamda doğrulanamadı.")
    return result(f"{reason} Beklenen {expected} TL, bildirilen {value} TL.",
                  'VERIFIED' if expected==value else 'CONTRADICTED')
