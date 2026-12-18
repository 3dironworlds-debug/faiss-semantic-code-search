# Security and privacy

- Only open FAISS binaries from sources you trust: FAISS native deserialization does not validate all malicious inputs. The UI explicitly prompts before loading. No sandbox is provided.
- Models are loaded locally with `trust_remote_code=False`; model artifacts still need to come from trusted sources. No bundled models, index or private corpus.
- New builds record a SHA-256 model-folder fingerprint and check it before search. This prevents accidental model mismatch; it does not establish model trust or integrity against a maliciously altered index. Older indexes display an unverified-model warning.
- Source paths and embeddings can reveal private information. Keep generated databases outside the public repository; the index may be stored in an arbitrary folder name, so inspect Git staging before committing.
- Hidden files, common dependency/generated Unity folders, symbolic links/Windows reparse paths and obvious secret filenames are skipped. This is **not** a secret scanner. Credentials in ordinary source files may still be indexed. Never index data without permission.
- Double-click reveals the selected file; it does not execute scripts. Relative paths are resolved and constrained to the stored source root.
- Report vulnerabilities through the repository's security reporting mechanism if enabled, or contact the maintainer privately. Do not include keys or private corpus data in public issues.
