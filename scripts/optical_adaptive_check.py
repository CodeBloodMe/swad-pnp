"""Independent numerical and finite-population checks for critical precision."""
from optical_adaptive import features, rank, tail, np, R2, ETA
from optical_envelope import W
from itertools import combinations
from math import comb

rng = np.random.default_rng(827)
z = rng.uniform(200.,3000.,size=(512,25))
z[0,0] = -1
s,l,h = features(z)
for w in [.45,.66688,.8,1.,1.3]:
    rho = .5/w**2
    bound = np.exp((np.log(h)+rho*R2)@W.T).min(1)
    assert np.array_equal(l[:,0]>bound,s[:,0]>rho)
print('direct envelope decisions',len(z)*5)
checks=0
for N in range(2,12):
    for n in range(1,N):
        m = N-n
        runs = np.array(list(combinations(range(N),n)))-np.arange(n)
        for j in range(1,n+1):
            for b in range(m):
                assert abs(np.mean(runs[:,j-1]>b)-tail(n,m,j,b))<1e-12
                checks+=1
print('exhaustive rank tails',checks)
# Worst possible warning risk over calibration counts for fixed populations.
# n out of N0 controls is binomial. Noncontrols do not enter the order statistic.
for N,N0 in [(500,400),(2000,1500),(3200,3000)]:
    prob=0.
    for n in range(N0+1):
        mass=comb(N0,n)/2**N0
        if mass<1e-17:
            prob+=mass
            continue
        j=rank(N,n)
        if j and n<N0:
            prob+=mass*tail(n,N0-n,j,(N0-n)//100)
    print('finite population',N,N0,prob,ETA)
    assert prob<ETA
