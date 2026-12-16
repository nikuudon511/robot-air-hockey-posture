"""Audit the submitted document, table values and a matched example using saved files."""
import fitz,numpy as np,pandas as pd,json,hashlib
from pathlib import Path
from check_set_c import check

dst = fitz.open("MANIP_Furumai.pdf")
assert len(dst) == 14
assert len({x["uri"] for x in dst[-1].get_links() if "uri" in x}) == 4
for i, page in enumerate(dst):
    assert "??" not in page.get_text()
    assert str(i+1) in [w[4] for w in page.get_text("words") if w[1] > 785]
    for block in page.get_text("blocks"):
        assert block[0] > 40 and block[2] < 555 and block[3] < 826, (i+1, block[:4])
for page, terms in {
    1: ["MANIP", "Laboratory exercises"],
    6: ["Independent study in robot air hockey"],
    10: ["128.85", "12.95", "10.67", "5.57", "15.33", "touched all 32"],
    11: ["8.41", "4.64", "47.20"],
    13: ["badminton", "11.64", "15.33"],
    14: ["What I learned from MANIP", "physical AI", "Author contribution", "all 32 improved"]
}.items():
    assert all(term in dst[page-1].get_text() for term in terms), page
check()
coeff=json.loads(Path("data/coefficients.json").read_text())
for mm,x,vy,t in [(0,0,.999,1),(0,1,.961,.962),(40,1,.999,1)]:
    k=coeff[str(mm)]
    A=np.array(k['A'])
    r=np.array(k['G'])@np.array([x,1.])
    s=1/max(1,max(abs(r)/(.97*np.array(k['L']))))
    assert abs((A@(r*s))[1]-vy)<.00051 and abs(s-t)<.00051
    print('Jacobian check',mm,x,r[1],s,(A@r)[1],(A@(s*r))[1])
a=pd.read_csv('results/paired_statistics.csv')
assert a[['both','base_only','plus_only','neither']].values.tolist()==[[261,0,16,23],[261,0,22,17]]
assert np.allclose(a.exact_two_sided_p,[2**-15,2**-21],atol=1e-14)
assert np.allclose(a[['low_pp','high_pp']],[[1.38,9.01],[2.89,11.43]],atol=.005)
z=pd.read_csv('results/intervention_pairs.csv').set_index('serve')
assert z.index[z.base!=z.restricted].tolist()==[128,200]
v=pd.read_csv('results/intervention.csv').set_index('mode').loc[['base','normal','restricted']]
assert np.allclose(v[['returned','abs_y_error_mm','gap']],[[261,3.35,10.52],[277,2.25,7.95],[261,3.37,10.55]],atol=.005)
c=pd.read_csv("results/contact_summary.csv").query('group=="gained"').set_index("variable")
for key,x,y in [('dx_mm',71.15,74.22),('gap_y_mm',31.84,23.54),('abs_n_deg',24.16,17.66),('vx_m',.881,.964),('abs_vy_m',.212,.171),('vx_in',-2.652,-2.658),('vx_out',-.234,.442),('dt_ms',18.30,13.98)]:
    assert np.allclose(c.loc[key,['baseline','plus40']].to_numpy(dtype=float),[x,y],atol=.0005 if 'v' in key else .005)
s=pd.read_csv('results/posture.csv')
u=s.query("cohort=='paired'").set_index('mm')
assert list(u.index[u.returns==296])==[200,220,240,260,280]
assert list(u.index[(u.j1+u.j2)==0])==list(range(200,341,20))
assert np.allclose(u.loc[[0,40],'time'],[108.6,115.7],atol=.05)
assert np.allclose(u.loc[[160,200,396],'joint2_Nm'],[44,47.9,64.2],atol=.05)
assert u.loc[360,'j1_cases']==261
b=pd.read_csv('data/ablation.csv')
assert len(b.query("peak_ratio>1"))==1
assert b.query("gain==0").groupby("mm").returned.sum().to_list()==[261,279]
h=pd.read_csv('data/history.csv.gz')
h=h.query('-120 <= from_deadline_ms < 0')
assert len(h)==18000 and h[h.from_deadline_ms< -116].groupby("mm").s.apply(lambda a:(a<1).sum()).tolist()==[289,90]
assert np.allclose(h.groupby("mm").s.sum()*4/300,[108.6,115.7],atol=.05)
if Path("policy.npz").exists():
    assert hashlib.sha256(Path('policy.npz').read_bytes()).hexdigest()=='c13ddc108a7e211f281b02ac363f84737970d8d3fdbaba2040e0afce7c2ed6de'
    print('Verified optional policy hash.')
print('Verified report, links, paired tests, limits and controller examples.')
