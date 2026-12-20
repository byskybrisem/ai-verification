"""Selected by the server. No network, no secrets, no model verdicts."""
from pathlib import Path
import json
from hybrid import decide

PROMPT=Path(__file__).with_name('policy.txt').read_text(encoding='utf8')


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError('Duplicate key')
        result[k]=v
    return result


def run_module(request, *, complete=None, offline_plan=None, allow_export=False):
    """Accept v0.4 AuditRequest by interface. No implicit fallback on error."""
    if 'semantic' not in request.modules:
        raise ValueError('Anlamsal modül seçilmedi')
    if (complete is None)==(offline_plan is None):
        raise ValueError('Tek plan kaynağı gerekli')
    triple=[request.task, request.ai_output, request.evidence]
    if any(type(x) is not str or len(x)>3000 for x in triple):
        raise ValueError('Alan uzunluğu veya türü')
    if complete is not None:
        if allow_export is not True:
            raise PermissionError('Dış aktarım kapalı')
        payload=complete(PROMPT,json.dumps(triple,ensure_ascii=False))
        if type(payload) is not str or len(payload)>65536:
            raise ValueError('Model yanıtı geçersiz')
        plan=json.loads(payload,object_pairs_hook=unique)
    else:
        plan=offline_plan
    result=decide(triple,plan)
    result['mode']='callback' if complete else 'offline'
    result['module']='semantic'
    return result


if __name__=='__main__':
    import sys
    from types import SimpleNamespace
    doc=json.loads(sys.stdin.read(65537),object_pairs_hook=unique)
    print(json.dumps(run_module(SimpleNamespace(**doc['request']),offline_plan=doc['plan']),
                     ensure_ascii=False,indent=2))
