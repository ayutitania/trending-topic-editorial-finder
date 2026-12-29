"""Text mining untuk Trending Topic & Editorial Research Finder.

Berisi:
- Preprocessing judul (hapus nama media, case folding, bersihkan simbol)
- Topic clustering dengan TF-IDF (ngram 1-2) + cosine similarity
- Trend scoring dengan kompensasi Bonus Lokal untuk berita Indonesia
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Any, Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------------------------------------------------------------------------
# Konstanta algoritma
# ---------------------------------------------------------------------------
DEFAULT_SIMILARITY_THRESHOLD = 0.30  # rentang yang disarankan: 0.28 - 0.32
DEFAULT_LOCAL_BONUS = 2.5
W_SOURCE = 2.0   # bobot jumlah sumber unik
W_COVERAGE = 1.5  # bobot jumlah artikel serupa
MAX_REFERENCES = 3

# Pola nama media di akhir judul Google News, mis. "Judul Berita - Kompas.com"
_MEDIA_SUFFIX_RE = re.compile(r"\s+[-|]\s+[^-|]+$")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_MULTI_SPACE_RE = re.compile(r"\s+")

# Stopword umum Indonesia + Inggris agar klaster tidak menyatu hanya karena
# kata penghubung yang terlalu generik.
STOPWORDS = [
    # Indonesia
    "yang", "dan", "di", "ke", "dari", "untuk", "pada", "dengan", "dalam",
    "ini", "itu", "atau", "juga", "akan", "tidak", "ada", "oleh", "sebagai",
    "karena", "bisa", "dapat", "lebih", "sudah", "telah", "baru", "para",
    "kata", "kita", "kami", "mereka", "saya", "anda", "apa", "siapa",
    "bagaimana", "mengapa", "kapan", "dimana", "manakah", "secara", "hingga",
    "sampai", "seperti", "namun", "tetapi", "jika", "kalau", "agar", "supaya",
    "bagi", "tentang", "terhadap", "masih", "belum", "harus", "banyak",
    "semua", "setiap", "beberapa", "satu", "dua", "juta", "ribu", "persen",
    "tahun", "hari", "kini", "kembali", "jadi", "menjadi", "buat", "bikin",
    "berita", "terbaru", "lengkap", "resmi", "daftar", "harga", "lowongan",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "you", "your", "how", "why", "what", "when", "where", "which", "will",
    "have", "has", "had", "not", "but", "about", "into", "over", "more",
    "most", "than", "then", "they", "them", "their", "its", "our", "out",
    "can", "could", "should", "would", "may", "might", "just", "also", "than",
]


# ---------------------------------------------------------------------------
# Preprocessing
# ---------------------------------------------------------------------------
def strip_media_suffix(title: str) -> str:
    """Hapus nama media di akhir judul RSS: pola `\\s+[-|]\\s+[^-|]+$`."""
    if not title:
        return ""
    cleaned = str(title).strip()
    # Terapkan sekali; jika masih ada pola (judul bertingkat) ulangi maksimal 1x
    for _ in range(2):
        new_cleaned = _MEDIA_SUFFIX_RE.sub("", cleaned).strip()
        if new_cleaned == cleaned or not new_cleaned:
            break
        cleaned = new_cleaned
    return cleaned


def clean_text(title: str) -> str:
    """Preprocessing teks untuk clustering: case folding + hapus non-alfanumerik."""
    text = strip_media_suffix(title).casefold()
    text = _NON_ALNUM_RE.sub(" ", text)
    return _MULTI_SPACE_RE.sub(" ", text).strip()


def display_title(title: str) -> str:
    """Judul bersih untuk ditampilkan (tanpa suffix nama media)."""
    cleaned = strip_media_suffix(title)
    return _MULTI_SPACE_RE.sub(" ", cleaned).strip() or " ".join(str(title or "").split())


# ---------------------------------------------------------------------------
# Clustering
# ---------------------------------------------------------------------------
class _UnionFind:
    def __init__(self, size: int) -> None:
        self.parent = list(range(size))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self.parent[root_b] = root_a


def cluster_articles(
    articles: list[dict[str, Any]],
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> list[list[dict[str, Any]]]:
    """Kelompokkan artikel dalam satu kategori berdasarkan kemiripan judul.

    Menggunakan TfidfVectorizer(ngram_range=(1, 2)) + cosine_similarity.
    Artikel dengan kemiripan >= threshold digabung ke klaster yang sama
    (single-linkage via union-find).
    """
    if not articles:
        return []

    corpus = [clean_text(article.get("title", "")) for article in articles]
    valid_indexes = [idx for idx, text in enumerate(corpus) if text.strip()]
    if not valid_indexes:
        return [[article] for article in articles]

    valid_corpus = [corpus[idx] for idx in valid_indexes]
    union_find = _UnionFind(len(articles))

    try:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words=STOPWORDS,
            sublinear_tf=True,
        )
        tfidf_matrix = vectorizer.fit_transform(valid_corpus)
    except ValueError:
        # Kosong setelah stopword removal, dsb. -> anggap semua singleton
        return [[article] for article in articles]

    similarity_matrix = cosine_similarity(tfidf_matrix)
    count = len(valid_indexes)
    for i in range(count):
        row = similarity_matrix[i]
        for j in range(i + 1, count):
            if row[j] >= threshold:
                union_find.union(valid_indexes[i], valid_indexes[j])

    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for idx, article in enumerate(articles):
        grouped[union_find.find(idx)].append(article)

    return list(grouped.values())


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def unique_sources(articles: Iterable[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for article in articles:
        source = str(article.get("source") or "").strip()
        key = source.casefold()
        if source and key not in seen:
            seen.add(key)
            result.append(source)
    return result


def compute_trend_score(
    cluster_articles: list[dict[str, Any]],
    local_bonus: float = DEFAULT_LOCAL_BONUS,
    w_source: float = W_SOURCE,
    w_coverage: float = W_COVERAGE,
) -> dict[str, Any]:
    """Hitung Skor Tren sesuai formula di project brief.

    Skor = (W_sumber x Jumlah Sumber Unik)
         + (W_liputan x Jumlah Artikel Serupa)
         + log10(1 + Engagement)
         + Bonus Lokal (jika klaster memuat sumber berita Indonesia)

    Engagement = total metrik interaksi (reactions/comments/points) klaster.
    Bila Engagement = 0 maka log10(1 + 0) = 0.

    Catatan kalibrasi: logaritma basis 10 dipakai agar komponen engagement
    (ratusan reactions/points ala Dev.to & Hacker News) berada di skala yang
    sebanding dengan bobot sumber/liputan. Dengan Bonus Lokal default 2.5,
    berita lokal singel (skor dasar 6.0) berada tepat di sekitar artikel
    global berengagement tinggi, sehingga keduanya tampil seimbang.
    """
    sources = unique_sources(cluster_articles)
    article_count = len(cluster_articles)
    has_local = any(bool(article.get("is_local")) for article in cluster_articles)
    local_count = sum(1 for article in cluster_articles if article.get("is_local"))
    engagement = sum(int(article.get("engagement") or 0) for article in cluster_articles)

    score = (
        (w_source * len(sources))
        + (w_coverage * article_count)
        + math.log10(1 + engagement)
        + (float(local_bonus) if has_local else 0.0)
    )

    return {
        "score": round(score, 2),
        "unique_sources": len(sources),
        "source_names": sources,
        "article_count": article_count,
        "has_local": has_local,
        "local_count": local_count,
        "engagement": engagement,
    }


def _build_references(cluster_articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ambil 1-3 URL referensi utama (prioritaskan berita lokal & engagement)."""
    ranked = sorted(
        cluster_articles,
        key=lambda article: (
            1 if article.get("is_local") else 0,
            int(article.get("engagement") or 0),
        ),
        reverse=True,
    )
    references: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for article in ranked:
        url = str(article.get("url") or "").strip()
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        references.append(
            {
                "title": display_title(article.get("title", "")),
                "url": url,
                "source": article.get("source", ""),
                "is_local": bool(article.get("is_local")),
            }
        )
        if len(references) >= MAX_REFERENCES:
            break
    return references


def _pick_representative_title(cluster_articles: list[dict[str, Any]]) -> str:
    """Pilih judul trending: utamakan artikel lokal, lalu judul paling informatif.

    Judul yang lebih panjang biasanya memuat konteks lengkap (siapa/apa),
    sehingga lebih baik sebagai Judul Trending dibanding judul singkat seperti
    "Berita Kini".
    """
    local_articles = [article for article in cluster_articles if article.get("is_local")]
    candidates = local_articles or cluster_articles
    candidates = sorted(
        candidates,
        key=lambda article: (
            0 if article.get("is_local") else 1,
            -int(article.get("engagement") or 0),
            -len(display_title(article.get("title", ""))),
        ),
    )
    return display_title(candidates[0].get("title", "")) if candidates else ""


def analyze_articles(
    articles: list[dict[str, Any]],
    top_n: int = 5,
    local_bonus: float = DEFAULT_LOCAL_BONUS,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> list[dict[str, Any]]:
    """Ubah daftar artikel satu kategori menjadi klaster tren terurut."""
    if not articles:
        return []

    raw_clusters = cluster_articles(articles, threshold=threshold)
    analyzed: list[dict[str, Any]] = []
    for cluster in raw_clusters:
        metrics = compute_trend_score(cluster, local_bonus=local_bonus)
        title = _pick_representative_title(cluster)
        if not title:
            continue
        category = cluster[0].get("category", "")
        analyzed.append(
            {
                "category": category,
                "title": title,
                "clean_title": clean_text(title),
                "score": metrics["score"],
                "unique_sources": metrics["unique_sources"],
                "source_names": metrics["source_names"],
                "article_count": metrics["article_count"],
                "is_local": metrics["has_local"],
                "local_count": metrics["local_count"],
                "engagement": metrics["engagement"],
                "references": _build_references(cluster),
                "articles": sorted(
                    cluster,
                    key=lambda article: (
                        1 if article.get("is_local") else 0,
                        int(article.get("engagement") or 0),
                    ),
                    reverse=True,
                ),
            }
        )

    analyzed.sort(
        key=lambda item: (item["score"], item["article_count"], item["unique_sources"]),
        reverse=True,
    )
    return analyzed[: max(1, int(top_n))]


def analyze_by_category(
    articles_by_category: dict[str, list[dict[str, Any]]],
    top_n_per_category: int = 5,
    local_bonus: float = DEFAULT_LOCAL_BONUS,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> list[dict[str, Any]]:
    """Analisis semua kategori lalu urutkan gabungan berdasarkan skor tren."""
    all_clusters: list[dict[str, Any]] = []
    for articles in articles_by_category.values():
        all_clusters.extend(
            analyze_articles(
                articles,
                top_n=top_n_per_category,
                local_bonus=local_bonus,
                threshold=threshold,
            )
        )
    all_clusters.sort(
        key=lambda item: (item["score"], item["article_count"], item["unique_sources"]),
        reverse=True,
    )
    return all_clusters


if __name__ == "__main__":
    # Uji cepat clustering & scoring tanpa jaringan
    demo_articles = [
        {"title": "OpenAI Rilis Model AI Generatif Baru - Kompas.com", "source": "Kompas.com", "url": "https://a", "is_local": True, "engagement": 0, "category": "Artificial Intelligencee"},
        {"title": "OpenAI rilis model AI generatif terbaru - Detik.com", "source": "Detik.com", "url": "https://b", "is_local": True, "engagement": 0, "category": "Artificial Intelligencee"},
        {"title": "OpenAI releases new generative AI model - TechCrunch", "source": "TechCrunch", "url": "https://c", "is_local": False, "engagement": 0, "category": "Artificial Intelligencee"},
        {"title": "How to build an AI agent with Python", "source": "Dev.to", "url": "https://d", "is_local": False, "engagement": 120, "category": "Artificial Intelligencee"},
    ]
    for item in analyze_articles(demo_articles, top_n=5, local_bonus=2.5):
        print(f"[{item['score']}] {item['title']} | artikel={item['article_count']} sumber={item['unique_sources']} lokal={item['is_local']}")
        for ref in item["references"]:
            print("    -", ref["source"], ref["url"])
