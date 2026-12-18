"""Local source indexing and semantic retrieval. No UI dependencies."""
from pathlib import Path, PureWindowsPath, PurePosixPath
import hashlib
import stat
import json
import os
import shutil
import tempfile
import numpy as np

MODELS = ('all-MiniLM-L6-v2', 'all-mpnet-base-v2', 'paraphrase-multilingual-MiniLM-L12-v2')
EXTENSIONS = set('.py .js .ts .jsx .tsx .java .c .cpp .h .hpp .cs .go .rs .rb .php .swift .kt .scala .sh .bash .zsh .ps1 .bat .cmd .lua .pl .r .sql .html .css .scss .sass .vue .svelte .yaml .yml .json .xml .toml .md .txt .ipynb'.split())
EXCLUDED = {'.git', '.idea', '.venv', 'venv', 'env', 'node_modules', '__pycache__', 'faiss_db', 'dist', 'build', 'secrets', 'credentials', 'library', 'temp', 'obj', 'logs', 'usersettings'}
class Cancelled(Exception): pass

def check_cancel(cancel):
    if cancel(): raise Cancelled()

def reparse_or_link(path):
    try:
        info = path.lstat()
        return path.is_symlink() or bool(getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))
    except OSError:
        return True

def relative_parts(relative):
    if not isinstance(relative, str) or not relative.strip() or '\x00' in relative:
        raise ValueError('Invalid relative source path')
    win = PureWindowsPath(relative)
    pos = PurePosixPath(relative.replace('\\','/'))
    if win.drive or win.root or pos.is_absolute() or '..' in pos.parts or not pos.parts:
        raise ValueError('Invalid relative source path')
    return pos.parts

def collect(root, output, chunk_size=800, overlap=100, cancel=lambda:False, exclude=()):
    root, output = Path(root).resolve(), Path(output).resolve()
    if not root.is_dir(): raise ValueError('Source folder does not exist')
    if not 0 <= overlap < chunk_size: raise ValueError('Invalid chunk size or overlap')
    excluded_paths = {Path(p).resolve() for p in exclude}
    if root in excluded_paths: raise ValueError('Source folder must differ from the model folder')
    documents, metadata, skipped = [], [], 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        p = Path(parent)
        dirs[:] = sorted(d for d in dirs if d.lower() not in EXCLUDED and not d.startswith('.') and not reparse_or_link(p/d) and (p/d).resolve().is_relative_to(root) and (p/d).resolve() not in excluded_paths | {output})
        for name in sorted(files):
            check_cancel(cancel)
            f = p/name
            if f.suffix.lower() not in EXTENSIONS or name.startswith('.') or reparse_or_link(f) or not f.resolve().is_relative_to(root) or any(x in name.lower() for x in ('secret', 'credential', 'private_key', 'apikey', 'api_key', 'password')): continue
            try:
                if f.stat().st_size > 2_000_000: skipped += 1; continue
                text = f.read_text(encoding='utf-8-sig')
            except (OSError, UnicodeError): skipped += 1; continue
            for start in range(0, len(text), chunk_size-overlap):
                end = min(start+chunk_size, len(text))
                part = text[start:end]
                if part.strip():
                    documents.append(part)
                    metadata.append({'filename': name, 'path': f.relative_to(root).as_posix(), 'start':start, 'end':end})
                if end == len(text): break
    if not documents: raise ValueError('No readable supported source files')
    return documents, metadata, skipped

def normalized(vectors):
    a = np.ascontiguousarray(vectors, dtype=np.float32)
    if a.ndim != 2 or not a.size or not np.isfinite(a).all(): raise ValueError('Invalid embeddings')
    norm = np.linalg.norm(a, axis=1, keepdims=True)
    if not np.isfinite(norm).all() or np.any(norm <= 0): raise ValueError('Zero-length embedding')
    return np.ascontiguousarray(a/norm, dtype=np.float32)

def make_index(vectors, kind='Flat', gpu=False):
    import faiss
    n,d = vectors.shape
    if kind == 'Flat': index = faiss.IndexFlatL2(d)
    elif kind == 'IVF':
        nlist = max(1, min(100,n//39))
        index = faiss.IndexIVFFlat(faiss.IndexFlatL2(d), d, nlist, faiss.METRIC_L2)
        index.train(vectors)
        index.nprobe = min(nlist, 8)
    elif kind == 'HNSW': index = faiss.IndexHNSWFlat(d,32); index.hnsw.efSearch = 64
    else: raise ValueError('Unsupported index type')
    used_gpu = False
    if gpu and kind != 'HNSW' and hasattr(faiss,'StandardGpuResources'):
        try:
            resources = faiss.StandardGpuResources()
            gpu_index = faiss.index_cpu_to_gpu(resources,0,index)
            gpu_index.add(vectors)
            index = faiss.index_gpu_to_cpu(gpu_index)
            used_gpu = True
        except (RuntimeError, AttributeError): index.add(vectors)
    else: index.add(vectors)
    return index, used_gpu

def load_model(model_dir, device='auto'):
    import torch
    from sentence_transformers import SentenceTransformer
    folder = Path(model_dir).resolve()
    if not folder.is_dir(): raise ValueError('Select a local Sentence Transformers model folder')
    device = ('cuda' if torch.cuda.is_available() else 'cpu') if device == 'auto' else device
    if device not in ('cpu','cuda'): raise ValueError('Unsupported embedding device')
    if device == 'cuda' and not torch.cuda.is_available(): raise ValueError('CUDA is unavailable; choose CPU or Auto')
    return SentenceTransformer(str(folder),device=device,local_files_only=True,trust_remote_code=False),device

def fingerprint_model(model_dir, cancel=lambda:False):
    # Content identity for visible model files, independent of the absolute folder path.
    folder = Path(model_dir).resolve()
    if not folder.is_dir(): raise ValueError('Select a local Sentence Transformers model folder')
    files = []
    for parent, dirs, names in os.walk(folder, followlinks=False):
        base = Path(parent)
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d != '__pycache__')
        if any(reparse_or_link(base/d) for d in dirs): raise ValueError('Model folder contains a linked directory')
        for name in sorted(names):
            if name.startswith('.') or name.endswith(('.pyc','.lock')): continue
            path = base/name
            if not path.is_file(): raise ValueError('Model folder contains an unreadable file')
            files.append(path)
    if not files: raise ValueError('Model folder contains no files')
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda x:x.relative_to(folder).as_posix()):
        check_cancel(cancel)
        rel = path.relative_to(folder).as_posix().encode('utf-8')
        content = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):
                check_cancel(cancel); content.update(chunk)
        digest.update(len(rel).to_bytes(8,'big'));digest.update(rel);digest.update(content.digest())
    return digest.hexdigest()

def verify_model_identity(config, model_dir, cancel=lambda:False):
    expected = config.get('model_fingerprint')
    if expected is None: return False
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in '0123456789abcdef' for c in expected):
        raise ValueError('Invalid model fingerprint')
    if fingerprint_model(model_dir,cancel)!=expected:
        raise ValueError('Model files differ from the indexed model; select the correct model or rebuild')
    return True

def publish_staged(staged, output):
    # Reserve a new directory exclusively; publish config last as the ready marker.
    output.mkdir()
    created=[]
    try:
        for name in ('index.faiss','metadata.json','config.json'):
            target=output/name
            with (staged/name).open('rb') as source, target.open('xb') as dest:
                created.append(target)
                shutil.copyfileobj(source,dest,1024*1024)
    except BaseException:
        for path in reversed(created):
            try:path.unlink()
            except OSError:pass
        try:output.rmdir()
        except OSError:pass
        raise

def build(root, output, model_dir, kind='Flat', device='auto', batch=32, cancel=lambda:False, progress=lambda *a:None):
    import faiss
    root,output,model_dir = map(lambda p:Path(p).resolve(),(root,output,model_dir))
    if output.exists(): raise FileExistsError('Choose a new output folder; existing indexes are never overwritten')
    if not 1 <= batch <= 512: raise ValueError('Batch must be 1–512')
    progress('scan',5)
    docs,meta,skipped = collect(root,output,cancel=cancel,exclude=(model_dir,))
    check_cancel(cancel); progress('model',15)
    fingerprint = fingerprint_model(model_dir,cancel)
    model,active = load_model(model_dir,device)
    vectors=[]
    for i in range(0,len(docs),batch):
        check_cancel(cancel)
        vectors.append(normalized(model.encode(docs[i:i+batch], batch_size=batch,show_progress_bar=False,convert_to_numpy=True)))
        progress('embed',20+int(55*min(i+batch,len(docs))/len(docs)))
    check_cancel(cancel); progress('index',80)
    index,gpu = make_index(np.concatenate(vectors),kind,active=='cuda')
    check_cancel(cancel); progress('save',90)
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='.faiss-build-',dir=output.parent))
    try:
        faiss.write_index(index,str(tmp/'index.faiss'))
        (tmp/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
        config={'format':2,'model':model_dir.name,'model_path':str(model_dir),'source_root':str(root),'dimension':index.d,'count':len(meta),'metric':'squared_l2_normalized','index_type':kind,'embedding_device':active,'index_gpu_used':gpu,'skipped':skipped,'model_fingerprint':fingerprint}
        (tmp/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
        check_cancel(cancel)
        try: publish_staged(tmp,output)
        except FileExistsError as e: raise FileExistsError('Output folder already exists') from e
    finally:
        if tmp.exists(): shutil.rmtree(tmp)
    progress('complete',100)
    return config

def validate_metadata(config,meta):
    if not isinstance(config,dict) or config.get('format') != 2:
        raise ValueError('Rebuild legacy indexes using this version')
    if (config.get('metric')!='squared_l2_normalized' or type(config.get('count')) is not int
            or type(config.get('dimension')) is not int or config['count']<=0 or config['dimension']<=0
            or not isinstance(meta,list) or len(meta)!=config['count']
            or not isinstance(config.get('model_path'),str) or not config['model_path']
            or not isinstance(config.get('source_root'),str) or not config['source_root']):
        raise ValueError('Index and metadata do not match')
    for row in meta:
        if not isinstance(row,dict): raise ValueError('Invalid index metadata row')
        parts=relative_parts(row.get('path'))
        if (row.get('filename')!=parts[-1] or type(row.get('start')) is not int or type(row.get('end')) is not int
                or row['start']<0 or row['end']<=row['start']):
            raise ValueError('Invalid index metadata row')

def read_database(folder):
    import faiss
    folder=Path(folder)
    config=json.loads((folder/'config.json').read_text(encoding='utf-8'))
    meta=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    validate_metadata(config,meta)
    # FAISS binaries are trusted local input only; native deserialization is not a sandbox.
    index=faiss.read_index(str(folder/'index.faiss'))
    if config.get('metric')!='squared_l2_normalized' or index.metric_type != faiss.METRIC_L2 or index.ntotal != len(meta) or index.ntotal != config['count'] or index.d != config['dimension']:
        raise ValueError('Index and metadata do not match')
    return config,meta,index

def result_rows(meta,ids,distances):
    rows=[]
    for idx,distance in zip(ids,distances):
        idx=int(idx)
        if not 0 <= idx < len(meta) or not np.isfinite(distance): continue
        # For unit vectors: squared Euclidean distance = 2 - 2*cosine.
        rows.append((idx,meta[idx],float(np.clip(1-float(distance)/2,-1,1))))
    return rows

def search(index,meta,model,query,k):
    if not query.strip() or not 1<=k<=100: raise ValueError('Enter a query and choose 1–100 results')
    q=normalized(model.encode([query],convert_to_numpy=True,show_progress_bar=False))
    if q.shape[1] != index.d: raise ValueError('Model dimension differs from index')
    distances,ids=index.search(q,min(k,index.ntotal))
    return result_rows(meta,ids[0],distances[0])

def source_file(root,relative):
    root=Path(root).resolve(); f=root.joinpath(*relative_parts(relative)).resolve()
    if not f.is_relative_to(root) or not f.is_file(): raise ValueError('Source file not available or outside the source directory')
    return f
