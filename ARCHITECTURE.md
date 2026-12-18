# Architecture

`app.py` provides two Tkinter views. Workers capture their input on the UI thread and send progress or result objects through a queue. Tk widgets are updated by the main event loop. `core.py` is independent of Tk: source scanning → overlapping character chunks → local Sentence Transformer embeddings → L2-normalized vectors → FAISS index → a staged database directory. Search loads a trusted index, checks its metadata count, dimension and metric, encodes the query, and maps returned vector IDs directly to metadata. `rtl.py` shapes static labels on Linux using system FriBidi where available, without changing logical query text.

Database format 2: `index.faiss`, `metadata.json` (filename, relative path, start/end character offsets), `config.json` (model path, source root, dimension, count, metric, index type and device). Existing directories are not overwritten. The index binary is native FAISS serialization, not a secure interchange format. It is saved in CPU form. Users must supply exactly the same embedding model at search time. Rebuild after source/model changes.

Normalized vectors satisfy squared L2 = 2 − 2 cosine; result score = 1 − squared L2/2. Flat is exact; IVF and HNSW trade retrieval recall for speed. IVF training and nprobe are set conservatively for small corpora; GPU FAISS is optional, HNSW stays CPU. CUDA embedding acceleration and GPU index construction are independent. Cancellation is cooperative between batches or before publication, not instantaneous during native model/index work.

Future work: token-aware chunking, model fingerprint verification, incremental indexing, corpus benchmarking, document previews, and integration with a RAG generator. These are not current features.
