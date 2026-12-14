"""Ders programı: veri PDF'le karşılaştırılır, gün ve filtreler elle hesaplanmış değerlerle sınanır. LLM yok.

Beklenen bloklar kaynak PDF'ten (data/2026_27_Güz_Lisans_v2.pdf) elle okunmuştur; her sınıftan bir örnek gün.
"""
from datetime import date

import pytest

from tools import schedule

DATA = schedule.load_schedule()
WEDNESDAY = date(2026, 10, 21)


def blocks(day, grade, name):
    return [(b["saatler"][0][:5] + "-" + b["saatler"][-1][-5:], b["sube"], b["yuva"], b["derslik"])
            for b in DATA["dersler"] if b["gun"] == day and b["sinif"] == grade and b["ders"] == name]


def test_saved_schedule_matches_the_pdf():
    assert DATA["dersler"] == schedule.parse_pdf()


def test_first_year_monday_with_aliased_name():
    assert blocks("Pazartesi", 1, "Matematik I") == [("13:30-18:15", None, None, "227")]


def test_second_year_wednesday_room_change_splits_the_block():
    assert blocks("Çarşamba", 2, "Elektrik Devreleri") == [("13:30-15:15", "B", None, "D.L."),
                                                          ("15:30-18:15", "B", None, "326")]


def test_third_year_tuesday_sections():
    assert blocks("Salı", 3, "Mikroişlemciler") == [("13:30-16:15", "A", None, "327"),
                                                    ("16:30-18:15", "A", None, "D.L.")]
    assert blocks("Salı", 3, "İşletim Sistemleri I") == [("08:30-13:15", "A", None, "326"),
                                                         ("13:30-18:15", "B", None, "326")]


def test_fourth_year_thursday_elective_slot():
    assert blocks("Perşembe", 4, "Bilişim Hukuku") == [("12:30-15:15", None, "Seç VII", "326")]


def test_fifth_day_is_friday():
    assert blocks("Cuma", 2, "Veri Yapıları") == [("08:30-13:15", "A", None, "B.L."), ("13:30-18:15", "B", None, "B.L.")]


@pytest.mark.parametrize("text, expected", [
    ("yarın", date(2026, 10, 22)),
    ("bugün", WEDNESDAY),
    ("PERŞEMBE", date(2026, 10, 22)),
    ("çarşamba", WEDNESDAY),
    ("salı", date(2026, 10, 27)),
    ("2026-10-29", date(2026, 10, 29)),
])
def test_day_is_resolved_from_today(text, expected):
    assert schedule.resolve_day(text, WEDNESDAY) == expected


def test_unknown_day_is_reported():
    with pytest.raises(ValueError):
        schedule.resolve_day("geçen hafta", WEDNESDAY)


def test_republic_day_is_a_holiday():
    result = schedule.lookup(DATA, date(2026, 10, 29))
    assert (result["durum"], result["dersler"]) == ("tatil", [])


def test_republic_day_eve_drops_lessons_from_13_00():
    result = schedule.lookup(DATA, date(2026, 10, 28), grade=1)
    assert [(b["ders"], b["saatler"][0][:5], b["saatler"][-1][-5:]) for b in result["dersler"]] == [
        ("Bilgisayar Mühendisliğine Giriş", "08:30", "10:15"),
        ("Kariyer Planlama", "11:30", "12:15"),
        ("Atatürk İlkeleri ve Inkilap Tarihi I", "12:30", "13:15"),
    ]


def test_weekend_and_outside_the_teaching_period():
    assert schedule.lookup(DATA, date(2026, 10, 24))["durum"] == "hafta_sonu"
    assert schedule.lookup(DATA, date(2027, 1, 5))["durum"] == "donem_disi"


def test_filter_by_course_name_accepts_the_schedule_spelling():
    result = schedule.lookup(DATA, date(2026, 10, 26), courses=["Sensör Ağları", "bilişim hukuku"])
    assert [b["ders"] for b in result["dersler"]] == ["Sensor Ağları"]      # Bilişim Hukuku perşembe


def test_my_courses_from_the_transcript():
    transcript = {"dersler": [
        {"yil": 2025, "donem": "Bahar", "kod": "1906003032015", "ad": "Algoritma Analizi", "akts": 6, "not": "BB"},
        {"yil": 2026, "donem": "Güz", "kod": "1906004232018", "ad": "Bilişim Hukuku", "akts": 4, "not": None},
        {"yil": 2026, "donem": "Güz", "kod": "1906004112015", "ad": "Yapay Zeka", "akts": 4, "not": None},
    ]}
    codes = schedule.current_course_codes(transcript)
    assert codes == {"1906004232018", "1906004112015"}
    assert schedule.current_course_codes({"dersler": []}) == set()      # dersi olmayan transkript
    thursday = schedule.lookup(DATA, date(2026, 10, 22), codes=codes)
    assert [b["ders"] for b in thursday["dersler"]] == ["Bilişim Hukuku"]


def test_llm_text_has_time_section_slot_and_room():
    text = schedule.schedule_text(schedule.lookup(DATA, date(2026, 10, 27), grade=3, courses=["Mikroişlemciler"]), DATA)
    assert "- 13:30-16:15 Mikroişlemciler (A şubesi), 3. sınıf, 327" in text
    assert "- 16:30-18:15 Mikroişlemciler (A şubesi), 3. sınıf, Donanım Laboratuvarı" in text


# --- Bu dönem açılan seçmeliler ---------------------------------------------------------------
# Beklenenler ders programındaki "(Seç III)" gibi yuva etiketlerinden elle okunmuştur (data/2026_27_Güz_Lisans_v2.pdf).
PLAN = schedule.graduation.load_plan()
OFFERED = schedule.offered_electives(DATA, PLAN)


def slot(name):
    return next(s for s in OFFERED["yuvalar"] if s["ad"] == name)


def test_offered_electives_come_from_the_slot_labels():
    assert sorted(c["ad"] for c in slot("Seçmeli III")["acilan"]) == [
        "Kablosuz Algılayıcı Ağlar", "Mühendislik Ekonomisi", "Programlama Dilleri Temelleri", "Web Programlama"]
    assert sorted(c["ad"] for c in slot("Seçmeli V")["acilan"]) == [
        "Doğal Dil İşleme", "Makine Öğrenmesine Giriş", "Paralel Hesaplama", "Veri Yönetişimi"]
    assert sorted(c["ad"] for c in slot("Seçmeli VII")["acilan"]) == [
        "Bilişim Hukuku", "Nesnelerin İnterneti", "Sensor Ağları", "Veri Madenciliği", "Yapay Sinir Ağları",
        "Yapay Zeka", "İleri Veri Tabanı Yönetim Sistemleri"]


def test_pool_courses_without_a_label_are_not_offered():
    assert slot("Seçmeli III")["acilmayan"] == []
    assert sorted(c["ad"] for c in slot("Seçmeli V")["acilmayan"]) == [
        "Dosya Yapıları", "Gönüllülük Çalışması", "Siber Güvenlik", "Tasarım Desenleri"]
    assert {"Robotik", "Bulanık Mantık", "E Ticaret"} <= {c["ad"] for c in slot("Seçmeli VII")["acilmayan"]}


def test_spring_slots_are_not_offered_this_term():
    for name in ("Seçmeli IV", "Seçmeli VI", "Seçmeli VIII"):
        s = slot(name)
        assert (s["durum"], s["acilan"]) == ("acilmiyor", []), name
        assert len(s["acilmayan"]) == len(next(p for p in PLAN["secmeli_yuvalar"] if p["ad"] == name)["havuz"])


def test_university_wide_slots_are_unknown_not_closed():
    # Rektörlük ve Alan Dışı seçmelilerini başka birimler açar; bölüm programında olmamaları açılmadıkları demek değil.
    rek = slot("Rek. Seçmeli I")
    assert rek["durum"] == "bilinmiyor" and rek["acilmayan"] == []
    assert [c["ad"] for c in rek["acilan"]] == ["Mühendislik Etiği"]    # bölüm programında etiketsiz geçiyor
    assert slot("Alan Dışı Seçmeli Ders")["durum"] == "bilinmiyor"


def test_offered_course_carries_its_lessons():
    web = next(c for c in slot("Seçmeli III")["acilan"] if c["ad"] == "Web Programlama")
    assert (web["kod"], web["akts"], web["sinif"]) == ("1906002192023", 4, 2)
    assert web["dersler"] and all({"gun", "saatler", "sube", "derslik"} <= set(b) for b in web["dersler"])


def test_every_slot_label_names_a_plan_slot_whose_pool_has_the_course():
    # Veri tutarlılığı: etiket plandaki bir yuvaya, etiketli ders o yuvanın havuzuna karşılık gelmeli.
    slots = {s["ad"]: {m["kod"] for m in s["havuz"]} for s in PLAN["secmeli_yuvalar"]}
    labelled = [(schedule.label_slot_name(b["yuva"]), b["kod"]) for b in DATA["dersler"] if b["yuva"]]
    assert labelled and all(name in slots and code in slots[name] for name, code in labelled)


def test_label_slot_name():
    assert schedule.label_slot_name("Seç III") == "Seçmeli III"
    assert schedule.label_slot_name("Seç VII") == "Seçmeli VII"


@pytest.mark.parametrize("text, expected", [
    ("Seçmeli III", "Seçmeli III"), ("seç iii", "Seçmeli III"), ("SEÇMELİ 3", "Seçmeli III"), ("3", "Seçmeli III"),
    ("Seçmeli VII", "Seçmeli VII"), ("rektörlük seçmeli 1", "Rek. Seçmeli I"), ("Seçmeli I", "Rek. Seçmeli I"),
    ("alan dışı", "Alan Dışı Seçmeli Ders"),
])
def test_slot_is_found_by_its_name_or_number(text, expected):
    assert schedule.find_slot(text, PLAN)["ad"] == expected


def test_unknown_slot_is_reported_with_the_slot_names():
    with pytest.raises(ValueError, match="Seçmeli III"):
        schedule.find_slot("Seçmeli XII", PLAN)


def test_offered_electives_text_for_one_slot():
    text = schedule.offered_electives_text(OFFERED, "Seçmeli III")
    assert text.startswith("2026-2027 Güz dönemi, Seçmeli III (3. yarıyıl, 4 AKTS)")
    assert "- Web Programlama (4 AKTS, 2. sınıf):" in text
    assert "Seçmeli V " not in text and "Kaynak:" in text


def test_offered_electives_text_marks_closed_and_unknown_slots():
    text = schedule.offered_electives_text(OFFERED)
    assert "Seçmeli VIII (8. yarıyıl, 20 AKTS): bu dönem açılmıyor" in text
    assert "Bu dönem açılmayanlar: Dosya Yapıları" in text
    assert "Rek. Seçmeli I" in text and "bölüm ders programında" in text


# --- Aynı havuzu paylaşan numaralı yuvalar (Gıda: "Seçmeli 7 (1)", "(2)", "(3)") ------------------
# Gıda programı havuz derslerini ortak adla ("Seçmeli 7") etiketler; bir dersin hangi numaralı yuvaya sayılacağını
# söylemez. Öğrenci açılan beş dersten üç farklı ders seçip üç yuvayı da doldurur.
import packs  # noqa: E402

GIDA = packs.load_department("muhendislik/gida")
GIDA_PLAN, GIDA_DATA = GIDA.plan_for(None), GIDA.schedule()
GIDA_OFFERED = schedule.offered_electives(GIDA_DATA, GIDA_PLAN)
SEVENTH = ["Beslenme İlkeleri", "Enzim Mühendisliği", "Gıda Ambalajlama", "Gıda Mevzuatı", "Mesleki Yabancı Dil III"]


def gida_slot(name):
    return next(s for s in GIDA_OFFERED["yuvalar"] if s["ad"] == name)


def test_slot_base_name():
    assert schedule.slot_base_name("Seçmeli 7 (2)") == "Seçmeli 7"
    assert schedule.slot_base_name("Seçmeli III") == "Seçmeli III"
    assert schedule.slot_base_name("Alan Dışı Seçmeli Ders") == "Alan Dışı Seçmeli Ders"


def test_gida_labels_name_a_slot_or_a_shared_pool_that_has_the_course():
    pools = {}
    for s in GIDA_PLAN["secmeli_yuvalar"]:
        for name in (s["ad"], schedule.slot_base_name(s["ad"])):
            pools.setdefault(name, set()).update(m["kod"] for m in s["havuz"])
    labelled = [(b["yuva"], b["kod"]) for b in GIDA_DATA["dersler"] if b["yuva"]]
    assert labelled and all(name in pools and code in pools[name] for name, code in labelled)
    assert not any(schedule.slot_base_name(name) != name for name, _ in labelled)   # numaralı yuva etiketi yok


@pytest.mark.parametrize("name", ["Seçmeli 7 (1)", "Seçmeli 7 (2)", "Seçmeli 7 (3)"])
def test_every_numbered_slot_of_a_shared_pool_gets_the_offered_courses(name):
    s = gida_slot(name)
    assert s["durum"] == "acilan_var" and sorted(c["ad"] for c in s["acilan"]) == SEVENTH
    assert len(s["acilan"]) + len(s["acilmayan"]) == 10
    assert s["ortak_havuz"] == {"ad": "Seçmeli 7", "yuvalar": ["Seçmeli 7 (1)", "Seçmeli 7 (2)", "Seçmeli 7 (3)"],
                                "toplam_akts": 9, "ders_sayisi": 3}


def test_shared_pool_of_the_fifth_semester_and_plain_slots():
    assert len(gida_slot("Seçmeli 5 (2)")["acilan"]) == 6
    assert gida_slot("Seçmeli 5 (2)")["ortak_havuz"]["yuvalar"] == ["Seçmeli 5 (1)", "Seçmeli 5 (2)"]
    assert "ortak_havuz" not in gida_slot("Seçmeli 3") and len(gida_slot("Seçmeli 3")["acilan"]) == 4
    assert not any("ortak_havuz" in s for s in OFFERED["yuvalar"])        # Bilgisayar'da numaralı yuva yok


@pytest.mark.parametrize("text, expected", [
    ("Seçmeli 7", "Seçmeli 7 (1)"), ("seçmeli 7", "Seçmeli 7 (1)"), ("7", "Seçmeli 7 (1)"),
    ("Seçmeli 7 (2)", "Seçmeli 7 (2)"), ("Seçmeli 5", "Seçmeli 5 (1)"), ("Seçmeli 5 (2)", "Seçmeli 5 (2)"),
    ("Seçmeli 3", "Seçmeli 3"), ("Alan Dışı Seçmeli Ders", "Alan Dışı Seçmeli Ders"),
    ("alan dışı", "Alan Dışı Seçmeli Ders"), ("Rektörlük Seçmeli Ders", "Rektörlük Seçmeli Ders"),
])
def test_gida_slot_is_found_by_name_or_shared_pool_name(text, expected):
    assert schedule.find_slot(text, GIDA_PLAN)["ad"] == expected


def test_exact_slot_name_wins_over_the_alan_keyword():
    slots = [{"ad": "Alan Dışı Seçmeli Ders", "tur": "alan_disi", "yariyil": 5, "havuz": []},
             {"ad": "Alan Seçmeli 1", "tur": "bolum", "yariyil": 6, "havuz": []}]
    plan = {"secmeli_yuvalar": slots}
    assert schedule.find_slot("Alan Seçmeli 1", plan)["ad"] == "Alan Seçmeli 1"
    assert schedule.find_slot("Alan Dışı Seçmeli Ders", plan)["ad"] == "Alan Dışı Seçmeli Ders"


def test_numbered_slots_with_different_pools_stay_ambiguous():
    slot = lambda n, code: {"ad": f"Seçmeli 7 ({n})", "tur": "bolum", "yariyil": 7,  # noqa: E731
                            "havuz": [{"kod": code, "ad": code, "akts": 3}]}
    with pytest.raises(ValueError, match=r"Seçmeli 7 \(1\), Seçmeli 7 \(2\)"):
        schedule.find_slot("Seçmeli 7", {"secmeli_yuvalar": [slot(1, "X1"), slot(2, "X2")]})


@pytest.mark.parametrize("name", ["Seçmeli 7 (1)", "Seçmeli 7 (2)", "Seçmeli 7"])
def test_shared_pool_text_names_the_slots_and_how_many_courses_are_chosen(name):
    text = schedule.offered_electives_text(GIDA_OFFERED, name)
    assert text.startswith("2026-2027 Güz dönemi, Seçmeli 7 havuzu (7. yarıyıl; Seçmeli 7 (1), Seçmeli 7 (2) ve "
                           "Seçmeli 7 (3) yuvaları bu ortak havuzdan dolar, her biri 3 AKTS; 3 yuva için havuzdan "
                           "3 farklı ders seçilir): bu dönem açılanlar:")
    assert all(f"- {course} (3 AKTS, 4. sınıf):" in text for course in SEVENTH)
    assert "bu dönem açılmıyor" not in text and "Bu dönem açılmayanlar: Fizibilite Tekniği" in text
    assert "hangi numaralı yuvaya sayılacağını belirtmez" in text


def test_full_text_writes_a_shared_pool_once():
    text = schedule.offered_electives_text(GIDA_OFFERED)
    assert text.count("Seçmeli 7 havuzu") == text.count("Seçmeli 5 havuzu") == 1
    assert text.count("- Gıda Mevzuatı (") == 1 and "bu dönem açılmıyor" not in text.split("Seçmeli 5 havuzu")[1]
    assert "Seçmeli 3 (3. yarıyıl, 3 AKTS): bu dönem açılanlar:" in text


def test_exact_numbered_labels_still_work():
    # Program numaralı yuvayı açıkça etiketlerse (eski veri) yalnız o yuva dolar, ortak havuz sayılmaz.
    data = {**GIDA_DATA, "dersler": [{**b, "yuva": "Seçmeli 7 (1)"} if b["yuva"] == "Seçmeli 7" else b
                                     for b in GIDA_DATA["dersler"]]}
    by_name = {s["ad"]: s for s in schedule.offered_electives(data, GIDA_PLAN)["yuvalar"]}
    assert len(by_name["Seçmeli 7 (1)"]["acilan"]) == 5 and by_name["Seçmeli 7 (2)"]["durum"] == "acilmiyor"
    assert "ortak_havuz" not in by_name["Seçmeli 7 (1)"]
    assert by_name["Seçmeli 7 (2)"]["ortak_havuz"]["yuvalar"] == ["Seçmeli 7 (2)", "Seçmeli 7 (3)"]


def test_schedule_text_shows_the_shared_pool_label():
    monday = schedule.lookup(GIDA_DATA, date(2026, 10, 19), courses=["Gıda Mevzuatı"])
    assert "Gıda Mevzuatı (A şubesi, Seçmeli 7), 4. sınıf, 149" in schedule.schedule_text(monday, GIDA_DATA)


# --- Derslik kısaltmaları programın kendi `derslikler` eşlemesinden açılır -------------------------
# "A.L." Bilgisayar'da Sistem Ağları Laboratuvarı; başka bölümün programında başka bir yer olabilir.
def other_department():
    block = {"gun": "Pazartesi", "sinif": 2, "ders": "Web Programlama", "kod": "1906002192023", "sube": None,
             "yuva": "Seç III", "derslik": "A.L.", "saatler": ["08:30-09:15"]}
    return {**DATA, "derslikler": {"A.L.": "Analiz Laboratuvarı"}, "dersler": [block]}


def test_offered_text_expands_rooms_from_the_schedule_itself():
    text = schedule.offered_electives_text(schedule.offered_electives(other_department(), PLAN), "Seçmeli III")
    assert "Pazartesi 08:30-09:15 (Analiz Laboratuvarı)" in text and "Sistem Ağları" not in text
    without = schedule.offered_electives_text(
        schedule.offered_electives({**other_department(), "derslikler": {}}, PLAN), "Seçmeli III")
    assert "Pazartesi 08:30-09:15 (A.L.)" in without and "Sistem Ağları" not in without


def test_room_search_uses_the_schedule_rooms():
    data = other_department()
    assert len(schedule.find_lessons(data, room="analiz laboratuvarı")) == 1
    assert schedule.find_lessons(data, room="Sistem Ağları Laboratuvarı") == []
    assert "Analiz Laboratuvarı" in schedule.week_text(schedule.find_lessons(data, room="A.L."), data)


def test_bilgisayar_rooms_are_unchanged():
    assert DATA["derslikler"] == schedule.ROOMS
    assert schedule.find_lessons(DATA, room="Sistem Ağları Laboratuvarı")
    assert "Laboratuvarı)" in schedule.offered_electives_text(OFFERED)
