# Recorded Part 5 runs

These files are recorded runs, not guarantees. Scores can differ slightly on other machines or package versions. Chunk counts and evidence labels should not.

- Source commit: `99d6a176bf7bc799a3c55fffd3e18791d5bb6754`
- Python: 3.12.5
- numpy: 2.5.4
- model2vec: 0.10.0

Commands were run from the `part5/` directory with `GENERATION_PROVIDER` unset.

| File | Command |
| --- | --- |
| `recursive-raw.txt` | `python part5_rag.py` |
| `fixed-raw.txt` | `python part5_rag.py --chunker fixed` |
| `recursive-parsed.txt` | `python part5_rag.py --html parsed` |
