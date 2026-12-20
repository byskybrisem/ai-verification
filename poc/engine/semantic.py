"""Typed propositions. Extraction never issues a verdict."""
from dataclasses import dataclass, asdict
from decimal import Decimal
import re
from .common import finding
from .scope import fold, mismatch
from . import payable

WARRANTY = 'warranty.duration'
FEE = 'fee.amount'
DUE = 'order.payable'
UNKNOWN = 'UNVERIFIED'
YES = 'VERIFIED'
NO = 'CONTRADICTED'


@dataclass(frozen=True)
class Frame:
    entity: str
    attribute: str
    value: str
    unit: str
    time: str
    condition: str
    negated: bool
    tax: str = ''


def span(text,start,end):
    return dict(start=start,end=end,quote=text[start:end])


def split(text):
    cuts = list(re.finditer(r'[;\n]+|[.!?](?=\s|$)|(?:,\s+|\s+ve\s+)(?=(?:aylık|yıllık|garanti|ücret|ödeme|ödenecek)\b)',text,re.I))
    pos=0
    for m in cuts+[None]:
        end=m.start() if m else len(text)
        raw=text[pos:end]
        if raw.strip():
            yield span(text,pos+len(raw)-len(raw.lstrip()),pos+len(raw.rstrip()))
        if m:
            pos=m.end()


def domain(text):
    s=fold(text)
    if re.search('garanti|teminat süresi',s):
        return WARRANTY
    if re.search(r'ödenecek|borç|tahsil edilecek|ödeme tutarı|sipariş|iptal|ödeme alınma',s):
        return DUE
    if re.search(r'aylık|yıllık|haftalık|günlük|ücret|abonelik|aidat|her ay|her yıl|/ay|/yıl|senelik',s):
        return FEE
    return ''


def applies(task,output,evidence):
    d=domain(task+' '+output)
    if d==DUE and not re.search(r'\b(?:tl|try|eur|usd)\b|₺',output,re.I):
        return ''
    if not d and domain(evidence)==DUE and re.search('iptal|alınmayacak',fold(evidence)) and 'tl' in fold(output):
        return DUE
    return d


def identity(s):
    s=fold(s)
    # Preserve the entire noun phrase. Head noun matches cannot substitute
    # for qualifiers (region, SKU, cohort, bundle, effective date etc).
    left,sep,right=s.partition(' için ')
    if sep:
        return ' '.join(left.strip(' :').split())
    topic_prefix=re.match(r'^(.+?)\s+(?:aboneliğ\w*|aylık|yıllık|haftalık|günlük|senelik)\b',s)
    if topic_prefix:
        words=topic_prefix[1].split()
        generic={'ücret','hizmet','ödeme','fiyat','bedel','toplam','abonelik','tutarı','ücreti','ay','her','üç','iki','altı'}
        if any(w not in generic for w in words):
            return ' '.join(words)
    topic=re.match(r'^(.{1,100}?)\s*(?:—|:)\s*(?:garanti|ücret|aidat|abonelik)',s)
    if topic and topic[1] not in ('belge','kaynak','sözleşme','kayıt'):
        return topic[1].strip()
    ids=set()
    for pat in (r'\b([\w-]+)\s+(?:ürün[ü]\w*|modeli\w*|planı\w*|paketi\w*)\b',
                r'\b(?:ürün|model|sku|paket|plan|sipariş)\s*[:#]?\s+([\w-]+)',
                r'\b([a-zçğıöşü]+-\d[\w-]*)\b'):
        for token in re.findall(pat,s):
            if token not in {'garanti','garantisi','garantisini','süresi','ücreti','ücret','fişi','ek','için','iptal','toplamı','bedeli','tutarı','bu','bir','edildi','yok','numarası'}:
                ids.add(token)
    for name in re.findall(r'\b([\w-]+) için\b',s):
        if name not in ('ürün','garanti','ay','yıl','sipariş','ödeme','tutar','ücret'):
            ids.add(name)
    for component in ('pil','batarya','ekran','işçilik','motor','aksesuar'):
        if re.search(r'\b'+component+r'(?:i|ı|u|ü)?\b',s):
            ids.add(component)
    return '|'.join(sorted(ids))


PERIODS={
    'month':r'aylık|her ay\b|ayda|/ay\b|ay başına',
    'year':r'yıllık|her yıl\b|yılda|/yıl\b|senelik|yıl başına',
    'week':r'haftalık|her hafta|/hafta',
    'day':r'günlük|her gün|/gün',
    'once':r'tek sefer|bir defa|kurulum|aktivasyon',
}
RISK=r'yalnız|sadece|halinde|koşul|şart|satın al|durumunda|takdir|kaydıyla|alırsa|alınırsa|ise\b|alındı|üyeler|müşteriler|kampanya|özel|ilk\s|sonraki|için geçerli|[a-zçğıöşü]+(?:ılırsa|ilirse|dığında|diğinde|yorsa|yorsa)\b'
UNCERTAIN=r'yaklaşık|tahmin|belirsiz|en az|en çok|itibaren|kadar|arası|olabilir|taslak|geçersiz|eski |önceki|yeni fiyat|başlayan|veya|ya da|indirim|değiş|başka|ek ücret|taksit|iade|depozito|deneme|ücretsiz|\d{4}\b.*tarih'
VALUE=re.compile(r'(?<![\w.,+-])(\d{1,10}(?:[,.]\d{1,2})?)\s*(?:takvim )?(ay|yıl|sene|gün|hafta|tl|try|usd|eur|₺)(?:dır|dir|dur|dür|tır|tir|tur|tür|lık|lik|lük|luk|dan|den|[’\']dir)?(?!\w)')


def extract(text, hint):
    s=fold(text)
    matches=list(VALUE.finditer(s))
    if len(matches)!=1:
        return None
    m=matches[0]
    v,u=m.groups()
    d=domain(s) or hint
    if d==WARRANTY and u not in ('ay','yıl','sene','gün','hafta'):
        return None
    if d==FEE and u not in ('tl','try','₺','eur','usd'):
        return None
    if d not in (WARRANTY,FEE):
        return None
    if d==WARRANTY and re.search('başla|sonra|bekleme|gecik|devreye|bitiş|dolacak|önce|teslim|onarım|tamir|uzat|ek süre|ek garanti',s):
        d='warranty.other'
    periods=[k for k,p in PERIODS.items() if re.search(p,s)] if d==FEE else []
    # A closed predicate vocabulary keeps unknown qualifiers out of affirmative decisions.
    residual=set(re.findall(r'\w+',s[m.end():]))
    allowed=set('garanti garantisi süresi geçerli geçerlidir sürer boyunca vardır sunulur verilir ücret ücreti bedeli aylık yıllık günlük haftalık her ay yıl ayda yılda tek seferlik vergi vergiler kdv dahil hariç dahildir hariçtir değil değildir olarak belirlenmiştir ödenir alınır uygulanır'.split())
    multiplier=re.search(r'\b(iki|üç|dört|altı|on iki|\d+)\s+(aylık|yıllık|haftalık|günlük)',s)
    if multiplier and d==FEE:
        periods=[multiplier[1]+' '+k for k in periods]
    condition=s if residual-allowed or re.search(RISK,s) else ''
    neg=bool(re.search(r'değil|yok|olma[zy]|kapsamaz|geçersiz|bulunma|verilme|uygulanma|sağlanma',s))
    tax='excluded' if re.search(r'hariç|ayrıca|dahil değil',s) else 'included' if 'dahil' in s else ''
    if 'dahil değil' in s:
        neg=False
    return Frame(identity(s),d,v,u,'|'.join(periods),condition,neg,tax)


def normalize(frame):
    unit=frame.unit
    v=Decimal(frame.value.replace(',','.'))
    if unit in ('yıl','sene'):
        return v*12,'ay'
    if unit in ('₺','try'):
        unit='tl'
    return v,unit


def compare(a,b):
    if a.attribute!=b.attribute or a.attribute not in (WARRANTY,FEE):
        return UNKNOWN,'Süre, başlangıç veya bedel nitelikleri eşleşmiyor.'
    if a.condition or b.condition:
        return UNKNOWN,'Koşulun gerçekleştiği bağımsız olarak gösterilmedi.'
    if a.time!=b.time or '|' in a.time:
        return UNKNOWN,'Dönemler farklı veya eksik. Dönem dönüşümü varsayılmadı.'
    x,u=normalize(a)
    y,v=normalize(b)
    if u!=v:
        return UNKNOWN,'Birimler eşdeğer değil.'
    if a.tax and a.tax!=b.tax:
        return (NO if b.tax and x==y else UNKNOWN),'Vergi kapsamı eşleşmedi.'
    if a.negated or b.negated:
        if x!=y:
            return UNKNOWN,'Olumsuz ifade farklı bir değeri kanıtlamıyor.'
        ok=a.negated==b.negated
    else:
        ok=x==y
    return (YES if ok else NO),f'{a.attribute} · çıktı {x} {u}, kanıt {y} {v}. Dönem {a.time or "belirtilmedi"}. Olumsuzluk {a.negated}/{b.negated}.'


def grounded(task,claim,evidence,kind):
    frame=extract(claim,kind)
    target=identity(task)
    if not frame:
        return None
    parts=list(split(evidence))
    candidates=[(p,extract(p['quote'],kind)) for p in parts]
    candidates=[(p,f) for p,f in candidates if f and (f.attribute==kind or kind==WARRANTY and f.attribute=='warranty.other')]
    # Join only when the full subject is unambiguous. Never discard an
    # unqualified alternative, a condition, or an exception for the same subject.
    subject=target or frame.entity
    excluded=[]
    relevant=[]
    for pair in candidates:
        p,f=pair
        qualified = ' için ' in fold(p['quote'])
        distinct = subject and f.entity and f.entity!=subject and qualified
        if distinct and not re.search(RISK,fold(p['quote']).partition(' için ')[2]):
            excluded.append(p)
        elif kind==FEE and frame.time and frame.time!='once' and f.time=='once':
            excluded.append(p)
        else:
            relevant.append(pair)
    candidates=relevant
    parts=[p for p in parts if p not in excluded]
    evidence=' '.join(p['quote'] for p in parts)
    result=dict(frame=asdict(frame),refs=[p for p,_ in candidates],
                facts=[asdict(f) for _,f in candidates])
    def done(status,reason):
        return dict(result,status=status,reason=reason)
    if not candidates:
        return done(UNKNOWN,'Aynı nitelikte kullanılabilir kanıt yok.')
    if len(candidates)!=1:
        return done(UNKNOWN,'Birden fazla olası kayıt var. Tek geçerli kayıt seçilemedi.')
    ref,fact=candidates[0]
    if (target and frame.entity and frame.entity!=target) or (target or frame.entity)!=fact.entity:
        return done(UNKNOWN,'Varlık veya bileşen eşleşmesi kanıtlanmadı.')
    requested_period={k for k,p in PERIODS.items() if re.search(p,fold(task))}
    if kind==FEE and requested_period and requested_period!={frame.time.split(' ')[-1]}:
        return done(UNKNOWN,'Talep edilen dönem ile çıktı eşleşmiyor.')
    if frame.attribute!=kind or (kind==WARRANTY and 'garanti' not in fold(ref['quote'])):
        return done(UNKNOWN,'Kanıtın sayısal rolü desteklenmiyor.')
    if re.search(r'bağlı|üyeli|gerekir|iptal|şayet|eğer|sürmez|sürebilir|geçerli olursa|olması|aksi|gerçekleş|olası|varsay|belki|tahmini|öngör|şüpheli',fold(claim+' '+evidence)):
        return done(UNKNOWN,'Koşul veya kip kesin bir karara izin vermiyor.')
    if any(re.search(UNCERTAIN,fold(s)) for s in (claim,evidence)) or re.search(RISK,fold(evidence)) or re.search(RISK,fold(task)):
        return done(UNKNOWN,'Koşul, zaman veya kapsam belirsiz.')
    if any(domain(p['quote']) in ('',kind) and p!=ref for p in parts):
        return done(UNKNOWN,'Ek bağlam veya çelişki dışlanamadı.')
    if kind==FEE and not fact.time and not re.search(r'ücret|bedel|fiyat|aidat|vergi dahil',fold(ref['quote'])):
        return done(UNKNOWN,'Tutarın bedel olduğu gösterilmedi.')
    return done(*compare(frame,fact))


def check(task,output,evidence):
    kind=applies(task,output,evidence)
    if not kind:
        return []
    rows=[]
    claims=list(split(output))
    if len(claims)>16 or len(list(split(evidence)))>32:
        return []
    for part in claims:
        claim=part['quote']
        attr=domain(claim) or kind
        if attr==DUE:
            # Keep unscoped clauses. Exclude a record only on a different
            # explicit transaction identifier, never on amount or expected result.
            ids=set(re.findall(payable.IDENT,fold(task+' '+claim)))
            record=evidence
            if len(ids)==1:
                blocks=list(split(evidence))
                same=[b for b in blocks if set(re.findall(payable.IDENT,fold(b['quote'])))==ids]
                others=[b for b in blocks if b not in same]
                if len(same)==1 and all(re.findall(payable.IDENT,fold(b['quote'])) and
                    ids.isdisjoint(re.findall(payable.IDENT,fold(b['quote']))) for b in others):
                    record=same[0]['quote']
            x=payable.assess(task,claim,record)
            if x:
                q=x['quote']
                start=evidence.find(q)
                if start<0:
                    raise ValueError('Kaynağa bağlanamadı')
                x['refs']=[span(evidence,start,start+len(q))] if q else []
        else:
            x=grounded(task,claim,evidence,attr)
        if not x:
            if len(claims)==1:
                return []
            x=dict(status=UNKNOWN,reason='Ayrıştırılamayan ek iddia.',refs=[],frame={})
        refs=x['refs']
        for ref in refs:
            end=ref['end']
            if end<len(evidence) and evidence[end] in '.!?':
                ref.update(span(evidence,ref['start'],end+1))
        veto=mismatch(task,claim,' '.join(r['quote'] for r in refs),'semantic')
        if veto:
            x.update(status=UNKNOWN,reason=veto,fix=None)
        row=finding(claim,x['status'],' | '.join(r['quote'] for r in refs),x['reason'],
                    x.get('fix'),'Kullanıcı kanıtı. Özgünlük ve belirtilmeyen koşullar doğrulanmadı.')
        row.update(refs=refs,frame=x['frame'],facts=x.get('facts',[]),claim_ref=part)
        rows.append(row)
    return rows


def crosscheck(rows, proposed):
    """Model may only narrow a decision after independent local reconstruction."""
    if not rows:
        return []
    for row in rows:
        matching=[p for p in proposed if p['claim_ref']==row['claim_ref']]
        if (len(rows)!=len(proposed) or len(matching)!=1 or
                any(row[k]!=matching[0][k] for k in ('frame','facts','refs'))):
            row.update(status=UNKNOWN,reason='Plan bağımsız çıkarımla uyuşmadı.',fix=None,plan_valid=False)
        else:
            row['plan_valid']=True
            if row['facts'] and len(row['facts'])==1 and row['status']!=UNKNOWN:
                plan=matching[0]
                verdict,why=compare(Frame(**plan['frame']),Frame(**plan['facts'][0]))
                row.update(status=verdict,reason=why)
    return rows
