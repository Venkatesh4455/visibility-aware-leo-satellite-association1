"""VA-LEO Cell 41 virtual candidate dataset. No fitting or split selection.
Read complete choice sets per snapshot, then apply target-independent geometric eligibility.
Keys, evaluation labels, and model features are separate objects.
"""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

KEY=['group_id','orbit_track']
TRACKS=('retrospective','collection_screen')
THRESHOLDS=(0,10,20,25,30,40)
AGES=(24,48,72)
GEOM=['elevation_deg','azimuth_deg','slant_range_km','tle_age_hours']
BASE=KEY+['norad_id','tle_audit_row']+GEOM
RANK=['elevation_rank_0deg','range_rank_0deg']
DWELL=['dwell0_code','dwell25_code']
FEATURES_GEOMETRY=['elevation_deg','slant_range_km','elevation_rank','range_rank','elevation_relative','range_inverse_relative','azimuth_sin','azimuth_cos']
FEATURES_DWELL=['dwell0_seconds','dwell0_censored','dwell0_missing','dwell25_seconds','dwell25_censored','dwell25_missing','dwell25_initially_ineligible']
FEATURES_MOBILITY=['heading_alignment_cos','heading_alignment_sin','observer_range_rate_proxy_mps','recorded_speed_mps','causal_speed_mps','heading_missing','causal_speed_missing','recorded_speed_missing']
FEATURES_HISTORY=['previous_match','previous_unavailable']
FEATURES_OPTIONAL=['tle_age_hours','candidate_count']

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''): h.update(b)
    return h.hexdigest()

def read_artifact(root,artifact,verify=True):
    import pyarrow.parquet as pq
    p=Path(root)/artifact['path']
    if verify: require(digest(p)==artifact['sha256'],'Artifact digest mismatch: '+artifact['path'])
    require(pq.ParquetFile(p).metadata.num_rows==artifact['rows'],'Artifact row count mismatch')
    return pq.read_table(p,use_threads=False).to_pandas()

def history(q):
    q=q.sort_values(['run_id','utc_ts'],kind='stable').copy()
    require(q.group_id.is_unique and not q.duplicated(['run_id','utc_ts']).any(),'Nonunique history keys')
    by=q.groupby('run_id',sort=False,observed=True)
    prev_t=by.utc_ts.shift(); prev_id=by.norad_id.shift(); prev_single=by.single_label.shift().eq(True)
    gap=q.utc_ts-prev_t
    require(gap.dropna().gt(0).all(),'Nonpositive history gap')
    ok=prev_single&prev_id.notna()&gap.gt(0)&gap.le(10000)
    return pd.DataFrame({'group_id':q.group_id,'previous_observed_norad_id':prev_id.where(ok).astype('Int64'),'previous_observed_utc_ms':prev_t.where(ok).astype('Int64'),'previous_observation_gap_ms':gap.where(ok).astype('Int64')}).reset_index(drop=True)

def candidate_map(z,g,r,d):
    require(set(z.columns)==set(BASE),'Candidate schema changed')
    require(set(r.columns)==set(['source_row_ordinal']+RANK) and set(d.columns)==set(['source_row_ordinal']+DWELL),'Sidecar schema changed')
    require(not g.duplicated(KEY).any(),'Duplicate group keys')
    code=pd.MultiIndex.from_frame(g[KEY]).get_indexer(pd.MultiIndex.from_frame(z[KEY])); require((code>=0).all(),'Unmapped candidate group')
    for side in (r,d): require(len(side)==len(z) and np.array_equal(side.source_row_ordinal,np.arange(len(z))),'Sidecar ordinal mismatch')
    ids=z.norad_id.to_numpy(np.int64); el=z.elevation_deg.to_numpy(float); rg=z.slant_range_km.to_numpy(float); age=z.tle_age_hours.to_numpy(float); az=z.azimuth_deg.to_numpy(float)
    require(np.isfinite([el,rg,age,az]).all() and ((el>=0)&(el<=90)&(rg>0)&(age>=0)&(age<=72)&(az>=0)&(az<360)).all(),'Invalid candidate geometry')
    order=np.lexsort((ids,code)); require(not ((code[order][1:]==code[order][:-1])&(ids[order][1:]==ids[order][:-1])).any(),'Duplicate candidate key')
    gps=g.gps_past_only.to_numpy(bool); require(gps[code].all(),'Candidate without GPS')
    for c in DWELL:
        v=d[c].to_numpy(); require(((v<=900)|np.isin(v,[65533,65534,65535])).all(),'Invalid dwell code')
    require(not d.dwell0_code.eq(65533).any() and np.array_equal(d.dwell25_code.eq(65533),el<25),'Dwell threshold mismatch')
    counts=np.bincount(code,minlength=len(g))
    for c in RANK:
        rr=r[c].to_numpy(); require(((rr>=1)&(rr<=counts[code])).all(),'Rank outside full group')
    return code,order

def make_targets(z,g,r,d):
    code,order=candidate_map(z,g,r,d); n=len(g); gps=g.gps_past_only.to_numpy(bool); single=g.single_label.to_numpy(bool); elig=gps&single
    obs=g.norad_id.fillna(-1).to_numpy(np.int64); ids=z.norad_id.to_numpy(np.int64); el=z.elevation_deg.to_numpy(float); age=z.tle_age_hours.to_numpy(float)
    pos=elig[code]&(obs[code]==ids); positive=np.bincount(code[pos],minlength=n); require((positive<=1).all(),'Multiple positives in choice set')
    out=g[KEY+['run_id','utc_ts','gps_past_only','gps_strict_retrospective','single_label','source_rows','norad_id','observed_primary_member','observed_visibility_status']].copy().rename(columns={'norad_id':'observed_norad_id'})
    out['observed_norad_id']=out.observed_norad_id.where(single).astype('Int64'); out['evaluation_eligible']=elig
    ordinal=np.full(n,-1,np.int64); ordinal[code[pos]]=np.flatnonzero(pos); out['positive_source_row_ordinal']=pd.array(np.where(ordinal>=0,ordinal,np.nan),dtype='Int64')
    for h in THRESHOLDS:
        for a in AGES:
            suffix=f'el{h}_age{a}'; sel=(el>=h)&(age<=a); counts=np.bincount(code[sel],minlength=n); hits=np.bincount(code[sel&pos],minlength=n).astype(bool)
            require(np.array_equal(counts,g['visible_'+suffix].fillna(0).to_numpy(np.int64)),'Candidate count mismatch '+suffix)
            if a==72: require(np.array_equal(hits[elig],g.loc[elig,f'observed_visible_el{h}'].fillna(False).to_numpy(bool)),'Observed hit mismatch '+suffix)
            out['count_'+suffix]=pd.array(np.where(gps,counts,np.nan),dtype='Int64'); out['hit_'+suffix]=pd.array(np.where(elig,hits,None),dtype='boolean')
    return out

def decode(v):
    v=np.asarray(v); valid=v<=900; cens=v==65534; missing=v==65535; below=v==65533
    require((valid|cens|missing|below).all(),'Invalid dwell code')
    return np.where(valid,v,np.where(cens,900,np.nan)).astype(float),cens,missing,below

def features_for_set(z,r,d,context,threshold,age_limit,include_history=False):
    """One full choice set; normalization/ranks never use observed target."""
    mask=z.elevation_deg.ge(threshold)&z.tle_age_hours.le(age_limit)
    z=z.loc[mask].reset_index(drop=True); r=r.loc[mask].reset_index(drop=True); d=d.loc[mask].reset_index(drop=True)
    n=len(z); el=z.elevation_deg.to_numpy(float); rg=z.slant_range_km.to_numpy(float); az=z.azimuth_deg.to_numpy(float); ids=z.norad_id.to_numpy(np.int64)
    def ranks(x):
        out=np.empty(n,np.int32); out[np.lexsort((ids,x))]=np.arange(1,n+1); return out
    def norm(x):
        if not len(x): return x.copy()
        spread=x.max()-x.min(); return (x-x.min())/spread if spread>0 else np.zeros(n)
    X=pd.DataFrame({'elevation_deg':el,'slant_range_km':rg,'elevation_rank':ranks(-el),'range_rank':ranks(rg),'elevation_relative':norm(el),'range_inverse_relative':norm(-rg),'azimuth_sin':np.sin(np.radians(az)),'azimuth_cos':np.cos(np.radians(az))})
    for h in (0,25):
        s,c,m,b=decode(d[f'dwell{h}_code']); X[f'dwell{h}_seconds']=s; X[f'dwell{h}_censored']=c; X[f'dwell{h}_missing']=m
        if h==25:X['dwell25_initially_ineligible']=b
    def number(v): return float(v) if pd.notna(v) else np.nan
    heading=number(context['heading_deg']); speed=number(context['causal_speed_mps']); rec=number(context['recorded_speed_mps']); valid=np.isfinite(heading)&np.isfinite(speed)
    angle=np.radians((az-heading+180)%360-180); X['heading_alignment_cos']=np.where(valid,np.cos(angle),np.nan); X['heading_alignment_sin']=np.where(valid,np.sin(angle),np.nan); X['observer_range_rate_proxy_mps']=np.where(valid,-speed*np.cos(np.radians(el))*np.cos(angle),np.nan)
    X['recorded_speed_mps']=rec; X['causal_speed_mps']=speed; X['heading_missing']=not np.isfinite(heading); X['causal_speed_missing']=not np.isfinite(speed); X['recorded_speed_missing']=not np.isfinite(rec)
    if include_history:
        prev=context['previous_observed_norad_id']; present=pd.notna(prev); X['previous_match']=(ids==int(prev)) if present else np.zeros(n,bool); X['previous_unavailable']=not present
    X['tle_age_hours']=z.tle_age_hours.to_numpy(float); X['candidate_count']=n
    cols=FEATURES_GEOMETRY+FEATURES_DWELL+FEATURES_MOBILITY+(FEATURES_HISTORY if include_history else [])+FEATURES_OPTIONAL
    require(list(X.columns)==cols,'Unexpected predictor schema'); require(not np.isinf(X.select_dtypes('number').to_numpy(float)).any(),'Infinite predictor')
    return z[KEY+['norad_id']].assign(source_row_ordinal=r.source_row_ordinal.to_numpy()),X

def iter_choice_sets(root,inventory,group_ids,track='retrospective',threshold=0,age_limit=72,conditional_training=False,include_history=False,verify=True):
    """Explicit group IDs required. Y null for unknown target/coverage failure.
    In evaluation, coverage-failure groups are yielded too (including empty sets).
    Prior-observed identity feature only for explicitly teacher-forced evaluation;
    sequential replay must supply simulated history instead of using this feature.
    """
    require(track in TRACKS and threshold in THRESHOLDS and age_limit in AGES,'Unsupported configuration')
    require(group_ids is not None,'Explicit split or audit group IDs required')
    wanted=set(group_ids); require(len(wanted)>0,'Empty requested group scope')
    targets=read_artifact(root,inventory['artifacts']['target_groups'],verify); ctx=read_artifact(root,inventory['artifacts']['feature_context'],verify).set_index('group_id')
    require(wanted<=set(ctx.index),'Unknown group IDs'); suffix=f'el{threshold}_age{age_limit}'
    targets=targets.loc[targets.orbit_track.eq(track)&targets.group_id.isin(wanted)].copy()
    require(len(targets)==len(wanted) and targets.group_id.is_unique,'Target scope mismatch')
    for part in inventory['parts']:
        g=targets.loc[targets.snapshot_utc.eq(part['snapshot_utc'])].reset_index(drop=True)
        if g.empty:continue
        z=read_artifact(root,part['candidate_artifact'],verify); r=read_artifact(root,part['rank_artifact'],verify); d=read_artifact(root,part['dwell_artifact'],verify)
        require(len(z)==len(r)==len(d) and np.array_equal(r.source_row_ordinal,np.arange(len(z))) and np.array_equal(d.source_row_ordinal,np.arange(len(z))),'Physical alignment mismatch')
        code=pd.Index(g.group_id).get_indexer(z.group_id); chosen=np.flatnonzero((code>=0)&z.orbit_track.eq(track).to_numpy()); order=chosen[np.argsort(code[chosen],kind='stable')]; cnt=np.bincount(code[order],minlength=len(g)); starts=np.cumsum(cnt)-cnt
        for i,row in g.iterrows():
            ix=order[starts[i]:starts[i]+cnt[i]]; info=row.to_dict(); c=ctx.loc[row.group_id].to_dict()
            keys,X=features_for_set(z.iloc[ix],r.iloc[ix],d.iloc[ix],c,threshold,age_limit,include_history)
            count=info['count_'+suffix]; hit=info['hit_'+suffix]; eligible=bool(info['evaluation_eligible']); known=eligible and pd.notna(hit) and bool(hit)
            require(len(keys)==(int(count) if pd.notna(count) else 0),'Reader count mismatch')
            if known:
                y=pd.Series(pd.array(keys.norad_id.eq(int(info['observed_norad_id'])).astype('int8'),dtype='Int8'),name='target'); require(int(y.sum())==1,'Reader positive mismatch')
            else:y=pd.Series(pd.array([None]*len(keys),dtype='Int8'),name='target')
            if conditional_training and not known:continue
            yield keys,X,y,info
        del z,r,d
