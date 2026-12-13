"""Ideal constant-speed example from the original p. 5. No measured latency is inferred."""
import numpy as np
from style import plt,primary,secondary,ink,save
primary='#131313';secondary='#606060'
fig,ax=plt.subplots(figsize=(6,2.38))
t=np.arange(0,221)
ax.plot(t,2*t,c=primary,label='Target')
ax.plot(t,2*(t-60).clip(0),ls='--',c=secondary,label='Tool (60 ms delay)')
ax.set(xlim=(0,220),ylim=(0,450),xticks=np.arange(0,221,20),yticks=np.arange(0,401,100),
       xlabel='Time (ms)',ylabel='Position along AB (mm)')
ax.legend(loc='upper left',borderaxespad=.55)
ap=dict(arrowstyle='<->',lw=.8,color=ink,mutation_scale=9,shrinkA=0,shrinkB=0)
ax.annotate('',(90,180),(90,60),arrowprops=ap)
ax.annotate('',(200,280),(140,280),arrowprops=ap)
ax.text(86,92,'120 mm',ha='right',va='center',color=ink)
ax.text(172,297,'60 ms',ha='center',color=ink)
ax.scatter([90,140],[180,280],s=13,c=primary,zorder=4)
ax.scatter([90,200],[60,280],s=13,c=secondary,zorder=4)
save(fig,'timing')
