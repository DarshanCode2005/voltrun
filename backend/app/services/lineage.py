"""TF-IDF nearest-neighbor lineage tracing for dataset samples.

Honest scope: this is a transparent proxy for influence. Real influence
functions / TracIn-style attribution is on the roadmap (v2). The API
response always tags the method as ``tfidf_neighbors`` so we never
overclaim gradient-based attribution.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DatasetSample

logger = logging.getLogger(__name__)


@dataclass
class _Index:
    sample_ids: list[int]
    vectorizer: TfidfVectorizer
    matrix: object  # sparse CSR


@dataclass
class LineageHit:
    sample: DatasetSample
    similarity: float


_index_cache: dict[int, _Index] = {}
_cache_lock = asyncio.Lock()


def _to_text(sample: DatasetSample) -> str:
    return f"{sample.prompt}\n{sample.response}"


def _build_index(samples: Iterable[DatasetSample]) -> _Index:
    samples_list = list(samples)
    sample_ids = [s.id for s in samples_list]
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=20000,
        lowercase=True,
        strip_accents="unicode",
    )
    matrix = vectorizer.fit_transform([_to_text(s) for s in samples_list])
    return _Index(sample_ids=sample_ids, vectorizer=vectorizer, matrix=matrix)


def invalidate_index(dataset_version_id: int) -> None:
    _index_cache.pop(dataset_version_id, None)


async def trace_top_k(
    session: AsyncSession,
    dataset_version_id: int,
    query: str,
    k: int = 5,
) -> list[LineageHit]:
    if not query.strip():
        return []

    async with _cache_lock:
        idx = _index_cache.get(dataset_version_id)
        if idx is None:
            rows = (
                (
                    await session.execute(
                        select(DatasetSample)
                        .where(DatasetSample.dataset_version_id == dataset_version_id)
                        .order_by(DatasetSample.idx.asc())
                    )
                )
                .scalars()
                .all()
            )
            if not rows:
                return []
            idx = _build_index(rows)
            _index_cache[dataset_version_id] = idx

    q_vec = idx.vectorizer.transform([query])
    sims = cosine_similarity(q_vec, idx.matrix).ravel()
    if sims.size == 0:
        return []

    k = max(1, min(k, sims.size))
    # argsort ascending; take last k and reverse for descending similarity.
    top_idx = sims.argsort()[-k:][::-1]
    top_ids = [idx.sample_ids[i] for i in top_idx]
    top_sims = {int(idx.sample_ids[i]): float(sims[i]) for i in top_idx}

    rows = (
        (await session.execute(select(DatasetSample).where(DatasetSample.id.in_(top_ids))))
        .scalars()
        .all()
    )
    by_id = {r.id: r for r in rows}
    return [
        LineageHit(sample=by_id[sid], similarity=top_sims[sid])
        for sid in top_ids
        if sid in by_id
    ]
