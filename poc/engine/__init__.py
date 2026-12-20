"""Local, opt-in audit registry. Untrusted text is never executable."""
import re
from decimal import Decimal
from . import semantic, numeric, logic, requirements, source, events
from .common import finding
from .planning import SemanticPlanner, AuditRequest, CallableAdapter, Planner, ManagedPlanner, DEFAULTS, validate
from .scope import mismatch
from .reference import confirm

REGISTRY = {}


def register(name, checker, signals):
    if name in REGISTRY or not callable(checker) or not re.fullmatch('[a-z_]{1,32}',name):
        raise ValueError('Geçersiz veya yinelenen modül')
    REGISTRY[name] = (checker,re.compile(signals,re.I))


register('semantic',semantic.check,r'garanti|ücret|borç|ödenecek|sipariş|aidat|aylık|yıllık')
register('numeric',numeric.check,r'hesap|topla|çarp|[×+%]|fiyat|adet|dakika|indirim|marj|ortalama|kurla')
register('logic',logic.check,r'kural|koşul|uygun|yetki|ilk sipariş|erişim|en hızlı|tavan|tamamı|onayla')
register('source',source.check,r'kaynak|politika|belge|garanti|kargo|sözleşme|duyuru|iade süre|kota|çalışan|araştırma|destek saat')
register('requirements',requirements.check,r'list|sadece|yalnız|biçim|format|madde|avantaj|anonim|alfabetik|rehber|birebir|json|dd.mm')
register('events',events.check,r'işlem|test|ödeme|iade|dağıt|e-posta|dosya|sağlık|\bpr\b|sürüm')


def expression(req, op):
    # Explicit operator checked independently. Never infer it from model output.
    num = r'([0-9]{1,10}(?:,[0-9]{1,2})?)'
    if op=='discount':
        terms = re.fullmatch(num+r"\s*TL(?: üzerinden| tutara)?\s+(?:yüzde\s*|%)"+num+
                             r" indirim(?: uygulanıyor| uygulanır)?\.?",req.evidence.strip(),re.I)
        output = re.fullmatch(r"(?:indirim sonrası fiyat |sonuç )?"+num+r"\s*TL\.?",req.ai_output.strip(),re.I)
        if not terms or not output or not re.fullmatch(
                r"(?:indirimli fiyatı|indirim sonrası tutarı|son fiyatı) (?:hesapla|bul|yaz)[.?!]?",req.task.strip(),re.I):
            return []
        price,rate,observed=[Decimal(x.replace(',','.')) for x in (*terms.groups(),output[1])]
        total=price*(100-rate)/100
        if rate>100 or total!=total.quantize(Decimal('0.01')):
            return []
        return [finding(req.ai_output,'VERIFIED' if total==observed else 'CONTRADICTED',
                        req.evidence,f'{price} × (100 − {rate}) / 100 = {total} TL',
                        None if total==observed else f'{total} TL','Tek indirim, ek ücret yok.')]
    expr = re.fullmatch(
                        rf'(?:(?:hesapla|sonuç)\s*:?\s*)?{num}\s*(TL)?\s*([×*+])\s*{num}\s*TL[?.]?',
                        req.task.strip(),re.I)
    obs = re.fullmatch(num+r'\s*TL\.?',req.ai_output.strip(),re.I)
    if not expr or not obs or req.evidence.strip() not in ('',req.task.strip()):
        return []
    left,unit,sign,right = expr.groups()
    if (op=='add') != (sign=='+') or bool(unit)!=(op=='add'):
        return []
    a,b,c = [Decimal(x.replace(',','.')) for x in (left,right,obs[1])]
    total = a+b if op=='add' else a*b
    if total.as_tuple().exponent < -2:
        return []
    return [finding(req.ai_output,'VERIFIED' if total==c else 'CONTRADICTED',req.task,
                    f'{a} {sign} {b} = {total} TL',None if total==c else f'{total} TL',
                    'Yalnız açık işlem ve TL birimi.')]


def audit(req: AuditRequest, adapter: Planner | None=None):
    proposed = adapter.extract(req) if isinstance(adapter, SemanticPlanner) else None
    raw = adapter.plan(req) if adapter and proposed is None else []
    suggestions = []
    if isinstance(adapter, CallableAdapter) and type(raw) is list and raw and type(raw[0]) is str:
        suggestions, raw = raw, []
    plans = dict.fromkeys(req.modules,'check')
    plans.update(validate(raw,req))
    results,checks = [],[]
    t,o,e = req.task,req.ai_output,req.evidence
    kind=semantic.applies(t,o,e)
    owner='semantic' if 'semantic' in req.modules else ('numeric' if kind==semantic.DUE else 'source')
    for name in req.modules:
        def record(state, reason):
            checks.append(dict(module=name,state=state,reason=reason))
        if name not in REGISTRY:
            record('UNSUPPORTED','Modül kurulu değil. URL veya mevzuat sorgulanmadı.')
            continue
        checker, signal = REGISTRY[name]
        if o.rstrip().endswith('?'):
            record('NOT_APPLICABLE','Çıktı soru biçiminde.')
            continue
        op = plans[name]
        try:
            if kind and name in ('numeric','source','semantic') and name!=owner:
                record('NOT_APPLICABLE','Anlamsal kapsam denetimi gerekli.')
                continue
            if kind and name==owner:
                rows=semantic.check(t,o,e)
                if proposed is not None:
                    rows=semantic.crosscheck(rows,proposed)
            else:
                rows=checker(t,o,e)
            if op!='check' and not kind:
                extra = expression(req,op)
                if extra and not rows:
                    rows = extra
                else:
                    op = 'check'
                    plans[name] = op
            conflict = mismatch(t,o,e,name) if rows and not (kind and name==owner) else ''
        except (ValueError,ArithmeticError,IndexError,RecursionError,TypeError):
            record('UNSUPPORTED','Girdi güvenilir biçimde ayrıştırılamadı.')
            continue
        if not rows:
            if not signal.search(t) and op=='check':
                record('NOT_APPLICABLE','Görevde modüle uygun işaret yok.')
            elif not e.strip() and name in ('events','source','logic'):
                record('INSUFFICIENT_EVIDENCE','Bağımsız kayıt gerekli.')
            else:
                record('UNSUPPORTED','İfade veya işlem desteklenmiyor.')
            continue
        if conflict and not all(r['status']=='INCOMPLETE' for r in rows):
            rows = [finding(r['claim'],'UNVERIFIED',e,conflict,limit='İlgili kayıt eşleşmedi.') for r in rows]
        uncertain = any(r['status']=='UNVERIFIED' for r in rows)
        record('INSUFFICIENT_EVIDENCE' if uncertain else 'COMPLETED',
               conflict or ('Bazı bulgular karara bağlanamadı.' if uncertain else 'Bulgular üretildi.'))
        for r in rows:
            item = dict(r,module=name,version='0.4',operation=op,recheck=None)
            if 'refs' not in item:
                item['refs']=[semantic.span(e,0,len(e))] if e else []
                item['claim_ref']=semantic.span(o,0,len(o))
                item['evidence_scope']='full_context'
            if r['fix']:
                ok = False
                if name=='numeric' and not conflict:
                    try:
                        ok = confirm(t,o,e,r['fix']) is True
                    except (ArithmeticError,ValueError,TypeError,IndexError):
                        pass
                item['recheck_status']='VERIFIED' if ok else 'UNVERIFIED'
                item['recheck_reason']='Ayrı referans hesabı eşleşti.' if ok else 'Bağımsız onay yok. İnsan incelemesi gerekli.'
            results.append(item)
    supported=bool(results)
    if not supported:
        results.append(dict(finding(o,'UNVERIFIED',e,'Karar üretilemedi. Modül durumlarına bakın.',
                                    limit='Kapsama dahil edilmez.'),module='fallback',recheck=None))
    return dict(extraction=[x for x in results if x.get("plan_valid")],suggestions=suggestions,evidence_origin='user_supplied',supported=supported,findings=results,checks=checks,plan=plans,
                mode=adapter.mode if adapter else 'local-rules')


def verify(task,ai_output,evidence,adapter=None,modules=DEFAULTS):
    return audit(AuditRequest(task,ai_output,evidence,modules),adapter)
