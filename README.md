# 🇮🇩 IPTV Public Indonesia

Kumpulan playlist IPTV publik dan EPG (XMLTV) untuk aplikasi IPTV yang mendukung format M3U dan XMLTV.

## 📺 Playlist IPTV

Playlist utama berisi **327 entri**: 209 channel live + 118 entri film/VOD.

| Playlist | URL |
|---|---|
| Utama | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.m3u |
| OTT | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist-ott.m3u |
| Dengan EPG (`tvg-id` sudah cocok) | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.epg.m3u |

## 📂 Playlist Berdasarkan Kategori

Semua playlist kategori bisa dipakai terpisah.

| Kategori | Channel | File |
|---|---:|---|
| Indonesia | 15 | [indonesia.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/indonesia.m3u) |
| Sports | 21 | [sports.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/sports.m3u) |
| Kids | 7 | [kids.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/kids.m3u) |
| News | 6 | [news.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/news.m3u) |
| Religion | 3 | [religion.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/religion.m3u) |
| Documentary | 2 | [documentary.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/documentary.m3u) |
| VOD Indo | 38 | [vod-indo.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlists/vod-indo.m3u) |

Playlist kategori dibuat otomatis dari `playlist.m3u` setiap kali playlist utama berubah. File `movies.m3u` dan `music.m3u` disiapkan untuk nanti kalau kategorinya sudah ada isinya.

## 📅 Electronic Program Guide (EPG)

EPG berisi **jadwal program** (judul, jam mulai–selesai, deskripsi) untuk channel di playlist. Datanya diambil dari feed EPG publik [epgshare01](https://epgshare01.online), lalu dicocokkan berdasarkan nama channel, `tvg-id`, alias, dan negaranya.

| File | Keterangan |
|---|---|
| [epg.xml](https://raw.githubusercontent.com/arifstia/iptv-public/main/epg.xml) | EPG XMLTV siap pakai |
| [playlist.epg.m3u](https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.epg.m3u) | Playlist dengan `tvg-id` yang sudah disamakan dengan EPG |
| [epg-report.txt](https://raw.githubusercontent.com/arifstia/iptv-public/main/epg-report.txt) | Laporan channel yang dapat/belum dapat jadwal |

**Cakupan saat ini:** 171 dari 209 channel live mendapat jadwal, sekitar 11.600 program untuk 3 hari ke depan. Entri film/VOD dilewati karena memang tidak punya jadwal.

### Cara pakai

1. Tambahkan `playlist.epg.m3u` sebagai playlist di aplikasi IPTV. Bisa juga pakai playlist biasa.
2. Buka pengaturan EPG aplikasi, masukkan URL `epg.xml`.
3. Refresh EPG.

Kalau memakai playlist sendiri, pastikan nilai `tvg-id` tiap channel sama dengan `id` channel di `epg.xml`. Paling gampang: pakai `playlist.epg.m3u` yang sudah beres.

### Kalau menambah channel baru

- Channel umum (RCTI, SCTV, BeIN, Sky Sports, ESPN, dsb.) biasanya langsung dapat jadwal karena sudah ada di feed.
- Channel langka/lokal bisa belum ada di feed publik, sehingga masuk daftar "belum cocok" di `epg-report.txt`.
- Untuk channel yang belum dapat, tambahkan feed baru di `SOURCES` atau alias di `ALIASES` pada `build_epg.py`.
- Setiap `playlist.m3u` di-push, workflow EPG ikut jalan dan `playlist.epg.m3u` dibuat ulang otomatis.

## 📱 Cara Menambahkan Playlist

1. Salin URL playlist yang diinginkan.
2. Buka aplikasi IPTV yang mendukung M3U.
3. Pilih menu tambah playlist lewat URL.
4. Tempel URL-nya, lalu simpan.
5. Untuk EPG, isi URL `epg.xml` di pengaturan EPG aplikasi.

## 🛠️ Struktur Repository

```
iptv-public/
├── README.md
├── playlist.m3u
├── playlist-ott.m3u
├── playlist.epg.m3u
├── epg.xml
├── epg-report.txt
├── build_epg.py
├── playlists/
│   ├── indonesia.m3u
│   ├── sports.m3u
│   ├── kids.m3u
│   ├── news.m3u
│   ├── religion.m3u
│   ├── documentary.m3u
│   ├── movies.m3u
│   ├── music.m3u
│   └── vod-indo.m3u
├── update-script/
│   ├── split_playlist.py
│   ├── create_ott.py
│   └── validate_playlist.py
└── .github/workflows/
    ├── auto-update.yml
    └── epg.yml
```

## ⚙️ Script

| Script | Fungsi |
|---|---|
| `split_playlist.py` | Memisahkan playlist utama per kategori. |
| `create_ott.py` | Membuat playlist OTT. |
| `validate_playlist.py` | Memeriksa format playlist dan URL stream. |
| `build_epg.py` | Membuat `epg.xml`, `playlist.epg.m3u`, dan `epg-report.txt`. |

`build_epg.py` tidak butuh dependensi luar, cukup Python 3.9+. Bisa dijalankan manual:

```bash
python3 build_epg.py
```

## 🔄 Pembaruan Otomatis

| Workflow | Kapan jalan | Yang diperbarui |
|---|---|---|
| `auto-update.yml` | Saat `playlist.m3u` atau script berubah | `playlist-ott.m3u`, `playlists/` |
| `epg.yml` | Tiap hari 03:00 WIB, saat `playlist.m3u` berubah, atau manual | `epg.xml`, `playlist.epg.m3u`, `epg-report.txt` |

Keduanya juga bisa dijalankan manual dari tab **Actions** di GitHub. URL raw selalu mengikuti perubahan terbaru di branch `main`.

## ⚠️ Catatan

- Ketersediaan channel bergantung pada sumber stream masing-masing.
- Tidak semua stream aktif atau bisa diputar di semua aplikasi.
- Dukungan EPG bergantung pada kecocokan `tvg-id` dan aplikasi IPTV.
- Gunakan hanya sumber siaran yang memiliki izin untuk didistribusikan secara publik.

## 📄 Lisensi dan Penggunaan

Repository ini menyediakan struktur playlist dan referensi sumber untuk penggunaan IPTV.

Hak cipta atas nama channel, logo, program, dan konten siaran tetap dimiliki oleh pemegang hak masing-masing.
