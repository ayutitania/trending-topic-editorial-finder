# Trending Topic & Editorial Research Finder

**Aplikasi online:** https://trending-topic-editorial-finder-titania.streamlit.app/

Dashboard riset editorial internal berbasis Python + Streamlit. Aplikasi menarik berita teknologi & bisnis digital 7 hari terakhir, mengelompokkan topik serupa menjadi klaster tren, memberi skor, menyusun paket brief siap tulis, dan mengekspor kalender editorial ke Excel.

## Fitur Utama

- **11 kategori standar** (multi-select dengan pilihan awal kosong, tombol Pilih Semua dan Kosongkan) dan **Topik Kustom** dengan Dynamic Google News RSS Query.
- **Mode Gelap:** toggle tema terang/gelap di sidebar tanpa menghilangkan fitur apa pun.
- **Sumber data:** Google News RSS Indonesia (`hl=id&gl=ID&ceid=ID:id`) & Global (`hl=en-US&gl=US&ceid=US:en`) dengan `when:7d`, 8 RSS blog teknis, Dev.to Public API, dan Hacker News Algolia API.
- **Caching 1 jam** (`@st.cache_data(ttl=3600)`) + tombol **Paksa Refresh Data Terbaru**.
- **Topic clustering:** `TfidfVectorizer(ngram_range=(1, 2))` + `cosine_similarity`, threshold `0.30` per kategori.
- **Skor Tren:** `(2.0 × Sumber Unik) + (1.5 × Jumlah Artikel Serupa) + log10(1 + Engagement) + Bonus Lokal`.
  Bonus Lokal default `2.5` (slider `0.0–5.0`) agar berita Indonesia dapat bersaing dengan artikel global berengagement tinggi.
- **Paket brief:** Judul Trending, badge sumber (Lokal/Global) & kategori, skor tren di kotak skor, Sudut Pandang Solusi, Kata Kunci Gambar Sampul, 1–3 tautan referensi, dan daftar artikel klaster.
- **Peringatan judul:** setelah data berhasil ditarik, hero menampilkan peringatan bahwa judul yang disarankan adalah judul artikel milik media lain dan hanya untuk referensi riset.
- **Ekspor Excel (.xlsx):** kalender editorial siap dibagikan ke tim konten.

## Struktur Proyek

```text
trending-topic-editorial-finder/
├── .streamlit/
│   └── config.toml          # Tema tampilan Streamlit
├── app.py                   # Entry point UI Streamlit, kartu hasil, ekspor Excel
├── config_categories.py     # Master 11 kategori, feed URL, sudut pandang, keyword gambar
├── scraper_engine.py        # Google News RSS, RSS blog, Dev.to API, Hacker News API
├── text_mining.py           # Preprocessing, TF-IDF clustering, Trend Scoring
├── PROJECT_BRIEF.md         # Spesifikasi sistem
├── README.md                # Panduan ini
└── requirements.txt         # Dependensi Python
```

## Cara Menjalankan

```powershell
# 1. (Disarankan) buat virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependensi
pip install -r requirements.txt

# 3. Jalankan dashboard
streamlit run app.py
```

Browser akan terbuka di `http://localhost:8501`.

### Uji via Terminal

```powershell
python scraper_engine.py   # uji penarikan data Google News, Dev.to, HN, RSS blog
python text_mining.py      # uji clustering & scoring dengan data demo
```

## Catatan Teknis

- Google News RSS sesekali membalas HTTP 429 saat banyak query paralel; scraper melakukan retry dengan backoff. Jika suatu sumber gagal, sumber lain tetap diproses.
- Skor Tren memakai logaritma basis 10 agar komponen engagement (ratusan reactions/points) sebanding dengan bobot sumber/liputan; dengan Bonus Lokal default `2.5`, berita lokal singel (skor dasar `6.0`) berada di sekitar artikel global berengagement tinggi.
- Kolom Excel: Kategori, Judul Trending, Skor Tren, Jumlah Artikel Serupa, Sumber Unik, Jenis Sumber, Total Engagement, Sudut Pandang Solusi, Kata Kunci Gambar Sampul, Media Peliput, Referensi 1–3, Tanggal Riset.
