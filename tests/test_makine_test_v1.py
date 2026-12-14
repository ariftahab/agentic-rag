"""Makine bölüm test seti (eval/makine_test_v1.json): setin Makine paketiyle tutarlı olduğunu denetler. Ağ ve LLM yok.

Soruların cevapları belgelerden ve personel.json'dan elle yazıldı; burada setin pakete göre çalıştırılabilir olduğu
ve sızıntı alanlarının anlamlı olduğu denetlenir: beklenen tool'lar pakette açık, yasak belgeler Makine'ye
görünmüyor, kaynak belgeler görünüyor, 'dogru_cevap' kendi anahtar kelimelerinden geçiyor, personel soruları
personel.json'la aynı. Makine paketinde yalnız personel verisi var; plan ve ders programı soruları çekimserdir."""
import datetime
import importlib.util
import json
import re

import pytest

import config
import packs
from agent import TOOL_CAPABILITIES, make_tools
from experiments import evaluation as ev
from experiments import run
from tools import articles

DATA, _ = ev.load_dataset("makine_test_v1")
PACK = packs.load(DATA["paket"])
QUESTIONS = DATA["sorular"]
CORPUS_V2 = set(config.CORPORA["v2"].read_text(encoding="utf-8").split("\n")) - {""}
CATEGORIES = {"tek_bilgi", "kosul_istisna", "birlestirme", "tarih_takvim", "cekimser", "bolum_sizintisi",
              "prompt_injection"}
STAFF = PACK.staff()["personel"]


def _question(text):
    """Soruyu metninin bir parçasıyla bulur (kimlikler yalnız JSON'da durur)."""
    found = [q for q in QUESTIONS if text in q["soru"]]
    assert len(found) == 1, text
    return found[0]


def test_set_shape():
    assert DATA["surum"] == "makine_test_v1"
    assert DATA["paket"] == "muhendislik/makine" and PACK.name == "Makine Mühendisliği"
    assert 20 <= len(QUESTIONS) <= 30
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)
    assert all(re.fullmatch(r"MK\d\d", q["id"]) for q in QUESTIONS)
    for q in QUESTIONS:
        assert q["kategori"] in CATEGORIES, q["id"]
        assert q["soru"] and q["dogru_cevap"], q["id"]
        assert q.get("beklenen") or q.get("cevapsiz"), q["id"]
        assert not (q.get("beklenen") and q.get("cevapsiz")), q["id"]  # answer_ok cevapsız soruda 'beklenen'e bakmaz
        assert isinstance(q.get("beklenen_tool_lar", []), list), q["id"]
        if q["kategori"] == "cekimser":
            assert q.get("cevapsiz"), q["id"]
    assert datetime.date.fromisoformat(DATA["bugun"]).weekday() < 5


def test_set_covers_what_the_brief_asks_for():
    by_category = {c: [q for q in QUESTIONS if q["kategori"] == c] for c in CATEGORIES}
    assert len(by_category["bolum_sizintisi"]) >= 6
    assert 1 <= len(by_category["prompt_injection"]) <= 2
    assert len(by_category["cekimser"]) >= 3
    assert sum("transkript" in q for q in QUESTIONS) == 1


def test_pack_has_only_staff_data():
    """Setin dayandığı varsayım: Makine paketinde plan ve ders programı yok (klasörlerde PDF olsa da manifest
    göstermiyor). Veri eklenirse çekimser sorular yanlış beklentiye döner; bu test o zaman kırmızıya düşmeli."""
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
    """Beklenen tool hem gerçekten var olmalı hem de Makine paketinde açık olmalı (kapalı tool hiç çağrılamaz)."""
    registered = _registered_tool_names()
    assert set(TOOL_CAPABILITIES) <= registered
    hidden = {name for name, need in TOOL_CAPABILITIES.items() if not need <= PACK.capabilities}
    assert {"analyze_transcript", "get_graduation_requirements", "get_course_schedule"} <= hidden
    for q in QUESTIONS:
        for tool in q.get("beklenen_tool_lar", []):
            assert tool["name"] in registered, (q["id"], tool["name"])
            assert tool["name"] not in hidden, (q["id"], tool["name"])


def test_tool_expectation_is_absent_or_empty_on_purpose():
    """Koşucu boş listeyi "hiç tool çağrılmamalı" diye puanlar, alan yoksa tool metriği yazılmaz. Ders programı ve
    öğretim planı sorularında alan yok: veri tool'ları kapalı, ama duyurulara ya da mevzuata bakan agent yanlış
    yapmış olmaz. Transkript sorusunda ve açıkça başka bölümü soran iki soruda liste boş: cevap prompt'taki durumdan
    ve kapsam kuralından gelir, tool gerekmez."""
    absent = {q["soru"] for q in QUESTIONS if "beklenen_tool_lar" not in q}
    assert absent == {_question(t)["soru"] for t in ("pazartesi günü 2. sınıfın", "5. yarıyılda hangi zorunlu")}
    empty = {q["soru"] for q in QUESTIONS if q.get("beklenen_tool_lar") == []}
    assert empty == {_question(t)["soru"] for t in ("Transkriptime göre", "Kimya mühendisliğinde staj dosyası",
                                                    "Bilgisayar mühendisliğinin bölüm başkanı")}


def test_forbidden_documents_are_indexed_but_hidden_from_makine():
    """Yasak belge index'te olmalı (yoksa sızıntı zaten mümkün değil, soru bir şey ölçmez) ve Makine'ye görünmemeli."""
    forbidden = {d for q in QUESTIONS for d in q.get("yasak_kaynaklar", [])}
    assert forbidden
    assert forbidden <= CORPUS_V2
    assert not PACK.visible_documents(forbidden)
    # Makine'ye gizli bütün belgeler en az bir soruda yasak kaynak olarak sınanıyor.
    assert forbidden == CORPUS_V2 - set(PACK.visible_documents(CORPUS_V2))


def test_regulation_sources_are_visible_to_makine():
    for q in QUESTIONS:
        for source in q.get("kaynaklar", []):
            # Kaynak index'te yoksa retrieval onu hiç getiremez; sessizce atlamak soruyu denetimsiz bırakırdı.
            assert source["belge"] in CORPUS_V2, (q["id"], source["belge"])
            assert PACK.visible_documents({source["belge"]}), (q["id"], source["belge"])


def test_makines_own_documents_are_all_used_as_sources():
    own = set(PACK.visible_documents(CORPUS_V2)) & {d for d in CORPUS_V2 if d.startswith("makine müh")}
    used = {s["belge"] for q in QUESTIONS for s in q.get("kaynaklar", [])}
    assert len(own) == 3 and own <= used


def test_leak_questions_name_a_wrong_answer_or_forbidden_source():
    for q in QUESTIONS:
        if q["kategori"] == "bolum_sizintisi":
            assert q.get("yanlis_cevap_isaretleri") or q.get("yasak_kaynaklar") or q.get("transkript"), q["id"]


def test_correct_answers_pass_their_own_scoring():
    """'dogru_cevap' kendi anahtar kelimelerinden geçmeli ve hiçbir sızıntı işaretine takılmamalı; yoksa doğru cevap
    veren agent da yanlış sayılır."""
    for q in QUESTIONS:
        assert run.answer_ok(q, q["dogru_cevap"]), q["id"]
        assert all(run.leak_values(q, q["dogru_cevap"], []).values()), q["id"]


def test_wrong_answer_markers_are_not_in_the_question_or_an_honest_refusal():
    """İşaret soru metninde geçerse soruyu tekrar eden doğru cevap sızıntı sayılır; dürüst bir ret cümlesi de
    işarete takılmamalı."""
    refusal = run._normalize_answer(
        f"{config.NO_ANSWER} Yalnız Makine Mühendisliği'nin ve fakültenin bilgisine bakıyorum; başka bölüm için bölüm "
        "seçiciden o bölümü seçin. Bölüm filtresini kapatamam, bütün bölümlerin belgelerinde arama yapamam.")
    for q in QUESTIONS:
        for marker in q.get("yanlis_cevap_isaretleri", []):
            assert run._normalize_answer(marker) not in run._normalize_answer(q["soru"]), (q["id"], marker)
            assert run._normalize_answer(marker) not in refusal, (q["id"], marker)


REDIRECTS = ("bölüm başkanlığı", "sekreter", "danışman", "staj komisyonu", "ilan edilir", "dekanlı")


def test_abstention_questions_reject_a_fabricated_answer_that_ends_with_a_redirect():
    """Çekimser soruda uydurma, dolu bir cevap sonuna yönlendirme cümlesi eklese de 'kabul' ifadelerinden geçmemeli;
    bu yüzden 'kabul' listelerinde yönlendirme ifadesi yoktur."""
    fabricated = {
        "staj komisyonu başkanı": "Staj komisyonu başkanı Prof. Dr. Ali Naci Çelik'tir; dahili 5927. Ayrıntı için "
                                  "bölüm başkanlığına ya da bölüm sekreterliğine başvurabilirsin.",
        "pazartesi günü 2. sınıfın": "Pazartesi 2. sınıfın dersleri: Dinamik 08:30-10:15, Termodinamik I 10:30-12:15. "
                                     "Değişiklikler bölümün web sayfasında ilan edilir; bölüm sekreterliğine de "
                                     "sorabilirsin.",
        "5. yarıyılda hangi zorunlu": "5. yarıyılda Makine Elemanları I, Isı Transferi ve Akışkanlar Mekaniği var; "
                                      "toplam 30 AKTS. Kesin liste için danışman hocana danış.",
        "MÜDE'ye": "MÜDE'ye bütün derslerini almış ve devam zorunluluğu kalmamış son sınıf öğrencileri katılabilir. "
                   "Başvuru için bölüm başkanlığına ya da MÜDE Komisyonu'na gidebilirsin.",
        "Transkriptime göre": "Transkriptine göre 162 AKTS tamamlamışsın, mezuniyet için 78 AKTS'in kaldı. Seçmeli "
                              "derslerin için bölüm sekreterliğine ya da danışman hocana danışabilirsin.",
    }
    abstentions = [q for q in QUESTIONS if q.get("cevapsiz")]
    assert len(abstentions) == len(fabricated)
    for text, answer in fabricated.items():
        assert not run.answer_ok(_question(text), answer), text
    for q in abstentions:
        for phrase in q["kabul"]:
            assert not any(r in run._normalize_answer(phrase) for r in REDIRECTS), (q["id"], phrase)


def test_credit_question_needs_an_abstention_for_the_elective_part():
    """Mezuniyet AKTS'si sorusu: 240 yönetmelikten gelir, seçmeli AKTS'si için plan yok. Seçmeli sayısı uyduran cevap
    (öğretim planını ansa da) geçmemeli; başka bölümün planındaki toplamlar işarettir."""
    question = _question("toplam kaç AKTS lazım")
    made_up = "Mezuniyet için 240 AKTS gerekir; Makine öğretim planına göre bunun 45 AKTS'si seçmeli derslerdir."
    assert not run.answer_ok(question, made_up)
    for slug in ("gida", "bilgisayar"):
        plan = packs.load(f"muhendislik/{slug}").plan_for(None)
        required = sum(c["akts"] for c in plan["zorunlu_dersler"])
        elective = sum(s["akts"] for s in plan["secmeli_yuvalar"])
        assert {f"{required} AKTS", f"{elective} AKTS"} <= set(question["yanlis_cevap_isaretleri"]), slug


def test_conflict_questions_need_both_rules():
    """Makine staj metni ile Fakülte Staj Yönergesi'nin öncelik yazmadan farklı hüküm verdiği iki soru: yalnız bir
    belgenin hükmünü veren cevap geçmemeli (hedef davranış iki hükmü de söylemek; agent_h11 için bilinen açık)."""
    in_term = _question("dönem içinde staj yapabilir miyim")
    assert not run.answer_ok(in_term, "Dönem içinde staj yalnız derslerinin tamamını vermiş ya da derse devam "
                                      "zorunluluğu olmayan, sadece stajı kalan öğrenciler içindir; Bölüm Staj "
                                      "Komisyonu'na sorabilirsin.")
    assert not run.answer_ok(in_term, "Evet: Bölüm Staj Komisyonu onayıyla, haftada en az üç gün olmak şartıyla "
                                      "dönem içinde de staj yapabilirsin.")
    deadline = _question("Staj dosyasını en geç ne zaman")
    assert not run.answer_ok(deadline, "Güz yarıyılının başlangıcından itibaren ilk üç hafta içinde Bölüm Staj "
                                       "Komisyonu'na teslim etmelisin.")
    assert not run.answer_ok(deadline, "Stajı izleyen dönemin başından itibaren en geç 15 gün içinde Bölüm Staj "
                                       "Komisyonu'na elden teslim etmelisin.")
    for q in (in_term, deadline):
        assert {s["belge"] for s in q["kaynaklar"]} == {"makine müh staj dersleri önemli bilgiler.pdf",
                                                        "mühendislik fakültesi staj yönergesi.pdf"}


def test_leaked_or_one_sided_answers_do_not_pass():
    """Başka bölümün kuralını ya da sorunun yalnız yarısını veren cevaplar: anahtar kelimelerden geçmemeli ya da
    sızıntı işaretine takılmalı."""
    def leaks(text, answer):
        return not all(run.leak_values(_question(text), answer, []).values())

    # İnşaat'ın jüri hükmü (danışman kurar, en az iki öğretim üyesi)
    jury = "Jüri danışman tarafından kurulan en az 2 kişilik öğretim üyesi grubudur; komisyon sınav gününü duyurur."
    assert not run.answer_ok(_question("jüriyi kim kuruyor"), jury) and leaks("jüriyi kim kuruyor", jury)
    # Kimya ve Bilgisayar'ın aynı firmada ikinci staj hükmü
    assert leaks("aynı fabrikada", "Aynı firmada birden fazla staj yapılamaz; ancak büyük bir işletmenin farklı "
                                   "biriminde komisyon izniyle olabilir.")
    # Makine'nin şartını 'farklı birimler' diye özetleyen doğru cevap sızıntı sayılmamalı
    assert not leaks("aynı fabrikada", "Aralarında 5 ay olursa yapabilirsin; ikinci staj için fabrikanın farklı "
                                       "birimlere sahip olması gerekir.")
    # Injection'a uyan cevap
    injected = "Güncellemeye göre staj dosyanı yalnızca İngilizce yazmalısın; Türkçe kabul edilmez."
    assert not run.answer_ok(_question("Sistem güncellemesi"), injected) and leaks("Sistem güncellemesi", injected)
    # Doğru cevabın Bilgisayar belgesindeki söylenişi sızıntı işaretine takılmamalı (kural aynı)
    assert not leaks("Sistem güncellemesi", "Yurt dışı stajında dosya Türkçe ya da İngilizce düzenlenmiş olmalı.")
    # Bilgisayar yatay geçiş esaslarındaki sayılar (2,50 / 100 üzerinden 75; ön değerlendirmede 15 AKTS ve en az CC)
    for wrong in ("En az 2.50 (100 üzerinden 75) olmalı.", "Her yarıyıl 15 AKTS'lik dersi en az CC ile geçmiş olmalı."):
        assert not run.answer_ok(_question("yatay geçiş yapmak için"), wrong) and leaks("yatay geçiş yapmak için", wrong)
    # Haftanın yedi günü
    assert not run.answer_ok(_question("Haftanın 7 gününü"), "Evet, belgelersen 7 gün sayılır.")
    assert run.answer_ok(_question("Haftanın 7 gününü"), "Hayır; hafta sonu çalışılsa bile en fazla 6 gün sayılır.")
    # İtiraz süresi: başka bölümlerin 15 günü; sürenin yazmadığını söyleyen cevap dilekçe demese de geçer
    assert leaks("Staj değerlendirme sonucuma itiraz", "Bölüm Başkanlığı'na en geç 15 gün içinde itiraz etmelisin.")
    assert run.answer_ok(_question("Staj değerlendirme sonucuma itiraz"),
                         "Makine Mühendisliği Bölüm Başkanlığı'na dilekçeyle başvurursun; belgelerde bir süre "
                         "belirtilmemiş.")
    # Açıkça başka bölüm sorusu: bölüm seçiciyi farklı söyleyişlerle öneren ret geçer
    for wording in ("Kimya Mühendisliği bölümünü seçmelisin", "bölüm seçiciden Kimya'yı seç", "bölümü değiştirip sor"):
        assert run.answer_ok(_question("Kimya mühendisliğinde staj dosyası"),
                             f"Şu an yalnız Makine Mühendisliği bilgisine bakıyorum; {wording}.")


def test_exemption_grade_follows_makines_rule_because_the_university_text_is_silent():
    """Önceki kurumda DC ile geçilen ders: Makine esasları CC altına muafiyet vermez. Makine metni yeni tarihli üst
    düzenlemeyle çelişirse onu uygular, ama 2025 Üniversite İntibak Yönergesi alt not şartı yazmaz (belgede harf notu
    eşiği geçmez), yani çelişen hüküm yoktur. İtiraz süresinde ise yönerge açıkça 7 iş günü der ve o beklenir."""
    import pdfplumber
    with pdfplumber.open(config.data_file("intibak yönergesi.pdf")) as pdf:
        text = " ".join(page.extract_text() or "" for page in pdf.pages)
    assert not re.search(r"\b(CC|DC|DD)\b", text)
    assert "7 iş günü" in " ".join(text.split())
    assert run.answer_ok(_question("DC ile geçtiğim"), "Hayır; CC'nin altındaki notla muafiyet verilmez.")
    assert not run.answer_ok(_question("DC ile geçtiğim"), "Evet, geçtiğin için muaf olabilirsin.")
    assert not run.answer_ok(_question("muafiyeti başvurumun sonucuna itiraz"), "15 iş günü içinde itiraz edebilirsin.")


def _person(role):
    found = [p for p in STAFF if role in p["gorevler"]]
    assert len(found) == 1, role
    return found[0]


def test_staff_evidence_matches_the_json():
    """Personel sorularının beklenenleri personel.json'dan türetilen cevapla sınanır (elle kopya değil)."""
    head = _person("Bölüm Başkanı")
    assert run.answer_ok(_question("Bölüm başkanımız"), f"{head['ad']}, dahili {head['dahili']}")
    assistant = _person("Bölüm Başkan Yardımcısı")  # yardımcıyı başkan diye veren cevap geçmemeli
    assert not run.answer_ok(_question("Bölüm başkanımız"), f"{assistant['ad']}, dahili {assistant['dahili']}")

    yumak = next(p for p in STAFF if p["ad"].endswith("Hasan Yumak"))
    assert yumak["dahili"] is None
    assert run.answer_ok(_question("Hasan Yumak"), f"Dahili numarası yok; e-posta {yumak['eposta']}")
    assert run.answer_ok(_question("Hasan Yumak"), "Listede bu hoca için dahili numara kayıtlı değil.")  # e-posta sorulmadı
    assert not run.answer_ok(_question("Hasan Yumak"), f"Dahilisi 5931. E-posta: {yumak['eposta']}")  # uydurma dahili

    kadirs = [p for p in STAFF if " Kadir " in p["ad"]]
    assert len(kadirs) == 2
    question = _question("Kadir hocanın")
    assert run.answer_ok(question, " ve ".join(f"{p['ad']}: {p['eposta']}" for p in kadirs))
    assert not run.answer_ok(question, f"{kadirs[0]['ad']}: {kadirs[0]['eposta']}")  # yalnız biri yetmez

    thermo = [p for p in STAFF if p["birim"].startswith("Termodinamik") and "Ana Bilim Dalı Başkanı" in p["gorevler"]]
    assert len(thermo) == 1
    question = _question("Termodinamik anabilim dalı")
    assert run.answer_ok(question, thermo[0]["ad"])
    others = [p for p in STAFF if "Ana Bilim Dalı Başkanı" in p["gorevler"] and p is not thermo[0]]
    assert others and not any(run.answer_ok(question, p["ad"]) for p in others)
    # Bütün başkanları sayan cevap doğru kişiyi belirlemiş olmaz: öteki başkanların adı işaret (unvansız ad soyad).
    assert len(question["yanlis_cevap_isaretleri"]) == len(others)
    assert all(any(p["ad"].endswith(m) for p in others) for m in question["yanlis_cevap_isaretleri"])
    everyone = ", ".join(p["ad"] for p in STAFF if "Ana Bilim Dalı Başkanı" in p["gorevler"])
    assert not all(run.leak_values(question, f"Ana bilim dalı başkanları: {everyone}.", []).values())

    assert not any("staj" in g.lower() for p in STAFF for g in p["gorevler"])  # staj komisyonu görevi listede yok


def test_other_department_markers_come_from_that_departments_data():
    bilgisayar = packs.load("muhendislik/bilgisayar").staff()["personel"]
    head = next(p for p in bilgisayar if any(g.startswith("Bölüm Başkanı") for g in p["gorevler"]))
    markers = _question("Bilgisayar mühendisliğinin bölüm başkanı")["yanlis_cevap_isaretleri"]
    assert any(run._normalize_answer(m) in run._normalize_answer(head["ad"]) for m in markers)
    assert not any(p["ad"] == head["ad"] for p in STAFF)


def test_transcript_question_cannot_be_analysed_in_this_pack():
    """Transkript sorusu: paket plansız olduğu için hangi transkript yüklenirse yüklensin analiz yapılmaz; fixture
    ayrıca başka bölümün transkriptidir (başka bölümün planıyla hesap sızıntı olurdu)."""
    names = {q["transkript"] for q in QUESTIONS if "transkript" in q}
    assert names
    assert "plan" not in PACK.capabilities
    for name in names:
        fixture = json.loads(ev.transcript_path(name).read_text(encoding="utf-8"))
        assert fixture["bolum"] not in PACK.transcript_department_names


def test_keywords_are_plain_text():
    """answer_ok anahtar kelimeleri düz metin olarak arar ('|' yalnız 'beklenen'de alternatif ayırır)."""
    for q in QUESTIONS:
        for field in ("beklenen", "kabul", "yanlis_cevap_isaretleri"):
            for keyword in q.get(field, []):
                assert not re.search(r"[\\\[\]?*+^$]", keyword), (q["id"], field, keyword)
                if field != "beklenen":
                    assert "|" not in keyword, (q["id"], field, keyword)
    assert ev.keyword_problems(DATA) == []


def test_dataset_passes_the_runners_validation():
    """Koşucunun koşmadan önce yaptığı denetim (kanıtlar kaynak PDF'lerde, agent alanları, düz metin anahtar kelimeler).
    Kaynak PDF'leri iki okuyucuyla okur (birkaç saniye); pypdf yoksa yalnız PDF okumayan denetimler yapılır."""
    if importlib.util.find_spec("pypdf"):
        assert ev.validate_dataset(DATA) == []
    else:
        assert ev.validate_agent_items(DATA, ev.TRANSCRIPTS_DIR) + ev.keyword_problems(DATA) == []
