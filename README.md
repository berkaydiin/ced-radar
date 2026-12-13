# ÇED Radar

**Live demo:** https://berkaydiin.github.io/ced-radar/
**Key phrase:** *After the headlines*

Kaz Dağları was national news in the summer of 2019. Its environmental impact approval (ÇED Olumlu) was signed in 2013. Cerattepe led the news in February 2016, eight months after its second approval. Akbelen was cleared in July 2023, two and a half years after its forest permit. In all three cases the country found out after the paperwork was done.

The headlines are gone. The way these approvals reach the public has not got better. Every ÇED notice in Türkiye is posted on one government web list ([eced-duyuru.csb.gov.tr](https://eced-duyuru.csb.gov.tr/eced-prod/duyurular.xhtml)). It has no alerts, no map and no export, and the public hearing date sits inside a paragraph of legal text you only see after clicking a button. Since the March 2026 amendment to the ÇED Regulation, hearings are announced on official websites and local notice boards; the newspaper ad is no longer mentioned.

ÇED Radar reads that list and turns it into something a resident can use:

- a map of every recent notice, placed at its district
- a filter by province, district, notice type and keyword, with a shareable link for each view ("everything in my district")
- the **public hearing date** pulled out of the free text, with an "add to calendar" file
- a **countdown to the court deadline** for each decision (30 days, İYUK art. 20/A)
- an "Act now" list: hearings in the next 30 days and court windows closing within 10 days

In the snapshot used for the demo (the 1,460 most recent notices, posted 21 October to 11 December 2026), there are 46 public hearings scheduled in the next 30 days and 670 decisions. One of those 670 decisions was negative.

---

## 1. Why this matters

A ÇED decision is usually the last point where people who live next to a quarry, mine, power plant or waste facility can change it. There are two tools: speak at the public hearing, or take the decision to administrative court within 30 days. Both depend on knowing about the project in time.

The numbers show how rarely the process says no. From 1993 to 2019, 54 projects got a negative ÇED decision, against roughly 70,000 that were approved or exempted ([Evrensel](https://www.evrensel.net/haber/397087/ced-verileri-aciklandi-26-yilda-yalnizca-54-proje-icin-olumsuz-karari-verildi)). In 2024 the portal posted 12,863 announcements ([Evrensel](https://www.evrensel.net/haber/538700/1-yilda-12-bin-863-ced-duyurusu)). That is about 35 a day, spread over 81 provinces, with no way to follow your own district.

The cases on the demo page show the cost. Planned tree loss at Kaz Dağları was 45,650 in the ÇED report; TEMA estimated 195,000 were cut. At Cerattepe the ÇED covered 22 hectares and a court later annulled a 240-hectare operating permit. At Akbelen, Danıştay ordered a new expert review of the "outside ÇED scope" decision in 2025, after the forest had been cleared.

Every country runs some kind of environmental impact process, and most publish notices the same way: a list on a ministry site. The method here (read the list, extract dates, map it, count down deadlines) would carry over.

## 2. Who else is working on this

What we searched (3 November 2026):

- GitHub code search for `eced-duyuru.csb.gov.tr`: 12 files, all lists of Turkish government domains. No scraper, tracker or dataset.
- GitHub repository search for ÇED / e-ÇED tools: nothing relevant ("ECED" matches university course codes).
- Web search for ÇED alert, tracking or map tools: none found. The Ekoloji Kolektifi citizen guide tells people to check the ministry and provincial "Duyurular" pages by hand ([guide, PDF](https://www.stgm.org.tr/sites/default/files/2020-09/ekoloji-kolektifi-derneginden-yurttaslar-icin-ced-sureci-takip-rehberi_0.pdf)).
- The ministry publishes a yearly ÇED metadata PDF. It is a backward-looking summary, not a live list.
- Journalists (Evrensel, BirGün, Bianet) report yearly totals and individual cases.

What we did not check: whether groups like Ekoloji Birliği or Kuzey Ormanları Savunması run internal trackers that are not public. If one exists, ÇED Radar's data and code are open and could feed it.

## 3. Why 24 hours was enough to start

The hard part is not the interface. It is getting the data out of a JSF/PrimeFaces page that has no API. The collector in `scraper/scrape_browser.js` runs inside the open portal page, asks the page's own table for 100 rows at a time, and opens each notice's detail text the same way the "Detay" button does. `scraper/build_data.py` then parses hearing dates and localities, places each notice at its district centre and computes the court deadline.

Next steps, in order:

1. Run the collector every day (it currently runs by hand) and keep a history, so notices can't quietly disappear.
2. E-mail or Telegram alerts per district.
3. Put projects at their real location. The project file (Başvuru Dosyası) usually has coordinates; reading them needs PDF parsing.
4. Partner with a bar association environment commission or an NGO, so an alert comes with someone who can act on it.

## What is in this repository

| Path | What it is |
| --- | --- |
| `index.html` | The whole site: map, filters, Act now list, table, case timelines |
| `data/announcements.json` | 1,460 notices collected on 13 December 2026, cleaned |
| `data/ced_announcements_raw.json` | The raw export from the portal, as collected |
| `data/cases.json` | Kaz Dağları, Cerattepe and Akbelen timelines, with sources |
| `data/tr_centroids.json` | District and province centres from OpenStreetMap boundaries |
| `scraper/scrape_browser.js` | Collector that runs inside the e-ÇED portal page |
| `scraper/build_data.py` | Parser: hearing dates, localities, coordinates, deadlines |
| `vendor/leaflet/` | Leaflet 1.9.4 (BSD-2-Clause), for the map |

To rebuild the data: open the portal, paste `scrape_browser.js` into the browser console, run `await cedRadarCollect()`, then `python scraper/build_data.py announcements.raw.json data/announcements.json`.

## Limitations

- **One snapshot.** The demo data was collected once, on 13 December 2026. It is not updated automatically yet.
- **Location is approximate.** Each point is the centre of its district, not the project site. About 18% of notices fall back to the province centre because district names don't match between the portal and OpenStreetMap (most are "Merkez").
- **Hearing dates come from free text.** All 108 hearing notices in this snapshot had a date we could read, but a change in wording would break the pattern. The portal gives no venue or time; the notice says to ask the provincial directorate.
- **The court deadline is a guide.** 30 days from the posting date under İYUK art. 20/A. When the clock starts can be argued in court. This is not legal advice.
- **We only cover what the ministry posts.** Projects declared "outside ÇED scope", as at Akbelen, may never appear on the list.
- **Case timelines** come from news reports. The Kaz Dağları approval date (August 2013) is the company's own statement.

## Sources for the case timelines

- Kaz Dağları: [Serbestiyet](https://serbestiyet.com/haberler/gundem/tum-yonleriyle-tartismali-maden-projesi-3769/), [Wikipedia](https://en.wikipedia.org/wiki/Kirazli_gold_mine), [Diken](https://www.diken.com.tr/350-bin-agac-kesilmisti-kaz-daglarinda-altin-arayan-sirketin-izni-iptal-edilmis/)
- Cerattepe: [Hürriyet](https://www.hurriyet.com.tr/gundem/turkiyenin-en-buyuk-cevre-davasinda-son-karar-40511344), [Bianet](https://bianet.org/haber/danistay-cerrattepe-de-madenin-onunu-acti-188068), [BirGün](https://www.birgun.net/haber/cerattepe-de-240-hektarlik-isletme-izni-karari-iptal-edildi-238360)
- Akbelen: [Medyascope](https://medyascope.tv/2023/07/26/ikizkoyluler-akbelen-ormanindaki-kiyima-engel-olmak-icin-agaclara-sarildi/), [Wikipedia](https://en.wikipedia.org/wiki/Akbelen_Forest), [Cumhuriyet](https://www.cumhuriyet.com.tr/turkiye/akbelen-in-ced-kapsam-disi-kararina-danistay-dan-ret-2425822)
- ÇED Regulation amendment, Resmî Gazete 5 March 2026, no. 33187 ([summary](https://www.alomaliye.com/2026/03/05/ced-yonetmeligi-degisti-ced-gerekli-degildir-kaldirildi-ced-raporu-hazirlanmalidir-donemi-basladi/))

## AI use

<!-- Berk: write this section yourself. -->

## Team

Unwatched: Mustafa Berk Aydın and Egemen Altun, Üsküdar American Academy, Istanbul.

Data: e-ÇED announcement portal, T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı. Map data © OpenStreetMap contributors (ODbL). Map tiles © CARTO.
