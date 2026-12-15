# Part 5: Build a RAG System in Practice

Companion code for Part 5 of the [RAG in Practice](https://aiinpracticehub.com/series/rag/) series.

**Article:** [Build a RAG System in Practice](https://aiinpracticehub.com/articles/build-a-rag-system-in-practice/)

**Explorer:** [Chunking and Parsing Explorer](https://aiinpracticehub.com/experiments/chunking-and-parsing/) (frozen export; nothing is recomputed in the browser)

Start by cloning the repository:

```
git clone https://github.com/gursharanmakol/rag-in-practice-samples.git
cd rag-in-practice-samples/part5
```

Every command below runs from `part5/`, inside the virtual environment the first step creates.

## Run it free first

Requires Python 3.12 or newer. Tested with Python 3.12.5, the version used for the recorded runs in `sample_output/`.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python part5_rag.py
```

If PowerShell blocks `Activate.ps1`, skip that line. Run these commands from `part5/` after creating `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe part5_rag.py
```

Readers who use this fallback should replace `python` with `.\.venv\Scripts\python.exe` in the later examples too.

macOS or Linux:

Check `python3 --version`. If it reports a version older than 3.12, use the command for your installed Python 3.12 or newer, such as `python3.12`, in the first line.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python part5_rag.py
```

Or:

```bash
bash run_part5.sh
```

No API key is required. The first run downloads the local embedding model `minishlab/potion-base-8M` (about 30 MB). Retrieval prints before any answer. If generation is off, or if it fails, the retrieval rows still print.

Recorded runs, not guarantees, are in [`sample_output/`](sample_output/). Scores can differ slightly on other machines or package versions. Chunk counts and evidence labels should not. The default command's run is `sample_output/recursive-raw.txt`.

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
pip install -r requirements-dev.txt
python -m pytest tests -v
```

The tests check offset integrity, the model-free expected chunking file, evidence independence, and the committed experiment export. The export test needs committed inputs. After you edit code or data, it fails until you re-run the export and commit.

## Experiment export

```bash
python export_experiment.py
```

This needs `requirements-dev.txt`. It writes `part5/experiment/part5_chunking.json` for the Hub [Chunking and Parsing Explorer](https://aiinpracticehub.com/experiments/chunking-and-parsing/). The explorer displays that file and does not recompute it. The export does not call a generator. Two runs at the same input commit are byte-identical. There is no timestamp in the file.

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

## Where this fits

[Part 4](https://aiinpracticehub.com/articles/chunking-retrieval-and-the-decisions-that-break-rag/) explains the decisions behind these settings, and the tools this baseline leaves out, such as hybrid search and reranking. [Part 7](https://aiinpracticehub.com/articles/your-rag-system-is-wrong-heres-how-to-find-out-why/) shows how to measure whether a change helped.
