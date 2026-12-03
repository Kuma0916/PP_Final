#!/usr/bin/env python3
"""Paired extension statistics, compact figures, and traceable path case studies."""
from pathlib import Path
import csv,json,subprocess,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from plot_audit import save_pdf
from matplotlib.patches import Rectangle,FancyArrowPatch,FancyBboxPatch
from matplotlib.ticker import MaxNLocator
ROOT=Path(__file__).resolve().parents[1];SMOOTH='--legacy' not in sys.argv
DATA=ROOT/('results/smooth_20261129' if SMOOTH else 'results/extension_20261129')
FIG=ROOT/'paper/figures' if SMOOTH else DATA/'figures';FIG.mkdir(parents=True,exist_ok=True)
SEARCH_N=8192 if SMOOTH else 4096
MODEL_FLAGS=['--smooth-track'] if SMOOTH else []
TRACKS=['berlin_2018','handling_track','modena_2019'];LABELS=['Berlin','Handling','Modena']
plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'savefig.bbox':'tight'})
def read(name):return list(csv.DictReader((DATA/name).open()))
def select(rows,**kw):return [r for r in rows if all(str(r.get(k))==str(v) for k,v in kw.items())]
def median(rows,key):return float(np.median([float(r[key]) for r in rows]))
def interval(a):
    a=np.array(a);rng=np.random.default_rng(29112026)
    return np.percentile(np.median(rng.choice(a,(10000,len(a))),axis=1),[2.5,97.5]).tolist()
def save(fig,name):
    save_pdf(fig,FIG/(name+'.pdf'));fig.savefig(FIG/(name+'.png'),dpi=180);plt.close(fig)
def plot_smooth_performance(dense):
    fig,ax=plt.subplots(figsize=(3.35,2.05),layout='constrained')
    # Population is categorical here. Dodge tracks so nearly equal measured
    # speedups and their intervals remain visible without changing their values.
    styles=zip(TRACKS,LABELS,[-.10,0,.10],['#167a9b','#309268','#a57939'],['o','s','^'],['-','--',':'])
    for t,label,offset,color,marker,linestyle in styles:
        g=[select(dense,track=t,population=p)[0] for p in [8192,32768]]
        v=np.array([r['speedup'] for r in g]);lo=np.array([r['ci95'][0] for r in g]);hi=np.array([r['ci95'][1] for r in g])
        ax.errorbar(np.arange(2)+offset,v,yerr=np.vstack([v-lo,hi-v]),color=color,
                    marker=marker,linestyle=linestyle,ms=4,capsize=2,lw=1,label=label)
    ax.set(ylabel='GA speedup / OpenMP-24',xlabel='Population (N=8192, G=40)',xlim=(-.23,1.23),ylim=(.85,5.2))
    ax.set_xticks([0,1],['8,192','32,768']);ax.axhline(1,color='gray',lw=.8)
    ax.legend(fontsize=7,loc='upper left');ax.grid(alpha=.2);save(fig,'smooth_performance')

def plot_resident_pipeline():
    from matplotlib.path import Path as ArrowPath
    fig,ax=plt.subplots(figsize=(3.35,2.45))
    ax.axis('off');ax.set(xlim=(-.01,1.09),ylim=(-.045,1.01))
    def box(x,y,w,h,label,color='#edf4f8',size=7):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=.012',
                                   lw=.8,fc=color,ec='#167a9b',zorder=2))
        ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=size,zorder=4)
    def arrow(points,**kw):
        path=ArrowPath(points,[ArrowPath.MOVETO]+[ArrowPath.LINETO]*(len(points)-1))
        ax.add_patch(FancyArrowPatch(path=path,arrowstyle='-|>',mutation_scale=7,
                                    lw=.9,color='#444444',zorder=3,**kw))
    box(.02,.88,.96,.10,'CPU: load track + initialize population')
    ax.text(.03,.805,'GPU resident',fontsize=7,weight='bold',va='center')
    arrow([(.65,.88),(.65,.78)])
    ax.text(.68,.83,'upload once',fontsize=6.5,va='center')
    box(.38,.67,.54,.11,'Current population P × K')
    box(.38,.50,.54,.11,'Fitness: one path/thread')
    box(.38,.33,.54,.11,'Tile min → global min')
    box(.38,.12,.54,.14,'Select, cross, mutate, elite\nNext buffer; swap')
    for y1,y2 in [(.67,.61),(.50,.44),(.33,.26)]:
        arrow([(.65,y1),(.65,y2)])
    box(.015,.315,.25,.14,'CPU log\n1 best float',size=6.7)
    arrow([(.38,.385),(.265,.385)])
    box(.015,.08,.25,.20,'CPU result\nbest index +\nK controls',size=6.3)
    arrow([(.38,.35),(.315,.35),(.315,.18),(.265,.18)],linestyle='--')
    ax.text(.292,.26,'stop',rotation=90,ha='center',va='center',fontsize=6)
    arrow([(.92,.19),(1.0,.19),(1.0,.725),(.92,.725)])
    ax.text(1.045,.455,'next generation',rotation=90,ha='center',va='center',fontsize=6.3)
    ax.text(.5,.025,'One stream; barriers only in minimum reductions',ha='center',fontsize=6.5)
    save(fig,'resident_pipeline')

if '--layout-only' in sys.argv:
    # Redraw these two figures from saved statistics; do not rerun searches
    # or modify experiment summaries and generated measurements.
    plot_smooth_performance(json.loads((DATA/'analysis.json').read_text())['dense_performance'])
    plot_resident_pipeline()
    sys.exit(0)

def fields(s):return dict(x.split('=',1) for x in s.strip().split() if '=' in x)
def command(cmd):
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True)
    if p.returncode:raise RuntimeError(' '.join(cmd)+'\n'+p.stdout+p.stderr)
    return fields(p.stdout)
assert (DATA/'COMPLETE').exists()
rows=read('searches.csv');repaired=read('repaired.csv');centers=read('centerlines.csv')
search_repaired=list(repaired)
if SMOOTH:
    # Common final delivery grid for every method, independent of search grid.
    # Preserve the original 8k repairs and all unfiltered grid checks.
    delivered=[];final_checks=[]
    for r in search_repaired:
        target=DATA/'delivered32768'/r['name']
        cache=target.with_suffix('.json')
        if cache.exists():
            saved=json.loads(cache.read_text());v=saved['repair'];checked=saved['validation']
        else:
            v=command(['./build/repair',f'data/tracks/{r["track"]}.csv',str(DATA/'search'/(r['name']+'.controls.csv')),
                       str(target),'--smooth-track','--samples','32768'])
            checked=command(['./build/racing_ga','--smooth-track','--track',f'data/tracks/{r["track"]}.csv',
                '--controls',r['controls'],'--validate-controls',str(target)+'.controls.csv','--samples','32768','--passes','64'])
            cache.write_text(json.dumps(dict(repair=v,validation=checked),indent=2))
        assert abs(float(v['lap_seconds'])-float(checked['lap_seconds']))<1e-4
        row=dict(r);row.update(v,delivery_grid=32768);delivered.append(row)
        checked.update(name=r['name']);final_checks.append(checked)
    repaired=delivered
    with (DATA/'delivered32768.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in repaired for k in r)));w.writeheader();w.writerows(repaired)
    (DATA/'final_delivery_validation.json').write_text(json.dumps(final_checks,indent=2))
all_high=json.loads((DATA/'resolution_validation.json').read_text())
high={r['name']:r for r in all_high if int(r['samples'])==16384}
assert len(rows)==len(repaired)==(216 if SMOOTH else 396) and len(high)==216
traffic_rows=list(csv.DictReader((ROOT/'results/extension_20261129/searches.csv').open()))
traffic=[]
for p in [8192,32768]:
    for n in [256,1024]:
        for mode in ['readback','roundtrip']:
            groups=[];baseline=[];target=[]
            for track in TRACKS:
                a=select(traffic_rows,group='traffic',population=p,samples=n,mode='resident',track=track)
                b=select(traffic_rows,group='traffic',population=p,samples=n,mode=mode,track=track)
                ref={r['seed']:float(r['loop_ms']) for r in a}
                groups.append(np.array([float(r['loop_ms'])/ref[r['seed']] for r in b]))
                baseline+=a;target+=b
            assert all(len(a)==5 for a in groups)
            rng=np.random.default_rng(29112026)
            boot=np.exp(np.mean([np.log(np.median(rng.choice(a,(10000,5)),axis=1)) for a in groups],axis=0))
            ratio=float(np.exp(np.mean([np.log(np.median(a)) for a in groups])))
            traffic.append(dict(population=p,samples=n,mode=mode,ratio=ratio,ci95=np.percentile(boot,[2.5,97.5]).tolist(),
                resident_ms=median(baseline,'loop_ms'),intervention_ms=median(target,'loop_ms'),
                extra_copy_ms=median(target,'extra_copy_ms')))
fig,ax=plt.subplots(figsize=(3.35,2.05),layout='constrained')
workloads=[(8192,256),(8192,1024),(32768,256),(32768,1024)]
for offset,mode,color,label in [(-.16,'readback','#a57939','Population download'),(.16,'roundtrip','#167a9b','Population round trip')]:
    g=[select(traffic,population=p,samples=n,mode=mode)[0] for p,n in workloads]
    v=np.array([100*(r['ratio']-1) for r in g]);lo=np.array([100*(r['ci95'][0]-1) for r in g]);hi=np.array([100*(r['ci95'][1]-1) for r in g])
    ax.bar(np.arange(4)+offset,v,.28,color=color,label=label)
    ax.errorbar(np.arange(4)+offset,v,yerr=np.vstack([v-lo,hi-v]),fmt='none',ecolor='#333333',capsize=2,lw=.8)
ax.axhline(0,color='black',lw=.7);ax.set_xticks(range(4),[f'P={p//1024}k\nN={n}' for p,n in workloads],fontsize=7)
ax.set_ylabel('Extra loop time (%)');ax.legend(fontsize=6.5);ax.grid(axis='y',alpha=.2);save(fig,'extension_traffic')

methods=[];differences=[];encoding=[]
for t in TRACKS:
    center=float(select(centers,track=t,samples=32768 if SMOOTH else SEARCH_N)[0]['lap_seconds'])
    center_high=float(select(centers,track=t,samples=16384)[0]['lap_seconds'])
    ga={r['seed']:float(r['lap_seconds']) for r in select(repaired,group='operators',track=t,controls=32,mode='ga')}
    for mode in ['ga','mutation','crossover','random']:
        g=select(repaired,group='operators',track=t,controls=32,mode=mode)
        gains=[100*(1-float(r['lap_seconds'])/center) for r in g]
        methods.append(dict(track=t,mode=mode,lap=median(g,'lap_seconds'),gain=float(np.median(gains)),ci95=interval(gains),
            min_scale=min(float(r['scale']) for r in g)))
        if mode!='ga':
            delta=[float(r['lap_seconds'])-ga[r['seed']] for r in g]
            differences.append(dict(track=t,mode=mode,minus_ga_seconds=float(np.median(delta)),ci95=interval(delta)))
    for k in [16,32,64]:
        g=select(repaired,group='operators',track=t,controls=k,mode='ga')
        gains=[100*(1-float(r['lap_seconds'])/center) for r in g]
        highg=[100*(1-float(high[r['name']]['lap_seconds'])/center_high) for r in g]
        original={r['name']:r for r in search_repaired}
        drift=[float(high[r['name']]['lap_seconds'])-float(original[r['name']]['lap_seconds']) for r in g]
        encoding.append(dict(track=t,controls=k,gain=float(np.median(gains)),gain_ci95=interval(gains),
            gain_16384=float(np.median(highg)),median_grid_drift_seconds=float(np.median(drift)),
            feasible_16384=sum(high[r['name']]['returncode']==0 for r in g),count=len(g)))
fig,ax=plt.subplots(figsize=(3.35,2.2))
fig.subplots_adjust(left=.17,right=.99,bottom=.18,top=.76)
for offset,mode,marker,color,label in [(-.24,'ga','o','#167a9b','Full GA'),(-.08,'mutation','s','#309268','Mutation only'),(.08,'crossover','^','#a57939','Crossover only'),(.24,'random','x','#9064a5','Random')]:
    a=[select(methods,track=t,mode=mode)[0] for t in TRACKS]
    v=np.array([r['gain'] for r in a]);lo=np.array([r['ci95'][0] for r in a]);hi=np.array([r['ci95'][1] for r in a])
    ax.errorbar(np.arange(3)+offset,v,yerr=np.vstack([v-lo,hi-v]),fmt=marker,color=color,capsize=2,ms=4,label=label,lw=.8)
ax.axhline(0,color='gray',lw=.7);ax.set_xticks(range(3),LABELS);ax.set_ylabel('Lap improvement (%)')
fig.legend(*ax.get_legend_handles_labels(),fontsize=6.5,ncol=2,loc='upper center',bbox_to_anchor=(.5,1.0))
ax.grid(axis='y',alpha=.2);save(fig,'extension_operators')

dense=[]
for t in TRACKS:
    for p in [8192,32768]:
        a=select(rows,group='dense-performance',track=t,population=p,mode='omp')
        b=select(rows,group='dense-performance',track=t,population=p,mode='cuda-resident')
        ref={r['seed']:float(r['ga_wall_ms']) for r in a}
        ratios=[ref[r['seed']]/float(r['ga_wall_ms']) for r in b]
        dense.append(dict(track=t,population=p,omp_ms=median(a,'ga_wall_ms'),gpu_ms=median(b,'ga_wall_ms'),
            speedup=float(np.median(ratios)),ci95=interval(ratios)))
if SMOOTH:
    plot_smooth_performance(dense)

    # Isolate geometry using the SAME archived controls, not separately
    # optimized lines or a favorable run picked at the evaluation grid.
    old=json.loads((ROOT/'results/extension_20261129/analysis.json').read_text())
    fixed=next(r for r in old['routes'] if r['track']=='handling_track')
    control=ROOT/'results/extension_20261129/repaired'/(fixed['name']+'.controls.csv')
    probes=[];fig,ax=plt.subplots(figsize=(3.35,2.05),layout='constrained')
    for label,flags,color in [('Original C1',[],'#a57939'),('Raw-knot C2',['--smooth-track','--reference-spacing','0'],'#9064a5'),('Fixed 5 m C2',['--smooth-track'],'#167a9b')]:
        gains=[]
        for n in [1024,4096,8192,16384,32768]:
            values=[]
            for kind,path in [('center','centerline'),('fixed-controls',str(control))]:
                v=command(['./build/racing_ga']+flags+['--track','data/tracks/handling_track.csv','--validate-controls',path,'--samples',str(n),'--passes','64'])
                probes.append(dict(model=label,kind=kind,**v));values.append(float(v['lap_seconds']))
            gains.append(100*(1-values[1]/values[0]))
        ax.plot([1024,4096,8192,16384,32768],gains,'o-',ms=3,lw=1,color=color,label=label)
    ax.set(xscale='log',xlabel='Evaluation samples (same archived controls)',ylabel='Lap improvement (%)')
    ax.set_xticks([1024,4096,8192,16384,32768],['1k','4k','8k','16k','32k']);ax.minorticks_off()
    ax.axhline(0,color='gray',lw=.8);ax.grid(alpha=.2);ax.legend(fontsize=6.5);save(fig,'geometry_resolution')
    with (DATA/'geometry_probe.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in probes for k in r)));w.writeheader();w.writerows(probes)

# A representative run is the fifth (lower median) of ten, ranked at the
# search/repair grid before viewing its geometry or higher-resolution score.
paths=DATA/'paths';paths.mkdir(exist_ok=True);routes=[];loaded={}
def load_path(prefix):return np.genfromtxt(str(prefix)+'.path.csv',delimiter=',',names=True)
def geometry(path):
    xy=np.column_stack([path['path_x'],path['path_y']]);delta=np.roll(xy,-1,axis=0)-xy
    ds=np.linalg.norm(delta,axis=1);v=path['speed'];dt=2*ds/(v+np.roll(v,-1))
    a=xy-np.roll(xy,1,axis=0);b=np.roll(xy,-1,axis=0)-xy
    curvature=2*np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1),1e-12)
    center=np.column_stack([path['center_x'],path['center_y']]);left=np.column_stack([path['left_x'],path['left_y']])-center
    right=np.column_stack([path['right_x'],path['right_y']])-center
    wl=np.linalg.norm(left,axis=1);wr=np.linalg.norm(right,axis=1);offset=np.sum((xy-center)*left/wl[:,None],axis=1)
    return dict(xy=xy,ds=ds,dt=dt,length=float(ds.sum()),lap=float(dt.sum()),curvature=curvature,
        offset=offset,min_clearance=float(np.minimum(wl-offset,wr+offset).min()))
for t in TRACKS:
    group=sorted(select(search_repaired,group='operators',track=t,controls=32,mode='ga'),key=lambda r:(float(r['lap_seconds']),int(r['seed'])))
    representative=group[4];prefix=paths/t
    center_result=command(['./build/racing_ga']+MODEL_FLAGS+['--track',f'data/tracks/{t}.csv','--validate-controls','centerline',
        '--samples','16384','--passes','64','--output-prefix',str(prefix)+'_center'])
    result=command(['./build/racing_ga']+MODEL_FLAGS+['--track',f'data/tracks/{t}.csv','--validate-controls',str(DATA/('delivered32768' if SMOOTH else 'repaired')/(representative['name']+'.controls.csv')),
        '--samples','16384','--passes','64','--output-prefix',str(prefix)+'_ga'])
    c=load_path(str(prefix)+'_center');g=load_path(str(prefix)+'_ga');gc=geometry(c);gg=geometry(g)
    assert abs(gc['lap']-float(center_result['lap_seconds']))<1e-4
    assert abs(gg['lap']-float(result['lap_seconds']))<1e-4
    routes.append(dict(track=t,seed=int(representative['seed']),name=representative['name'],selection_rank=5,
        center_lap=gc['lap'],ga_lap=gg['lap'],gain_pct=100*(1-gg['lap']/gc['lap']),
        center_length=gc['length'],ga_length=gg['length'],length_change_pct=100*(gg['length']/gc['length']-1),
        mean_speed_change_pct=100*((gg['length']/gg['lap'])/(gc['length']/gc['lap'])-1),
        min_clearance=gg['min_clearance'],max_offset=float(np.max(np.abs(gg['offset']))),
        center_curvature95=float(np.percentile(gc['curvature'],95)),ga_curvature95=float(np.percentile(gg['curvature'],95)),
        local_time_loss_fraction=float(np.mean(gg['dt']>gc['dt']))))
    loaded[t]=(c,g,gc,gg)

t='handling_track';c,g,gc,gg=loaded[t];station=np.r_[0,np.cumsum(gc['ds'])];gain=np.r_[0,np.cumsum(gc['dt']-gg['dt'])]
w=max(1,int(round(80/gc['length']*len(c))));start=int(np.argmax(gain[w:]-gain[:-w]));end=start+w
window=dict(track=t,start_m=float(station[start]),end_m=float(station[end]),time_gain_seconds=float(gain[end]-gain[start]))
fig,axes=plt.subplots(1,2,figsize=(3.35,2.2))
fig.subplots_adjust(left=.16,right=.99,bottom=.20,top=.78,wspace=.55)
left=np.column_stack([c['left_x'],c['left_y']]);right=np.column_stack([c['right_x'],c['right_y']])
for ax in axes:
    for edge in [left,right]:ax.plot(*np.vstack([edge,edge[0]]).T,color='#aaaaaa',lw=.6)
    ax.plot(*np.vstack([gc['xy'],gc['xy'][0]]).T,'--',color='#b35b32',lw=.8,label='Centerline')
    ax.plot(*np.vstack([gg['xy'],gg['xy'][0]]).T,color='#167a9b',lw=1,label='GA')
    ax.set_aspect('equal');ax.set_xlabel('x (m)');ax.tick_params(labelsize=6.5)
axes[0].set_ylabel('y (m)');axes[0].set_title('(a) Full lap',fontsize=8)
points=np.vstack([left[start:end],right[start:end]]);lo=points.min(axis=0)-2;hi=points.max(axis=0)+2
axes[0].add_patch(Rectangle(lo,*(hi-lo),fill=False,color='#309268',lw=.8))
axes[1].set(xlim=(lo[0],hi[0]),ylim=(lo[1],hi[1]));axes[1].set_title('(b) 80 m section',fontsize=8)
for ax in axes:ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4))
fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',ncol=2,fontsize=7,bbox_to_anchor=(.5,1.01))
save(fig,'extension_racing_line')

fig,axes=plt.subplots(2,1,figsize=(3.35,2.35),sharex=True,layout='constrained')
axes[0].plot(station[:-1],c['speed']*3.6,'--',color='#b35b32',lw=.8,label='Centerline')
axes[0].plot(station[:-1],g['speed']*3.6,color='#167a9b',lw=.9,label='GA')
axes[0].set_ylabel('Speed (km/h)');axes[0].legend(fontsize=6.5,ncol=2)
axes[1].plot(station,gain,color='#167a9b',lw=.9);axes[1].axhline(0,color='gray',lw=.6)
axes[1].set(xlabel='Reference-centerline station (m)',ylabel='Time saved (s)')
axes[1].text(.98,.10,f'Total: {gain[-1]:+.2f} s',ha='right',transform=axes[1].transAxes,fontsize=7)
for ax in axes:
    ax.axvspan(station[start],station[end],alpha=.10,color='#309268');ax.grid(alpha=.2);ax.xaxis.set_major_locator(MaxNLocator(4))
save(fig,'extension_speed_gain')

plot_resident_pipeline()

summary=dict(searches=len(rows),traffic=traffic,methods=methods,method_differences=differences,encoding=encoding,
    dense_performance=dense,routes=routes,illustration_window=window,
    higher_resolution_feasible=sum(r['returncode']==0 for r in high.values()),higher_resolution_count=len(high),
    grid32768_feasible=sum(r['returncode']==0 for r in all_high if int(r['samples'])==32768),
    grid32768_count=sum(int(r['samples'])==32768 for r in all_high),model='fixed-5m-C2' if SMOOTH else 'legacy-C1')
if SMOOTH:
    replication=list(csv.DictReader((DATA/'gpu1_replication.csv').open()));assert len(replication)==18
    rep_summary=[]
    for t in TRACKS:
        for p in [8192,32768]:
            ref={r['seed']:float(r['ga_wall_ms']) for r in select(rows,group='dense-performance',track=t,population=p,mode='omp')}
            g=select(replication,track=t,population=p)
            rep_summary.append(dict(track=t,population=p,gpu1_ms=median(g,'ga_wall_ms'),
                speedup=float(np.median([ref[r['seed']]/float(r['ga_wall_ms']) for r in g]))))
    resolution=list(csv.DictReader((DATA/'objective_resolution.csv').open()));assert len(resolution)==27
    resolution_summary=[]
    for t in TRACKS:
        center=float(select(centers,track=t,samples=32768)[0]['lap_seconds'])
        for n in [2048,4096,8192]:
            g=select(resolution,track=t,search_samples=n)
            resolution_summary.append(dict(track=t,search_samples=n,lap=median(g,'lap_seconds'),
                gain=100*(1-median(g,'lap_seconds')/center),cold_ms=median(g,'ga_wall_ms'),
                min_scale=min(float(r['scale']) for r in g)))
    summary.update(replication=rep_summary,objective_resolution=resolution_summary,
        final_delivery_count=len(final_checks),final_scaled=sum(float(r['scale'])<1 for r in repaired))
    if (DATA/'controls_followup.csv').exists():
        follow=list(csv.DictReader((DATA/'controls_followup.csv').open()))
        center=float(select(centers,track='handling_track',samples=32768)[0]['lap_seconds'])
        before=[r for r in select(repaired,group='operators',track='handling_track',controls=64,mode='ga') if r['seed'] in ['17','42','91']]
        summary['controls_followup']=dict(seeds=3,history_prefixes_exact=True,generations=320,
            before_lap=median(before,'lap_seconds'),after_lap=median(follow,'lap_seconds'),
            before_gain=100*(1-median(before,'lap_seconds')/center),
            after_gain=100*(1-median(follow,'lap_seconds')/center))
(DATA/'analysis.json').write_text(json.dumps(summary,indent=2))
tables=[]
if SMOOTH:
    for name,pop in [('SmoothSpeedupRange',32768),('SmoothSmallRange',8192)]:
        a=[r['speedup'] for r in dense if r['population']==pop]
        tables.append('\\newcommand{\\'+name+'}{'+f'{min(a):.2f}--{max(a):.2f}'+'}\n')
def tex_rows(name,lines):tables.append('\\newcommand{\\'+name+'}{%\n'+'\n'.join(lines)+'\n}\n')
tex_rows('DenseExtensionRows',[
    label+' & '+' & '.join(f"{r['speedup']:.2f} [{r['ci95'][0]:.2f}, {r['ci95'][1]:.2f}]" for r in
        [select(dense,track=t,population=p)[0] for p in [8192,32768]])+r'\\'
    for t,label in zip(TRACKS,LABELS)])
tex_rows('EncodingRows',[
    label+' & '+' & '.join(f"{select(encoding,track=t,controls=k)[0]['gain']:.2f}" for k in [16,32,64])+r'\\'
    for t,label in zip(TRACKS,LABELS)])
tex_rows('RouteRows',[
    f"{label} & {r['center_lap']:.3f} & {r['ga_lap']:.3f} & {r['length_change_pct']:+.2f} & {r['min_clearance']:.2f}"+r'\\'
    for label,r in zip(LABELS,routes)])
if SMOOTH:
    tex_rows('ResolutionRows',[
        label+' & '+' & '.join(f"{select(resolution_summary,track=t,search_samples=n)[0]['gain']:.2f}" for n in [2048,4096,8192])+r'\\'
        for t,label in zip(TRACKS,LABELS)])
(ROOT/'paper/extension_measurements.tex' if SMOOTH else DATA/'legacy_measurements.tex').write_text('% Generated by scripts/analyze_extension.py; do not edit values by hand.\n'+''.join(tables))
print(json.dumps(summary,indent=2))
