"""chat.js'in saf mantığı (yazı kutusu ipucu, bölüm değişim notu, busy sıfırlama), Node'un vm modülüyle.

DOM sahtedir (her öğe bir Proxy); gerçek tarayıcı davranışı elle doğrulanır. Node yoksa test atlanır.
"""
import json
import shutil
import subprocess

import pytest

from app.main import STATIC

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node yok")

HARNESS = r"""
const fs = require("fs"), vm = require("vm");
const els = new Map();
const fake = () => new Proxy(function () {}, {
  get: (t, k) => (k === "classList" ? { toggle() {}, contains: () => false, add() {}, remove() {} }
    : k === "dataset" ? {} : k === "style" ? {} : k in t ? t[k] : (t[k] = typeof k === "string" && /^[a-z]/.test(k) ? fake() : undefined)),
  set: (t, k, v) => { t[k] = v; return true; },
  apply: () => fake(),
});
const calls = { notes: [] };
const shell = {
  pack: "b", packs: [{ id: "b", ad: "B Müh.", fakulte: "F", capabilities: ["staff"] }], packsReady: true, packsError: false,
  packInfo: () => shell.packs[0], hasCap: () => true, onShow() {}, onPack() {}, chats: [], setChatTitle() {}, renderRecents() {},
  setCollapsed() {}, saveChats() {},
};
const ctx = vm.createContext({
  Shell: shell, document: { addEventListener() {} }, crypto: { randomUUID: () => "x" }, matchMedia: () => ({ matches: false }),
  panel: { close() {} }, escapeHtml: (s) => s, api: async () => ({}), console,
  $: (id) => { if (!els.has(id)) els.set(id, fake()); return els.get(id); },
});
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const run = (code) => vm.runInContext(code, ctx);
const out = {};
out.ph_all = run('questionPlaceholder(() => true)');
out.ph_staff = run('questionPlaceholder((c) => c === "staff")');
out.ph_plan = run('questionPlaceholder((c) => c === "plan")');
out.ph_sched = run('questionPlaceholder((c) => c === "schedule")');
out.note_first = run('packChangeNote({ad: "X"}, false, false)');
out.note_change = run('packChangeNote({ad: "X"}, false, true)');
out.note_tr = run('packChangeNote({ad: "X"}, true, true)');
out.note_tr_first = run('packChangeNote({ad: "X"}, true, false)');
run('state.busy = true; state.sendSeq = 4; state.transcript = {dersler: []};');
run('onPackChange("change", "a")');
out.busy_after = run('state.busy');
out.seq_after = run('state.sendSeq');
out.note_text = els.get("tr-note").textContent;
console.log(JSON.stringify(out));
"""


def _run():
    res = subprocess.run([NODE, "-e", HARNESS, str(STATIC / "chat.js")], capture_output=True, text=True, encoding="utf-8",
                         timeout=30)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_placeholder_follows_capabilities():
    out = _run()
    assert out["ph_all"] == "Mevzuat, mezuniyet durumu veya ders programı hakkında sorun…"
    for key in ("ph_staff",):
        assert "ders programı" not in out[key] and "mezuniyet" not in out[key]
    assert out["ph_staff"] == "Mevzuat hakkında sorun…"
    assert out["ph_plan"] == "Mevzuat veya mezuniyet durumu hakkında sorun…"
    assert out["ph_sched"] == "Mevzuat veya ders programı hakkında sorun…"


def test_pack_change_note_only_when_meaningful():
    out = _run()
    assert out["note_first"] == ""  # ilk seçim, transkript yok
    assert out["note_change"] == "Bölüm: X. Yeni sohbet başladı."
    assert "transkript kaldırıldı" in out["note_tr"] and "transkript kaldırıldı" in out["note_tr_first"]


def test_pack_change_resets_busy_and_invalidates_old_request():
    out = _run()
    assert out["busy_after"] is False
    assert out["seq_after"] == 5  # eski isteğin finally'si (seq=4) busy'yi yeniden açmaz/kapatmaz
    assert "transkript kaldırıldı" in out["note_text"]
