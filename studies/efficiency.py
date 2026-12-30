"""Render observed token costs, grades and the retrospective coverage curve."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from comparison import measure
here=Path(__file__).resolve().parent
data=json.loads((here/'comparison.json').read_text())
s=measure(data)
labels=['Site','Landscape','MEP routing','Fire memo','Foundation','Cable','Wind']
assert [t['task'].split('-')[0] for t in data['selected']]==['data','landscape','data','fire','foundation','lv','wind']
ink='#102d40'
teal='#057361'
clay='#a94529'
quiet='#455f6d'
line='#d3dedc'
paper='#faf9f5'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'axes.labelcolor':ink,
    'xtick.color':quiet,'ytick.color':quiet,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':line})
fig=plt.figure(figsize=(14.6,8.6),facecolor=paper)
fig.text(.055,.92,'EVIDENCE LOOP     /     COMPUTE AND CREDIT                                       DEVELOPMENT SET',weight='bold',color=teal,fontsize=12)
fig.text(.055,.833,'Three expensive runs accounted for 58% of tokens and no credit',fontsize=22,weight='bold')
fig.text(.055,.775,'Seven runs in the selected commit. Token counts include model input and output. Judge and build costs are excluded.',fontsize=13,color=quiet)
fig.text(.055,.672,'A    Local grade by worker cost',fontsize=15,weight='bold')
fig.text(.544,.672,'B    Credit retained under a cost ceiling',fontsize=15,weight='bold')
a=fig.add_axes([.091,.263,.376,.353],facecolor=paper)
b=fig.add_axes([.602,.263,.352,.353],facecolor=paper)
for ax in [a,b]:
    ax.grid(axis='y',color=line,zorder=0)
    ax.set_xlim(3000,13300)
    ax.set_xticks([4000,6000,8000,10000,12000])
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.tick_params(length=0,pad=7)
    ax.set_xlabel('Tokens per run' if ax is a else 'Observed token ceiling',labelpad=11)
a.set_ylim(-.04,.495)
a.set_ylabel('Task grade',labelpad=7)
for i,(r,name) in enumerate(zip(data['selected'],labels)):
    x,y=r['tokens'],r['grade']
    c=teal if y else clay
    a.scatter(x,y,s=79,color=c,edgecolors='white',zorder=3)
    dx,dy,ha=[(4,9,'left'),(-6,12,'right'),(-7,-12,'right'),(9,-4,'left'),(10,9,'left'),(-8,21,'right'),(5,9,'left')][i]
    a.annotate(name,(x,y),xytext=(dx,dy),textcoords='offset points',ha=ha,color=c,weight='bold',fontsize=10.6)
b.set_ylabel('29-slot local mean',labelpad=6)
b.set_ylim(-.001,.025)
b.set_yticks([0,.005,.01,.015,.02,.025])
x,y=zip(*s['coverage_curve'])
b.step([3000,*x,13300],[0,*y,y[-1]],where='post',color=teal,lw=2.8,zorder=3)
b.scatter(x,y,s=55,edgecolors='white',color=teal,zorder=4)
b.axvline(6290,color=quiet,lw=1.1,ls='--')
b.text(6600,.0152,'6,290 tokens',weight='bold',color=ink,fontsize=13)
b.text(6600,.0115,'All observed credit retained',color=quiet)
b.text(12600,.0221,'0.02105',ha='right',weight='bold',color=teal)
fig.text(.055,.113,'The ceiling excludes completed runs above each threshold, counting them as zero. No task was rerun with a smaller token cap.',size=12,color=ink)
fig.text(.055,.062,'Fire memo and landscape used substitute judges. These seven different tasks cannot establish an optimal budget for a new task.',size=11.6,color=quiet)
fig.savefig(here/'efficiency.png',dpi=132,facecolor=paper)
plt.close(fig)
