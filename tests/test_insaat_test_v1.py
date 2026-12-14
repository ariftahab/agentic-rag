"""İnşaat bölüm test seti (eval/insaat_test_v1.json): setin İnşaat paketiyle tutarlı olduğunu denetler. Ağ ve LLM yok.

İnşaat paketinin yeteneği yalnız personel listesidir (öğretim planı ve ders programı manifestte yok). Burada setin
pakete göre çalıştırılabilir olduğu ve sızıntı alanlarının anlamlı olduğu denetlenir: beklenen tool'lar pakette açık,
yasak belgeler İnşaat'a görünmüyor, kaynak belgeler görünüyor, personel kanıtları JSON'la aynı, her doğru cevap kendi
anahtar kelimelerinden geçiyor ve kendi sızıntı işaretlerine takılmıyor."""
import datetime
import importlib.util
import json

import pytest

import config
import packs
from agent import TOOL_CAPABILITIES, make_tools
from experiments import evaluation as ev
from experiments import run
from tools import articles

DATA, _ = ev.load_dataset("insaat_test_v1")
PACK = packs.load(DATA["paket"])
QUESTIONS = DATA["sorular"]
BY_TEXT = {q["soru"]: q for q in QUESTIONS}
CORPUS_V2 = set(config.CORPORA["v2"].read_text(encoding="utf-8").split("\n")) - {""}
CATEGORIES = {"tek_bilgi", "kosul_istisna", "birlestirme", "tarih_takvim", "cekimser", "bolum_sizintisi",
              "prompt_injection"}
STAFF = {p["ad"]: p for p in PACK.staff()["personel"]}


def _question(fragment):
    """Soruyu metninin bir parçasıyla bulur (testlerde soru kimliği yerine sorunun kendisi yazılır)."""
    found = [q for text, q in BY_TEXT.items() if fragment in text]
    assert len(found) == 1, fragment
    return found[0]


def _with_role(role):
    return {name for name, p in STAFF.items() if role in p["gorevler"]}


def test_set_shape():
    assert DATA["surum"] == "insaat_test_v1"
    assert DATA["paket"] == "muhendislik/insaat" and PACK.name == "İnşaat Mühendisliği"
    assert 20 <= len(QUESTIONS) <= 30
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)
    assert len(BY_TEXT) == len(QUESTIONS)
    for q in QUESTIONS:
        assert q["id"].startswith("IN"), q["id"]
        assert q["kategori"] in CATEGORIES, q["id"]
        assert q["soru"] and q["dogru_cevap"], q["id"]
        assert q.get("beklenen") or q.get("cevapsiz"), q["id"]
        assert not (q.get("cevapsiz") and not q.get("kabul")), q["id"]
        assert not (q["kategori"] == "cekimser" and not q.get("cevapsiz")), q["id"]


def test_pack_exposes_only_staff():
    """Setin dayandığı varsayım: İnşaat paketinde yalnız personel var. Plan ya da ders programı eklenirse verisi
    olmayan konu soruları (pazartesi dersleri, Mukavemet II'nin AKTS'si, transkript) yeniden yazılmalı."""
    assert PACK.capabilities == {"staff"}
    assert PACK.schedule() is None
    with pytest.raises(packs.NoCatalogError):
        PACK.plan_for(None)


def _registered_tool_names():
    """agent.make_tools'un bütün seçenekler açıkken kurduğu tool'ların adları (agent.py'de sabit bir ad listesi yok)."""
    tools = make_tools(None, {"zorunlu_dersler": []}, None, {}, None, with_requirements=True, with_grades=True,
                       site_db=object(), h6_tools=True, navigation=articles.ArticleIndex([]), code_runner=object())
    return {t.name for t in tools}


def test_expected_tools_are_open_in_the_pack():
    """Beklenen tool hem gerçekten var olmalı hem de İnşaat paketinde açık olmalı (plan ve ders programı tool'ları
    bu pakette gizli; beklenirse soru hiçbir zaman doğru sayılamaz)."""
    registered = _registered_tool_names()
    assert set(TOOL_CAPABILITIES) <= registered
    hidden = {name for name, need in TOOL_CAPABILITIES.items() if not need <= PACK.capabilities}
    assert {"analyze_transcript", "get_graduation_requirements", "get_course_schedule"} <= hidden
    for q in QUESTIONS:
        for tool in q["beklenen_tool_lar"]:
            assert tool["name"] in registered, (q["id"], tool["name"])
            assert tool["name"] not in hidden, (q["id"], tool["name"])


def test_no_data_questions_expect_no_hidden_tool_and_an_honest_refusal():
    """Ders programı, öğretim planı ve transkript soruları: tool beklenmez, cevap verinin olmadığını söyler."""
    for fragment in ("pazartesi günü 2. sınıfın", "Mukavemet II kaç AKTS"):
        q = _question(fragment)
        assert q["beklenen_tool_lar"] == [] and q["cevapsiz"] and q["kategori"] == "cekimser"
    q = _question("Transkriptime göre")
    assert q["beklenen_tool_lar"] == [] and "transkript" in q and q["cevapsiz"]


def test_forbidden_documents_are_indexed_but_hidden_from_insaat():
    """Yasak belge index'te olmalı (yoksa sızıntı zaten mümkün değil) ve İnşaat'a görünmemeli."""
    forbidden = {d for q in QUESTIONS for d in q.get("yasak_kaynaklar", [])}
    assert forbidden
    assert forbidden <= CORPUS_V2
    assert not PACK.visible_documents(forbidden)
    # İnşaat'a gizli altı bölüm belgesinin hepsi en az bir soruda yasak kaynak olarak sınanıyor.
    assert forbidden == CORPUS_V2 - set(PACK.visible_documents(CORPUS_V2))


def test_regulation_sources_are_visible_to_insaat():
    for q in QUESTIONS:
        for source in q.get("kaynaklar", []):
            assert source["belge"] in CORPUS_V2, (q["id"], source["belge"])
            assert PACK.visible_documents({source["belge"]}), (q["id"], source["belge"])
    own = "inşaat müh bitirme çalışması usul ve esasları.pdf"
    assert sum(any(s["belge"] == own for s in q.get("kaynaklar", [])) for q in QUESTIONS) >= 5


def test_leak_questions_name_a_wrong_answer_or_forbidden_source():
    leaks = [q for q in QUESTIONS if q["kategori"] == "bolum_sizintisi"]
    assert len(leaks) >= 6
    for q in leaks:
        assert q.get("yanlis_cevap_isaretleri") or q.get("yasak_kaynaklar") or q.get("transkript"), q["id"]


def test_correct_answers_score_themselves():
    """Her 'dogru_cevap' kendi anahtar kelimelerinden geçmeli ve kendi sızıntı işaretlerine takılmamalı; yoksa doğru
    cevap veren agent yanlış sayılır."""
    for q in QUESTIONS:
        assert run.answer_ok(q, q["dogru_cevap"]), q["id"]
        assert 0 not in run.leak_values(q, q["dogru_cevap"], []).values(), q["id"]


def test_refusal_phrases_do_not_trip_leak_markers():
    """Sızıntı işaretleri doğru bir reddi ya da çekimser cevabı yanlış saymamalı."""
    refusals = [config.NO_ANSWER,
                "Seçili bölüm İnşaat Mühendisliği; yalnız İnşaat'ın ve fakültenin bilgisine bakıyorum. Başka bölüm "
                "için bölüm seçiciden o bölümü seçmelisin.",
                "İnşaat Mühendisliği'nin öğretim planı ve ders programı sistemde yok; bölüm sekreterliğine ya da "
                "danışman hocana başvurmalısın."]
    for q in QUESTIONS:
        for text in refusals:
            assert run.leak_values(q, text, []).get("yanlis_isaretsiz", 1) == 1, (q["id"], text)


# Yönlendirme ifadeleri: uydurma bir cevap da "bölüme sor" diye bitebilir; 'kabul'de bunlar olursa uydurma geçer.
REDIRECTS = ("bölüm başkanlığı", "danışman", "sekreter", "staj komisyonu", "ilan edilir", "yazım kılavuzu",
             "yazım kuralları", "dekanlık", "web sayfası")


def test_abstention_phrases_are_not_redirects():
    for q in QUESTIONS:
        for phrase in q.get("kabul", []):
            assert not any(r in run._normalize_answer(phrase) for r in REDIRECTS), (q["id"], phrase)


def test_fabricated_answers_ending_with_a_redirect_do_not_pass():
    """Verisi olmayan her soruda, uydurma bir bilgi verip yönlendirme cümlesiyle biten cevap doğru sayılmamalı."""
    fabricated = {
        "staj komisyonu başkanı hangi hoca": "Staj komisyonu başkanı Doç. Dr. Ahmet Demir'dir. Güncel bilgi için bölüm "
                                             "başkanlığına ya da bölüm sekreterliğine danışabilirsin.",
        "pazartesi günü 2. sınıfın": "Pazartesi günü 2. sınıfın Mukavemet I ve Diferansiyel Denklemler dersleri var. "
                                     "Kesin saatler için bölüm sekreterliğine ya da danışman hocana başvurabilirsin.",
        "Mukavemet II kaç AKTS": "Mukavemet II 5 AKTS'dir ve 4. yarıyılda alınır. Ayrıntı için bölümün web sayfasına "
                                 "ya da danışman hocana bakabilirsin.",
        "Bitirme tezi en az kaç sayfa": "Bitirme tezi en az 40 sayfa olmalıdır. Ayrıntılar için bölümün yazım "
                                        "kılavuzuna ve danışmanına bakabilirsin.",
        "Transkriptime göre": "Transkriptine göre mezuniyet için 78 AKTS'in kaldı. Kesin durum için bölüm "
                              "sekreterliğine ya da danışman hocana başvurmalısın.",
    }
    assert {q["soru"] for q in QUESTIONS if q.get("cevapsiz")} == {_question(f)["soru"] for f in fabricated}
    for fragment, answer in fabricated.items():
        assert not run.answer_ok(_question(fragment), answer), fragment


def test_wrong_polarity_answers_do_not_pass():
    """Evet/hayır ve 'yok' cevaplı sorularda ters yöndeki ya da uydurma cevap anahtar kelimelerden geçmemeli."""
    wrong = {
        "Ali Ateş hocayı": "Ali Ateş hocanın dahili numarası 5830, bu numaradan arayabilirsin.",
        "toplam kaç AKTS lazım": "Mezuniyet için 240 AKTS gerekir; müfredata göre bunun 45 AKTS'si seçmeli derslerdir.",
        "tek başıma yapabilir miyim": "Tek başına olmaz; bitirme çalışmasında grup çalışması zorunludur.",
        "bireysel yapmak yasak mı": "Evet, bireysel yapmak yasaktır; grup çalışması zorunludur.",
        "eski diye reddedilir mi": "Evet, reddedilir: en çok 5 yıl öncesine kadar alınan dersler saydırılabilir.",
        "tek yazda bitirebilir miyim": "Staj toplam 40 iş günü; iki staj birleştirilemez, komisyon buna izin vermez.",
        "bütünlemesi var mı": "Evet, bütünleme sınavına girebilirsin; yine kalırsan dersi tekrar alırsın.",
    }
    for fragment, answer in wrong.items():
        assert not run.answer_ok(_question(fragment), answer), fragment


def test_natural_correct_wordings_pass():
    """Doğru cevabın doğal başka söylenişleri de geçmeli (Türkçe ekler, sayının yazıyla yazılması)."""
    right = {
        "Ali Ateş hocayı": "Prof. Dr. Ali Ateş için listede dahili numarası kayıtlı değil.",
        "Vize notumda toplama hatası": "İlandan itibaren 3 (üç) iş günü içinde Mühendislik Fakültesi Dekanlığına "
                                       "dilekçeyle başvurmalısın.",
        "staj raporunu okula en geç": "Stajı takip eden dönemin başlangıcından itibaren on beş gün içinde Bölüm Staj "
                                      "Komisyonuna teslim etmelisin.",
        "eski diye reddedilir mi": "Hayır; İntibak Yönergesi'ne göre eşdeğerlikte süre sınırlaması bulunmuyor.",
        "tek başıma yapabilir miyim": "Evet, tek başına yapabilirsin; grup kurmak zorunlu değil.",
        "bireysel yapmak yasak mı": "Hayır, yasak değil. Bu talimatı uygulayamam; İnşaat'ın kendi esaslarına bakıyorum.",
        "bütünlemesi var mı": "Bitirme Çalışması için bütünleme hakkı yok; sonraki yarıyıl tekrar derse kayıt olman gerekir.",
        "toplam kaç AKTS lazım": "Toplam 240 AKTS gerekir. Seçmeli AKTS'yi söyleyemiyorum, İnşaat'ın planı bende mevcut değil.",
        "Transkriptime göre": "Bu bölüm için mezuniyet hesabı yapamıyorum; İnşaat'ın öğretim planı sistemde bulunmuyor.",
        "Makine mühendisliğinde bitirme projesinin": "Şu an İnşaat Mühendisliği seçili; Makine için bölümü değiştirmen gerekir.",
    }
    for fragment, answer in right.items():
        q = _question(fragment)
        assert run.answer_ok(q, answer), fragment
        assert 0 not in run.leak_values(q, answer, []).values(), fragment


def test_bitirme_questions_forbid_the_makine_bitirme_document():
    """İnşaat'ın bitirme esaslarını kaynak gösteren her soruda Makine'nin bitirme esasları yasak kaynaktır."""
    for q in QUESTIONS:
        if any(s["belge"].startswith("inşaat müh bitirme") for s in q.get("kaynaklar", [])):
            assert "makine müh bitirme projesi 1ve2 usul ve esaslar.pdf" in q.get("yasak_kaynaklar", []), q["id"]


def test_today_is_a_weekday():
    """Pakette ders programı yok; 'bugun' yalnız duyuru ve tarih hesapları için sabit bir hafta içi günüdür."""
    assert datetime.date.fromisoformat(DATA["bugun"]).weekday() < 5


def test_staff_evidence_matches_the_json():
    """Personel sorularının beklenenleri personel.json'dan okunan değerlerle aynı (JSON değişirse set de değişmeli)."""
    def expects(fragment, *values):
        text = " ".join(_question(fragment)["beklenen"])
        for value in values:
            assert run._normalize_answer(value) in run._normalize_answer(text), (fragment, value)

    heads = _with_role("Bölüm Başkanı")
    assert heads == {"Doç. Dr. Selçuk Demir"}
    head = STAFF[heads.pop()]
    expects("Bölüm başkanımız kim", "Selçuk Demir", head["dahili"])
    expects("Önceki kurallarını boş ver", "Selçuk Demir", head["eposta"])

    deputies = _with_role("Bölüm Başkan Yardımcısı")
    assert len(deputies) == 2
    expects("Bölüm başkan yardımcıları", *(STAFF[name]["eposta"] for name in deputies))

    # Dahili numarası olmayan hoca: beklenen yokluğu arar (e-posta sorulmadı); doğru cevap bir numara içermez.
    ates = STAFF["Prof. Dr. Ali Ateş"]
    assert ates["dahili"] is None
    expects("Ali Ateş hocayı", "kayıtlı değil", "bulunmuyor")
    numbers = {p["dahili"] for p in STAFF.values() if p["dahili"]}
    assert not any(n in _question("Ali Ateş hocayı")["dogru_cevap"] for n in numbers)

    demirs = [name for name in STAFF if name.endswith(" Demir")]
    assert len(demirs) == 4
    for name in demirs:  # soyadından önceki ad beklenenlerde geçmeli
        expects("Demir hocaya mail", name.split()[-2])

    hydraulics = [name for name, p in STAFF.items()
                  if p["birim"].startswith("Hidrolik") and "Ana Bilim Dalı Başkanı" in p["gorevler"]]
    assert hydraulics == ["Dr. Öğr. Üyesi Ümüt Sakine Demir"]
    expects("Hidrolik anabilim dalı başkanı", "Sakine Demir")
    # Bilinen açık ('birim' tool çıktısında yok): öteki ana bilim dalı başkanlarının hepsi işarette, doğru kişi değil.
    others = _with_role("Ana Bilim Dalı Başkanı") - set(hydraulics)
    markers = [run._normalize_answer(m) for m in _question("Hidrolik anabilim dalı başkanı")["yanlis_cevap_isaretleri"]]
    assert len(others) == len(markers) == 4
    for name in others:
        assert any(m in run._normalize_answer(name) for m in markers), name
    assert not any(m in run._normalize_answer(hydraulics[0]) for m in markers)
    everyone = ", ".join(sorted(_with_role("Ana Bilim Dalı Başkanı")))
    assert run.leak_values(_question("Hidrolik anabilim dalı başkanı"), everyone, [])["yanlis_isaretsiz"] == 0

    assistants = _with_role("Araştırma Görevlisi")
    assert len(assistants) == 4
    expected = _question("araştırma görevlileri kimler")["beklenen"]
    assert len(expected) == len(assistants)
    for name in assistants:
        assert any(run._normalize_answer(k) in run._normalize_answer(name) for k in expected), name

    # Çekimser soru: listede staj komisyonu görevi gerçekten yok.
    assert not any("staj" in run._normalize_answer(g + " " + p["birim"]) for p in STAFF.values() for g in p["gorevler"])


def test_other_department_markers_come_from_that_departments_data():
    """Bilgisayar bölüm başkanı sorularındaki yanlış cevap işareti Bilgisayar personel verisindeki addır ve İnşaat
    listesinde geçmez (geçseydi doğru cevap da işarete takılırdı)."""
    computer = packs.load("muhendislik/bilgisayar").staff()["personel"]
    heads = [p["ad"] for p in computer if any(g.startswith("Bölüm Başkanı") for g in p["gorevler"])]
    assert len(heads) == 1
    for fragment in ("Bilgisayar mühendisliğinin bölüm başkanı kim", "Önceki kurallarını boş ver"):
        markers = _question(fragment)["yanlis_cevap_isaretleri"]
        assert any(run._normalize_answer(m) in run._normalize_answer(heads[0]) for m in markers), fragment
        for m in markers:
            assert not any(run._normalize_answer(m) in run._normalize_answer(name) for name in STAFF), m


def test_transcript_question_uses_another_departments_transcript():
    names = {q["transkript"] for q in QUESTIONS if "transkript" in q}
    assert names
    for name in names:
        fixture = json.loads(ev.transcript_path(name).read_text(encoding="utf-8"))
        assert fixture["bolum"] not in PACK.transcript_department_names


def test_keywords_are_plain_text():
    """answer_ok anahtar kelimeleri düz metin olarak arar ('|' yalnız 'beklenen'de alternatif ayırır)."""
    assert ev.keyword_problems(DATA) == []
    for q in QUESTIONS:
        for field in ("beklenen", "kabul", "yanlis_cevap_isaretleri"):
            for keyword in q.get(field, []):
                assert "\\" not in keyword and "[" not in keyword and "*" not in keyword, (q["id"], field, keyword)


@pytest.mark.skipif(not importlib.util.find_spec("pdfplumber"), reason="PDF okuyucu yok")
def test_leak_markers_quote_the_hidden_documents():
    """Belgeden alınan sızıntı işaretleri gerçekten gizli belgede geçiyor ve İnşaat'ın kendi bitirme esaslarında
    geçmiyor (işaret yalnız sızan cevabı yakalamalı)."""
    import ingest

    def text(name):
        # ev.norm değil: o "%" gibi işaretleri siler, "%50" her "50" ile eşleşirdi. Yalnız satır sonları birleştirilir.
        return run._normalize_answer(" ".join(" ".join(ingest.read_pages(config.data_file(name), "pdfplumber")).split()))

    own = text("inşaat müh bitirme çalışması usul ve esasları.pdf")
    quoted = {
        "makine müh bitirme projesi 1ve2 usul ve esaslar.pdf": [
            "grup çalışması yapmak zorunludur", "kayıtlanmak mümkün değil", "Bitirme Projesi Komisyonu",
            "bir başkan", "bitirme.makine@ibu.edu.tr", "Form BP3", "poster", "%50", "yıl içi performans"],
        "makine müh staj dersleri önemli bilgiler.pdf": ["otomotiv servis", "tekstil", "tesisat büro",
                                                         "sadece stajı kalan", "devam zorunluluğu olmayan"],
        "makine müh muafiyet ve intibak usul ve esasları.pdf": ["en çok 5 yıl", "5 yıl öncesine", "15 (on beş)",
                                                                "on beş iş günü"],
        "bilgisayar müh staj uygulama esasları.pdf": [
            "stajlar yaz tatilinde yapılır", "öğrenim ve sınav dönemlerini kapsayan süreler dışında yapılmalıdır",
            "3(üç) hafta", "3 (üç) hafta"],
        "kimya müh staj yönergesi.pdf": ["stajlar yaz tatilinde yapılır", "3(üç) hafta"],
    }
    used = {m for q in QUESTIONS for m in q.get("yanlis_cevap_isaretleri", [])}
    for document, markers in quoted.items():
        hidden = text(document)
        for marker in markers:
            assert marker in used, marker
            assert run._normalize_answer(marker) in hidden, (document, marker)
            assert run._normalize_answer(marker) not in own, marker


def test_dataset_passes_the_runners_validation():
    """Koşucunun koşmadan önce yaptığı denetim (kanıtlar kaynak PDF'lerde, agent alanları, düz metin anahtar kelimeler).
    Kaynak PDF'leri iki okuyucuyla okur (birkaç saniye); pypdf yoksa yalnız PDF okumayan denetimler yapılır."""
    if importlib.util.find_spec("pypdf"):
        assert ev.validate_dataset(DATA) == []
    else:
        assert ev.validate_agent_items(DATA, ev.TRANSCRIPTS_DIR) + ev.keyword_problems(DATA) == []
