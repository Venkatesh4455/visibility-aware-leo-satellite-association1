import hashlib
import numpy as np
import pandas as pd

TRACKS=('retrospective','collection_screen')
BASELINES=('B01','B02','B03','B04','B05','B06','B07')
SEED=42
OMEGA=7.2921158553e-5

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def jd_split(ms):
    day,rem=np.divmod(np.asarray(ms,dtype=np.int64),86400000)
    return day.astype(float)+2440587.5,rem.astype(float)/86400000.

def gmst82(ut1):
    t=(np.asarray(ut1,float)-2451545.)/36525.
    return np.mod(67310.54841+(876600.*3600.+8640184.812866)*t+0.093104*t*t-6.2e-6*t*t*t,86400.)*2*np.pi/86400.

def fixed(r,theta):
    c=np.cos(theta);s=np.sin(theta)
    return np.column_stack([c*r[:,0]+s*r[:,1],-s*r[:,0]+c*r[:,1],r[:,2]])

def observer(lat,lon):
    p=np.radians(lat);l=np.radians(lon);e2=1-(1-1/298.257223563)**2;n=6378.137/np.sqrt(1-e2*np.sin(p)**2)
    up=np.column_stack([np.cos(p)*np.cos(l),np.cos(p)*np.sin(l),np.sin(p)])
    ob=up*n[:,None];ob[:,2]*=1-e2
    return ob,up

def angular_rate(r,v,theta,ob):
    rf=fixed(r,theta);vf=fixed(v,theta)
    vf[:,0]+=OMEGA*rf[:,1];vf[:,1]-=OMEGA*rf[:,0]
    los=rf-ob;dist=np.linalg.norm(los,axis=1)
    rate=np.degrees(np.linalg.norm(np.cross(los,vf),axis=1)/dist**2)
    return rate,los,dist

def angle_between(a,b):
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b),axis=1),np.sum(a*b,axis=1)))

def angular_snapshot(z,q,u,key,ts):
    from sgp4.api import Satrec
    require(q.group_id.is_unique and not u.duplicated(['orbit_track','norad_id']).any(),'Nonunique angular source keys')
    q=q.set_index('group_id'); qi=q.index.get_indexer(z.group_id);require((qi>=0).all(),'Angular group not found')
    qm=q.utc_ts.to_numpy(np.int64); lat=q.vehicle_lat_primary.to_numpy(float);lon=q.vehicle_lon_primary.to_numpy(float)
    require(q.gps_past_only.to_numpy(bool)[qi].all(),'No GPS candidate')
    require(np.isfinite(lat[qi]).all() and np.isfinite(lon[qi]).all(),'Invalid observer')
    ob,up=observer(lat,lon);jd,fr=jd_split(qm);theta=gmst82(ts.from_datetimes(pd.to_datetime(qm,unit='ms',utc=True).to_pydatetime()).ut1)
    out=np.full(len(z),np.nan,np.float32); max_el=max_range=max_ref=0.;refs=0
    ids=z.norad_id.to_numpy(np.int64);age=z.tle_age_hours.to_numpy(float);audit=z.tle_audit_row.to_numpy(np.int64);el=z.elevation_deg.to_numpy(float);rg=z.slant_range_km.to_numpy(float)
    cutoff=pd.Timestamp(key).value
    for tr in TRACKS:
        ix=np.flatnonzero(z.orbit_track.eq(tr).to_numpy());
        if not len(ix):continue
        uu=u[u.orbit_track.eq(tr)&u.primary_identity_lifecycle_eligible].set_index('norad_id')
        ix=ix[np.argsort(ids[ix],kind='stable')];bounds=np.r_[0,np.flatnonzero(np.diff(ids[ix]))+1,len(ix)]
        # Deterministic physical reference sample, independent of labels or split.
        sample=set(ix[np.linspace(0,len(ix)-1,min(32,len(ix)),dtype=int)].tolist())
        for a,b in zip(bounds[:-1],bounds[1:]):
            ii=ix[a:b];sid=int(ids[ii[0]]);row=uu.loc[sid];g=qi[ii]
            require((audit[ii]==int(row.audit_row_number)).all(),'Angular TLE lineage mismatch')
            epoch=pd.Timestamp(row.tle_epoch_utc).value;require(epoch<=cutoff,'Future TLE epoch')
            require(np.allclose((qm[g]*1000000-epoch)/3.6e12,age[ii],rtol=0,atol=1e-10),'TLE age mismatch')
            if tr=='collection_screen':require(pd.notna(row.collection_utc) and pd.Timestamp(row.collection_utc).value<=cutoff,'Collection screen violated')
            sat=Satrec.twoline2rv(row.tle_line1,row.tle_line2);require(sat.satnum==sid,'TLE satellite mismatch')
            err,r,v=sat.sgp4_array(jd[g],fr[g]);require((err==0).all() and np.isfinite(r).all() and np.isfinite(v).all(),'Origin propagation failure')
            rate,los,dist=angular_rate(r,v,theta[g],ob[g]);require(np.isfinite(rate).all() and (rate>=0).all(),'Invalid angular rate')
            elev=np.degrees(np.arcsin(np.clip(np.sum(los*up[g],axis=1)/dist,-1,1)))
            de=float(np.max(abs(elev-el[ii])));dr=float(np.max(abs(dist-rg[ii])));max_el=max(max_el,de);max_range=max(max_range,dr)
            require(de<=1e-5 and dr<=1e-4,'Angular origin geometry inconsistent')
            out[ii]=rate.astype(np.float32)
            jj=np.array([k for k,vv in enumerate(ii) if int(vv) in sample],dtype=int)
            if len(jj):
                gg=g[jj]; positions=[]
                for offset in (-500,500):
                    mm=qm[gg]+offset;j,f=jd_split(mm);e,p,_=sat.sgp4_array(j,f);require((e==0).all(),'Finite-difference reference propagation failure')
                    th=gmst82(ts.from_datetimes(pd.to_datetime(mm,unit='ms',utc=True).to_pydatetime()).ut1);positions.append(fixed(p,th)-ob[gg])
                ref=angle_between(*positions);delta=abs(ref-rate[jj]);max_ref=max(max_ref,float(delta.max()));refs+=len(jj)
                require((delta<=.002+.01*ref).all(),'Angular finite-difference reference discrepancy')
    require(np.isfinite(out).all(),'Missing angular sidecar rows')
    return pd.DataFrame({'source_row_ordinal':np.arange(len(z),dtype=np.uint32),'angular_rate_deg_s':out}),{'rows':len(z),'reference_rows':refs,'max_reference_abs_deg_s':max_ref,'max_origin_elevation_delta_deg':max_el,'max_origin_range_delta_km':max_range,'min_deg_s':float(out.min()) if len(out) else None,'max_deg_s':float(out.max()) if len(out) else None}

def mix64(x):
    x=np.asarray(x,dtype=np.uint64).copy()
    with np.errstate(over='ignore'):
        x=(x^(x>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9)
        x=(x^(x>>np.uint64(27)))*np.uint64(0x94d049bb133111eb)
    return x^(x>>np.uint64(31))

def random_keys(group_ids,code,ids,seed=42):
    base=np.array([int.from_bytes(hashlib.sha256((str(seed)+'|'+str(x)).encode()).digest()[:8],'little') for x in group_ids],dtype=np.uint64)
    return mix64(base[code]^mix64(np.asarray(ids,dtype=np.uint64)))

def group_normalize(values,code,n):
    lo=np.full(n,np.inf);hi=np.full(n,-np.inf);np.minimum.at(lo,code,values);np.maximum.at(hi,code,values)
    spread=hi[code]-lo[code];return np.divide(values-lo[code],spread,out=np.zeros(len(values)),where=spread>0)

def rank_baselines(group_ids,code,ids,el,rg,dwell,angular,previous,seed=42):
    """Feature-only complete-set ranker. No current labels or split outcomes supplied."""
    n=len(group_ids);code=np.asarray(code,int);ids=np.asarray(ids,np.int64)
    require(len(code)==len(ids)==len(el)==len(rg)==len(dwell)==len(angular),'Feature length mismatch')
    require((code>=0).all() and (code<n).all() and np.isfinite(el).all() and np.isfinite(rg).all(),'Invalid group/geometry')
    cnt=np.bincount(code,minlength=n);starts=np.cumsum(cnt)-cnt
    require(np.isin(dwell,[65534,65535]).all() or ((dwell<=900)|np.isin(dwell,[65534,65535])).all(),'Invalid eligible dwell code')
    score=np.where(dwell==65534,900,np.where(dwell<=900,dwell,-np.inf))
    dvalid=np.bincount(code[np.isfinite(score)],minlength=n)>0
    ascore=np.where(np.isfinite(angular),angular,np.inf);avalid=np.bincount(code[np.isfinite(ascore)],minlength=n)>0
    same=ids==previous[code];has_prev=np.bincount(code[same],minlength=n)>0
    geom=.5*group_normalize(el,code,n)+.5*group_normalize(-rg,code,n)
    specs={'B01':(random_keys(group_ids,code,ids,seed),None),'B02':(-el,None),'B03':(rg,None),'B04':(np.where(dvalid[code],-score,-el),None),'B05':(np.where(avalid[code],ascore,-el),None),'B06':(~same,-el),'B07':(-geom,None)}
    ranks={};pred={}
    for k,(s,tie) in specs.items():
        order=np.lexsort((ids,s,code)) if tie is None else np.lexsort((ids,tie,s,code))
        rank=np.empty(len(code),np.int32);rank[order]=np.arange(len(code))-starts[code[order]]+1
        top=np.full(n,-1,np.int64);top[code[rank==1]]=ids[rank==1];ranks[k]=rank;pred[k]=top
    return ranks,pred,{'candidate_count':cnt,'dwell_all_missing':(~dvalid)&(cnt>0),'angular_all_missing':(~avalid)&(cnt>0),'persistence_fallback':(~has_prev)&(cnt>0)}

def evaluate_snapshot(z,dwell,ang,t,context,split,key):
    out=[];t=t[t.evaluation_eligible.astype(bool)&t.group_id.isin(split.index)].copy()
    require(set(split.unique())<= {'TRAIN','VALIDATION'},'Attempted test scoring')
    for tr in TRACKS:
        g=t[t.orbit_track.eq(tr)].reset_index(drop=True)
        if g.empty:continue
        c=pd.Index(g.group_id).get_indexer(z.group_id);ix=np.flatnonzero((c>=0)&z.orbit_track.eq(tr).to_numpy())
        el=z.elevation_deg.to_numpy(float);rg=z.slant_range_km.to_numpy(float);ids=z.norad_id.to_numpy(np.int64);prev=context.loc[g.group_id,'previous_observed_norad_id'].fillna(-1).to_numpy(np.int64)
        obs=g.observed_norad_id.to_numpy(np.int64)
        for h in (0,25):
            sel=ix[el[ix]>=h];code=c[sel];dc=dwell[f'dwell{h}_code'].to_numpy()[sel];ranks,pred,audit=rank_baselines(g.group_id.tolist(),code,ids[sel],el[sel],rg[sel],dc,ang[sel],prev)
            cnt=audit['candidate_count'];hit=g[f'hit_el{h}_age72'].fillna(False).to_numpy(bool);pos=ids[sel]==obs[code];require(np.array_equal(np.bincount(code[pos],minlength=len(g)),hit.astype(int)),'Observed rank target mismatch')
            require(np.array_equal(cnt,g[f'count_el{h}_age72'].to_numpy(np.int64)),'Candidate rank count mismatch')
            for b in BASELINES:
                rr=np.zeros(len(g),np.int32);rr[code[pos]]=ranks[b][pos];require(np.array_equal(rr>0,hit),'Covered rank missing')
                fallback= audit['persistence_fallback'] if b=='B06' else audit['dwell_all_missing'] if b=='B04' else audit['angular_all_missing'] if b=='B05' else np.zeros(len(g),bool)
                out.append(pd.DataFrame({'group_id':g.group_id,'run_id':g.run_id,'snapshot_utc':key,'split':split.loc[g.group_id].to_numpy(),'orbit_track':tr,'threshold_deg':h,'max_tle_age_hours':72,'baseline':b,'candidate_count':cnt,'observed_hit':hit,'observed_rank':pd.array(np.where(rr>0,rr,np.nan),dtype='Int32'),'predicted_norad_id':pd.array(np.where(cnt>0,pred[b],np.nan),dtype='Int64'),'fallback':fallback}))
    return pd.concat(out,ignore_index=True) if out else pd.DataFrame()

def metrics(frame):
    f=frame.copy();r=f.observed_rank.fillna(0).to_numpy(float);hit=f.observed_hit.to_numpy(bool);n=len(f)
    f['top1']=(r==1).astype(float);f['top3']=((r>0)&(r<=3)).astype(float);f['top5']=((r>0)&(r<=5)).astype(float);f['mrr']=np.divide(1,r,out=np.zeros(n),where=r>0);f['ndcg']=np.divide(1,np.log2(r+1),out=np.zeros(n),where=r>0)
    records=[];keys=['split','orbit_track','threshold_deg','max_tle_age_hours','baseline']
    for key,g in f.groupby(keys,sort=True):
        covered=g[g.observed_hit];base=dict(zip(keys,key));base.update(eligible_groups=len(g),covered_groups=len(covered),runs=g.run_id.nunique(),fallback_groups=int(g.fallback.sum()),empty_choice_sets=int(g.candidate_count.eq(0).sum()),candidate_recall=len(covered)/len(g))
        for k in ('top1','top3','top5','mrr','ndcg'):
            base[k+'_unconditional']=float(g[k].mean());base[k+'_conditional']=float(covered[k].mean()) if len(covered) else None;base[k+'_unconditional_equal_run']=float(g.groupby('run_id')[k].mean().mean());base[k+'_conditional_equal_run']=float(covered.groupby('run_id')[k].mean().mean()) if len(covered) else None
        records.append(base)
    return pd.DataFrame(records),f
