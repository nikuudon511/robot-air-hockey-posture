"""One update per serve and bin, aligned to the predicted crossing time."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
h=pd.read_csv("data/history.csv.gz")
h=h[(h.from_deadline_ms>=-120)&(h.from_deadline_ms<0)].copy()
h["start"]=(h.from_deadline_ms//4*4).astype(int)
h["limited"]=(h.s<1)
assert len(h)==2*30*300 and not h.duplicated(['serve','mm','start']).any()
counts=h.pivot_table(index='start',columns='mm',values='limited',aggfunc='sum')
assert list(counts.iloc[0])==[289,90] and list(counts.iloc[-1])==[300,23]
print(counts.T.to_string())
counts.to_csv('data/limited_counts.csv')
from style import plt,primary,secondary,save
fig,ax=plt.subplots(figsize=(6.35,1.95))
for mm,color,ls,mark,label in [(0,primary,'-','o','Baseline'),(40,secondary,'--','s','Elbow +40 mm')]:
    ax.stairs(counts[mm].values,np.arange(-120,1,4),baseline=None,color=color,ls=ls)
    ax.plot(counts.index+2,counts[mm],ls='none',marker=mark,mec=color,mfc='white',ms=3.5,mew=.86,markevery=list(range(0,29,3))+[29])
    ax.plot([],[],c=color,ls=ls,marker=mark,mfc='white',ms=4,mew=.95,label=label)
ax.set(xlim=(-120,0),ylim=(0,335),yticks=[0,75,150,225,300],xticks=np.arange(-120,1,20))
ax.set_ylabel('Serves with scaling')
ax.set_xlabel('Time relative to predicted puck arrival (ms)')
ax.text(-119,213,str(counts[0].iloc[0])+'/300',color=primary,fontsize=9.6)
ax.text(-119,34,str(counts[40].iloc[0])+'/300',color=secondary,fontsize=9.6)
ax.text(0,1.05,'Swing starts',ha='left',transform=ax.transAxes,fontsize=9.5)
ax.text(1,1.05,'Predicted arrival at $x=-0.66$ m',ha='right',transform=ax.transAxes,fontsize=9.5)
ax.legend(ncol=2,loc='center',bbox_to_anchor=(.57,.53))
save(fig,'limits')
u=h.groupby(['serve','mm']).s.sum().unstack()*4
assert (u[40]>u[0]).all()
print("Effective correction time (ms):",u.mean())
