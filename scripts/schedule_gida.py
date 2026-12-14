"""Gıda Mühendisliği 2026-2027 Güz ders programı PDF'ini yapılandırılmış JSON'a çevirir (çevrimdışı, LLM'siz).

PDF'in tuhaflıkları:
- Tablo gün başına bir kez tekrarlanan başlık satırlarıyla gelir; gün hücresi dikey yazılmış ve ters sırada
  ("İSE\\nT\\nR\\nA\\nZ\\nA\\nP" = PAZARTESİ), yalnız günün ilk satırında dolu, aşağı doğru taşınır.
- Her satır bir saat başı dilimidir; ders saati 45 dakikadır (08:30 -> 08:30-09:15). Cuma 14:00, 15:00 gibi
  farklı başlangıçlar da aynı kuralla çözülür. Ders adı boş satır (öğle arası) atlanır.
- Sütunlar sınıf başına (Dersin Adı, Öğr. Üyesi, Derslik); öğretim elemanı adı JSON'a yazılmaz.
- Ders adlarında "(2024 ve sonrası kayıtlılar)" gibi ekler var; eşleşme için atılır.
- PDF'te seçmeli yuva etiketi yok; havuz dersleri için yuva adı plandaki yuvanın numarasız havuz adıdır ("Seçmeli 7"); numaralı yuvalar aynı havuzu paylaşır.

Komut: python -m scripts.schedule_gida
"""
import json
import re
from datetime import datetime, timedelta

import pdfplumber

import config
from tools import gpa, graduation
from tools.schedule import DAYS, SCHEDULE_PATH, load_schedule, slot_base_name

PLAN_PATH = config.DATA_DIR / "muhendislik" / "gida" / "mufredat" / "gida_2024-2025.json"  # pack manifestinden bağımsız (manifest bu çıktıyı bekler)
PDF_PATH = config.DATA_DIR / "muhendislik" / "gida" / "ders_programi" / "gıda 2026-2027 güz ders programı.pdf"
OUT_PATH = config.DATA_DIR / "muhendislik" / "gida" / "ders_programi" / "gida_2026-2027_guz.json"
SOURCE = "BAİBÜ Gıda Mühendisliği Bölümü 2026-2027 Güz Dönemi Ders Programı (data/gıda 2026-2027 güz ders programı.pdf)"
COLUMNS = {1: (2, 4), 2: (5, 7), 3: (8, 10), 4: (11, 13)}  # sınıf -> (ders adı, derslik) sütunu
ALIASES = {"Gıda İş Etiği": "Gıda ve İş Etiği", "A.İ.İ.T. I": "Atatürk İlkeleri ve İnkılap Tarihi I"}
SUFFIX_RE = re.compile(r"\s*\([^)]*\)\s*$")
DAY_KEYS = {gpa.course_key(d): d for d in DAYS[:5]}


def _day(cell):
    """Dikey ve ters yazılmış gün hücresi -> gün adı."""
    return DAY_KEYS.get(gpa.course_key(cell.replace("\n", "")[::-1]))


def _hours(start):
    end = datetime.strptime(start, "%H:%M") + timedelta(minutes=45)
    return f"{start}-{end:%H:%M}"


def _lookups(plan):
    codes, pools = {}, {}
    for c in graduation.plan_courses(plan):
        codes.setdefault(gpa.course_key(c["ad"]), c["kod"])
    for slot in plan["secmeli_yuvalar"]:
        for m in slot["havuz"]:
            pools.setdefault(m["kod"], slot_base_name(slot["ad"]))
    return codes, pools


def parse_pdf(path=PDF_PATH, plan=None):
    plan = plan or json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    codes, pools = _lookups(plan)
    with pdfplumber.open(path) as pdf:
        table = pdf.pages[0].extract_tables()[0]
    blocks, day = [], None
    for row in table:
        if row[0] == "Gün" or row[1] is None:
            continue
        day = (_day(row[0]) if row[0] else None) or day
        for grade, (name_col, room_col) in COLUMNS.items():
            name = SUFFIX_RE.sub("", (row[name_col] or "").strip())
            if not name:
                continue
            room, hour = (row[room_col] or "").strip(), _hours(row[1])
            last = next((b for b in reversed(blocks) if (b["gun"], b["sinif"], b["ders"], b["derslik"])
                         == (day, grade, name, room)), None)
            if last and int(row[1][:2]) == int(last["saatler"][-1][:2]) + 1:
                last["saatler"].append(hour)
                continue
            code = codes.get(gpa.course_key(ALIASES.get(name, name)))
            blocks.append({"gun": day, "sinif": grade, "ders": name, "kod": code, "sube": "A",
                           "yuva": pools.get(code), "derslik": room, "saatler": [hour]})
    return blocks


def write_schedule(path=OUT_PATH):
    shared = load_schedule(SCHEDULE_PATH)  # akademik takvim bölümler arasında ortak
    data = {"kaynak": SOURCE, "donem": "2026-2027 Güz",
            **{k: shared[k] for k in ("ders_baslangic", "ders_bitis", "takvim_kaynak", "tatiller")},
            "derslikler": {}, "dersler": parse_pdf()}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    from collections import Counter
    written = write_schedule()
    print(f"{len(written['dersler'])} ders bloğu yazıldı: {OUT_PATH}")
    print(Counter(b["gun"] for b in written["dersler"]))
    print("Eşleşmeyen:", sorted({b["ders"] for b in written["dersler"] if b["kod"] is None}))
