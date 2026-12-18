"""Local source indexing and semantic retrieval. No UI dependencies."""
from pathlib import Path
import json
import os
import shutil
import tempfile
import numpy as np

MODELS = ('all-MiniLM-L6-v2', 'all-mpnet-base-v2', 'paraphrase-multilingual-MiniLM-L12-v2')
EXTENSIONS = set('.py .js .ts .jsx .tsx .java .c .cpp .h .hpp .cs .go .rs .rb .php .swift .kt .scala .sh .bash .zsh .ps1 .bat .cmd .lua .pl .r .sql .html .css .scss .sass .vue .svelte .yaml .yml .json .xml .toml .md .txt .ipynb'.split())
EXCLUDED = {'.git', '.idea', '.venv', 'venv', 'env', 'node_modules', '__pycache__', 'faiss_db', 'dist', 'build', 'secrets', 'credentials'}
class Cancelled(Exception): pass

def check_cancel(cancel):
    if cancel(): raise Cancelled()

def collect(root, output, chunk_size=800, overlap=100, cancel=lambda:False, exclude=()):
    root, output = Path(root).resolve(), Path(output).resolve()
    if not root.is_dir(): raise ValueError('Source folder does not exist')
    if not 0 <= overlap < chunk_size: raise ValueError('Invalid chunk size or overlap')
    excluded_paths = {Path(p).resolve() for p in exclude}
    documents, metadata, skipped = [], [], 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        p = Path(parent)
        dirs[:] = sorted(d for d in dirs if d.lower() not in EXCLUDED and not d.startswith('.') and not (p/d).is_symlink() and (p/d).resolve() not in excluded_paths | {output})
        for name in sorted(files):
            check_cancel(cancel)
            f = p/name
            if f.suffix.lower() not in EXTENSIONS or name.startswith('.') or f.is_symlink() or any(x in name.lower() for x in ('secret', 'credential', 'private_key', 'apikey', 'api_key', 'password')): continue
            try:
                if f.stat().st_size > 2_000_000: skipped += 1; continue
                text = f.read_text(encoding='utf-8-sig')
            except (OSError, UnicodeError): skipped += 1; continue
            for start in range(0, len(text), chunk_size-overlap):
                end = min(start+chunk_size, len(text))
                part = text[start:end]
                if part.strip():
                    documents.append(part)
                    metadata.append({'filename': name, 'path': str(f.relative_to(root)), 'start':start, 'end':end})
                if end == len(text): break
    if not documents: raise ValueError('No readable supported source files')
    return documents, metadata, skipped

def normalized(vectors):
    a = np.ascontiguousarray(vectors, dtype=np.float32)
    if a.ndim != 2 or not a.size or not np.isfinite(a).all(): raise ValueError('Invalid embeddings')
    norm = np.linalg.norm(a, axis=1, keepdims=True)
    if np.any(norm <= 0): raise ValueError('Zero-length embedding')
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
    return SentenceTransformer(str(folder),device=device,local_files_only=True,trust_remote_code=False),device

def build(root, output, model_dir, kind='Flat', device='auto', batch=32, cancel=lambda:False, progress=lambda *a:None):
    import faiss
    root,output,model_dir = map(lambda p:Path(p).resolve(),(root,output,model_dir))
    if output.exists(): raise FileExistsError('Choose a new output folder; existing indexes are never overwritten')
    if not 1 <= batch <= 512: raise ValueError('Batch must be 1–512')
    progress('scan',5)
    docs,meta,skipped = collect(root,output,cancel=cancel,exclude=(model_dir,))
    check_cancel(cancel); progress('model',15)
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
        config={'format':2,'model':model_dir.name,'model_path':str(model_dir),'source_root':str(root),'dimension':index.d,'count':len(meta),'metric':'squared_l2_normalized','index_type':kind,'embedding_device':active,'index_gpu_used':gpu,'skipped':skipped}
        (tmp/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
        check_cancel(cancel)
        if output.exists(): raise FileExistsError('Output folder already exists')
        tmp.rename(output)
    finally:
        if tmp.exists(): shutil.rmtree(tmp)
    progress('complete',100)
    return config

def read_database(folder):
    import faiss
    folder=Path(folder)
    config=json.loads((folder/'config.json').read_text(encoding='utf-8'))
    meta=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    if config.get('format') != 2: raise ValueError('Rebuild legacy indexes using this version')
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
    root=Path(root).resolve(); f=(root/relative).resolve()
    if not f.is_relative_to(root) or not f.is_file(): raise ValueError('Source file not available or outside the source directory')
    return f
