# Part 5: Build a RAG System in Practice

Companion code for Part 5 of the [RAG in Practice](https://aiinpracticehub.com/series/rag/) series.

**Article:** [RAG in Practice, Part 5: Build a RAG System in Practice](https://aiinpracticehub.com/articles/build-a-rag-system-in-practice/)

## Run it free first

From `part5/`, with Python 3.10+:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt   # Windows
# source .venv/bin/activate && pip install -r requirements.txt   # macOS or Linux
python part5_rag.py
```

Or:

```bash
bash run_part5.sh
```

No API key is required. The first run downloads the local embedding model `minishlab/potion-base-8M` (about 30 MB). Retrieval prints before any answer. If generation is off, or if it fails, the retrieval rows still print.

Recorded runs, not guarantees, are in [`sample_output/`](sample_output/). Scores can differ slightly on other machines or package versions. Chunk counts and evidence labels should not.

`inspect_chunks.py` shows where the chunks fall. It does not load the model.

## Flags

`part5_rag.py` and `inspect_chunks.py` share these flags. Sizes and overlaps are characters.

| Flag | Values | Default |
| --- | --- | --- |
| `--chunker` | `recursive`, `fixed` | `recursive` |
| `--size` | character length | 500 |
| `--overlap` | characters, fixed chunker only | 100 for fixed. An error with recursive |
| `--html` | `raw`, `parsed` | `raw` |
| `--question` | any text (`part5_rag.py` only) | the four questions |
| `--file` | one data file (`inspect_chunks.py` only) | all files |

`--overlap` with `--chunker recursive` exits with code 2 and the message `--overlap applies to --chunker fixed only`.

```bash
python part5_rag.py
python part5_rag.py --chunker fixed
python part5_rag.py --html parsed
python inspect_chunks.py --chunker fixed
python inspect_chunks.py --chunker recursive
```

## Evidence labels are for evaluation only

Each question prints an evidence line and an evidence column (`all`, `some`, or `none`). Those labels come from `evidence_rules.json` after retrieval. Chunking, embedding, retrieval, and ranking never read them. A custom `--question` has no rules, so its evidence column is `-`.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest part5/tests -v
```

Run pytest from the repo root. The tests check offset integrity, the model-free expected chunking file, evidence independence, and the committed experiment export.

## Experiment export

```bash
python part5/export_experiment.py
```

This writes `part5/experiment/part5_chunking.json` for a later Hub page. The page displays that file and does not recompute it. The export does not call a generator. Two runs at the same input commit are byte-identical. There is no timestamp in the file.

## Optional generation

Set `GENERATION_PROVIDER` to turn generation on. Copy `.env.example` to `.env` (git-ignored) and fill in a key. Retrieval does not change when a generator runs.

| GENERATION_PROVIDER | base_url | Key | Default model |
| --- | --- | --- | --- |
| (empty) | generation disabled | | |
| `openai` | SDK default | `OPENAI_API_KEY` | `gpt-6-luna` (`OPENAI_MODEL`) |
| `gemini` | `https://generativelanguage.googleapis.com/v1beta/openai/` | `GEMINI_API_KEY` | `gemini-3.5-flash-lite` (`GEMINI_MODEL`) |
| `xai` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.3` (`XAI_MODEL`) |
| `ollama` | `http://localhost:11434/v1` | none (the adapter sends `ollama`) | `llama3.2` (`OLLAMA_MODEL`) |

Doc pages used for the cloud defaults:

- OpenAI: https://developers.openai.com/api/docs/models/gpt-6-luna
- Gemini: https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite
- xAI: https://docs.x.ai/docs/models

If generation fails, the Answer line is `(generation failed: ...)` and the run continues with the next question. The reason never includes an API key.

## Layout

```
part5/
  part5_rag.py
  inspect_chunks.py
  corpus.py
  chunkers.py
  html_table_to_text.py
  retrieval.py
  questions.py
  evidence.py
  evidence_rules.json
  generation.py
  export_experiment.py
  experiment/
  sample_output/
  tests/
  requirements.txt
  requirements-dev.txt
  run_part5.sh
  .env.example
```

## Sentences kept from the previous README

shared sample files (used by Parts 5–8)

The patterns that address those failures (structure-aware chunking, hybrid retrieval, reranking by metadata) are covered in Parts 7 and 8.
