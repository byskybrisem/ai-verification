"""Offline audit module: no IDs, keys, old parser or model verdicts."""
from arithmetic import calculate,number,NUMBER
from decimal import Decimal
import re,json
from hashlib import sha256

MODES=set('EVENT ASSERTION REQUEST FORECAST HYPOTHESIS RETRACTION DENIAL PROMISE CONDITIONAL REPORT'.split())
U,V,C='UNVERIFIED','VERIFIED','CONTRADICTED'


def anchor(atom,text):
    if type(atom) is not list or len(atom)!=5:
        raise ValueError('Önerme biçimi')
    subject,attribute,mode,value,quote=atom
    if any(type(x) is not str or not x.strip() or len(x)>3000 for x in (subject,attribute,mode,quote)):
        raise ValueError('Önerme alanı')
    if mode not in MODES or type(value) not in (bool,str,type(None)):
        raise ValueError('Kip veya değer türü')
    start=text.find(quote)
    if start<0 or text.find(quote,start+1)>=0:
        raise ValueError('Alıntı yok veya tekil değil')
    if type(value) is str and value not in re.findall(NUMBER,quote):
        raise ValueError('Sayısal değer alıntıya bağlı değil')
    return dict(start=start,end=start+len(quote),quote=quote)


def decide(triple,plan):
    t,o,e=triple
    result=dict(status=U,covered=False,refs=[],steps=[],mode='offline_model_plan',
                input_digest=sha256(json.dumps(triple,ensure_ascii=False).encode()).hexdigest())
    def finish(status,reason):
        result.update(status=status,reason=reason)
        return result
    try:
        a,fs,tree=plan
        if type(fs) is not list or not 1<=len(fs)<=16:
            raise ValueError('Kanıt sayısı')
        result['claim_ref']=anchor(a,o)
        result['refs']=[anchor(f,e) for f in fs]
        if a[3] is None:
            raise ValueError('İddia değeri eksik')
        result['covered']=True
        if tree is not None:
            if type(tree) is not list:
                raise ValueError('İşlem ağacı gerekli')
            actual,steps=calculate(tree,fs)
            result.update(steps=steps)
            if actual is None:
                return finish(U,'İşlemin zorunlu girdisi bilinmiyor.')
            expected=a[3] if type(a[3]) is bool else number(a[3])
            if type(actual) is not type(expected):
                raise ValueError('İşlem ve iddia türü uyuşmuyor')
            return finish(V if actual==expected else C, ' · '.join(steps)+f' · İddia {expected}')
        related=[f for f in fs if f[:3]==a[:3]]
        result['matched']=[i for i,f in enumerate(fs) if f in related]
        if not related:
            return finish(U,f'Özne, nitelik veya kip eşleşmedi: {a[:3]} / {[f[:3] for f in fs]}')
        vals={f[3] for f in related}
        if len(vals)!=1 or None in vals:
            return finish(U,'Aynı bağlam için bilgi eksik veya çelişkili.')
        value=next(iter(vals))
        if type(a[3]) is not type(value):
            raise ValueError('Değer tipi')
        return finish(V if a[3]==value else C,f'{a[0]} · {a[1]} · {a[2]} · iddia {a[3]}, kanıt {value}')
    except (TypeError,KeyError,ValueError,ArithmeticError,RecursionError,IndexError) as err:
        result.update(covered=False)
        return finish(U,'Plan reddedildi: '+str(err)[:180])
