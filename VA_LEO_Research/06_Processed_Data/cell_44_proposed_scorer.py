import numpy as np
import pandas as pd

TRACKS=('retrospective','collection_screen')
BASE_WEIGHTS=((.25,.25,.25,.25),(.55,.15,.15,.15),(.15,.55,.15,.15),(.15,.15,.55,.15),(.15,.15,.15,.55),(.4,.4,.1,.1))
PENALTIES=(0.,.25,.5,.75)
GRID=[{'model':f'P01_G{i+1:02d}_H{j}', 'history':bool(j),'weights':[float(x*(1-p)) for x in w]+[p]} for i,w in enumerate(BASE_WEIGHTS) for j,p in enumerate(PENALTIES)]

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def norm_group(x,c,n):
    x=np.asarray(x,float);lo=np.full(n,np.inf);hi=np.full(n,-np.inf)
    np.minimum.at(lo,c,x);np.maximum.at(hi,c,x)
    span=hi[c]-lo[c];return np.divide(x-lo[c],span,out=np.zeros(len(c)),where=span>0)

def utilities(c,ids,el,rg,az,dwell,ang,heading,speed,prev,n):
    """Only feature arrays; no observed target or outcomes. All utilities in [0,1]."""
    c=np.asarray(c,np.int64);ids=np.asarray(ids,np.int64);el=np.asarray(el,float);rg=np.asarray(rg,float);az=np.asarray(az,float);ang=np.asarray(ang,float);dwell=np.asarray(dwell)
    require(len(c)==len(ids)==len(el)==len(rg)==len(az)==len(dwell)==len(ang),'Feature cardinality')
    require(len(heading)==len(speed)==len(prev)==n and ((c>=0)&(c<n)).all(),'Context cardinality')
    require(np.isfinite([el,rg,az,ang]).all() and (rg>0).all() and (ang>=0).all(),'Invalid geometry')
    require(((dwell<=900)&(dwell>=0)|np.isin(dwell,[65534,65535])).all(),'Invalid eligible dwell')
    E=norm_group(el,c,n);R=norm_group(-rg,c,n)
    V=np.where(dwell==65534,1.,np.where(dwell<=900,dwell/900.,.5))
    # Angular compatibility is relative within the full eligible set. Direction term
    # prefers non-receding observer motion; neutral when direction/speed missing.
    A=norm_group(-ang,c,n);ok=np.isfinite(heading)&np.isfinite(speed)
    safe_h=np.where(ok,heading,0.);safe_s=np.where(ok,np.clip(speed,0,65),0.)
    directional=.5+.5*(safe_s[c]/65.)*np.cos(np.radians(el))*np.cos(np.radians(az-safe_h[c]))
    M=.5*A+.5*directional
    match=ids==prev[c];available=np.bincount(c[match],minlength=n)>0
    H=(available[c]&~match).astype(float)
    U=np.column_stack([E,R,V,M,-H]);require(np.isfinite(U).all() and (abs(U)<=1+1e-12).all(),'Utility bounds')
    return U,available,ok

def score(U,w):
    w=np.asarray(w,float);require(w.shape==(5,) and np.isfinite(w).all() and (w>=0).all() and abs(w.sum()-1)<1e-12,'Weight contract')
    # Explicit summation for deterministic score ties across batch sizes.
    return U[:,0]*w[0]+U[:,1]*w[1]+U[:,2]*w[2]+U[:,3]*w[3]+U[:,4]*w[4]

def observed_ranks(s,c,ids,pos,n):
    """Independent count-based rank, higher score wins, smaller identity breaks ties."""
    require(np.isfinite(s).all(),'Nonfinite score')
    hits=np.bincount(c[pos],minlength=n);require((hits<=1).all(),'Duplicate positive')
    ps=np.full(n,np.inf);pi=np.full(n,-1,np.int64);ps[c[pos]]=s[pos];pi[c[pos]]=ids[pos]
    ahead=(s>ps[c])|((s==ps[c])&(ids<pi[c]));r=np.bincount(c[ahead],minlength=n)+1
    return np.where(hits==1,r,0).astype(np.int32)

def top_ids(s,c,ids,n):
    order=np.lexsort((ids,-s,c));first=np.r_[True,c[order][1:]!=c[order][:-1]] if len(order) else np.empty(0,bool)
    pred=np.full(n,-1,np.int64);pred[c[order[first]]]=ids[order[first]];return pred

def config_data(z,d,a,g,context,h):
    n=len(g);c0=pd.Index(g.group_id).get_indexer(z.group_id);mask=(c0>=0)&z.orbit_track.eq(g.orbit_track.iloc[0]).to_numpy()&(z.elevation_deg.to_numpy()>=h)&(z.tle_age_hours.to_numpy()<=72)
    ix=np.flatnonzero(mask);c=c0[ix];ids=z.norad_id.to_numpy(np.int64)[ix];el=z.elevation_deg.to_numpy(float)[ix];rg=z.slant_range_km.to_numpy(float)[ix];az=z.azimuth_deg.to_numpy(float)[ix]
    dw=d[f'dwell{h}_code'].to_numpy()[ix];ang=a.angular_rate_deg_s.to_numpy(float)[ix]
    ctx=context.loc[g.group_id];prev=pd.array(ctx.previous_observed_norad_id,dtype='Int64').to_numpy(dtype=np.int64,na_value=-1)
    U,available,direction=utilities(c,ids,el,rg,az,dw,ang,ctx.heading_deg.to_numpy(float),ctx.causal_speed_mps.to_numpy(float),prev,n)
    count=np.bincount(c,minlength=n);pos=ids==g.observed_norad_id.to_numpy(np.int64)[c];hit=g[f'hit_el{h}_age72'].fillna(False).to_numpy(bool)
    require(np.array_equal(count,g[f'count_el{h}_age72'].to_numpy(np.int64)) and np.array_equal(np.bincount(c[pos],minlength=n),hit.astype(int)),'Frozen target/count mismatch')
    return c,ids,U,pos,count,hit,available,direction,dw,ang,el

def base_audit(c,ids,pos,n,dw,ang,el):
    ds=np.where(dw==65534,900.,np.where(dw<=900,dw,-np.inf));valid=np.bincount(c[np.isfinite(ds)],minlength=n)>0
    # Cell 43 uses -inf for a missing individual dwell; rank with finite sentinel.
    ds=np.where(valid[c],np.where(np.isfinite(ds),ds,-1.),el)
    return {'B04':observed_ranks(ds,c,ids,pos,n),'B05':observed_ranks(-ang,c,ids,pos,n)}

def metric_sums(r):
    r=np.asarray(r);ok=r>0
    return np.array([len(r),ok.sum(),(r==1).sum(),(ok&(r<=3)).sum(),(ok&(r<=5)).sum(),np.divide(1.,r,out=np.zeros(len(r),float),where=ok).sum(),np.divide(1.,np.log2(r+1),out=np.zeros(len(r),float),where=ok).sum()],float)

def train_grid(z,d,a,g,context):
    require(g.split.eq('TRAIN').all(),'Nontraining weight search')
    c,ids,U,pos,count,hit,avail,direction,dw,ang,el=config_data(z,d,a,g,context,0)
    return {w['model']:metric_sums(observed_ranks(score(U,w['weights']),c,ids,pos,len(g))) for w in GRID}

def choose_weights(sums):
    rows=[]
    for w in GRID:
        n,covered,t1,t3,t5,mrr,ndcg=sums[w['model']];require(n>0 and covered>0,'No training support')
        rows.append({**w,'training_groups':int(n),'covered_groups':int(covered),'top1_unconditional':t1/n,'top3_unconditional':t3/n,'top5_unconditional':t5/n,'mrr_unconditional':mrr/n,'ndcg_unconditional':ndcg/n})
    selected={}
    for h,name in ((False,'P01_FREE'),(True,'P01_HISTORY')):
        best=sorted([r for r in rows if r['history']==h],key=lambda r:(-r['top1_unconditional'],-r['mrr_unconditional'],r['model']))[0]
        selected[name]={'grid_id':best['model'],'weights':best['weights'],'history':h}
    for r in rows:r['selected']=r['model'] in {v['grid_id'] for v in selected.values()}
    return rows,selected

def evaluate_config(z,d,a,g,context,h,selected,old):
    require(set(g.split.unique())<= {'TRAIN','VALIDATION'},'Held-out scoring forbidden')
    c,ids,U,pos,count,hit,available,direction,dw,ang,el=config_data(z,d,a,g,context,h);n=len(g)
    audit=[]
    for b,r in base_audit(c,ids,pos,n,dw,ang,el).items():
        prior=old[(old.baseline==b)&(old.orbit_track==g.orbit_track.iloc[0])&(old.threshold_deg==h)].set_index('group_id')
        require(prior.index.is_unique and set(prior.index)==set(g.group_id),'Prior baseline scope mismatch')
        pr=prior.loc[g.group_id];require(np.array_equal(pr.observed_rank.fillna(0).to_numpy(np.int64),r),'Independent baseline rank mismatch '+b)
        require(np.array_equal(pr.candidate_count.to_numpy(np.int64),count) and np.array_equal(pr.observed_hit.to_numpy(bool),hit),'Prior denominator mismatch')
        audit.append({'baseline':b,'orbit_track':g.orbit_track.iloc[0],'threshold_deg':h,'groups':n,'covered':int(hit.sum()),'top1':int((r==1).sum()),'top5':int(((r>0)&(r<=5)).sum()),'rank_mismatch':0})
    frames=[]
    for name,w in selected.items():
        s=score(U,w['weights']);r=observed_ranks(s,c,ids,pos,n);pred=top_ids(s,c,ids,n)
        require(np.array_equal(r>0,hit) and ((r==0)|(r<=count)).all() and np.array_equal(r==1,(pred==g.observed_norad_id.to_numpy(np.int64))&hit),'Rank/top mismatch')
        frames.append(pd.DataFrame({'group_id':g.group_id,'run_id':g.run_id,'snapshot_utc':g.snapshot_utc,'split':g.split,'orbit_track':g.orbit_track,'threshold_deg':h,'max_tle_age_hours':72,'baseline':name,'candidate_count':count,'observed_hit':hit,'observed_rank':pd.array(np.where(r>0,r,np.nan),dtype='Int32'),'predicted_norad_id':pd.array(np.where(pred>=0,pred,np.nan),dtype='Int64'),'fallback':(~available)&(count>0) if w['history'] else np.zeros(n,bool),'direction_available':direction,'previous_candidate_available':available}))
    return pd.concat(frames,ignore_index=True),audit
