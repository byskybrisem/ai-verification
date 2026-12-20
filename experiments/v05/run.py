"""No access to references. Python 3.10+."""
import json,sys,time,hashlib
from pathlib import Path
from hybrid import decide
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'poc'))
from engine import verify


def load(name):
    return json.loads((HERE/name).read_bytes())


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')


def baseline(triple):
    r=verify(*triple)
    findings=r['findings']
    single=r['supported'] and len(findings)==1
    return dict(covered=single,status=findings[0]['status'] if single else 'UNVERIFIED',
                reason=' / '.join(f['reason'] for f in findings),
                refs=[x for f in findings for x in f.get('refs',[])],raw=r)


def plain(triple,row):
    status,reason,quote=row
    pos=triple[2].find(quote)
    if status not in ['VERIFIED','CONTRADICTED','UNVERIFIED']:
        raise ValueError('Bilinmeyen etiket')
    return dict(covered=True,status=status,reason=reason,refs=[dict(start=pos,end=pos+len(quote),quote=quote)])


def run():
    triples=load('input.json')
    plans=load('part1.json')+load('part2.json')
    direct=load('plain.json')
    assert len(plans)==len(triples)==len(direct)==36
    timings={}
    for name,fn in [('rules',lambda i,t:baseline(t)),('pure',lambda i,t:plain(t,direct[i])),
                    ('hybrid',lambda i,t:decide(t,plans[i]))]:
        start=time.perf_counter()
        rows=[fn(i,t) for i,t in enumerate(triples)]
        timings[name]=time.perf_counter()-start
        assert rows==[fn(i,t) for i,t in enumerate(triples)]
        save(name+'.json',rows)
        print(name,len(rows),sum(x['covered'] for x in rows))
    save('seconds.json',timings)


if __name__=='__main__':
    run()
