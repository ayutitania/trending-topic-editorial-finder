"""Master data kategori, sumber feed, dan pemetaan sudut pandang solusi.

Semua konfigurasi bisnis yang mudah diubah (kategori, query berita, feed,
perspektif solusi, kata kunci gambar) dikumpulkan di modul ini agar
scraper_engine.py, text_mining.py, dan app.py tetap bersih.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Daftar 11 kategori standar (urutan tampilan di UI)
# Key internal dipertahankan sesuai CMS, termasuk typo historis
# "Artificial Intelligencee".
# ---------------------------------------------------------------------------
CATEGORY_ORDER = [
    "Artificial Intelligencee",
    "Karir",
    "Web Development",
    "Teknologi",
    "Mobile Apps",
    "Riset & Inovasi IT",
    "Strategi Bisnis",
    "Infrastruktur TI",
    "Projek & Solusi Digital",
    "Event",
    "Start Up",
]

CATEGORY_LABELS = {
    "Artificial Intelligencee": "Artificial Intelligence",
    "Karir": "Karir",
    "Web Development": "Web Development",
    "Teknologi": "Teknologi",
    "Mobile Apps": "Mobile Apps",
    "Riset & Inovasi IT": "Riset & Inovasi IT",
    "Strategi Bisnis": "Strategi Bisnis",
    "Infrastruktur TI": "Infrastruktur TI",
    "Projek & Solusi Digital": "Projek & Solusi Digital",
    "Event": "Event",
    "Start Up": "Start Up",
}

# ---------------------------------------------------------------------------
# Filter sumber di sidebar
# ---------------------------------------------------------------------------
SOURCE_FILTERS = {
    "Semua Sumber (Indonesia + Global)": "all",
    "Khusus Berita Indonesia": "local",
    "Khusus Global": "global",
}

# ---------------------------------------------------------------------------
# RSS blog teknis (sumber global)
# ---------------------------------------------------------------------------
TECH_FEEDS = {
    "huggingface": {
        "name": "Hugging Face Blog",
        "url": "https://huggingface.co/blog/feed.xml",
    },
    "techcrunch": {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/feed/",
    },
    "the_verge": {
        "name": "The Verge",
        "url": "https://www.theverge.com/rss/index.xml",
    },
    "webdev": {
        "name": "web.dev",
        "url": "https://web.dev/feed.xml",
    },
    "android_dev": {
        "name": "Android Developers",
        "url": "https://android-developers.googleblog.com/feeds/posts/default?alt=rss",
    },
    "mit_tech_review": {
        "name": "MIT Technology Review",
        "url": "https://www.technologyreview.com/feed/",
    },
    "aws": {
        "name": "AWS Blog",
        "url": "https://aws.amazon.com/blogs/aws/feed/",
    },
    "cloudflare": {
        "name": "Cloudflare Blog",
        "url": "https://blog.cloudflare.com/rss/",
    },
}

# ---------------------------------------------------------------------------
# Endpoint Google News RSS (query dibangun di scraper_engine.py)
# ---------------------------------------------------------------------------
GOOGLE_NEWS_ENDPOINTS = {
    "id": {
        "base": "https://news.google.com/rss/search",
        "hl": "id",
        "gl": "ID",
        "ceid": "ID:id",
    },
    "global": {
        "base": "https://news.google.com/rss/search",
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    },
}

DEVTO_API_URL = "https://dev.to/api/articles"
HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"

# ---------------------------------------------------------------------------
# Master 11 kategori
# ---------------------------------------------------------------------------
CATEGORIES: dict[str, dict] = {
    "Artificial Intelligencee": {
        "label": "Artificial Intelligence",
        "description": "Kecerdasan buatan, machine learning, dan AI generatif untuk bisnis.",
        "news_queries_id": [
            '"kecerdasan buatan" Indonesia',
            '"AI generatif" bisnis',
        ],
        "news_queries_global": [
            "artificial intelligence",
            "generative AI enterprise",
        ],
        "devto_tags": ["ai", "machinelearning"],
        "hn_query": "artificial intelligence",
        "feeds": ["huggingface", "techcrunch", "mit_tech_review", "the_verge"],
        "perspective": (
            "Hubungkan tren AI dengan layanan konsultasi IT: integrasi "
            "chatbot dan AI generatif ke website/aplikasi bisnis, otomasi proses "
            "internal, serta pendampingan adopsi AI yang aman dan terukur."
        ),
        "image_keywords": [
            "artificial intelligence",
            "AI neural network",
            "robot assistant",
            "machine learning abstract",
        ],
    },
    "Karir": {
        "label": "Karir",
        "description": "Pengembangan karier, keterampilan digital, dan dunia kerja teknologi.",
        "news_queries_id": [
            '"talenta digital" Indonesia',
            '"keterampilan digital" Indonesia',
        ],
        "news_queries_global": [
            "tech career",
            "remote work developer",
        ],
        "devto_tags": ["career", "productivity"],
        "hn_query": "developer career",
        "feeds": ["techcrunch"],
        "perspective": (
            "Kaitkan dengan peningkatan kapasitas talenta digital: pelatihan tim, "
            "rekrutmen IT, dan pengembangan karier profesional di proyek "
            "transformasi digital."
        ),
        "image_keywords": [
            "career growth",
            "professional development",
            "team collaboration office",
        ],
    },
    "Web Development": {
        "label": "Web Development",
        "description": "Pengembangan website, frontend, backend, dan performa web.",
        "news_queries_id": [
            "web development Indonesia",
            "pengembangan website bisnis Indonesia",
        ],
        "news_queries_global": [
            "web development",
            "frontend framework",
        ],
        "devto_tags": ["webdev", "javascript"],
        "hn_query": "web development",
        "feeds": ["webdev", "cloudflare", "aws", "techcrunch"],
        "perspective": (
            "Tawarkan jasa pembuatan website company profile, landing page, "
            "e-commerce, hingga optimasi performa dan SEO oleh tim pengembang "
            "web profesional."
        ),
        "image_keywords": [
            "web development",
            "website coding",
            "ui ux design laptop",
        ],
    },
    "Teknologi": {
        "label": "Teknologi",
        "description": "Tren teknologi digital, perangkat, dan inovasi terkini.",
        "news_queries_id": [
            '"tren teknologi" Indonesia',
            '"teknologi digital" Indonesia',
        ],
        "news_queries_global": [
            "technology trends",
            "tech news",
        ],
        "devto_tags": ["technology", "tech"],
        "hn_query": "technology",
        "feeds": ["the_verge", "techcrunch", "mit_tech_review"],
        "perspective": (
            "Tekankan peran konsultan IT dalam membantu bisnis memilih dan "
            "mengadopsi teknologi tepat guna untuk efisiensi serta pertumbuhan."
        ),
        "image_keywords": [
            "technology abstract",
            "futuristic gadgets",
            "digital innovation",
        ],
    },
    "Mobile Apps": {
        "label": "Mobile Apps",
        "description": "Pengembangan aplikasi mobile Android, iOS, dan cross-platform.",
        "news_queries_id": [
            '"aplikasi mobile" Indonesia',
            '"pengembangan aplikasi" Android iOS',
        ],
        "news_queries_global": [
            "mobile app development",
            "Android iOS app",
        ],
        "devto_tags": ["android", "ios", "flutter"],
        "hn_query": "mobile app",
        "feeds": ["android_dev", "techcrunch", "the_verge"],
        "perspective": (
            "Arahkan ke layanan pembuatan aplikasi mobile Android/iOS (native "
            "maupun cross-platform), dari riset pengguna hingga rilis ke store."
        ),
        "image_keywords": [
            "mobile app development",
            "smartphone app mockup",
            "flutter android ios",
        ],
    },
    "Riset & Inovasi IT": {
        "label": "Riset & Inovasi IT",
        "description": "Riset teknologi, inovasi digital, dan perkembangan ilmu komputer.",
        "news_queries_id": [
            "riset teknologi Indonesia",
            "inovasi digital Indonesia",
        ],
        "news_queries_global": [
            "IT research innovation",
            "emerging technology research",
        ],
        "devto_tags": ["research", "innovation"],
        "hn_query": "computer science research",
        "feeds": ["mit_tech_review", "huggingface", "aws"],
        "perspective": (
            "Hubungkan temuan riset dengan peluang implementasi nyata: proof of "
            "concept, digitalisasi proses, dan kolaborasi riset terapan."
        ),
        "image_keywords": [
            "research innovation",
            "technology laboratory",
            "scientist coding",
        ],
    },
    "Strategi Bisnis": {
        "label": "Strategi Bisnis",
        "description": "Strategi bisnis digital, transformasi digital, dan model bisnis.",
        "news_queries_id": [
            "strategi bisnis digital Indonesia",
            "transformasi digital bisnis Indonesia",
        ],
        "news_queries_global": [
            "business strategy digital transformation",
            "technology business strategy",
        ],
        "devto_tags": ["business", "productivity"],
        "hn_query": "digital transformation",
        "feeds": ["techcrunch", "mit_tech_review"],
        "perspective": (
            "Kaitkan dengan layanan konsultasi IT: digitalisasi proses "
            "bisnis, implementasi sistem ERP/CRM, dan penyusunan peta jalan "
            "transformasi digital."
        ),
        "image_keywords": [
            "business strategy",
            "digital transformation",
            "business meeting analytics",
        ],
    },
    "Infrastruktur TI": {
        "label": "Infrastruktur TI",
        "description": "Cloud, jaringan, keamanan siber, server, dan operasional IT.",
        "news_queries_id": [
            '"infrastruktur digital" Indonesia',
            '"cloud computing" Indonesia',
        ],
        "news_queries_global": [
            "cloud infrastructure",
            "devops cybersecurity",
        ],
        "devto_tags": ["devops", "cloud", "security"],
        "hn_query": "cloud infrastructure",
        "feeds": ["aws", "cloudflare", "techcrunch"],
        "perspective": (
            "Soroti kebutuhan modernisasi infrastruktur: migrasi cloud, keamanan "
            "siber, penerapan DevOps, dan pengelolaan server oleh tim IT "
            "profesional."
        ),
        "image_keywords": [
            "cloud infrastructure",
            "data center server",
            "cybersecurity network",
        ],
    },
    "Projek & Solusi Digital": {
        "label": "Projek & Solusi Digital",
        "description": "Studi kasus proyek digital, manajemen proyek, dan solusi perangkat lunak.",
        "news_queries_id": [
            '"proyek digital" Indonesia',
            '"solusi digital" bisnis Indonesia',
        ],
        "news_queries_global": [
            "digital solutions case study",
            "software project management",
        ],
        "devto_tags": ["showdev", "productivity"],
        "hn_query": "software project",
        "feeds": ["aws", "webdev", "cloudflare"],
        "perspective": (
            "Ceritakan bagaimana tim mengerjakan proyek digital end-to-end: "
            "analisis kebutuhan, desain, pengembangan, pengujian, hingga dukungan "
            "pascabangun."
        ),
        "image_keywords": [
            "digital project",
            "software development team",
            "agile project management",
        ],
    },
    "Event": {
        "label": "Event",
        "description": "Konferensi teknologi, webinar, dan agenda komunitas digital.",
        "news_queries_id": [
            '"hackathon" Indonesia',
            '"festival" teknologi Indonesia',
        ],
        "news_queries_global": [
            "tech conference",
            "developer event",
        ],
        "devto_tags": ["events", "community"],
        "hn_query": "tech conference",
        "feeds": ["techcrunch", "the_verge", "android_dev"],
        "perspective": (
            "Manfaatkan momentum acara untuk konten recap/agenda, lalu tawarkan "
            "layanan digital atau kolaborasi yang relevan dengan tema acara."
        ),
        "image_keywords": [
            "tech conference",
            "event stage audience",
            "networking event",
        ],
    },
    "Start Up": {
        "label": "Start Up",
        "description": "Dunia startup, pendanaan, pertumbuhan bisnis, dan wirausaha digital.",
        "news_queries_id": [
            "startup Indonesia",
            "bisnis rintisan digital Indonesia",
        ],
        "news_queries_global": [
            "startup funding",
            "startup growth",
        ],
        "devto_tags": ["startup", "entrepreneur"],
        "hn_query": "startup",
        "feeds": ["techcrunch", "the_verge"],
        "perspective": (
            "Dukung pertumbuhan startup dengan pengembangan MVP cepat, aplikasi "
            "mobile, dan sistem internal yang siap scale-up."
        ),
        "image_keywords": [
            "startup team",
            "entrepreneur pitch",
            "business growth rocket",
        ],
    },
}

# Fallback untuk pencarian topik kustom di luar 11 kategori resmi
CUSTOM_CATEGORY_KEY = "Topik Kustom"
CUSTOM_CATEGORY_META = {
    "label": "Topik Kustom",
    "description": "Topik spesifik yang dicari pengguna di luar kategori standar.",
    "perspective": (
        "Kaitkan topik ini dengan layanan inti: pembuatan website, "
        "aplikasi mobile, sistem ERP/CRM, dan konsultasi IT untuk membantu bisnis "
        "mengeksekusi peluang di balik tren tersebut."
    ),
    "image_keywords": [
        "digital technology",
        "business technology",
        "indonesia digital",
    ],
}


def get_category_label(category_key: str) -> str:
    """Label UI yang bersih untuk sebuah kategori internal."""
    if category_key in CATEGORIES:
        return CATEGORIES[category_key]["label"]
    if category_key == CUSTOM_CATEGORY_KEY:
        return CUSTOM_CATEGORY_META["label"]
    return category_key


def get_perspective(category_key: str, custom_topic: str = "") -> str:
    """Sudut pandang solusi untuk kategori / topik kustom."""
    if category_key in CATEGORIES:
        return CATEGORIES[category_key]["perspective"]
    base = CUSTOM_CATEGORY_META["perspective"]
    if custom_topic:
        return f'Topik "{custom_topic}": {base}'
    return base


def get_image_keywords(category_key: str, custom_topic: str = "") -> list[str]:
    """Saran kata kunci gambar sampul (bahasa Inggris untuk Freepik/Pinterest)."""
    if category_key in CATEGORIES:
        return list(CATEGORIES[category_key]["image_keywords"])
    keywords = list(CUSTOM_CATEGORY_META["image_keywords"])
    cleaned = " ".join(custom_topic.split()).strip()
    if cleaned:
        keywords = [f"{cleaned} technology", f"{cleaned} business"] + keywords
    return keywords
