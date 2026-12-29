# PROJECT BRIEF: Trending Topic & Editorial Research Finder

## 1. Konteks & Tujuan Proyek
Aplikasi web internal berbasis **Python + Streamlit** untuk membantu tim konten internal (software house & konsultan solusi digital) melakukan riset ide artikel secara otomatis dan berbasis data.

### Masalah yang Diselesaikan
* Pencarian ide artikel secara manual memakan waktu dan sulit membandingkan banyak sumber berita dalam waktu cepat.
* Sulit mengukur topik mana yang benar-benar sedang *trending* di berbagai media dibandingkan sekadar berita baru biasa.

### Target Output Sistem
Aplikasi ini **bukan** generator artikel otomatis penuh, melainkan **Editorial Research Dashboard** yang menghasilkan paket *brief* siap tulis berisi:
1. **Judul Asli Trending** (dari berita & forum teknologi 7 hari terakhir).
2. **Skor Tren & Metrik Liputan** (seberapa banyak media berbeda yang membahas topik serupa + skor interaksi).
3. **Tautan Referensi Sumber** (1–3 URL asli untuk bahan riset penulisan).
4. **Sudut Pandang Solusi** (arahan mengaitkan berita dengan jasa pembuatan website, aplikasi mobile, sistem ERP/CRM, atau konsultasi IT).
5. **Saran Kata Kunci Gambar Sampul** (untuk pencarian aset di Freepik/Pinterest sebelum diedit di Canva).
6. **Ekspor Kalender Editorial (`.xlsx`)** untuk koordinasi tim konten.

---

## 2. Arsitektur Tech Stack & Struktur Direktori
Gunakan pendekatan modular agar logika *scraping*, *text mining*, dan *UI* terpisah dengan rapi:

```text
trending-topic-editorial-finder/
├── .streamlit/
│   └── config.toml          # Konfigurasi tema tampilan Streamlit
├── app.py                   # Entry point UI Streamlit, filter sidebar, kartu hasil, & ekspor Excel
├── config_categories.py     # Master data 11 kategori standar, feed URL, & pemetaan sudut pandang
├── scraper_engine.py        # Modul pengambilan data RSS (feedparser) & REST API (Dev.to/HN) + Dynamic Query
├── text_mining.py           # Preprocessing teks, TF-IDF + Cosine Similarity clustering, & Trend Scoring
├── PROJECT_BRIEF.md         # Dokumen spesifikasi sistem ini
└── requirements.txt         # Dependensi Python
```

### Dependensi Wajib (`requirements.txt`)
* `streamlit`
* `pandas`
* `requests`
* `feedparser`
* `scikit-learn`
* `openpyxl`

---

## 3. Aturan Bisnis & Spesifikasi Teknis (WAJIB DIPATUHI AGENT)

### A. Master Data Kategori (11 Kategori Standar)
Sistem berfokus pada **11 kategori standar** berikut (pertahankan key internal sesuai CMS, dengan label UI yang bersih):
1. `Artificial Intelligencee` (Label UI: Artificial Intelligence)
2. `Karir`
3. `Web Development`
4. `Teknologi`
5. `Mobile Apps`
6. `Riset & Inovasi IT`
7. `Strategi Bisnis`
8. `Infrastruktur TI`
9. `Projek & Solusi Digital`
10. `Event`
11. `Start Up`

**Fitur Pencarian Kategori di UI:**
* **Multi-Select / Dropdown Kategori:** Pengguna dapat memilih satu atau beberapa dari 11 kategori standar sekaligus.
* **Custom Topic Search:** Input teks bebas agar pengguna dapat mencari topik spesifik di luar 11 kategori menggunakan *Dynamic Google News RSS Query Builder*.

### B. Sumber Data & Mekanisme Pembaruan (*Real-Time* + *Caching*)
* **Sumber Primer:**
  * **Google News RSS Indonesia (`hl=id&gl=ID&ceid=ID:id`):** Menggunakan parameter `when:7d` dan kata kunci Bahasa Indonesia yang relevan dengan fokus tiap kategori agar berita lokal Indonesia terambil secara konsisten.
  * **Google News RSS Global (`hl=en-US&gl=US&ceid=US:en`):** Menggunakan parameter `when:7d` untuk tren teknologi internasional.
  * **RSS Blog Teknis:** Hugging Face, TechCrunch, The Verge, web.dev, Android Developers, MIT Tech Review, AWS Blog, Cloudflare Blog.
  * **Dev.to Public API (`https://dev.to/api/articles?tag={tag}&top=7`):** Untuk mendapatkan metrik interaksi nyata (`public_reactions_count`).
* **Aturan Caching:** Gunakan `@st.cache_data(ttl=3600)` pada fungsi penarikan data per kategori agar aplikasi cepat dan terhindar dari *rate-limit* Google News saat pengujian berulang, namun sediakan tombol **"Paksa Refresh Data Terbaru"** untuk memaksa penarikan ulang dari internet.

### C. Algoritma Text Mining & Penyeimbangan Skor Tren (Berita Lokal vs Global)
1. **Preprocessing (`text_mining.py`):**
   * Hapus nama media di akhir judul RSS (pola regex: `\s+[-|]\s+[^-|]+$`).
   * Lakukan *case folding* dan pembersihan karakter non-alfanumerik.
2. **Topic Clustering:**
   * Gunakan `TfidfVectorizer(ngram_range=(1, 2))` dan `cosine_similarity` dengan ambang batas (*threshold*) kemiripan sekitar `0.28 - 0.32` di dalam masing-masing kategori.
3. **Formula Skor Tren (Penyeimbangan Sumber Lokal Indonesia):**
   * RSS berita tidak memiliki metrik *likes/reactions* seperti Dev.to. Oleh karena itu, sistem wajib memberikan bobot kompensasi pada sumber berbahasa Indonesia (`is_local = True`) agar berita lokal Indonesia dapat bersaing dan tampil seimbang dengan artikel global dari Dev.to:
     $$\text{Skor Tren} = (W_{\text{sumber}} \times \text{Jumlah Sumber Unik}) + (W_{\text{liputan}} \times \text{Jumlah Artikel Serupa}) + \log(1 + \text{Engagement}) + \text{Bonus Lokal}$$
   * Nilai default `Bonus Lokal = 2.5` untuk sumber berita Indonesia, dan dapat diatur secara dinamis oleh pengguna melalui slider di sidebar UI (`0.0` – `5.0`).

---

## 4. Standar Antarmuka Pengguna (UI/UX Streamlit)
* **Layout:** `st.set_page_config(layout="wide")` dengan tampilan bersih dan terstruktur.
* **Sidebar Kontrol:**
  * Pilihan Kategori: Multi-select 11 Kategori Standar (dengan tombol *"Pilih Semua"*) + kolom input *Topik Kustom*.
  * Filter Bahasa / Sumber: *Semua Sumber (Indonesia + Global)*, *Khusus Berita Indonesia*, atau *Khusus Global*.
  * Slider *Prioritas Berita Lokal Indonesia* (`0.0` – `5.0`, default `2.5`).
  * Slider *Jumlah Topik per Kategori* (`3` – `10`, default `5`).
  * Tombol *Jalankan Riset* & tombol *Paksa Refresh Data Terbaru*.
* **Area Utama:**
  * Ringkasan metrik singkat (Total Artikel Ditarik, Jumlah Klaster Trending, Kategori Aktif).
  * Tampilan hasil dalam bentuk **Kartu / Expander Terstruktur** yang memuat: Judul Trending, Kotak Skor Tren, Label Sumber (Lokal/Global) & Kategori, Sudut Pandang Solusi, Keyword Gambar Canva, dan link referensi yang bisa diklik.
  * Peringatan di area hero setelah data berhasil ditarik: judul yang disarankan merupakan judul artikel media lain, gunakan hanya sebagai referensi riset, dan jangan menyalin judul atau isi artikel secara mentah.
  * Tombol **Download Excel (`.xlsx`)** di bagian atas hasil riset.

---

## 5. Tahapan Implementasi Bertahap
1. **Tahap 1 (Fondasi):** Buat `requirements.txt`, `config_categories.py`, dan `scraper_engine.py` lalu uji penarikan data via terminal.
2. **Tahap 2 (Engine Analisis):** Buat `text_mining.py`.
3. **Tahap 3 (Dashboard UI):** Rakit `app.py` dan uji coba seluruh 11 kategori serta fitur ekspor Excel.