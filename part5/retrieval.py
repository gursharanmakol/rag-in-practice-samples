"""Local Model2Vec embeddings and numpy cosine top-k.

model2vec 0.10 StaticModel.from_pretrained has no revision argument, and the
loader calls snapshot_download without one. The revision is therefore null.
"""
import numpy as np
from model2vec import StaticModel

MODEL_ID = "minishlab/potion-base-8M"
LIBRARY = "model2vec"
MODEL_REVISION = None

_model = None


def library_version():
    from importlib.metadata import version
    return version("model2vec")


def get_model():
    global _model
    if _model is None:
        _model = StaticModel.from_pretrained(MODEL_ID, force_download=False)
    return _model


def _as_float32(value):
    array = np.asarray(value, dtype=np.float32)
    if array.ndim == 1:
        array = array.reshape(1, -1)
    return array


def _l2_normalize(array):
    norms = np.linalg.norm(array, axis=1)
    out = np.zeros_like(array)
    nonzero = norms > 0
    out[nonzero] = array[nonzero] / norms[nonzero, None]
    return out


def embed_texts(texts):
    model = get_model()
    encoded = model.encode(list(texts), show_progress_bar=False, normalize=False)
    return _as_float32(encoded)


def build_index(records, texts, text_of):
    """Embed every chunk once. Rows are float32 and L2-normalized."""
    slices = [text_of(texts, record) for record in records]
    matrix = _l2_normalize(embed_texts(slices))
    return {"records": records, "matrix": matrix}


def search(index, question, top_k=3):
    """Rank by full-precision dot product. Ties break by file, then chunk number."""
    records = index["records"]
    matrix = index["matrix"]
    query = _l2_normalize(embed_texts([question]))[0]
    scores = matrix @ query
    order = sorted(
        range(len(records)),
        key=lambda row: (-float(scores[row]), records[row]["file"], records[row]["n"]),
    )
    top = []
    for rank, row in enumerate(order[:top_k], start=1):
        top.append({
            "rank": rank,
            "id": records[row]["id"],
            "file": records[row]["file"],
            "n": records[row]["n"],
            "score": float(scores[row]),
        })
    return top
