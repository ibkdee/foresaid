"""Independent restricted boolean evaluator for the maternal relevance expressions.
Does not import Foresaid, pyxform or JavaRosa. Fixed context as in the published trial.
"""
import ast,re,csv
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).parent
MATERNAL=set('Id10296 Id10299 Id10305 Id10312 Id10313 Id10314 Id10306 Id10334 Id10308 Id10310 Id10304 Id10304_a'.split())
def expr(rule, state):
    if not rule:return True
    rule=re.sub(r"selected\(\$\{(\w+)\}\s*,\s*'([^']+)'\)",lambda m:repr(state.get(m[1])==m[2]),str(rule))
    rule=re.sub(r'\$\{(\w+)\}',lambda m:repr(state[m[1]]),rule).strip()
    tree=ast.parse(rule,mode='eval')
    def run(x):
        if isinstance(x,ast.Constant) and isinstance(x.value,(bool,int)):return x.value
        if isinstance(x,ast.BoolOp):return (all if isinstance(x.op,ast.And) else any)(run(z) for z in x.values)
        if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.Not):return not run(x.operand)
        if isinstance(x,ast.Compare) and len(x.ops)==1:
            a,b=run(x.left),run(x.comparators[0])
            if isinstance(x.ops[0],ast.Lt):return a<b
            if isinstance(x.ops[0],ast.Gt):return a>b
        raise ValueError(ast.dump(x))
    return run(tree.body)
def inspect(path):
    w=load_workbook(path,read_only=True,data_only=True)
    cs=iter(w['choices'].values); h=list(next(cs)); lists={}
    for r in cs:
        if r[h.index('list_name')]: lists.setdefault(r[h.index('list_name')],[]).append(r[h.index('name')])
    ss=iter(w['survey'].values); h=list(next(ss)); order=[]
    for r in ss:
        name=r[h.index('name')]
        if name in MATERNAL:
            kind=r[h.index('type')]; order.append((name,r[h.index('relevant')],lists[kind.split()[1]]))
    w.close()
    totals=[0,0,0,0]
    def walk(i,state):
        if i==len(order):
            if state.get('Id10305')=='yes':
                totals[0]+=1;totals[1]+=int('Id10304' in state)
            if state.get('Id10304')=='yes':
                totals[2]+=1;totals[3]+=int('Id10304_a' in state)
            return
        name,rule,opts=order[i]
        if not expr(rule,state):walk(i+1,state);return
        for answer in opts[:1] if name=='Id10304_a' else opts:walk(i+1,{**state,name:answer})
    walk(0,{'ageInYears2':30,'Id10077_a':None})
    return totals
if __name__=='__main__':
    for p in sorted((ROOT/'forms').glob('*.xlsx')):print(p.stem,inspect(p))
