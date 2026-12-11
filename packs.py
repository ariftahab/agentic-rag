"""Veri paketi yükleyici: data/ altındaki katmanları (üniversite -> fakülte -> bölüm) zincire dizer.

Paket kimliği bölüm klasörünün yoludur ("muhendislik/bilgisayar"). Zincir klasör ağacından kurulur: önce kökteki
`genel` katmanı, sonra paket yolunun üst klasörlerinden başlayarak `katman.json` taşıyan her klasör (üstten alta).
Yollar manifestin klasörüne göre çözülür. Okumalar her çağrıda tazedir (önbellek yok).
Kurallar (`kurallar` alanı) zincir boyunca birleştirilir: aynı `id` yerinde değişir, yeni `id` sona (ya da `once` ile
bir kuralın önüne) eklenir. `tools.graduation` bu modülü içe aktarır; tersi yapılmaz.
"""
import copy
import functools
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import config

MANIFEST = "katman.json"
KINDS = ("universite", "fakulte", "bolum")
GENEL = "genel"


class PackError(Exception):
    """Manifest, zincir ya da dosya hatası; mesajda katman kimliği bulunur."""


class NoCatalogError(PackError):
    """Kayıt yılına uyan öğretim planı (katalog) yok."""


@dataclass
class Layer:
    id: str
    name: str
    kind: str
    dir: Path
    manifest: dict = field(default_factory=dict)


def _read_json(path, layer_id):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise PackError(f"{layer_id}: {path.name} okunamadı: {e}")


def _read_manifest(path, layer_id):
    """`katman.json` okur; sözlük değilse katmanı adlandıran PackError."""
    data = _read_json(path, layer_id)
    if not isinstance(data, dict):
        raise PackError(f"{layer_id}: {path.name} bir sözlük olmalı, {type(data).__name__} bulundu")
    return data


def _document_index(root):
    """root altındaki belge dosyalarının ad -> yol sözlüğü (config.data_file ile aynı tekillik kuralı)."""
    index = {}
    for path in Path(root).rglob("*"):
        if path.is_file() and path.suffix.lower() in config.DOCUMENT_SUFFIXES:
            if path.name in index:
                raise PackError(f"{root} altında aynı adlı iki belge var: {index[path.name]} ve {path}")
            index[path.name] = path
    return index


def _range(entry, layer_id):
    if not isinstance(entry, dict):
        raise PackError(f"{layer_id}: 'planlar' öğesi sözlük olmalı: {entry!r}")
    r = entry.get("kayit_yili", {})
    if not isinstance(r, dict):
        raise PackError(f"{layer_id}: kayit_yili sözlük olmalı: {r!r}")
    lo, hi = r.get("ilk"), r.get("son")
    for bound in (lo, hi):
        if bound is not None and (not isinstance(bound, int) or isinstance(bound, bool)):
            raise PackError(f"{layer_id}: kayit_yili uçları int ya da null olmalı: {r}")
    if lo is not None and hi is not None and lo > hi:
        raise PackError(f"{layer_id}: kayit_yili aralığı ters: {r}")
    return lo, hi


def _contains(lo, hi, year):
    return (lo is None or lo <= year) and (hi is None or year <= hi)


def _overlap(a, b):
    (alo, ahi), (blo, bhi) = a, b
    return (alo is None or bhi is None or alo <= bhi) and (blo is None or ahi is None or blo <= ahi)


def apply_regulation_only(rules, regulation_only):
    """Kural sözlüğüne regulation_only dönüşümü (rules yerinde değişir, döner).

    regulation_only=True: kuralların mevzuattan alıntısı ('alinti') kullanılır, mevzuatta olmayan eklemeler
    ('plan_toplami_bagla') çıkarılır (agent_v11 ve sonrası). False: mevzuat dışı kurallar ('yalniz_mevzuat_modu')
    çıkarılır (eski deneyler için varsayılan davranış)."""
    if not regulation_only:
        rules["kurallar"] = [r for r in rules["kurallar"] if not r.get("yalniz_mevzuat_modu")]
        return rules
    for r in rules["kurallar"]:
        if "alinti" in r:
            r["aciklama"] = r["alinti"]
        r.pop("plan_toplami_bagla", None)
    return rules


def _load_layer(layer_dir, layer_id):
    manifest = _read_manifest(layer_dir / MANIFEST, layer_id)
    for key in ("ad", "tur"):
        if key not in manifest:
            raise PackError(f"{layer_id}: katman.json'da zorunlu '{key}' alanı yok")
    if manifest["tur"] not in KINDS:
        raise PackError(f"{layer_id}: bilinmeyen tur '{manifest['tur']}'")
    return Layer(layer_id, manifest["ad"], manifest["tur"], layer_dir, manifest)


class Pack:
    def __init__(self, pack_id, chain, root):
        self.id = pack_id
        self.chain = chain
        self.name = chain[-1].name
        self._root = Path(root)
        self._validate()

    # --- doğrulama ---

    def _validate(self):
        index = None
        for layer in self.chain:
            m = layer.manifest
            belgeler = m.get("belgeler") or []
            if belgeler:
                index = index if index is not None else _document_index(self._root)
                for name in belgeler:
                    if name not in index:
                        raise PackError(f"{layer.id}: 'belgeler' içindeki '{name}' {self._root} altında yok")
            ranges = [_range(p, layer.id) for p in m.get("planlar") or []]
            for i, a in enumerate(ranges):
                for b in ranges[i + 1:]:
                    if _overlap(a, b):
                        raise PackError(f"{layer.id}: çakışan kayit_yili aralıkları: {a} ve {b}")
            for rel in self._files(layer):
                if not (layer.dir / rel).is_file():
                    raise PackError(f"{layer.id}: manifestte geçen dosya yok: {rel}")

    @staticmethod
    def _files(layer):
        m = layer.manifest
        files = []
        for p in m.get("planlar") or []:
            if not isinstance(p, dict) or "dosya" not in p:
                raise PackError(f"{layer.id}: 'planlar' öğesinde 'dosya' alanı yok: {p!r}")
            files.append(p["dosya"])
        for key in ("esdegerlikler", "personel", "kurallar"):
            if m.get(key):
                files.append(m[key])
        if m.get("ders_programi"):
            if not isinstance(m["ders_programi"], dict) or "dosya" not in m["ders_programi"]:
                raise PackError(f"{layer.id}: 'ders_programi' içinde 'dosya' alanı yok")
            files.append(m["ders_programi"]["dosya"])
        if m.get("prompt_eki"):
            files.append(m["prompt_eki"])
        return files

    # --- yardımcılar ---

    def _nearest(self, key):
        """Zincirde alttan yukarı bakıp `key` alanı dolu olan ilk katman (yoksa None)."""
        for layer in reversed(self.chain):
            if layer.manifest.get(key):
                return layer
        return None

    # --- veri erişimi ---

    @property
    def root(self):
        """Paketin yüklendiği data kökü (aynı kökteki diğer paketler için: `available(pack.root)`)."""
        return self._root

    @property
    def capabilities(self):
        caps = set()
        for key, cap in (("planlar", "plan"), ("ders_programi", "schedule"), ("personel", "staff")):
            if self._nearest(key):
                caps.add(cap)
        return caps

    def plan_for(self, kayit_yili):
        """Kayıt yılına uyan öğretim planı. `kayit_yili` None ise yalnız bütün yılları kapsayan ({}) plan eşleşir."""
        layer = self._nearest("planlar")
        if layer is None:
            raise NoCatalogError(f"{self.id}: pakette öğretim planı yok")
        for entry in layer.manifest["planlar"]:
            lo, hi = _range(entry, layer.id)
            hit = (lo is None and hi is None) if kayit_yili is None else _contains(lo, hi, kayit_yili)
            if hit:
                return _read_json(layer.dir / entry["dosya"], layer.id)
        raise NoCatalogError(f"{self.id}: {kayit_yili} kayıt yılı için öğretim planı yok")

    def schedule(self):
        layer = self._nearest("ders_programi")
        return _read_json(layer.dir / layer.manifest["ders_programi"]["dosya"], layer.id) if layer else None

    def staff(self):
        layer = self._nearest("personel")
        return _read_json(layer.dir / layer.manifest["personel"], layer.id) if layer else None

    def equivalences(self):
        layer = self._nearest("esdegerlikler")
        if layer is None:
            return []
        return _read_json(layer.dir / layer.manifest["esdegerlikler"], layer.id)["esdegerlikler"]

    def _merged_rules(self):
        """Zincirdeki kural dosyalarının ham birleşimi (her kurala `katman` eklenir, `once` işlenir)."""
        aciklama, kurallar = None, []
        for layer in self.chain:
            rel = layer.manifest.get("kurallar")
            if not rel:
                continue
            data = _read_json(layer.dir / rel, layer.id)
            if aciklama is None:
                aciklama = data.get("aciklama")
            for rule in data["kurallar"]:
                rule = copy.deepcopy(rule)
                once = rule.pop("once", None)
                rule["katman"] = layer.id
                ids = [r["id"] for r in kurallar]
                if rule["id"] in ids:
                    kurallar[ids.index(rule["id"])] = rule
                elif once is None:
                    kurallar.append(rule)
                elif once in ids:
                    kurallar.insert(ids.index(once), rule)
                else:
                    raise PackError(f"{layer.id}: '{rule['id']}' kuralının 'once' hedefi '{once}' zincirde yok")
        return {"aciklama": aciklama, "kurallar": kurallar}

    def rules(self, regulation_only=False):
        """Birleşmiş mezuniyet kuralları (`graduation.load_rules` ile aynı biçim; her kuralda `katman` alanı)."""
        return apply_regulation_only(self._merged_rules(), regulation_only)

    def rules_hash(self):
        """Birleşmiş ham kuralların kısa hash'i (deney sonuçlarında kural zincirinin parmak izi)."""
        raw = json.dumps(self._merged_rules(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def prompt_supplement(self):
        """Zincirin `prompt_eki` dosyalarının metni (üstten alta, aralarında boş satır; yoksa "")."""
        parts = []
        for layer in self.chain:
            rel = layer.manifest.get("prompt_eki")
            if rel:
                try:
                    parts.append((layer.dir / rel).read_text(encoding="utf-8").strip())
                except (OSError, ValueError) as e:  # UnicodeDecodeError ValueError'dır
                    raise PackError(f"{layer.id}: {rel} okunamadı: {e}")
        return "\n\n".join(parts)

    @property
    def announcement_unit(self):
        """En yakın katmanın `duyuru_birimi` alanı (yoksa None)."""
        layer = self._nearest("duyuru_birimi")
        return layer.manifest["duyuru_birimi"] if layer else None

    @property
    def announcement_page(self):
        """En yakın katmanın `duyuru_sayfasi` alanı: duyuru listesinin URL'si (yoksa None)."""
        layer = self._nearest("duyuru_sayfasi")
        return layer.manifest["duyuru_sayfasi"] if layer else None

    @property
    def transcript_department_names(self):
        """Bölüm katmanının `transkript_bolum_adlari` alanı (yoksa [])."""
        return list(self.chain[-1].manifest.get("transkript_bolum_adlari") or [])

    def documents(self):
        """Zincirin bütün belge adları (üstten alta, tekrarsız)."""
        names = []
        for layer in self.chain:
            for name in layer.manifest.get("belgeler") or []:
                if name not in names:
                    names.append(name)
        return names

    def visible_documents(self, names):
        """`names` içinden bu bölümün görebileceği belgeler (agent_h11'in retrieval süzgeci): zincirindeki katmanların
        belgeleri ve hiçbir katmanın sahiplenmediği belgeler. Başka bölümün manifestindeki belge görünmez."""
        own = set(self.documents())
        claimed = _claimed_documents(str(self.root))
        return {n for n in names if n in own or n not in claimed}


@functools.lru_cache(maxsize=None)
def _claimed_documents(root):
    """Kökteki bütün katman manifestlerinin `belgeler` listelerinin birleşimi."""
    claimed = set()
    for path in Path(root).rglob(MANIFEST):
        claimed.update(_read_manifest(path, str(path.parent.relative_to(root))).get("belgeler") or [])
    return frozenset(claimed)


def load(pack_id, root=config.DATA_DIR):
    root = Path(root)
    pack_dir = root / pack_id
    if not (pack_dir / MANIFEST).is_file():
        raise PackError(f"{pack_id}: paket yok ({MANIFEST} bulunamadı)")
    chain = []
    if pack_id != GENEL and (root / GENEL / MANIFEST).is_file():
        chain.append(_load_layer(root / GENEL, GENEL))
    parts = Path(pack_id).parts
    for i in range(1, len(parts) + 1):
        layer_id = "/".join(parts[:i])
        layer_dir = root.joinpath(*parts[:i])
        if (layer_dir / MANIFEST).is_file() and layer_id != GENEL:
            chain.append(_load_layer(layer_dir, layer_id))
    if not chain or chain[-1].dir != pack_dir:  # "genel" tek başına paket değildir: zincir boş kalır
        raise PackError(f"{pack_id}: paket klasörünün manifesti okunamadı")
    return Pack(pack_id, chain, root)


def available(root=config.DATA_DIR):
    """`tur == "bolum"` olan bütün paketlerin kimlikleri (sıralı). Bozuk manifest `PackError` verir."""
    root = Path(root)
    ids = []
    for path in root.rglob(MANIFEST):
        layer_id = path.parent.relative_to(root).as_posix()
        if _read_manifest(path, layer_id).get("tur") == "bolum":
            ids.append(layer_id)
    return sorted(ids)


def load_department(pack_id, root=config.DATA_DIR):
    """`load` ile aynı, ama yalnız `available(root)` içindeki bölüm kimliklerini kabul eder (kullanıcı girdisi için)."""
    if not isinstance(pack_id, str) or pack_id not in available(root):
        raise PackError(f"{pack_id!r}: geçerli bir bölüm kimliği değil")
    return load(pack_id, root)
