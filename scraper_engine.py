"""Mesin pengambilan data untuk Trending Topic & Editorial Research Finder.

Sumber data:
- Google News RSS Indonesia (hl=id&gl=ID&ceid=ID:id) dengan filter when:7d
- Google News RSS Global (hl=en-US&gl=US&ceid=US:en) dengan filter when:7d
- RSS blog teknis (Hugging Face, TechCrunch, The Verge, web.dev, Android
  Developers, MIT Technology Review, AWS Blog, Cloudflare Blog)
- Dev.to Public API (metrik public_reactions_count)
- Hacker News Search API (Algolia) untuk metrik points + komentar

Semua fungsi pengambilan mengembalikan list[dict] dengan skema seragam:
    title, url, source, published, is_local, engagement, category, origin
Kegagalan satu sumber tidak menggagalkan keseluruhan proses.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable
from urllib.parse import quote_plus

import feedparser
import requests

from config_categories import (
    CATEGORIES,
    CUSTOM_CATEGORY_KEY,
    DEVTO_API_URL,
    GOOGLE_NEWS_ENDPOINTS,
    HN_SEARCH_URL,
    TECH_FEEDS,
)

# ---------------------------------------------------------------------------
# Konstanta teknis
# ---------------------------------------------------------------------------
HTTP_TIMEOUT = 12
MAX_ITEMS_PER_QUERY = 15
MAX_WORKERS = 6
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, application/json, text/xml, */*",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}


# ---------------------------------------------------------------------------
# Helper HTTP & parsing
# ---------------------------------------------------------------------------
def _get(url: str, params: dict[str, Any] | None = None, retries: int = 1) -> requests.Response | None:
    """HTTP GET dengan timeout, header wajar, dan retry singkat.

    HTTP 429 (rate limit, sesekali muncul pada Google News RSS saat banyak
    query paralel) di-backoff lebih panjang: 2 detik lalu 4 detik.
    """
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = requests.get(
                url,
                params=params,
                headers=REQUEST_HEADERS,
                timeout=HTTP_TIMEOUT,
            )
            if response.ok:
                return response
            status = response.status_code
            last_error = requests.HTTPError(f"HTTP {status} untuk {url}")
            if status == 429:
                if attempt < retries:
                    time.sleep(2.0 * (attempt + 1))
                continue
            # 4xx selain 429 tidak akan berubah dengan retry
            if 400 <= status < 500:
                break
        except requests.RequestException as exc:  # timeout, koneksi, dsb.
            last_error = exc
        if attempt < retries:
            time.sleep(0.6 * (attempt + 1))
    if last_error is not None:
        # Sengaja tidak melempar error: scraper harus tahan banting.
        print(f"[scraper] Gagal mengambil {url}: {last_error}")
    return None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_feed_time(entry: Any) -> str:
    """Ambil waktu publikasi dari entry feedparser dalam format ISO-8601."""
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                dt = datetime(*parsed[:6], tzinfo=timezone.utc)
                return dt.isoformat()
            except (TypeError, ValueError):
                pass
    for key in ("published", "updated", "created"):
        value = entry.get(key)
        if value:
            return str(value)
    return ""


def _extract_google_news_source(entry: Any, title: str) -> str:
    source = entry.get("source")
    if isinstance(source, dict):
        name = source.get("title") or source.get("href")
        if name:
            return str(name).strip()
    # Fallback: Google News menambahkan " - Nama Media" di akhir judul
    if " - " in title:
        candidate = title.rsplit(" - ", 1)[-1].strip()
        if 2 <= len(candidate) <= 60:
            return candidate
    return "Google News"


def _make_article(
    *,
    title: str,
    url: str,
    source: str,
    published: str,
    is_local: bool,
    engagement: int,
    category: str,
    origin: str,
) -> dict[str, Any]:
    return {
        "title": " ".join(str(title or "").split()),
        "url": str(url or "").strip(),
        "source": str(source or "Tanpa Sumber").strip() or "Tanpa Sumber",
        "published": published or "",
        "is_local": bool(is_local),
        "engagement": max(0, int(engagement or 0)),
        "category": category,
        "origin": origin,
    }


def _dedupe(articles: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hapus duplikat berdasarkan URL dan judul yang dinormalisasi."""
    seen_urls: set[str] = set()
    seen_titles: dict[str, int] = {}
    result: list[dict[str, Any]] = []
    for article in articles:
        title = article.get("title", "").strip()
        url = article.get("url", "").strip()
        if not title:
            continue
        title_key = "".join(ch for ch in title.casefold() if ch.isalnum())
        if not title_key:
            continue
        if url and url in seen_urls:
            continue
        if title_key in seen_titles:
            # Simpan versi dengan engagement lebih tinggi bila duplikat
            idx = seen_titles[title_key]
            if article.get("engagement", 0) > result[idx].get("engagement", 0):
                result[idx] = article
            continue
        seen_titles[title_key] = len(result)
        if url:
            seen_urls.add(url)
        result.append(article)
    return result


# ---------------------------------------------------------------------------
# Builder URL
# ---------------------------------------------------------------------------
def build_google_news_url(query: str, locale: str = "id") -> str:
    """Bangun URL Google News RSS dengan parameter when:7d.

    locale: "id" untuk berita Indonesia, "global" untuk berita internasional.
    """
    endpoint = GOOGLE_NEWS_ENDPOINTS.get(locale, GOOGLE_NEWS_ENDPOINTS["id"])
    clean_query = " ".join(str(query or "").split())
    search_term = f"{clean_query} when:7d" if "when:" not in clean_query else clean_query
    return (
        f"{endpoint['base']}?q={quote_plus(search_term)}"
        f"&hl={endpoint['hl']}&gl={endpoint['gl']}&ceid={endpoint['ceid']}"
    )


def build_devto_url(tag: str) -> str:
    return f"{DEVTO_API_URL}?tag={quote_plus(tag)}&top=7&per_page={MAX_ITEMS_PER_QUERY}"


# ---------------------------------------------------------------------------
# Fetcher per sumber
# ---------------------------------------------------------------------------
def fetch_google_news(
    query: str,
    category: str,
    locale: str = "id",
    limit: int = MAX_ITEMS_PER_QUERY,
) -> list[dict[str, Any]]:
    """Ambil berita Google News RSS 7 hari terakhir untuk satu query."""
    is_local = locale == "id"
    url = build_google_news_url(query, locale)
    # Google News RSS sesekali membalas 429 saat query paralel -> retry 2x
    response = _get(url, retries=2)
    if response is None:
        return []
    feed = feedparser.parse(response.content)
    articles: list[dict[str, Any]] = []
    for entry in feed.entries[:limit]:
        title = str(entry.get("title", "")).strip()
        link = str(entry.get("link", "")).strip()
        if not title:
            continue
        source = _extract_google_news_source(entry, title)
        articles.append(
            _make_article(
                title=title,
                url=link,
                source=source,
                published=_parse_feed_time(entry),
                is_local=is_local,
                engagement=0,  # Google News RSS tidak menyediakan metrik interaksi
                category=category,
                origin="google_news_id" if is_local else "google_news_global",
            )
        )
    return _dedupe(articles)


def fetch_rss_feed(
    feed_key: str,
    category: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Ambil artikel dari satu RSS blog teknis global."""
    meta = TECH_FEEDS.get(feed_key)
    if not meta:
        return []
    response = _get(meta["url"])
    if response is None:
        return []
    feed = feedparser.parse(response.content)
    articles: list[dict[str, Any]] = []
    for entry in feed.entries[:limit]:
        title = str(entry.get("title", "")).strip()
        link = str(entry.get("link", "")).strip()
        if not title:
            continue
        articles.append(
            _make_article(
                title=title,
                url=link,
                source=meta["name"],
                published=_parse_feed_time(entry),
                is_local=False,
                engagement=0,
                category=category,
                origin="rss_blog",
            )
        )
    return _dedupe(articles)


def fetch_devto(tag: str, category: str, limit: int = MAX_ITEMS_PER_QUERY) -> list[dict[str, Any]]:
    """Ambil artikel populer 7 hari terakhir dari Dev.to Public API."""
    response = _get(build_devto_url(tag))
    if response is None:
        return []
    try:
        payload = response.json()
    except ValueError:
        return []
    if not isinstance(payload, list):
        return []
    articles: list[dict[str, Any]] = []
    for item in payload[:limit]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        link = str(item.get("url", "")).strip()
        if not title:
            continue
        reactions = int(item.get("public_reactions_count") or 0)
        comments = int(item.get("comments_count") or 0)
        articles.append(
            _make_article(
                title=title,
                url=link,
                source="Dev.to",
                published=str(item.get("published_at") or item.get("created_at") or ""),
                is_local=False,
                engagement=reactions + comments,
                category=category,
                origin="devto",
            )
        )
    return _dedupe(articles)


def fetch_hacker_news(query: str, category: str, limit: int = 10) -> list[dict[str, Any]]:
    """Ambil cerita Hacker News 7 hari terakhir via Algolia Search API."""
    since = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
    params = {
        "query": query,
        "tags": "story",
        "numericFilters": f"created_at_i>{since}",
        "hitsPerPage": limit,
    }
    response = _get(HN_SEARCH_URL, params=params)
    if response is None:
        return []
    try:
        payload = response.json()
    except ValueError:
        return []
    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    articles: list[dict[str, Any]] = []
    for hit in hits[:limit]:
        if not isinstance(hit, dict):
            continue
        title = str(hit.get("title", "")).strip()
        if not title:
            continue
        object_id = hit.get("objectID", "")
        link = str(hit.get("url") or f"https://news.ycombinator.com/item?id={object_id}")
        points = int(hit.get("points") or 0)
        comments = int(hit.get("num_comments") or 0)
        articles.append(
            _make_article(
                title=title,
                url=link,
                source="Hacker News",
                published=str(hit.get("created_at") or ""),
                is_local=False,
                engagement=points + comments,
                category=category,
                origin="hacker_news",
            )
        )
    return _dedupe(articles)


# ---------------------------------------------------------------------------
# Orkestrasi per kategori & topik kustom
# ---------------------------------------------------------------------------
def _run_tasks(tasks: list[tuple[Callable[..., list[dict[str, Any]]], tuple[Any, ...]]]) -> list[dict[str, Any]]:
    """Jalankan banyak fetcher secara paralel lalu gabungkan hasilnya."""
    collected: list[dict[str, Any]] = []
    if not tasks:
        return collected
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(tasks))) as executor:
        future_map = {executor.submit(func, *args): (func.__name__, args) for func, args in tasks}
        for future in as_completed(future_map):
            name, args = future_map[future]
            try:
                result = future.result()
            except Exception as exc:  # pengaman terakhir agar UI tidak crash
                print(f"[scraper] Task {name}{args[:2]} error: {exc}")
                continue
            if result:
                collected.extend(result)
    return collected


def fetch_category_articles(
    category: str,
    source_filter: str = "all",
) -> list[dict[str, Any]]:
    """Tarik seluruh artikel untuk satu kategori.

    source_filter:
        "all"    -> berita Indonesia + global (blog, Dev.to, HN)
        "local"  -> hanya Google News RSS Indonesia
        "global" -> Google News Global + RSS blog + Dev.to + HN
    """
    config = CATEGORIES.get(category)
    if not config:
        return []

    allow_local = source_filter in ("all", "local")
    allow_global = source_filter in ("all", "global")

    tasks: list[tuple[Callable[..., list[dict[str, Any]]], tuple[Any, ...]]] = []

    if allow_local:
        for query in config.get("news_queries_id", []):
            tasks.append((fetch_google_news, (query, category, "id")))

    if allow_global:
        for query in config.get("news_queries_global", []):
            tasks.append((fetch_google_news, (query, category, "global")))
        for tag in config.get("devto_tags", []):
            tasks.append((fetch_devto, (tag, category)))
        for feed_key in config.get("feeds", []):
            tasks.append((fetch_rss_feed, (feed_key, category)))
        hn_query = config.get("hn_query")
        if hn_query:
            tasks.append((fetch_hacker_news, (hn_query, category)))

    return _dedupe(_run_tasks(tasks))


def fetch_custom_topic(
    topic: str,
    source_filter: str = "all",
) -> list[dict[str, Any]]:
    """Dynamic Google News RSS Query untuk topik bebas pengguna."""
    clean_topic = " ".join(str(topic or "").split())
    if not clean_topic:
        return []

    allow_local = source_filter in ("all", "local")
    allow_global = source_filter in ("all", "global")

    tasks: list[tuple[Callable[..., list[dict[str, Any]]], tuple[Any, ...]]] = []
    if allow_local:
        tasks.append((fetch_google_news, (clean_topic, CUSTOM_CATEGORY_KEY, "id")))
    if allow_global:
        tasks.append((fetch_google_news, (clean_topic, CUSTOM_CATEGORY_KEY, "global")))

    return _dedupe(_run_tasks(tasks))


def fetch_all_categories(
    categories: list[str],
    source_filter: str = "all",
) -> dict[str, list[dict[str, Any]]]:
    """Helper untuk pengujian terminal: ambil beberapa kategori sekaligus."""
    return {category: fetch_category_articles(category, source_filter) for category in categories}


if __name__ == "__main__":
    # Uji cepat via terminal: python scraper_engine.py
    sample_category = "Artificial Intelligencee"
    print(f"Menarik data untuk kategori: {sample_category}")
    results = fetch_category_articles(sample_category, "all")
    print(f"Total artikel unik: {len(results)}")
    for article in results[:10]:
        flag = "LOKAL " if article["is_local"] else "GLOBAL"
        print(f"  [{flag}] ({article['source']}) {article['title'][:90]}")
    print("\nUji topik kustom: 'fintech syariah'")
    custom = fetch_custom_topic("fintech syariah", "all")
    print(f"Total artikel unik: {len(custom)}")
    for article in custom[:5]:
        print(f"  ({article['source']}) {article['title'][:90]}")
