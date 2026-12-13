"""Turn the raw e-ÇED export into the data file the ÇED Radar page reads.

    python scraper/build_data.py announcements.raw.json data/announcements.json

What it does:
  * normalises the table columns (province, district, project, owner, sector, type, date)
  * pulls the public-hearing (Halkın Katılım Toplantısı) date and the village/locality
    out of the free-text "Detay" field, since the portal has no separate column for them
  * places each project on the map at its district centre (OSM boundaries), falling back
    to the province centre
  * computes the dates a resident actually cares about:
      - hearing date for HKT notices
      - the 30-day window to take a ÇED decision to administrative court
        (İYUK art. 20/A fast-track procedure, counted from the online announcement)
"""
import difflib
import json
import re
import sys
from datetime import date, datetime, timedelta

LAWSUIT_DAYS = 30  # İYUK art. 20/A fast-track procedure for ÇED decisions

COLS = {
    "İl": "province", "İlçe": "district", "Proje Adı": "project", "Proje Sahibi": "owner",
    "Sektör": "sector", "Alt Sektör": "subsector", "Toplantı/Karar Tipi": "type",
    "Tarih": "date", "Proje Türü": "annex",
}

TYPE_KIND = {
    "HKT": "hearing",
    "ÇED Süreci Başlayan": "started",
    "ÇED Gerekli Değil/ÇED Olumlu": "decision",
    "ÇED Olumlu": "decision",
    "ÇED Olumsuz": "decision",
    "ÇED Gerekli/ÇED Raporu Hazırlanmalıdır": "decision",
    "Nihai Karar": "decision",
    "İptal/İade": "other",
    "IDK": "other",
}

MONTHS_TR = {"ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6, "temmuz": 7,
             "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12}


def tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper().strip()


def parse_date(s: str):
    s = (s or "").strip()
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


HEARING_RE = re.compile(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})\s*tarihinde[^.]{0,80}?Halk[ıi]n Kat[ıi]l[ıi]m", re.I)
HEARING_TIME_RE = re.compile(r"saat\s*(\d{1,2})[:.](\d{2})", re.I)
VILLAGE_RE = re.compile(r"([A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ]+(?:\s[A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ]+)?)\s+(Köyü|Mahallesi|mevkii|Mevkii|Mevkisi|mevkiindeki)", re.U)


def extract(detail: str):
    out = {}
    if not detail:
        return out
    m = HEARING_RE.search(detail)
    if m:
        d, mo, y = map(int, m.groups())
        try:
            out["hearing_date"] = date(y, mo, d).isoformat()
        except ValueError:
            pass
        t = HEARING_TIME_RE.search(detail)
        if t:
            out["hearing_time"] = f"{int(t.group(1)):02d}:{t.group(2)}"
    v = VILLAGE_RE.search(detail)
    if v:
        out["locality"] = f"{v.group(1)} {v.group(2).replace('mevkiindeki', 'mevkii')}"
    return out


def fold(s: str) -> str:
    """Accent- and case-insensitive key: the portal and OSM spell districts differently."""
    s = re.sub(r"\(.*?\)", "", tr_upper(s)).strip()
    return s.translate(str.maketrans("ÇĞİIÖŞÜÂÎÛ", "CGIIOSUAIU")).replace(" ", "")


_INDEX = {}


def locate(geo, p, di):
    """District centre for (province, district); falls back to the province centre."""
    if not _INDEX:
        for k, v in geo["districts"].items():
            pk, dk = k.split("|")
            _INDEX.setdefault(fold(pk), {})[fold(dk)] = v
    pf, df = fold(p), fold(di)
    dists = _INDEX.get(pf, {})
    if df in ("MERKEZ", "") and pf in dists:  # OSM names the central district after the province
        return dists[pf]
    if df in dists:
        return dists[df]
    for alt in re.findall(r"\((.*?)\)", di):  # e.g. KALE(DEMRE)
        if fold(alt) in dists:
            return dists[fold(alt)]
    close = difflib.get_close_matches(df, list(dists), n=1, cutoff=0.85)
    return dists[close[0]] if close else None


def main(src, dst, centroids_path="data/tr_centroids.json"):
    raw = json.load(open(src, encoding="utf-8"))
    geo = json.load(open(centroids_path, encoding="utf-8"))
    rows, seen = [], set()
    for r in raw["rows"]:
        rec = {COLS.get(k, k): v for k, v in r.items() if not k.startswith("_")}
        rec.pop("Detay", None)
        d = parse_date(rec.get("date"))
        if not d:
            continue
        key = (rec.get("project"), rec.get("type"), rec.get("date"), rec.get("district"))
        if key in seen:  # the portal lists some notices twice
            continue
        seen.add(key)
        rec["date"] = d.isoformat()
        rec["kind"] = TYPE_KIND.get(rec.get("type", ""), "other")
        rec.update(extract(rec.get("detail", "")))
        p, di = tr_upper(rec.get("province", "")), tr_upper(rec.get("district", ""))
        ll = locate(geo, p, di)
        rec["geo_precision"] = "district" if ll else "province"
        ll = ll or geo["provinces"].get(p)
        if ll:
            rec["lat"], rec["lon"] = ll
        if rec["kind"] == "decision":
            rec["lawsuit_deadline"] = (d + timedelta(days=LAWSUIT_DAYS)).isoformat()
        files = [u for u in rec.get("links", []) if "eced.csb.gov.tr" in u]
        if files:
            rec["file_url"] = files[0]
        rec.pop("links", None)
        rows.append(rec)
    rows.sort(key=lambda x: x["date"], reverse=True)
    out = {
        "collected_at": raw.get("collectedAt"),
        "source": "https://eced-duyuru.csb.gov.tr/eced-prod/duyurular.xhtml",
        "count": len(rows),
        "rows": rows,
    }
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print(f"{len(rows)} notices -> {dst}; by kind: {kinds}; "
          f"hearing dates parsed: {sum(1 for r in rows if r.get('hearing_date'))}; "
          f"district-level geo: {sum(1 for r in rows if r['geo_precision'] == 'district')}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
