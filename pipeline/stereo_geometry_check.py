#!/usr/bin/env python3
"""stereo_geometry_check.py — do the stored structures have the cis/trans/exo/endo the patent names state?

OPSIN cannot read these words for several ring systems, so rewrites.json gives R*/S* labels instead (v1.0.1). This
read-only check derives the geometry from the chirality marks of the stored SMILES, without using the labels, and
compares it with the word in the name. Known compounds are tested first. Run: python3 pipeline/stereo_geometry_check.py
"""
import json
import pathlib
import re
def parse(s):
    tok=re.findall(r'\[[^\]]+\]|Br|Cl|[BCNOPSFIcnops]|[=#\\/]|\(|\)|%\d\d|\d',s)
    at=[];nb=[];chi=[];st=[];prev=None;ring={}
    for t in tok:
        if t in '=#\\/': continue
        if t=='(': st.append(prev); continue
        if t==')': prev=st.pop(); continue
        if t[0].isdigit() or t[0]=='%':
            if t in ring:
                a,i=ring.pop(t); nb[a][i]=prev; nb[prev].append(a)
            else: ring[t]=(prev,len(nb[prev])); nb[prev].append(None)
            continue
        i=len(at); el=re.sub(r'[\[\]@H\d+-]','',t) or 'C'; at.append(el); nb.append([]); chi.append(None)
        if prev is not None: nb[i].append(prev); nb[prev].append(i)
        if '@' in t:
            chi[i]=1 if '@@' in t else -1      # looking from first neighbour, rest clockwise = +1
            if 'H' in t: nb[i].append('H')
        prev=i
    return at,nb,chi
def par(a,b):
    p=[b.index(x) for x in a]; return -1 if sum(p[i]>p[j] for i in range(len(p)) for j in range(i+1,len(p)))%2 else 1
def sign(m,i,order): return m[2][i]*par(m[1][i],order)
def ringpath(m,a,b,first,avoid):
    q=[[first]];
    while q:
        p=q.pop(0)
        for x in m[1][p[-1]]:
            if x=='H' or x in p or x==a: continue
            if x==b: return p
            if len(p)<7: q.append(p+[x])
def fused(m,a,b,xa,xb):
    """a-b bonded fusion atoms; is xa cis to xb? mirror image => opposite signs"""
    ra=[x for x in m[1][a] if x not in(b,xa)]; pr=[ringpath(m,a,b,r,None)[-1] for r in ra]
    assert len(set(pr))==2 and xb not in pr,(ra,pr,xb)
    return 'cis' if sign(m,a,[b,*ra,xa])!=sign(m,b,[a,*pr,xb]) else 'trans'
def exo(m,c1,c2,c3,c4,c7,c6,c5,x,other):
    P={c7:(0,0,1.2),c1:(0,1.1,.3),c4:(0,-1.1,.3),c2:(1.2,.78,-.5),c3:(1.2,-.78,-.5),c5:(-1.2,-.78,-.5),c6:(-1.2,.78,-.5)}
    def s3(c,n,xyz):   # +1 if n[1:] clockwise seen from n[0]
        v=[tuple(xyz[k][i]-xyz[c][i] for i in range(3)) for k in n[1:]]
        d=v[0][0]*(v[1][1]*v[2][2]-v[1][2]*v[2][1])-v[0][1]*(v[1][0]*v[2][2]-v[1][2]*v[2][0])+v[0][2]*(v[1][0]*v[2][1]-v[1][1]*v[2][0])
        return 1 if d<0 else -1
    res=[]
    for up in(True,False):
        Q=dict(P); e=(1.9,1.3,.4); n=(1.4,1.2,-1.6); Q[x]=e if up else n; Q[other]=n if up else e
        g=[s3(c2,[c1,c3,x,other],Q)*sign(m,c2,[c1,c3,x,other])]
        for c,h in((c1,(0,2.1,.7)),(c4,(0,-2.1,.7))):
            Q['H']=h; ns=[k for k in m[1][c] if k!='H']; g.append(s3(c,ns+['H'],Q)*sign(m,c,ns+['H']))
        res.append(len(set(g))==1)
    assert res[0]!=res[1],res
    return 'exo' if res[0] else 'endo'

def norbornane(s):
    """exo or endo: the longer substituent on the stereocentre next to a bridgehead"""
    m = parse(s); ch = [i for i, c in enumerate(m[2]) if c]; N = lambda i: [x for x in m[1][i] if x != 'H']
    for c2 in ch:
        for c1 in N(c2):
            for c4 in ch:
                if c1 not in ch or c4 in (c1, c2) or 'H' not in m[1][c1] or 'H' not in m[1][c4]: continue
                c7 = [x for x in N(c1) if x in N(c4)]; c3 = [x for x in N(c2) if x != c1 and x in N(c4)]
                c65 = [(x, y) for x in N(c1) for y in N(c4) if x != c2 and x not in c7 and y not in c7 + c3 and y in N(x)]
                if len(c7) != 1 or len(c3) != 1 or len(c65) != 1: continue
                sub = [x for x in m[1][c2] if x not in (c1, c3[0])]; chain = max((x for x in sub if x != 'H'), key=lambda x: len(m[1][x]))
                return exo(m, c1, c2, c3[0], c4, c7[0], *c65[0], chain, [x for x in sub if x != chain][0])


def fusion(s):
    """cis or trans: the H or methyl groups on the two ring-fusion atoms"""
    m = parse(s); a, b = [i for i, c in enumerate(m[2]) if c]
    m = (m[0], [[f'H{i}' if x == 'H' else x for x in l] for i, l in enumerate(m[1])], m[2])
    f = lambda i: next((x for x in m[1][i] if isinstance(x, str)), None) or [x for x in m[1][i] if len(m[1][x]) == 1][0]
    ra = [x for x in m[1][a] if x not in (b, f(a))]
    pr = [ringpath((m[0], [[x for x in l if not isinstance(x, str)] for l in m[1]], m[2]), a, b, r, None)[-1] for r in ra]
    return 'cis' if sign(m, a, [b, *ra, f(a)]) != sign(m, b, [a, *pr, f(b)]) else 'trans'


CONTROLS = [(norbornane, 'C1C[C@@H]2C[C@H]1C[C@@H]2O', 'endo', 'endo-norborneol'), (norbornane, 'C1C[C@H]2C[C@@H]1C[C@@H]2O', 'exo', 'exo-norborneol'),
            (norbornane, 'CC(=CCC[C@@]1([C@H]2CC[C@H](C2)C1=C)C)CO', 'exo', 'beta-santalol (side chain)'),
            (fusion, 'C1CCC[C@@H]2CCCC[C@H]12', 'cis', 'cis-decalin'), (fusion, 'C1CCC[C@@H]2CCCC[C@@H]12', 'trans', 'trans-decalin')]
# words of the name -> geometry of the side chain; a methyl named exo puts the chain endo, and the other way round
WORDS = [('2-exo-methyl', 'endo'), ('2-endo-methyl', 'exo'), ('2-endo-propanol', 'endo'), ('2-exo-propanol', 'exo'), ('3-exo', 'exo'),
         ('Normethyldihydro-B-santalol', 'exo')]          # US3673261A defines this one with the 3-exo name

if __name__ == '__main__':
    root = pathlib.Path(__file__).resolve().parent.parent / 'corpus' / 'structures'; bad = 0
    names = [json.loads(l) for l in (root / 'names.jsonl').open(encoding='utf-8')]
    norm = lambda s: ' '.join(s.lower().split()); smi = {norm(x): n['smiles'] for n in names for x in n['spellings'] + [n['raw']]}
    todo = list(CONTROLS)
    for w in json.loads((root / 'rewrites.json').read_text(encoding='utf-8'))['rewrites']:
        if 'R*' not in w['reading']: continue
        r = w['raw']
        if 'bicyclo' in w['reading']: todo.append((norbornane, smi[norm(r)], next(v for k, v in WORDS if k in r), r))
        else: todo.append((fusion, smi[norm(r)], 'cis' if 'cis' in r.lower() else 'trans', r))
    for fn, s, want, label in todo:
        got = fn(s); bad += got != want; print('ok ' if got == want else 'BAD', want, '|', label)
    raise SystemExit(f'{bad} mismatches' if bad else 0)
