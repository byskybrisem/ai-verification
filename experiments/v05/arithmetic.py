"""A small non-executable plan language. No natural language recognition."""
from decimal import Decimal,localcontext
import re
import operator

NUMBER=r'(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?(?!\d|[.,]\d)'


def number(s):
    if type(s) is not str or len(s)>30 or not re.fullmatch(NUMBER,s):
        raise ValueError('Geçersiz sayı')
    return Decimal(s.replace('.','').replace(',','.'))


def calculate(tree, facts):
    steps=[]
    def visit(node,level=0):
        if level>8:
            raise ValueError('İşlem derinliği')
        if node is None:
            return None
        if type(node) is not list:
            if not any(type(f[3]) is type(node) and f[3]==node and f[2] in ('EVENT','ASSERTION','REPORT') for f in facts):
                raise ValueError('Kaynağa bağlı olmayan işlem girdisi')
            return node if type(node) is bool else number(node)
        if not 2<=len(node)<=9 or type(node[0]) is not str:
            raise ValueError('İşlem biçimi')
        op=node[0]
        args=[visit(x,level+1) for x in node[1:]]
        if op in ('and','or','not'):
            if any(x is not None and type(x) is not bool for x in args):
                raise ValueError('Mantıksal tür')
            if op=='not':
                x,=args
                out=None if x is None else not x
            else:
                stop=op=='or'
                out=stop if stop in args else None if None in args else not stop
        elif None in args:
            out=None
        elif all(type(x) is Decimal for x in args):
            if op in ('min','max','add'):
                out={'min':min,'max':max,'add':sum}[op](args)
            else:
                a,b=args
                if op in ('pct','off') and not 0<=b<=100:
                    raise ValueError('Yüzde sınırı')
                out={'sub':operator.sub,'mul':operator.mul,'gt':operator.gt,'ge':operator.ge,
                     'lt':operator.lt,'le':operator.le,'eq':operator.eq,
                     'pct':lambda a,b:a*b/100,'off':lambda a,b:a*(100-b)/100}[op](a,b)
        else:
            raise ValueError('Sayısal tür')
        steps.append(f"{op}({', '.join(map(str,args))}) = {out}")
        return out
    with localcontext() as ctx:
        ctx.prec=80
        ctx.traps[__import__('decimal').Inexact]=True
        return visit(tree),steps
