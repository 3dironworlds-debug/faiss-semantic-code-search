# FAISS Semantic Code Search

[فارسی](README.fa.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md)

![Project banner](assets/social-preview.png)

A bilingual, local-first desktop toolkit for turning source files and text documents into searchable vector indexes. Built for developers who want to locate relevant code by meaning rather than exact keywords. It can serve as a retrieval component for a future RAG pipeline; it is not an end-to-end RAG chatbot.

## About the creator & AI-assisted development

**Iron Crow — Unity Game Developer & AI-Assisted Project Engineer**

My primary specialization is game development in Unity. I engineered this project: its concept, functional requirements, workflows, roadmap and overall direction. Coding and implementation were carried out with the assistance of OpenAI's GPT models (ChatGPT), under my direction. All projects in my GitHub portfolio are AI-assisted creations.

**Project engineering & direction:** Iron Crow · **Coding & implementation assistance:** OpenAI GPT / ChatGPT

## Actual interface screenshots

![English semantic search](assets/search-en.png)

![English index builder](assets/builder-en.png)

[Persian builder](assets/builder-fa.png) · [Persian search](assets/search-fa.png) · [Bilingual gallery](assets/SCREENSHOTS.md)

Example paths and scores are synthetic preview data, not results of a live model. The publishing tool refreshes the actual Tkinter screenshots before upload.

## Features

- English and Persian screens with a language switch, right-aligned Persian layout and right-to-left result columns; only the language preference is saved locally, not queries or private paths.
- Scan supported programming and text extensions (including C#, Python, JavaScript, Markdown and JSON), avoiding common dependency folders, Unity generated folders (Library, Temp, Logs, obj and UserSettings), linked paths and hidden files.
- Overlapping 800-character chunks (100-character overlap), with relative source paths and character offsets.
- Local Sentence Transformers models: all-MiniLM-L6-v2, all-mpnet-base-v2, and paraphrase-multilingual-MiniLM-L12-v2 are suggested options. The model files are **not** included.
- CPU or CUDA embedding generation; Flat, IVF and HNSW FAISS indexes. Optional GPU FAISS indexing for Flat/IVF only if a compatible FAISS GPU distribution is already installed. The default dependency is CPU FAISS.
- Background worker with queued UI updates, batch cancellation, staged output with exclusive destination creation and no overwrite. New indexes record a SHA-256 content fingerprint of visible model files; changing the selected index/model/device invalidates the previously loaded data.
- Exact result-to-file mapping, cosine similarity from normalized squared L2 distances, and reveal-source-file action.

## Getting started (Windows)

Install Python 3.11 or 3.12 with Tcl/Tk. From the repository folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --lang en
```

On Linux, install the distribution's Tk package (e.g. `python3-tk`) and optionally `libfribidi0` for static Persian label shaping. Use `python3 -m venv .venv` and `.venv/bin/python` instead. For CUDA embeddings, install the appropriate CUDA-enabled PyTorch wheel following [PyTorch's installation guide](https://pytorch.org/get-started/locally/). The app does not install drivers or select a CUDA wheel itself.

Obtain a trusted Sentence Transformers model folder separately (for example [multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)). Download all required model/tokenizer files in advance; the application loads local files only and disables remote custom code. Verify the model's license. Select the model directory in the app, rather than the parent cache directory.

1. Select a source folder containing files you are allowed to index. Select a **new** output directory and a local model folder. Choose Flat for exact search, IVF or HNSW for approximate search, and CPU or CUDA as appropriate. Click **Build database**.
2. Switch to **Search index**. Select the trusted index folder and the **exact same model files** used when building (a moved copy is permitted; newly built indexes compare the model content fingerprint; older format-2 indexes display a warning and remain readable, but rebuild is recommended). Click **Load index**.
3. Enter a search query, choose 1–100 results and click Search. Double-click to reveal the source file. One file may appear multiple times because each result represents a chunk. Scores are cosine similarities in [-1, 1], not probabilities or confidence levels.

Original launch names remain usable: `python FAISS-Database-Builder.py --lang fa` and `python search.py --lang en`. A language switch is available in both modes. Choose a new output folder and rebuild older databases; format 2 does not silently reinterpret legacy indexes.

## Testing & limitations

```shell
python -m unittest discover -s tests -v
```

v1.0.1 preparation checks: 18 tests passed, including 2 actual FAISS integration tests with synthetic embeddings (FAISS 1.16.1); 5 Tkinter tests were skipped because the preparation environment lacked a usable display. The Windows publisher runs all 23 tests and captures the real interface before pushing. CI is configured to test FAISS and the UI. Live Sentence Transformers embedding, CUDA, Windows display and large-corpus performance have not been validated. The screenshot utility uses synthetic rows explicitly marked as preview data (`pip install pillow`, then `python capture_screenshots.py` on a desktop).

Chunking is character-based, not token-aware; model token limits may still truncate a chunk. Files larger than 2 MB and undecodable UTF-8 files are skipped. Chunk text and embeddings are held in memory during building; no scalability benchmark is claimed. Persian text entry and native dialogs depend on platform Tk bidirectional support; library error details may remain in English. Search quality depends on the embedding model, language and corpus. No online LLM, chatbot, or code-generation engine is bundled.

## License

Released under the [MIT License](LICENSE).
