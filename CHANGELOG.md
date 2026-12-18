# v1.0.1 — Model identity, bilingual reliability and safer indexing

- Persist only the selected language; improve Persian result-table direction, localized application errors and Windows font choice.
- Invalidate previously loaded indexes when the model, database or device changes; lock editable fields during work.
- Add model-file SHA-256 identity checks for new format-2 databases; warn on legacy databases without fingerprints.
- Validate metadata and portable relative paths before native FAISS loading; exclude Unity generated folders and linked paths.
- Reserve a new output directory exclusively and write the completion marker last.
- Add safety and UI regression tests and an updated bilingual screenshot capture tool.
- Full model inference, CUDA and Windows verification remain pending until the local publisher runs.

# v1.0.0 — First bilingual public edition

- Consolidate the original builder and search GUIs into one bilingual application; preserve original launchers.
- Correct squared-L2 similarity calculation and metadata mapping.
- Add chunking, local model selection, batch progress, safe new-directory publishing and cancellation.
- Add documentation, actual interface screenshots with synthetic preview data, and automated core/GUI/integration tests.
- Rebuild previous index formats. Full model/CUDA/Windows validation remains pending.
