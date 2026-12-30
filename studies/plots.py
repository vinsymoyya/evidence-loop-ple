"""Draw diagnostics from an archived export and the aggregate budget sweep."""
from pathlib import Path
import json
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator

from layout import parse,connect,evidence,ifcopenshell

out=Path(__file__).parent
ink='#163043'
paper='#F8F8F3'
green='#047769'
red='#B14429'
muted='#486474'
grid='#CCDAD7'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'axes.facecolor':paper,
                     'figure.facecolor':paper,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False,'xtick.color':muted,
                     'ytick.color':muted,'font.size':12})


def board(tag,title,sub):
    f=plt.figure(figsize=(14,7.875))
    f.text(.052,.93,'EVIDENCE LOOP     /     '+tag+'     •     ENGINEERING STUDIES',color=green,weight='bold')
    f.text(.05,.844,title,fontsize=25,weight='bold')
    f.text(.052,.783,sub,fontsize=14,color=muted)
    return f


def draw(root):
    a=parse(ifcopenshell.open(next(root.rglob('*.ifc'))))
    from copy import deepcopy
    b=connect(deepcopy(a),[],None)
    fig=board('05','What does it cost to reach all four destinations?',
        'The revised drawing closes four gaps with 15.01 m of additional path. All seven footprints stay fixed.')
    for i,(data,title,color) in enumerate([(a,'Submitted drawing',red),(b,'Fixed-layout experiment',green)]):
        left=.052+i*.467
        stats=evidence(data)
        fig.text(left,.688,title,fontsize=15,weight='bold')
        fig.text(left,.640,f"{stats['reached']}/8 contacts    •    {stats['length_m']:.2f} m total path",color=color,weight='bold')
        ax=fig.add_axes([left,.135,.425,.46])
        ax.set_aspect('equal',adjustable='box',anchor='W')
        ax.set_xlim(-2,331)
        ax.set_ylim(-2,272)
        ax.set_xticks([])
        ax.set_yticks([])
        for tag,kind,_,x,y,w,d,*_ in data['buildings']:
            src=kind=='substation'
            ax.add_patch(Rectangle((x,y),w,d,facecolor=ink if src else '#DAE5E4',edgecolor=ink,lw=1))
            if w>45:
                ax.text(x+w/2,y+d/2,'Hall',ha='center',va='center',weight='bold',fontsize=10)
        net=data['site'][2]
        keys={e['via'] for e in net['graph']['edges']}
        for line in net['networks']:
            if line['id'] not in keys:
                continue
            pts=line['geom']
            ax.plot(*zip(*pts),lw=2.3,color=color)
            ax.scatter(*zip(pts[0],pts[-1]),s=21,c=color,zorder=5)
        ax.plot([250,300],[250,250],lw=2,color=ink)
        ax.text(275,238,'50 m',ha='center',va='top',fontsize=10)
        ax.text(185,85,'Largest gap',color=muted,fontsize=11)
        ax.text(185,63,f"{stats['worst_m']:.2f} m",color=color,fontsize=16,weight='bold')
    fig.text(.052,.059,'Dark block = source. Each link contributes two contacts. This plan omits parcel limits, exclusions and physical terminals.',color=muted,fontsize=11)
    fig.savefig(out/'route.png',dpi=135)
    plt.close(fig)


def recall(data):
    f=board('06','Where extra context stopped helping',
            'Count of 27 explicit output filenames present in the excerpt. Two directory-only instructions were excluded.')
    ax=f.add_axes([.079,.208,.837,.46])
    ax.set_xscale('log')
    ax.set_ylim(0,30)
    ax.set_yticks([0,9,18,27])
    ax.set_xticks([300,450,600,900,1500,2400,3400,6000],['300','450','600','900','1,500','2,400','3,400','6,000'])
    ax.minorticks_off()
    ax.grid(axis='y',color=grid)
    ax.tick_params(length=0,pad=8)
    x,h,e,i=zip(*data['budgets'])
    for y,label,color,marker in [(h,'Opening text',red,'o'),(e,'Both ends',muted,'s'),(i,'Indexed excerpt',green,'D')]:
        ax.plot(x,y,lw=2.4,label=label,color=color,marker=marker,markersize=6)
    ax.axvline(900,ls='--',color=green,linewidth=1,zorder=0)
    ax.legend(frameon=False,loc='lower right',ncol=3)
    ax.set_xlabel('Maximum characters per brief   /   log scale',color=muted,labelpad=14)
    f.text(.052,.055,'A filename can be present even when the agent chooses the wrong file. This measures visibility only.',fontsize=11,color=muted)
    f.savefig(out/'context.png',dpi=135)
    plt.close(f)


if __name__=='__main__':
    draw(Path(sys.argv[1]))
    recall(json.loads((out/'results.json').read_text())['review'])
