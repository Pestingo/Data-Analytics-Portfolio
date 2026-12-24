"""Create a design mockup using independent CSV calculations, not Desktop."""
import csv, collections
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.patches import FancyBboxPatch

root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'payment_attempts.csv').open()))
ink="#142B2E";teal="#087D79";gray="#576B6B";cream="#F7F6EF"
fig=plt.figure(figsize=(14,8.75),dpi=150,facecolor=cream)
fig.text(.025,.949,"PAYMENT OPERATIONS | Quality & reliability",color=ink,weight="bold",size=24)
fig.text(.025,.919,"INDEPENDENT CASE STUDY   •   4,800 SIMULATED ATTEMPTS   •   JAN–JUN 2026   •   PESTER MBHETSE",color=gray,size=10)
fig.text(.025,.888,"DESIGN PREVIEW — independently calculated, not a Power BI screenshot",color=teal,weight="bold",size=10)
def box(x,y,w,h,fc="#FFFFFF",ec="#DCE4DE"):
    p=FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.004,rounding_size=0.008",facecolor=fc,edgecolor=ec,linewidth=.8,transform=fig.transFigure,zorder=-2);fig.add_artist(p)
for i,label in enumerate(["Month", "Channel", "Payment type"]):
    x=.025+i*.323;box(x,.808,.301,.058);fig.text(x+.01,.842,label,color=gray,size=10,weight="bold");fig.text(x+.01,.819,"All",color=ink,size=11);fig.text(x+.28,.82,"▾",color=gray,size=10)
n=len(rows);success=sum(r['status']=='Successful' for r in rows);failed=sum(r['status']=='Failed' for r in rows);breach=sum(int(r['response_ms'])>2000 for r in rows);mm=sum(r['status']=='Successful' and r['ledger_check']=='Mismatch' for r in rows)
for i,(label,val) in enumerate([("PAYMENT ATTEMPTS",f"{n:,}"),("SUCCESS RATE",f"{success/n:.2%}"),("FAILURE RATE",f"{failed/n:.2%}"),("LATENCY BREACH RATE",f"{breach/n:.2%}"),("LEDGER MISMATCHES",str(mm))]):
    x=.025+i*.194;box(x,.668,.171,.117);fig.text(x+.012,.751,label,color=gray,size=9,weight="bold");fig.text(x+.012,.698,val,color=teal,size=27,weight="bold")

def chart(rect,title,cardrect):
    x,y,w,h=rect;box(*cardrect)
    ax=fig.add_axes(rect,facecolor="white");ax.set_title(title,loc="left",fontsize=13,color=ink,weight="bold",pad=9);ax.spines[['top','right','left']].set_visible(False);ax.spines['bottom'].set_color('#dce4de');ax.tick_params(axis='both',colors=gray,labelsize=9,length=0);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);return ax
def rate_by(column,predicate):
    total=collections.Counter(r[column] if column!='month' else r['attempt_date'][:7] for r in rows)
    num=collections.Counter(r[column] if column!='month' else r['attempt_date'][:7] for r in rows if predicate(r))
    return [(k,num[k]/v) for k,v in total.items()]
ax=chart([.064,.408,.405,.185],"Monthly failure rate",(.025,.367,.465,.263))
m=sorted(rate_by('month',lambda r:r['status']=='Failed'));ax.plot(['Jan','Feb','Mar','Apr','May','Jun'],[k[1] for k in m],color=teal,marker='o',lw=2.5);ax.set_ylim(0,.085);ax.yaxis.set_major_formatter(PercentFormatter(1))
ax=chart([.568,.408,.394,.185],"Failure rate by channel",(.509,.367,.467,.263))
c=sorted(rate_by('channel',lambda r:r['status']=='Failed'),key=lambda t:t[1]);ax.barh([k for k,v in c],[v for k,v in c],color=teal);ax.xaxis.set_major_formatter(PercentFormatter(1))
ax=chart([.064,.115,.405,.185],"Latency breach rate by channel",(.025,.074,.465,.263))
l=sorted(rate_by('channel',lambda r:int(r['response_ms'])>2000),key=lambda t:-t[1]);ax.bar([k for k,v in l],[v for k,v in l],color=['#087D79','#629D96','#8DB8B2','#B5CFCA']);ax.yaxis.set_major_formatter(PercentFormatter(1))
ax=chart([.636,.115,.326,.185],"Failed attempts by reason",(.509,.074,.467,.263))
f=collections.Counter(r['failure_reason'] for r in rows if r['status']=='Failed');f=sorted(f.items(),key=lambda t:t[1]);ax.barh([k for k,v in f],[v for k,v in f],color='#407E83');ax.grid(axis='x',alpha=.2)
fig.text(.025,.025,"SYNTHETIC DATA ONLY   •   Rates use all attempts; mismatch count is restricted to successful attempts.  |  Designed by Pester Mbhetse",color=gray,size=9)
fig.savefig(root/'design_preview.png',dpi=150)
plt.close(fig)
