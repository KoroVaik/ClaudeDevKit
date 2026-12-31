import pickle,sys,statistics as st
R=pickle.load(open(sys.argv[1],'rb'))
SAVE=60000
def fit(r,j):
    u=r['use']
    if len(u)<=j+10 or u[-1][2]<200000: return
    L0=u[j][2]; gr=(u[-1][2]-L0)/(len(u)-1-j)
    if gr<=0 or L0>320000: return
    return L0,gr,sum(x[1] for x in u[:j+1])-sum(.1*x[2] for x in u[:j+1])+SAVE
def cost(p,L):
    L0,g,C=p; return .1*(L0+L)/2+C*g/(L-L0)
for j in(10,20,30):
    print('reload = first',j,'calls')
    for name,sel in(('that session',lambda r,p:'додавання точок' in r['title']),('others',lambda r,p:'додавання точок' not in r['title']),('heavy: over 200k after it',lambda r,p:p[0]>=200000),('heavy, not that session',lambda r,p:p[0]>=200000 and 'додавання точок' not in r['title']),('light',lambda r,p:p[0]<200000)):
        X=[p for r in R for p in[fit(r,j)] if p and sel(r,p)]
        if len(X)<3: continue
        # overhead per call of a whole group doing the same number of calls: mean of per-chat cost per call
        b=sum(cost(p,330000) for p in X); w=lambda L:sum((L-p[0])/p[1] for p in X)/len(X)
        print(f"  {name:27} n={len(X):2} L0 {st.median(p[0] for p in X)/1e3:.0f}k",' '.join(f"{L//10000}%:{sum(cost(p,L) for p in X)/b:.2f}/{st.median((L-p[0])/p[1] for p in X):.0f}" for L in(330000,400000,450000,500000)))
