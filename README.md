# IPTV Public Indonesia

Kumpulan playlist IPTV publik dan EPG (XMLTV) untuk aplikasi IPTV.

## Playlist

| Playlist | URL |
|---|---|
| Utama | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.m3u |
| OTT | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist-ott.m3u |
| Dengan EPG | https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.epg.m3u |

Playlist utama berisi 327 entri: 209 channel live dan 118 entri film/VOD.

## Playlist Kategori

| Kategori | Channel | File |
|---|---:|---|
| Indonesia | 15 | [indonesia.m3u](playlists/indonesia.m3u) |
| Sports | 21 | [sports.m3u](playlists/sports.m3u) |
| Kids | 7 | [kids.m3u](playlists/kids.m3u) |
| News | 6 | [news.m3u](playlists/news.m3u) |
| Religion | 3 | [religion.m3u](playlists/religion.m3u) |
| Documentary | 2 | [documentary.m3u](playlists/documentary.m3u) |
| VOD Indo | 38 | [vod-indo.m3u](playlists/vod-indo.m3u) |

## EPG

| File | Keterangan |
|---|---|
| [epg.xml](epg.xml) | EPG XMLTV, 171 dari 209 channel live, sekitar 11.600 program |
| [playlist.epg.m3u](playlist.epg.m3u) | Playlist dengan `tvg-id` yang sudah cocok dengan EPG |
| [epg-report.txt](epg-report.txt) | Daftar channel yang sudah dan belum mendapat jadwal |

Entri film/VOD tidak memiliki jadwal.

## Struktur Repository

```
iptv-public/
├── playlist.m3u
├── playlist-ott.m3u
├── playlist.epg.m3u
├── epg.xml
├── epg-report.txt
├── build_epg.py
├── playlists/
├── update-script/
└── .github/workflows/
```

## Script

| Script | Fungsi |
|---|---|
| `split_playlist.py` | Memisahkan playlist per kategori |
| `create_ott.py` | Membuat playlist OTT |
| `validate_playlist.py` | Memeriksa format playlist dan URL stream |
| `build_epg.py` | Membuat EPG dan playlist dengan `tvg-id` yang cocok |

## Catatan

- Ketersediaan channel bergantung pada sumber stream masing-masing.
- Tidak semua stream aktif atau dapat diputar di semua aplikasi.
- Dukungan EPG bergantung pada kecocokan `tvg-id` dan aplikasi IPTV.
- Gunakan hanya sumber siaran yang memiliki izin untuk didistribusikan secara publik.

## Lisensi

Hak cipta atas nama channel, logo, program, dan konten siaran tetap dimiliki oleh pemegang hak masing-masing.
