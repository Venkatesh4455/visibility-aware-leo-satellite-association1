"""VA-LEO v1.0: persistent, single-writer checkpoint and recovery utilities."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, uuid, random
from pathlib import Path
from datetime import datetime, timezone
import importlib.metadata as md

VERSION = '1.0'
GB = 10**9
GIB = 2**30
CAP = 4_500_000_000
RESERVE = 1_220_000_000
CONFIG = '01_Configuration/cell_06_master_configuration.json'
PLAN = '00_Master_Plan/VA_LEO_Master_Plan_v1.0.json'
POLICY = '01_Configuration/cell_05_resource_policy.json'
REQ = '02_Environment/cell_03_requirements_verified.txt'
MODULE = '23_Checkpoints/va_leo_recovery_v1.py'
ANCHORS = {
    '22_Validation/cell_02_directory_validation.json':'267ab807e5019130db4df2aa8ed62fb47c168dce23e5eda496f2e73a14e06309',
    REQ:'6005cb95cb03cadcb27b9d1f07ca82e63d708a45f7edd7965e7f7ea6a0666b23',
    '02_Environment/cell_03_dependencies.json':'9ff7bba31c6ef07dd438fd5ea9eb2eff7999bad181b63b39d86280f8c024d09f',
    '02_Environment/cell_04_environment.json':'453fc2764cdda9e934158e20bfa3c6f35c72395522176ed24a74f8a6f804d92a',
    '02_Environment/cell_04_installed_distributions.txt':'365d0e71752e122645de18e474d4b7e711f0246ab7d90697d30bb4bcdc108ae9',
    '02_Environment/cell_04_sha256.json':'d679df6ae047946f94698b31ec672c4ba1cbed15cfdafb653b78a194dddb33d9',
    '02_Environment/cell_05_resource_validation.json':'f87a1e8049270b4b5dbe5a1d68bfed9143b509c0560928637140ba9337a9e6d0',
    POLICY:'2a41508059586342efb4c387516fe5e594448a41b333899d1a7d3128b84931cc',
    '02_Environment/cell_05_sha256.json':'4c04dbdb3180dbf427d032db2fe70e39c1efca1c4d3c2001ed80758278f230dd',
    CONFIG:'51b8380b899a1bc94dd441299946152dc4fc1ad39ffcadb5f4b351930c5afefc',
    PLAN:'54c3cdb1182db8463f1ff77776939704def2d691929d2552c06a29988d45299b',
    '22_Validation/cell_06_configuration_validation.json':'728cc98295f562059228a84ca1996f4419ba59538b8fc41b3f2ea2c5e6739122',
    '22_Validation/cell_06_sha256.json':'84d9fd27f3e74da8bfe742d2ba0e9f94071b8d1f5cbabe24db9d16b09ed5422e',
}

def utc(): return datetime.now(timezone.utc).isoformat()
def require(ok, msg):
    if not ok: raise RuntimeError(msg)
def encoded(obj): return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+'\n').encode('utf-8')
def sha_bytes(data): return hashlib.sha256(data).hexdigest()
def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024), b''): h.update(block)
    return h.hexdigest()
def safe_path(root, relative):
    root=Path(root).absolute(); rel=Path(relative)
    require(not rel.is_absolute() and rel.parts and '..' not in rel.parts, 'Unsafe project path: '+str(relative))
    p=root/rel
    require(not root.is_symlink(), 'Symlink project root rejected.')
    for q in [p,*p.parents]:
        if q==root: break
        require(not q.is_symlink(), 'Symlink project path rejected: '+str(q))
    require(p.resolve().is_relative_to(root.resolve()), 'Path outside project root.')
    return p

def tree_size(root):
    total=count=0
    def onerror(exc): raise exc
    for base, dirs, files in os.walk(root, followlinks=False,onerror=onerror):
        dirs[:]=[n for n in dirs if not (Path(base)/n).is_symlink()]
        for name in files:
            p=Path(base)/name
            if not p.is_symlink(): total+=p.stat().st_size; count+=1
    return total,count

def account_free_bytes():
    """Read account quota; authentication may prompt; do not persist identity/tokens."""
    from google.colab import auth
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    auth.authenticate_user()
    credentials,_=google.auth.default(scopes=['https://www.googleapis.com/auth/drive.metadata.readonly'])
    with AuthorizedSession(credentials) as session:
        r=session.get('https://www.googleapis.com/drive/v3/about',params={'fields':'storageQuota(limit,usage)'},timeout=30)
        require(r.status_code==200,'Drive quota API HTTP '+str(r.status_code))
        q=r.json()['storageQuota']
    limit,used=int(q['limit']),int(q['usage'])
    require(limit>0 and used>=0,'Invalid Drive quota values.')
    return max(0,limit-used)

def storage_guard(root, extra_bytes, *, bulk=False, quota_provider=None):
    """Count full staging copy (including replacements); fresh API for bulk. Single writer only."""
    root=Path(root); extra_bytes=int(extra_bytes)
    require(extra_bytes>=0,'Negative write size.')
    used,count=tree_size(root); mount=shutil.disk_usage(root).free
    api=None
    if bulk:
        api=int((quota_provider or account_free_bytes)())
        require(api>=0,'Invalid API free bytes.')
        require(abs(api-mount)<=max(750_000_000,0.20*max(api,mount)), 'Account quota and mount disagree; verify same account before bulk persistence.')
    free=min(mount,api) if api is not None else mount
    # Small metadata writes use the live mount, not an authoritative account quota.
    require(used+extra_bytes<=CAP,'Project storage cap would be exceeded.')
    require(free-extra_bytes>=RESERVE,'Drive free-space reserve would be violated.')
    return {'project_bytes':used,'files':count,'mount_free_bytes':mount,'account_free_bytes':api,'requested_bytes':extra_bytes,'additional_headroom_bytes':max(0,min(CAP-used,free-RESERVE)),'quota_basis':'live account API and mount' if bulk else 'live mount only; small metadata write','same_account_identity_independently_verified':False}

def _atomic(root, relative, writer, size, expected_hash, *, bulk, immutable=False, guard=None):
    root=Path(root); dst=safe_path(root,relative)
    require(dst.parent.is_dir(),'Destination parent missing: '+str(dst.parent))
    if dst.exists():
        require(dst.is_file(),'Destination is not a file.')
        if sha256(dst)==expected_hash: return expected_hash
        require(not immutable,'Immutable file conflict: '+str(relative))
    (guard or storage_guard)(root,size,bulk=bulk)
    fd,tmp=tempfile.mkstemp(prefix='.va_leo_',suffix='.partial',dir=dst.parent)
    tmp=Path(tmp)
    try:
        with os.fdopen(fd,'wb') as f:
            writer(f); f.flush(); os.fsync(f.fileno())
        require(tmp.stat().st_size==size and sha256(tmp)==expected_hash,'Staging verification failed.')
        os.replace(tmp,dst)
        require(sha256(dst)==expected_hash,'Persistent read-back failed: '+str(relative))
        return expected_hash
    finally:
        if tmp.exists(): tmp.unlink()

def write_metadata(root, relative, data, *, immutable=False, guard=None):
    if not isinstance(data,bytes): data=encoded(data)
    require(len(data)<=2_000_000,'Metadata exceeds 2 MB; use persist_file with quota check.')
    return _atomic(root,relative,lambda f:f.write(data),len(data),sha_bytes(data),bulk=False,immutable=immutable,guard=guard)

def persist_file(root, relative, local_file, *, immutable=True, guard=None):
    """Persist a completed local artifact; never publish a partially copied output."""
    local_file=Path(local_file); n=local_file.stat().st_size; h=sha256(local_file)
    def copy(f):
        with local_file.open('rb') as src: shutil.copyfileobj(src,f,4*1024*1024)
    return _atomic(root,relative,copy,n,h,bulk=True,immutable=immutable,guard=guard)

def read_json(root, rel): return json.loads(safe_path(root,rel).read_text(encoding='utf-8'))
def verify_hashes(root, entries):
    require(isinstance(entries,dict) and bool(entries),'Empty or invalid evidence mapping.')
    for name,h in entries.items():
        require(isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h),'Invalid expected SHA-256.')
        p=safe_path(root,name)
        require(p.is_file() and sha256(p)==h,'Missing or changed evidence: '+name)
    return True

def snapshot(root, names): return {str(n):sha256(safe_path(root,n)) for n in sorted(set(names))}

def verify_foundation(root):
    verify_hashes(root,ANCHORS)
    conf=read_json(root,CONFIG); policy=read_json(root,POLICY)
    require(conf['project']=='VA-LEO' and conf['plan_version']==VERSION,'Configuration identity mismatch.')
    require(policy['drive_max_project_bytes']==CAP and policy['drive_reserve_bytes']==RESERVE,'Resource policy mismatch.')
    require(conf['environment_reference']['requirements_sha256']==ANCHORS[REQ],'Manifest reference mismatch.')
    for rel in ['02_Environment/cell_05_sha256.json','22_Validation/cell_06_sha256.json']:
        verify_hashes(root,read_json(root,rel))
    verify_hashes(root,{'02_Environment/'+k:v for k,v in read_json(root,'02_Environment/cell_04_sha256.json').items()})
    return conf

def run(args, timeout=300):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=timeout)
    return {'returncode':p.returncode,'output':p.stdout.strip()}
def version(name):
    try: return md.version(name)
    except md.PackageNotFoundError: return None

def restore_environment(root, *, repair=False):
    """Recheck direct pins, optionally repair exact versions; fresh-process imports, no blanket upgrade."""
    conf=verify_foundation(root); expected=dict(conf['environment_reference']['direct_packages']); expected['jedi']=conf['environment_reference']['jedi']
    require(len(expected)==21,'Unexpected pinned package count.')
    # Python minor version changes can break binary wheels; stop rather than silently changing the experiment.
    require(sys.version_info[:2]==(3,13),'Python major/minor differs from validated environment (3.13).')
    drift={n:{'actual':version(n),'expected':v} for n,v in expected.items() if version(n)!=v}
    repairs=[]
    if drift and repair:
        args=[sys.executable,'-m','pip','install','--disable-pip-version-check','--no-cache-dir','-c',str(safe_path(root,REQ))]+[n+'=='+expected[n] for n in drift]
        r=run(args,timeout=900); repairs.append(r)
        require(r['returncode']==0,'Pinned environment restore failed: '+r['output'][-2000:])
    require(all(version(n)==v for n,v in expected.items()),'Pinned dependency mismatch: '+str(drift))
    git=run(['git','--version']) if shutil.which('git') else {'returncode':1,'output':'git missing'}
    lfs=run(['git','lfs','version']) if git['returncode']==0 else {'returncode':1,'output':'Git LFS unavailable'}
    if lfs['returncode'] and repair and git['returncode']==0 and shutil.which('apt-get'):
        r=run(['apt-get','update'],timeout=300); repairs.append(r)
        require(r['returncode']==0,'Git LFS package index refresh failed.')
        r=run(['apt-get','install','-y','git-lfs'],timeout=300); repairs.append(r)
        require(r['returncode']==0,'Git LFS restoration failed.')
        lfs=run(['git','lfs','version'])
    require(git['returncode']==0 and lfs['returncode']==0,'Git/Git LFS unavailable.')
    modules={'scikit-learn':'sklearn','scikit-posthocs':'scikit_posthocs'}
    seed=int(conf['primary_seed']); os.environ['PYTHONHASHSEED']=str(seed)
    for n in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS','BLIS_NUM_THREADS'): os.environ[n]='1'
    random.seed(seed)
    p=run([sys.executable,'-c','import importlib,json,sys; [importlib.import_module(n) for n in json.loads(sys.argv[1])]; print("IMPORTS_OK")',json.dumps([modules.get(n,n) for n in expected])])
    require(p['returncode']==0 and 'IMPORTS_OK' in p['output'].splitlines(),'Fresh imports failed: '+p['output'][-1500:])
    check=run([sys.executable,'-m','pip','check'])
    # A fresh worker must be used after any dependency repair; in-memory modules can be stale.
    if not drift:
        import numpy as np
        from threadpoolctl import threadpool_limits
        global _THREAD_LIMIT
        _THREAD_LIMIT=threadpool_limits(limits=1); np.random.seed(seed)
    return {'status':'WARNING' if check['returncode'] else 'PASS','versions':expected,'initial_drift':drift,'repair_count':len(repairs),'fresh_imports':'PASS','pip_check':check,'git':git['output'],'git_lfs':lfs['output'],'python':sys.version.split()[0],'fresh_worker_required':bool(drift),'pythonhashseed_child_process_only':True,'max_workers':min(2,os.cpu_count() or 1)}

class CheckpointStore:
    """Hash-bound records, independent batch checkpoints, no skip without full validation.
    One active writer per project; records commit last. Atomic replacement is best-effort
    on Drive's mounted filesystem, not a guarantee of remote crash durability.
    """
    def __init__(self,root,config_hash,module_hash,*,guard=None):
        self.root=Path(root); self.config_hash=config_hash; self.module_hash=module_hash; self.guard=guard
    @staticmethod
    def cell_id(cell):
        i=int(cell); require(1<=i<=64,'Invalid cell number.'); return f'CELL_{i:03d}'
    def rel(self,cell,batch=None):
        cid=self.cell_id(cell)
        if batch is None: return f'23_Checkpoints/{cid}.json'
        require(isinstance(batch,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',batch),'Invalid batch identifier.')
        return f'23_Checkpoints/{cid}__batch_{batch}.json'
    def fingerprint(self,inputs,parameters):
        return sha_bytes(encoded({'configuration_sha256':self.config_hash,'recovery_module_sha256':self.module_hash,'inputs':inputs,'parameters':parameters}))
    def commit(self,cell,*,inputs,outputs,parameters,batch=None,status='PASS',warnings=None,details=None,elapsed_seconds=None,required_batches=()):
        require(status in ('PASS','WARNING','FAIL','RUNNING','NOT_APPLICABLE'),'Invalid checkpoint status.')
        warnings=list(warnings or []); required_batches=list(required_batches)
        require(status!='WARNING' or bool(warnings),'Warning record requires details.')
        require(status not in ('PASS','WARNING') or bool(outputs),'Successful checkpoint requires persistent outputs.')
        if inputs: verify_hashes(self.root,inputs)
        if outputs: verify_hashes(self.root,outputs)
        require(not(set(inputs)&set(outputs)),'Inputs and outputs must be distinct immutable artifacts.')
        require(not required_batches or batch is None,'Batch checkpoint cannot contain child batches.')
        require(len(required_batches)==len(set(required_batches)),'Duplicate required batch IDs.')
        batch_records={}
        for b in required_batches:
            rel=self.rel(cell,b)
            valid=self.inspect(cell,batch=b,allow_warning=False)
            require(valid['valid'],'Required batch not verified: '+b+'; '+valid['reason'])
            batch_records[rel]=sha256(safe_path(self.root,rel))
        payload={'schema_version':VERSION,'project':'VA-LEO','cell_id':self.cell_id(cell),'batch_id':batch,'status':status,'warnings':warnings,'completed_utc':utc(),'elapsed_seconds':elapsed_seconds,'config_sha256':self.config_hash,'module_sha256':self.module_hash,'inputs':inputs,'outputs':outputs,'parameters':parameters,'fingerprint':self.fingerprint(inputs,parameters),'required_batch_records':batch_records,'details':details or {}}
        rel=self.rel(cell,batch)
        require(rel not in inputs and rel not in outputs,'Self-referential checkpoint.')
        envelope={'payload':payload,'payload_sha256':sha_bytes(encoded(payload))}
        return write_metadata(self.root,rel,envelope,guard=self.guard)
    def inspect(self,cell,*,batch=None,inputs=None,parameters=None,allow_warning=False):
        try:
            rel=self.rel(cell,batch); env=read_json(self.root,rel); p=env['payload']
            require(sha_bytes(encoded(p))==env['payload_sha256'],'Checkpoint payload digest mismatch.')
            require((p['schema_version'],p['project'],p['cell_id'],p['batch_id'])==(VERSION,'VA-LEO',self.cell_id(cell),batch),'Checkpoint identity mismatch.')
            require(p['config_sha256']==self.config_hash and p['module_sha256']==self.module_hash,'Configuration or recovery module changed.')
            require(p['fingerprint']==self.fingerprint(p['inputs'],p['parameters']),'Checkpoint fingerprint mismatch.')
            require(p['status']=='PASS' or (allow_warning and p['status']=='WARNING'),'Checkpoint not reusable: '+p['status'])
            require(bool(p['outputs']),'No persistent output evidence.')
            if inputs is not None: require(inputs==p['inputs'],'Requested inputs changed.')
            if parameters is not None: require(parameters==p['parameters'],'Requested parameters changed.')
            if p['inputs']: verify_hashes(self.root,p['inputs'])
            verify_hashes(self.root,p['outputs'])
            if p['required_batch_records']:
                verify_hashes(self.root,p['required_batch_records'])
                for name in p['required_batch_records']:
                    b=Path(name).stem.split('__batch_',1)[1]
                    child=self.inspect(cell,batch=b)
                    require(child['valid'],'Child batch invalid: '+b)
            return {'valid':True,'reason':'Verified','record':p}
        except Exception as e: return {'valid':False,'reason':str(e),'record':None}
    def reusable(self,cell,*,inputs,parameters,batch=None,allow_warning=False):
        # Explicit expected inputs and parameters are required to skip scientific work.
        return self.inspect(cell,batch=batch,inputs=inputs,parameters=parameters,allow_warning=allow_warning)['valid']
    def pending_batches(self,cell,batches,*,inputs_by_batch,parameters_by_batch):
        return [b for b in batches if not self.reusable(cell,batch=b,inputs=inputs_by_batch[b],parameters=parameters_by_batch[b])]
    def log(self,cell,event,details=None):
        # Immutable event files avoid fragile append operations or concurrent line interleaving.
        rel=f'24_Logs/{self.cell_id(cell)}_{uuid.uuid4().hex}.json'
        return write_metadata(self.root,rel,{'project':'VA-LEO','cell_id':self.cell_id(cell),'utc':utc(),'event':event,'details':details or {}},immutable=True,guard=self.guard)
    def progress(self):
        # Historical cell 1 is user-reported; no fabricated machine checkpoint.
        result={1:'USER_REPORTED_PASS'}
        for i in range(2,65):
            p=safe_path(self.root,self.rel(i))
            if p.exists():
                r=self.inspect(i,allow_warning=True); result[i]=r['record']['status'] if r['valid'] else 'NOT_REUSABLE'
        return result
