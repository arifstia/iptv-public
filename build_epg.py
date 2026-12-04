#!/usr/bin/env python3
"""
build_epg.py — bikin EPG (XMLTV) untuk playlist IPTV.

Cara kerja:
  1. Baca playlist M3U (lokal atau URL).
  2. Download beberapa feed EPG publik (epgshare01).
  3. Cocokkan channel playlist ke channel EPG (id, nama, alias, negara).
  4. Tulis epg.xml + playlist.epg.m3u (tvg-id sudah disesuaikan) + laporan.

Jalanin:  python3 build_epg.py
Butuh:    Python 3.9+ (tanpa dependensi luar)
"""

import gzip
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timedelta, timezone

# ----------------------------------------------------------------------------
# Konfigurasi
# ----------------------------------------------------------------------------

PLAYLIST = os.environ.get(
    "PLAYLIST",
    "https://raw.githubusercontent.com/arifstia/iptv-public/main/playlist.m3u",
)

EPG_URL = os.environ.get("EPG_URL", "epg.xml")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(OUT_DIR, "cache")

# Feed EPG publik. Tambah/hapus sesuai kebutuhan.
SOURCES = [
    "https://epgshare01.online/epgshare01/epg_ripper_ID1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_MY1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_SG1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_UK1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_US2.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_CA2.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_AU1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_IT1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_DE1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_FR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_ES1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_PL1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_PT1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_RO1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_HR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_RS1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_GR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_NL1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_BR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_AR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_CZ1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_ZA1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_TR1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_AL1.xml.gz",
    # EPG Indonesia tambahan (Trans7, TransTV, dll.)
    "https://raw.githubusercontent.com/AqFad2811/epg/main/indonesia.xml",
]

# Sumber tambahan: jadwal di-scrape langsung dari tivie.id.
# Beberapa channel cuma terdaftar di feed publik tapi jadwalnya kosong.
TIVIE_TARGETS = [
    # (slug tivie, id EPG, nama tampil)
    ("cnnindonesia", "CNNIndonesia.id", "CNN Indonesia"),
    ("mentaritv", "MentariTV.id", "Mentari TV"),
    ("rtv", "Rajawali.TV.id", "Rajawali TV"),
]

MAXSTREAM_TARGETS = [
    # (site id Maxstream, id EPG, nama tampil)
    ("0_do3tuwa9", "CNBC.Indonesia.id", "CNBC Indonesia"),
    ("0_9km1pl2v", "Rodja.TV.id", "Rodja TV"),
    ("0_voqn75wc", "MQTV.id", "MQTV"),
    ("0_1qolvnju", "My.Kidz.id", "My Kidz"),
]

# Group yang isinya film/VOD — memang nggak punya jadwal, dilewati.
VOD_GROUPS = {"INDONESIA™ VIP", "VOD INDO"}

# Berapa hari ke depan jadwal yang disimpan (termasuk sisa hari ini).
DAYS_AHEAD = 3
# Simpan jadwal yang sudah lewat berapa jam (biar player nggak kosong di awal).
HOURS_BACK = 6

# --- Alias manual: nama playlist (normal) -> channel id di feed EPG ----------
ALIASES = {
    # Indonesia
    "indosiar": "Indosiar.id",
    "mnctv": "MNCTV.id",
    "gtv": "GTV.id",
    "rcti": "RCTI.id",
    "sctv": "SCTV.id",
    "antv": "ANTV.id",
    "inews": "iNews.id",
    "metrotv": "Metro.TV.id",
    "transtv": "TransTV.id",
    "trans7": "Trans7.id",
    "cnnindonesia": "CNN.Indonesia.id",
    "cnbcindonesia": "CNBC.Indonesia.id",
    "tvone": "tvOne.id",
    "kompastv": "Kompas.TV.id",
    "moji": "Moji.id",
    "tvrinasional": "TVRI.id",
    "mdtvnet": "MDTV.id",
    "beritasatu": "Berita.Satu.id",
    "mqtu": "MQTV.id",
    "rodjatv": "Rodja.TV.id",
    "realmadridtv": "Real.Madrid.TV.id",
    "realmadridtvenglish": "Real.Madrid.TV.id",
    # Indonesia sports
    "spotv1": "SPOTV.id",
    "spotv2": "SPOTV.2.id",
    "nbatv": "NBA.id",
    "soccerchannel": "Soccer.Channel.id",
    "sportstars1": "Sportstars.id",
    "sportstars2": "Sportstars.2.id",
    "beinsport1": "Bein.1.id",
    "beinsport2": "Bein.2.id",
    "beinsport3": "Bein.3.id",
    "beinsport1english": "Bein.1.id",
    "beinsport2english": "Bein.2.id",
    "beinsport3english": "Bein.3.id",
    "alqurankareem": "Al.Quran.Al.Kareem.id",
    # Kids / lain-lain
    "mentaritv": "Mentari.TV.id",
    "mykidz": "My.Kidz.id",
    "aniplus": "Aniplus.id",
    "nickelodeon": "Nickelodeon.id",
    "nickelodeonmaxstream": "Nickelodeon.id",
    "rajawalitv": "Rajawali.TV.id",
    "moonbugkids": "Moonbug.id",
    "lovenature": "Love.Nature.id",
    # UK
    "skysportsf1": "SkySp.F1.HD.uk",
    "skysportsarena": "SkySp+.uk",
    "skysportsfootball": "SkySp.Fball.HD.uk",
    "skysportsmainevent": "SkySpMainEvHD.uk",
    "skysportspremierleague": "SkySp.PL.HD.uk",
    "skysportsgolf": "SkySp.Golf.HD.uk",
    "skysportscricket": "SkySp.Cricket.uk",
    "tntsports1": "TNT.Sports.1.HD.uk",
    "tntsports2": "TNT.Sports.2.HD.uk",
    "tntsports3": "TNT.Sports.3.HD.uk",
    "tntsport4": "TNT.Sports.4.HD.uk",
    "tntsportsultimate": "TNT.Sports.Ultimate.HD.uk",
    # US / Kanada
    "usanetworkeast": "USA.Network.HD.us2",
    "usanetworkwest": "USA.Network.HD.(Pacific).us2",
    "cbssportnetwork": "CBS.Sports.Network.HD.us2",
    "cbssportsnetwork": "CBS.Sports.Network.HD.us2",
    "foxsport1": "FS1.Fox.Sports.1.HD.us2",
    "foxsport2": "FS2.Fox.Sports.2.HD.us2",
    "tenischannel": "Tennis.Channel.HD.us2",
    "wwe": "WWE.Network.us2",
    "tsn1": "TSN.1.ca2",
    "tsn2": "TSN.2.HD.ca2",
    "tsn3": "TSN.3.HD.ca2",
    # Brasil / Argentina
    "sportv1": "São.Paulo/SP..SporTV.HD.³.br",
    "sportv2": "São.Paulo/SP..SporTV.2.HD.³.br",
    "sportv3": "São.Paulo/SP..SporTV.3.HD.³.br",
    "tycsport": "Canal.TyC.Sports.ar",
    "tr|beinsport3": "Beinsports.3.tr",
    # Afrika Selatan
    "supersportgrandstand": "GRANDSTAND.za",
    "supersportmaximo": "MAXIMO.1.za",
    # Yunani
    "novasport1": "Novasports1.gr",
    "novasport2": "Novasports2.gr",
    "novasport3": "Novasports3.gr",
    "novasport4": "Novasports4.gr",
    "novasport5": "Novasports5.gr",
    "novasport6": "Novasports6.gr",
    "novasportspremierleague": "Novasports.Premier.League..gr",
    # Malaysia
    "astroarena1": "Astro.Arena.my",
    "astrobadminton1": "Astro.Badminton.my",
    # Polandia
    "elevensport1": "Eleven.Sports.1.pl",
    "elevensport2": "Eleven.Sports.2.pl",
    "elevensport3": "Eleven.Sports.3.pl",
    "elevensport4": "Eleven.Sports.4.pl",
    # tambahan
    "arenasport1premium": "Arena.PREMIUM.1.rs",
    "arenasport2premium": "Arena.PREMIUM.2.rs",
    "arenasport3premium": "Arena.PREMIUM.3.rs",
    "cnasingapore": "CNA.(HD).sg",
    "astrobadminton2": "Astro.Badminton.my",
}

# Prefix negara di nama playlist -> kode negara feed.
COUNTRY_PREFIXES = {
    "uk": "uk", "gb": "uk",
    "it": "it", "de": "de", "fr": "fr", "es": "es", "pl": "pl", "pt": "pt",
    "ro": "ro", "hr": "hr", "sr": "rs", "rs": "rs", "ex-yu": "rs",
    "nl": "nl", "cz": "cz", "gr": "gr", "br": "br", "ar": "ar", "arg": "ar",
    "tr": "tr", "dstv": "za", "za": "za", "id": "id", "us": "us", "usa": "us",
    "ca": "ca", "au": "au", "my": "my", "sg": "sg", "be": "be", "ch": "ch",
}

QUALITY_WORDS = r"\b(fhd|uhd|hd|sd|4k|8k|h265|hevc|fps|raw)\b"
ID_SUFFIXES = {
    "id", "manual", "tv", "uk", "us", "us2", "fr", "de", "it", "es", "pt",
    "pl", "ro", "hr", "rs", "gr", "nl", "br", "ar", "cz", "za", "tr", "ca",
    "ca2", "au", "my", "sg", "hk", "kr", "jp", "cn", "com", "net",
}


# ----------------------------------------------------------------------------
# Util
# ----------------------------------------------------------------------------

def log(*a):
    print(*a, file=sys.stderr, flush=True)


def norm(s: str) -> str:
    """Normalisasi nama channel untuk pencocokan."""
    s = s.lower()
    s = s.replace("&amp;", "&").replace("&", " and ")
    s = re.sub(r"\(.*?\)", " ", s)          # buang isi kurung
    s = re.sub(QUALITY_WORDS, " ", s)
    s = re.sub(r"[ⓧ®™]", " ", s)
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def split_country(name: str):
    """Pisahkan prefix negara, mis. 'UK: Sky Sports F1' -> ('uk', 'Sky Sports F1')."""
    m = re.match(r"^\s*([A-Za-z][A-Za-z\-]{1,6})\s*:\s*(.+)$", name)
    if not m:
        return None, name
    code = COUNTRY_PREFIXES.get(m.group(1).lower())
    if code:
        return code, m.group(2)
    return None, name


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "channel"


def id_fits(tvg_id: str, name: str) -> bool:
    """Cek apakah tvg-id di playlist 'masuk akal' untuk nama channel ini."""
    core = tvg_id
    if "." in core:
        head, tail = core.rsplit(".", 1)
        if tail.lower() in ID_SUFFIXES:
            core = head
    a, b = norm(core), norm(name)
    if not a or not b:
        return False
    return a in b or b in a


def fetch(url: str, dest: str) -> str:
    """Download ke cache (kalau belum ada / masih segar)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and time.time() - os.path.getmtime(dest) < 6 * 3600:
        return dest
    tmp = dest + ".part"
    log(f"  ↓ {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 EPG-builder"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    os.replace(tmp, dest)
    return dest


def open_maybe_gz(path: str):
    with open(path, "rb") as f:
        magic = f.read(2)
    if magic == b"\x1f\x8b":
        return gzip.open(path, "rb")
    return open(path, "rb")


def parse_time(s: str):
    s = s.strip()
    fmt = "%Y%m%d%H%M%S %z" if " " in s else "%Y%m%d%H%M%S"
    try:
        return datetime.strptime(s, fmt)
    except ValueError:
        return None


def fmt_time(dt: datetime) -> str:
    return dt.strftime("%Y%m%d%H%M%S %z")


# ----------------------------------------------------------------------------
# 1. Baca playlist
# ----------------------------------------------------------------------------

def read_playlist(src: str):
    if re.match(r"^https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0 EPG-builder"})
        text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8-sig")
    else:
        text = open(src, encoding="utf-8-sig").read()

    channels, cur, order = [], None, 0
    for line in text.splitlines():
        line = line.rstrip("\r")
        if line.startswith("#EXTINF"):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            name = line.split(",", 1)[1].strip() if "," in line else ""
            cur = {
                "order": order,
                "tvg_id": attrs.get("tvg-id", "").strip(),
                "tvg_name": attrs.get("tvg-name", "").strip(),
                "logo": attrs.get("tvg-logo", "").strip(),
                "group": attrs.get("group-title", "").strip(),
                "name": name,
                "raw_extinf": line,
            }
            order += 1
        elif line.startswith("#EXTGRP:") and cur:
            cur["group"] = line.split(":", 1)[1].strip()
        elif line and not line.startswith("#") and cur:
            cur["url"] = line.strip()
            channels.append(cur)
            cur = None
    return channels


# ----------------------------------------------------------------------------
# 2. Baca feed EPG (pass 1: channel saja)
# ----------------------------------------------------------------------------

def scan_channels(path: str):
    """Return (list of (channel_id, [display names]), {channel_id: jumlah programme})."""
    out, counts = [], {}
    try:
        with open_maybe_gz(path) as fh:
            for _, elem in ET.iterparse(fh, events=("end",)):
                if elem.tag == "channel":
                    cid = elem.get("id", "")
                    names = [e.text.strip() for e in elem.findall("display-name") if e.text]
                    out.append((cid, names))
                    elem.clear()
                elif elem.tag == "programme":
                    cid = elem.get("channel", "")
                    counts[cid] = counts.get(cid, 0) + 1
                    elem.clear()
    except Exception as e:  # feed rusak? lewati saja
        log(f"  ! gagal baca {path}: {e}")
    return out, counts


# ----------------------------------------------------------------------------
# 3. Pencocokan
# ----------------------------------------------------------------------------

def build_index(scanned):
    """normalized name -> list of (channel_id, country, prog). Juga index id."""
    by_name, by_id = {}, {}
    for _, chans, counts in scanned:
        for cid, names in chans:
            country = cid.rsplit(".", 1)[-1].lower() if "." in cid else None
            prog = counts.get(cid, 0)
            by_id[cid.lower()] = (cid, country, prog)
            for n in names:
                key = norm(n)
                if key:
                    by_name.setdefault(key, []).append((cid, country, prog))
    return by_name, by_id


def match(channel, by_name, by_id):
    """Return (channel_id, score) atau (None, 0).

    Semua kandidat dikumpulkan, lalu yang punya jadwal (programme > 0)
    diprioritaskan supaya nggak nyangkut ke channel 'stub' tanpa jadwal.
    """
    raw = channel["name"]
    country, bare = split_country(raw)
    bare_key, full_key = norm(bare), norm(raw)
    tvgid = channel["tvg_id"].lower()

    cands = []  # (cid, score)

    # a. alias manual (bisa dibatasi negara: "cz|novasport1")
    alias = None
    if country:
        alias = ALIASES.get(f"{country}|{bare_key}")
    alias = alias or ALIASES.get(bare_key) or ALIASES.get(full_key)
    if alias and alias.lower() in by_id:
        cands.append((by_id[alias.lower()][0], 100))

    # b. nama persis (setelah buang prefix negara / kualitas)
    for key in (bare_key, full_key):
        for cid, ccountry, _ in by_name.get(key, []):
            cands.append((cid, 95 if (country and ccountry == country) else 90))

    # c. tvg-id persis
    if tvgid and tvgid in by_id:
        cands.append((by_id[tvgid][0], 85))

    # d. cocok longgar: buang akhiran "channel/tv/television"
    for key in (bare_key, full_key):
        stripped = re.sub(r"(channel|tv|television)$", "", key)
        if stripped and stripped != key:
            for cid, ccountry, _ in by_name.get(stripped, []):
                cands.append((cid, 80 if (country and ccountry == country) else 75))

    if not cands:
        return None, 0

    # kalau nama punya prefix negara (UK:, IT:, dst), utamakan feed negara itu.
    if country:
        same = [c for c in cands if by_id[c[0].lower()][1] == country]
        if same:
            cands = same
        else:
            strong = [c for c in cands if c[1] >= 95]
            if not strong:
                return None, 0
            cands = strong

    # dedupe: simpan skor tertinggi per channel id
    best = {}
    for cid, score in cands:
        if cid not in best or score > best[cid]:
            best[cid] = score

    with_prog = [c for c in best if by_id[c.lower()][2] > 0]
    pool = with_prog or list(best)
    pool.sort(key=lambda c: (-best[c], -by_id[c.lower()][2]))
    return pool[0], best[pool[0]]


# ----------------------------------------------------------------------------
# 4. Ambil programme (pass 2) hanya untuk channel yang dipakai
# ----------------------------------------------------------------------------

def grab_programmes(path, wanted_ids, out_ids_for, window_start, window_stop):
    """Append (out_id, start_dt, stop_dt, info) untuk tiap channel yang dipakai."""
    result = []
    if not wanted_ids:
        return result
    keep = {"title", "sub-title", "desc", "category", "icon", "date", "episode-num"}
    with open_maybe_gz(path) as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            if elem.tag != "programme":
                continue
            cid = elem.get("channel")
            outs = out_ids_for.get(cid)
            if not outs:
                elem.clear()
                continue
            start = parse_time(elem.get("start", ""))
            stop = parse_time(elem.get("stop", ""))
            if not start or not stop or stop <= start or stop <= window_start or start >= window_stop:
                elem.clear()
                continue
            info = []
            for child in elem:
                if child.tag not in keep:
                    continue
                item = {"tag": child.tag, "text": (child.text or "").strip()}
                for k, v in child.attrib.items():
                    item[k] = v
                info.append(item)
            for out_id in outs:
                result.append((out_id, start, stop, info))
            elem.clear()
    return result


# ----------------------------------------------------------------------------
# 5. Tulis output
# ----------------------------------------------------------------------------

def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def write_epg(path, channels, programmes):
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<tv generator-info-name="iptv-epg-builder" '
                'generator-info-url="https://github.com/arifstia/iptv-public">\n')
        for ch in channels:
            f.write(f'  <channel id="{esc(ch["epg_id"])}">\n')
            f.write(f'    <display-name>{esc(ch["name"])}</display-name>\n')
            if ch.get("tvg_name") and ch["tvg_name"] != ch["name"]:
                f.write(f'    <display-name>{esc(ch["tvg_name"])}</display-name>\n')
            if ch.get("logo"):
                f.write(f'    <icon src="{esc(ch["logo"])}" />\n')
            f.write('  </channel>\n')
        for out_id, start, stop, info in programmes:
            f.write(f'  <programme start="{fmt_time(start)}" stop="{fmt_time(stop)}" '
                    f'channel="{esc(out_id)}">\n')
            for item in info:
                tag = item["tag"]
                attrs = "".join(
                    f' {k}="{esc(v)}"' for k, v in item.items()
                    if k not in ("tag", "text", "src")
                )
                if tag == "icon" and "src" in item:
                    f.write(f'    <icon src="{esc(item["src"])}" />\n')
                elif item["text"] or attrs:
                    f.write(f'    <{tag}{attrs}>{esc(item["text"])}</{tag}>\n')
            f.write('  </programme>\n')
        f.write('</tv>\n')


def http_get_text(url, timeout=45):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 EPG-builder"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def build_tivie_feed(dest):
    """Ambil jadwal dari tivie.id lalu tulis sebagai feed XMLTV kecil."""
    now = datetime.now(timezone(timedelta(hours=7)))
    dates = [now - timedelta(days=1), now, now + timedelta(days=1)]
    chans, programmes = [], []
    for slug, epg_id, name in TIVIE_TARGETS:
        chans.append({"epg_id": epg_id, "name": name, "tvg_name": "", "logo": ""})
        seen = set()
        for d in dates:
            url = f"https://tivie.id/channel/{slug}/{d:%Y%m%d}"
            try:
                html = http_get_text(url)
            except Exception as e:
                log(f"  ! tivie {slug} {d:%Y%m%d}: {e}")
                continue
            for block in re.findall(
                r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S
            ):
                try:
                    data = json.loads(block)
                except Exception:
                    continue
                for ev in data if isinstance(data, list) else [data]:
                    if not isinstance(ev, dict) or ev.get("@type") != "BroadcastEvent":
                        continue
                    try:
                        start = datetime.fromisoformat(ev["startDate"])
                        stop = datetime.fromisoformat(ev["endDate"])
                    except Exception:
                        continue
                    if (epg_id, start, stop) in seen:
                        continue
                    seen.add((epg_id, start, stop))
                    info = [{"tag": "title", "text": (ev.get("name") or name).strip()}]
                    desc = (ev.get("description") or "").strip()
                    if desc:
                        info.append({"tag": "desc", "text": desc})
                    programmes.append((epg_id, start, stop, info))
        log(f"      tivie {slug}: {sum(1 for p in programmes if p[0] == epg_id)} programme")
    write_epg(dest, chans, programmes)
    return dest


def build_maxstream_feed(dest):
    """Jadwal dari API Maxstream (CNBC Indonesia, Rodja TV, MQTV, My Kidz)."""
    chans, programmes = [], []
    for site_id, epg_id, name in MAXSTREAM_TARGETS:
        chans.append({"epg_id": epg_id, "name": name, "tvg_name": "", "logo": ""})
        url = f"https://vmp.maxstream.tv/api/v3/videos/{site_id}/schedules"
        try:
            data = json.loads(http_get_text(url))
        except Exception as e:
            log(f"  ! maxstream {name}: {e}")
            continue
        seen = set()
        events = []
        for day in data.get("data") or []:
            for ev in day.get("metadata") or []:
                if ev.get("parentId") not in (None, site_id):
                    continue
                try:
                    # Maxstream menulis waktu WIB tapi diberi akhiran "Z".
                    start = datetime.fromisoformat(
                        (ev.get("startTime") or "").replace("Z", "+07:00"))
                    stop = datetime.fromisoformat(
                        (ev.get("endTime") or "").replace("Z", "+07:00"))
                except Exception:
                    continue
                if (start, stop) in seen:
                    continue
                seen.add((start, stop))
                info = [{"tag": "title", "text": (ev.get("tvProgram") or name).strip()}]
                desc = (ev.get("description") or "").strip()
                if desc:
                    info.append({"tag": "desc", "text": desc})
                events.append((start, stop, info))
        # Beberapa channel punya dua versi jadwal yang tumpang tindih.
        # Ambil satu urutan saja biar tidak dobel/overlap di player.
        events.sort(key=lambda x: (x[0], x[1]))
        last, kept = None, 0
        for start, stop, info in events:
            if last and start < last:
                continue
            programmes.append((epg_id, start, stop, info))
            last = stop
            kept += 1
        log(f"      maxstream {name}: {kept} programme")
    write_epg(dest, chans, programmes)
    return dest


def write_patched_playlist(src_channels, path):
    """Tulis ulang playlist dengan tvg-id yang sudah pasti cocok."""
    lines = [f'#EXTM3U x-tvg-url="{EPG_URL}"']
    for ch in sorted(src_channels, key=lambda c: c["order"]):
        ext = ch["raw_extinf"]
        new_id = ch.get("epg_id") or ch["tvg_id"] or slug(ch["name"])
        if 'tvg-id="' in ext:
            ext = re.sub(r'tvg-id="[^"]*"', f'tvg-id="{new_id}"', ext, count=1)
        else:
            ext = ext.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-id="{new_id}"', 1)
        lines.append(ext)
        if ch.get("group") and "#EXTGRP:" not in ext:
            lines.append(f'#EXTGRP:{ch["group"]}')
        lines.append(ch["url"])
        lines.append("")
    open(path, "w", encoding="utf-8").write("\n".join(lines))


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    t0 = time.time()
    os.makedirs(CACHE_DIR, exist_ok=True)

    log("[1/5] Baca playlist…")
    channels = read_playlist(PLAYLIST)
    live = [c for c in channels if c["group"] not in VOD_GROUPS]
    log(f"      {len(channels)} entri ({len(live)} live, {len(channels)-len(live)} VOD dilewati)")

    log("[2/5] Download feed EPG…")
    local = []
    for url in SOURCES:
        try:
            local.append(fetch(url, os.path.join(CACHE_DIR, url.rsplit("/", 1)[-1])))
        except Exception as e:
            log(f"  ! skip {url}: {e}")

    # Jadwal tambahan yang cuma ada di tivie.id / Maxstream.
    for fname, builder, label in (
        ("tivie.xml", build_tivie_feed, "tivie.id"),
        ("maxstream.xml", build_maxstream_feed, "Maxstream"),
    ):
        fp = os.path.join(CACHE_DIR, fname)
        if not (os.path.exists(fp) and time.time() - os.path.getmtime(fp) < 3600):
            log(f"[2b/5] Ambil jadwal {label}…")
            try:
                builder(fp)
            except Exception as e:
                log(f"  ! gagal {label}: {e}")
        if os.path.exists(fp):
            local.append(fp)

    log("[3/5] Scan daftar channel EPG…")
    scanned = []
    for p in local:
        chans, counts = scan_channels(p)
        log(f"      {os.path.basename(p)}: {len(chans)} channel, {sum(counts.values())} programme")
        scanned.append((p, chans, counts))
    by_name, by_id = build_index(scanned)

    log("[4/5] Cocokkan…")
    matched, unmatched = [], []
    used_ids = set()
    for ch in live:
        cid, score = match(ch, by_name, by_id)
        if cid and score >= 70:
            tvg_id = ch["tvg_id"]
            if tvg_id and id_fits(tvg_id, ch["name"]):
                out_id = tvg_id
            else:
                out_id = slug(ch["name"])
            base, n = out_id, 2
            while out_id in used_ids:
                out_id = f"{base}-{n}"
                n += 1
            used_ids.add(out_id)
            ch["epg_id"] = out_id
            ch["src_id"] = cid
            ch["score"] = score
            matched.append(ch)
        else:
            unmatched.append(ch)

    log(f"      cocok: {len(matched)} / {len(live)} live channel")

    log("[5/5] Ambil jadwal…")
    now = datetime.now(timezone.utc)
    w_start = now - timedelta(hours=HOURS_BACK)
    w_stop = now + timedelta(days=DAYS_AHEAD)

    src_to_outs = defaultdict(list)
    for ch in matched:
        src_to_outs[ch["src_id"]].append(ch["epg_id"])

    # Kalau satu id channel ada di beberapa feed, pilih satu feed saja:
    # yang punya programme paling banyak. Biar jadwal tidak dobel.
    best_src = {}
    for p, chans, counts in scanned:
        for cid, _ in chans:
            if cid not in src_to_outs:
                continue
            n = counts.get(cid, 0)
            if cid not in best_src or n > best_src[cid][1]:
                best_src[cid] = (p, n)

    per_path = defaultdict(dict)
    for cid, (p, _n) in best_src.items():
        per_path[p][cid] = src_to_outs[cid]

    programmes = []
    for p, sub in per_path.items():
        got = grab_programmes(p, set(sub), sub, w_start, w_stop)
        log(f"      {os.path.basename(p)}: {len(got)} programme")
        programmes.extend(got)

    # Buang duplikat persis (channel + waktu mulai + selesai).
    seen = set()
    unique = []
    for row in programmes:
        key = (row[0], row[1], row[2])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    programmes = unique

    programmes.sort(key=lambda x: (x[0], x[1]))

    epg_path = os.path.join(OUT_DIR, "epg.xml")
    write_epg(epg_path, matched, programmes)
    log(f"      → {epg_path}")

    write_patched_playlist(channels, os.path.join(OUT_DIR, "playlist.epg.m3u"))

    report = [f"Live channel cocok: {len(matched)}/{len(live)}  "
              f"(programme: {len(programmes)})\n", "=== COCOK ==="]
    for ch in matched:
        report.append(f"[{ch['score']:3d}] {ch['name']:<45} -> {ch['epg_id']:<35} ({ch['src_id']})")
    report.append("\n=== BELUM COCOK (live) ===")
    for ch in unmatched:
        report.append(f"      {ch['name']:<45} [{ch['group']}]")
    open(os.path.join(OUT_DIR, "epg-report.txt"), "w", encoding="utf-8").write("\n".join(report))

    log(f"Selesai dalam {time.time()-t0:.1f}s. "
        f"{len(matched)} channel, {len(programmes)} programme.")


if __name__ == "__main__":
    main()
