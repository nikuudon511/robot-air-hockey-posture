"""Common Matplotlib settings for the printed laboratory and simulation plots."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({
    'font.family':'serif','mathtext.fontset':'cm','pgf.texsystem':'pdflatex','pgf.rcfonts':False,'pgf.preamble':r'\usepackage[T1]{fontenc}\usepackage{lmodern}','font.size':10.8,
    'legend.fontsize':10.0,'axes.labelsize':11.0,'xtick.labelsize':10,'ytick.labelsize':10,
    'pdf.fonttype':42,'axes.linewidth':.65,'lines.linewidth':1.18,
    'xtick.direction':'in','ytick.direction':'in','xtick.top':True,'ytick.right':True,
    'xtick.major.size':3,'ytick.major.size':3,'legend.frameon':False,
    'legend.handlelength':2.4,'axes.axisbelow':True,'axes.grid':True,
    'grid.linewidth':.4,'grid.color':'.85','grid.linestyle':':',
    'legend.borderaxespad':.25,'legend.columnspacing':1.5,'axes.labelpad':3,
    'xtick.major.pad':4,'ytick.major.pad':4})
primary='#1d4269'
secondary='#a44b20'
ink='#1d1d1d'
def save(fig,name):
    fig.savefig('report/fig/'+name+'.pdf',backend='pgf',bbox_inches='tight',pad_inches=.045)
    plt.close(fig)
