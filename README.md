# RAG in Practice: Companion Code and Data

Runnable examples and sample documents for the [RAG in Practice](https://aiinpracticehub.com/series/rag/) series on [AI in Practice Hub](https://aiinpracticehub.com/).

## Part 5 example

Start here: [`part5/`](part5/)

Companion code for [Build a RAG System in Practice](https://aiinpracticehub.com/articles/build-a-rag-system-in-practice/).

What the baseline uses:

- [Model2Vec](https://github.com/MinishLab/model2vec) with `minishlab/potion-base-8M`
- numpy cosine similarity over all chunks in memory
- no vector database for this small corpus
- retrieval with no API key
- optional answer generation (OpenAI, Gemini, xAI, or Ollama)

Interactive explorer (frozen export, browser only):

https://aiinpracticehub.com/experiments/chunking-and-parsing/

## Sample documents

The fictional TechNova corpus lives in `data/`:

| File | Role |
| --- | --- |
| `data/return-policy.md` | Short policy page |
| `data/warranty-terms.md` | Structured terms with headings |
| `data/troubleshooting-guide.md` | Numbered procedures |
| `data/firmware-changelog.md` | Versioned changelog entries |
| `data/product-specs.html` | HTML comparison tables |

## Articles

- [Part 4: Chunking, Retrieval, and the Decisions That Break RAG](https://aiinpracticehub.com/articles/chunking-retrieval-and-the-decisions-that-break-rag/) (references these files)
- [Part 5: Build a RAG System in Practice](https://aiinpracticehub.com/articles/build-a-rag-system-in-practice/) (runs them in [`part5/`](part5/))

## Note

These documents are fictional teaching material. TechNova is not a real company.

## License

The code and the documents in this repository are released under the [MIT License](LICENSE). The license covers every commit of this repository, including earlier commits that have no LICENSE file, such as `9414fbb73268202b47728687d9c79fa15093ed79`, the commit the Try It Yourself exercises download.

The AI in Practice Hub name identifies the Hub. The license does not give permission to use it as your own brand. The Hub website and its articles are separate from this repository and are not covered by this license.
