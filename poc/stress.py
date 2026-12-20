"""Arithmetic metamorphic test. Oracle uses repeated addition, not engine formulas."""
from engine import verify
import json

def measure():
    wrong=[]
    trials=0
    approved=0
    false=0
    fixed=0
    for q in range(1,21):
        for price in (1,3,5,11,17,27,50,77,97,129):
            amount=sum([price]*q)
            for observed in (amount,amount+1):
                trials+=1
                r=verify('Toplamı hesapla',f'{observed} TL',f'{q} adet × {price} TL',modules=['numeric'])['findings'][0]
                target='VERIFIED' if observed==amount else 'CONTRADICTED'
                approved+=int(r['status']=='VERIFIED')
                false+=int(r['status']=='VERIFIED' and observed!=amount)
                exact_fix=r['fix']==f'{amount} TL' and r.get('recheck_status')=='VERIFIED'
                fixed+=int(exact_fix)
                if r['status']!=target or (amount!=observed and not exact_fix):
                    wrong.append([q,price,observed,r])
    return dict(trials=trials,verified=approved,false_verified=false,correct_rechecked_fixes=fixed,failures=wrong)

if __name__=='__main__':
    print(json.dumps(measure(),ensure_ascii=False,indent=2))
