"""Pack loader öncesi mezuniyet çıktılarını dondurur (regresyon ölçütü).

Çalıştırma: venv/Scripts/python.exe tests/make_pack_snapshots.py
Sentetik transkriptlerin snapshot'ları tests/fixtures/pack_regression/ altına gider (commit edilir).
Gerçek transkriptlerin (tests/private/*_tarihsel_transkript.pdf) snapshot'ları yalnız
tests/private/pack_regression/ altına yazılır (git'e girmez).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from tools import graduation  # noqa: E402
from tools.transcript import parse_transcript  # noqa: E402

FIXTURE_DIR = ROOT / "tests" / "fixtures" / "pack_regression"
PRIVATE_DIR = ROOT / "tests" / "private" / "pack_regression"
TRANSKRIPT_DIR = ROOT / "eval" / "transkriptler"
PRIVATE_PDF_GLOB = "*_tarihsel_transkript.pdf"


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, default=str)


def sentetik_transkriptler():
    """{ad: transkript dict}: eval/transkriptler/*.json + test_graduation.SAMPLE."""
    import test_graduation
    sonuc = {"sample": test_graduation.SAMPLE}
    for yol in sorted(TRANSKRIPT_DIR.glob("*.json")):
        sonuc[yol.stem] = json.loads(yol.read_text(encoding="utf-8"))
    return sonuc


def private_transkriptler():
    """{ad: transkript dict}: gerçek PDF'ler; ad = dosya adından ek çıkarılmış hali."""
    sonuc = {}
    for yol in sorted((ROOT / "tests" / "private").glob(PRIVATE_PDF_GLOB)):
        ad = yol.stem.removesuffix("_tarihsel_transkript")
        sonuc[ad] = parse_transcript(str(yol))
    return sonuc


def ortak_ciktilar():
    """Transkriptten bağımsız çıktılar: {dosya adı: çıktı}."""
    return {
        "rules_default": graduation.load_rules(regulation_only=False),
        "rules_regulation": graduation.load_rules(regulation_only=True),
        "plan": graduation.load_plan(),
        "requirements": graduation.graduation_requirements(),
    }


def evaluate_ciktilari(transkriptler):
    plan = graduation.load_plan()
    return {f"evaluate_{ad}": graduation.evaluate(t, plan) for ad, t in transkriptler.items()}


def yaz(klasor, ciktilar):
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, cikti in ciktilar.items():
        (klasor / f"{ad}.json").write_text(dump(cikti), encoding="utf-8")
        print("yazıldı:", (klasor / f"{ad}.json").relative_to(ROOT))


if __name__ == "__main__":
    yaz(FIXTURE_DIR, {**ortak_ciktilar(), **evaluate_ciktilari(sentetik_transkriptler())})
    private = private_transkriptler()
    if private:
        yaz(PRIVATE_DIR, evaluate_ciktilari(private))
