// Ortak kabuk: tema, kenar çubuğu (aç/kapa, gezinme sayıları, durum satırı), "Son sohbetler" ve görünüm yönlendirmesi.
// Sohbet, Belgeler ve Araçlar TEK dokümandır (index.html): bağlantılara tıklamak history.pushState ile adresi değiştirir
// ve görünümü açar, sayfa yeniden yüklenmez; böylece yalnız bellekte duran transkript ve sohbet durumu korunur.
// Gizlenen görünüm DOM'da kalır. /admin ayrı sayfadır (yeni sekmede açılır).
// Her sayfa bunu <head>'de senkron yükler (tema sayfa çizilmeden uygulansın, yanıp sönmesin).
// Sohbet saklama yalnız bu tarayıcının localStorage'ındadır; sunucuya hiçbir sohbet verisi gönderilmez.

const THEME_KEY = "danisman.tema";

// localStorage özel pencerede, site verisi kapalıyken ya da doluyken hata fırlatabilir: her erişim try/catch içinde,
// sayfa depo olmadan da çalışır.
function storageGet(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function storageSet(key, value) {
  try { localStorage.setItem(key, value); return true; } catch { return false; }
}

(function applyTheme() {
  const saved = storageGet(THEME_KEY);
  const dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
})();

const Shell = {
  CHATS_KEY: "danisman.chats.v1",
  MAX_CHATS: 50,
  chats: [],       // en yeni başta; her biri {id, title, ts, sid, transcript, msgs} (bkz. chat.js)
  currentId: null, // açık sohbetin id'si (sohbet sayfasında)
  // chat.js {open(id), reset(), send(text)} verir. Admin sayfasında null kalır; orada sohbet açmak
  // sohbet sayfasına gitmek demektir (/?sohbet=<id>).
  chatPage: null,

  // --- Görünümler ---
  VIEWS: {
    sohbet: { path: "/", title: "" },   // başlığı açık sohbetin adı (chatTitle)
    belgeler: { path: "/belgeler", title: "Belgeler" },
    araclar: { path: "/araclar", title: "Araçlar" },
  },
  view: null,
  chatTitle: "",
  chatScroll: 0,
  hooks: {},       // görünüm adı -> [{fn, once, done}]

  // --- Bölüm (paket) seçimi ---
  // Seçim localStorage["paket"]'te durur (bölüm kimliği, ör. "muhendislik/bilgisayar"); sunucuya her /agent/ask
  // isteğinde `paket` olarak gider. GET /packs listesi yüklenene kadar capability'ler bilinmez: o sürece her şey açık sayılır.
  PACK_KEY: "paket",
  pack: null,        // seçili bölüm kimliği ya da null (henüz seçilmedi)
  packsReady: false, // GET /packs geldi ve kayıtlı bölüm doğrulandı; o zamana dek soru gönderilmez
  packsError: false, // GET /packs alınamadı: arayüz hata metni ve "Tekrar dene" düğmesi gösterir (loadPacks yeniden dener)
  packs: null,       // GET /packs sonucu [{id, ad, fakulte, capabilities}] ya da null (yüklenmedi / alınamadı)
  faculty: null,     // kenar çubuğundaki fakülte seçicisinin gösterdiği fakülte
  modalFaculty: null, // ilk açılış penceresinde solda seçili fakülte
  packListeners: [], // fn(neden, önceki): neden "load" (liste geldi), "loading" / "error" (liste isteniyor / alınamadı) ya da
                     // "change" (kullanıcı bölümü değiştirdi; önceki: bir önceki bölüm kimliği ya da null)

  onPack(fn) { this.packListeners.push(fn); },

  packInfo(id = this.pack) { return (this.packs || []).find((p) => p.id === id) || null; },

  // Seçili bölüm bu yeteneğe ("plan", "schedule", "staff") sahip mi? Bilinmiyorsa true (kısıtlama uygulanmaz).
  hasCap(cap) {
    const info = this.packInfo();
    return info ? info.capabilities.includes(cap) : true;
  },

  setPack(id, reason = "change") {
    if (id === this.pack) return;
    const previous = this.pack;
    this.pack = id || null;
    if (id) storageSet(this.PACK_KEY, id);
    this.renderPackSelect();
    this.paintPackModal();
    this.notifyPack(reason, previous);
  },

  notifyPack(reason, previous = null) {
    for (const fn of this.packListeners) fn(reason, previous);
    this.paintToolCount();
  },

  // Fakülte adı -> o fakültenin bölümleri (GET /packs sırasıyla).
  facultyGroups() {
    const groups = new Map();
    for (const p of this.packs || []) {
      const key = p.fakulte || "Diğer";
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(p);
    }
    return groups;
  },

  // Kenar çubuğunda iki açılır menü: fakülte ve o fakültenin bölümleri. Fakülte değişince bölüm henüz seçilmemiş sayılır
  // ("Bölüm seçin") ve bölüm menüsü açılır; paket ancak bir bölüm seçilince değişir. this.faculty yalnız kenar çubuğunun
  // gösterdiği fakültedir.
  renderPackSelect() {
    if (!this.packs) return;
    const groups = this.facultyGroups();
    const current = this.packInfo();
    if (current) this.faculty = current.fakulte || "Diğer";
    if (!groups.has(this.faculty)) this.faculty = groups.keys().next().value || null;
    const list = groups.get(this.faculty) || [];
    const inFaculty = current && list.includes(current);
    this.paintDropdown("faculty", this.faculty || "Fakülte seçin",
      [...groups.keys()].map((f) => ({ value: f, label: f, on: f === this.faculty })));
    this.paintDropdown("pack", inFaculty ? current.ad : "Bölüm seçin",
      list.map((p) => ({ value: p.id, label: p.ad, on: inFaculty && p === current })), !inFaculty);
  },

  paintDropdown(name, label, options, placeholder = false) {
    const dd = document.querySelector(`.dd[data-dd="${name}"]`);
    if (!dd) return;
    const val = dd.querySelector(".dd-val");
    val.textContent = label;
    val.classList.toggle("placeholder", placeholder);
    dd.querySelector(".dd-menu").innerHTML = options.map((o) =>
      `<button class="dd-opt${o.on ? " on" : ""}" type="button" role="option" aria-selected="${o.on}" data-value="${escapeHtml(o.value)}">` +
      `<span>${escapeHtml(o.label)}</span><svg class="ico"><use href="#i-check"/></svg></button>`).join("");
  },

  // Tek seferde yalnız bir menü açık; name null ise hepsi kapanır.
  toggleDropdown(name) {
    for (const dd of document.querySelectorAll(".dd")) {
      const open = dd.dataset.dd === name && dd.querySelector(".dd-menu").hidden;
      dd.querySelector(".dd-menu").hidden = !open;
      dd.querySelector(".dd-btn").setAttribute("aria-expanded", String(open));
      dd.classList.toggle("open", open);
    }
  },

  // İlk açılış penceresi: bölüm seçilmemişse (ya da liste alınamadıysa) açık. Solda fakülteler, sağda seçili fakültenin
  // bölümleri; bir bölüme tıklanınca seçim yapılır ve pencere kapanır.
  paintPackModal() {
    const modal = document.getElementById("pack-modal");
    if (!modal) return;
    const open = this.packsError || (this.packsReady && !this.pack);
    modal.hidden = !open;
    if (!open) return;
    const facs = document.getElementById("pack-faculties");
    const deps = document.getElementById("pack-departments");
    if (this.packsError) {
      facs.innerHTML = `<p class="pack-error">Bölüm listesi yüklenemedi. Sunucuya ulaşılamıyor olabilir.</p>` +
        `<button class="pack-item" type="button" data-retry="packs">Tekrar dene</button>`;
      deps.innerHTML = "";
      return;
    }
    const groups = this.facultyGroups();
    if (!groups.has(this.modalFaculty)) this.modalFaculty = groups.keys().next().value || null;
    facs.innerHTML = [...groups.keys()].map((f) => `<button class="pack-item${f === this.modalFaculty ? " on" : ""}" type="button" ` +
      `data-faculty="${escapeHtml(f)}">${escapeHtml(f)}<svg class="ico"><use href="#i-chev"/></svg></button>`).join("");
    deps.innerHTML = (groups.get(this.modalFaculty) || []).map((p) =>
      `<button class="pack-item" type="button" data-pack="${escapeHtml(p.id)}">${escapeHtml(p.ad)}</button>`).join("");
  },

  async loadPacks() {
    this.packsError = false;
    this.notifyPack("loading");
    try {
      this.packs = await api("/packs");
    } catch {
      this.packs = null;
      this.packsError = true;
      this.paintDropdown("faculty", "Fakülteler yüklenemedi", [], true);
      this.paintDropdown("pack", "Bölümler yüklenemedi", [], true);
      this.paintPackModal();
      this.notifyPack("error");
      return;
    }
    // Kayıtlı bölüm artık listede yoksa seçim geçersizdir.
    if (this.pack && !this.packInfo()) { this.pack = null; try { localStorage.removeItem(this.PACK_KEY); } catch {} }
    this.renderPackSelect();
    this.packsReady = true;
    this.paintPackModal();
    this.notifyPack("load");
  },

  paintToolCount() {
    const el = document.getElementById("tool-count");
    if (el && typeof TOOL_CARDS !== "undefined") el.textContent = TOOL_CARDS.filter(toolAvailable).length;
  },

  // Görünüm gösterilince çalışacak iş: once=true ise yalnız ilk gösterimde (belgeler/araçlar verisi böyle lazy yüklenir).
  onShow(view, fn, once = false) {
    (this.hooks[view] ||= []).push({ fn, once, done: false });
  },

  viewFromPath(path) {
    return Object.keys(this.VIEWS).find((v) => this.VIEWS[v].path === path.replace(/\/+$/, "") || (path === "/" && v === "sohbet")) || "sohbet";
  },

  setChatTitle(title) {
    this.chatTitle = title || "";
    if (this.view === "sohbet") this.paintTitle();
  },

  paintTitle() {
    const v = this.VIEWS[this.view];
    document.getElementById("page-title").textContent = this.view === "sohbet" ? (this.chatTitle || "Yeni sohbet") : v.title;
    document.title = this.view === "sohbet" ? "Danışman Asistanı" : `${v.title} · Danışman Asistanı`;
  },

  show(view, push = false) {
    if (!this.VIEWS[view]) view = "sohbet";
    const scroll = document.getElementById("scroll");
    if (this.view === "sohbet" && scroll) this.chatScroll = scroll.scrollTop; // gizlenince kaydırma konumu kaybolmasın
    const changed = this.view !== view;
    this.view = view;
    document.getElementById("app").dataset.view = view;
    document.querySelectorAll(".nav a[data-nav]").forEach((a) => {
      const on = a.dataset.nav === view;
      a.classList.toggle("active", on);
      if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    this.paintTitle();
    if (push && changed) history.pushState({ view }, "", this.VIEWS[view].path);
    if (view === "sohbet" && scroll) scroll.scrollTop = this.chatScroll;
    for (const h of this.hooks[view] || []) {
      if (h.once && h.done) continue;
      h.done = true;
      h.fn();
    }
    if (matchMedia("(max-width:860px)").matches) this.setCollapsed(true);
  },

  // Başka görünümden (Belgeler, Araçlar) soru gönderir: sayfa yenilenmeden sohbet görünümüne geçer.
  ask(text) {
    this.show("sohbet", true);
    if (this.chatPage) this.chatPage.send(text);
  },

  // --- Sohbet deposu ---

  loadChats() {
    try {
      const data = JSON.parse(storageGet(this.CHATS_KEY) || "[]");
      this.chats = Array.isArray(data) ? data.filter((c) => c && typeof c.id === "string" && Array.isArray(c.msgs)) : [];
    } catch {
      this.chats = [];
    }
  },

  // Transkript içeriği ve ondan çıkan veri buraya hiç gelmez (chat.js yalnız "transkriptle yapıldı" bayrağını ve
  // transkriptten bağımsız cevapları verir). Depo dolarsa en eski sohbet atılıp yeniden denenir.
  saveChats() {
    this.chats = this.chats.slice(0, this.MAX_CHATS);
    while (!storageSet(this.CHATS_KEY, JSON.stringify(this.chats)) && this.chats.length > 1) this.chats.pop();
  },

  deleteChat(id) {
    this.chats = this.chats.filter((c) => c.id !== id);
    this.saveChats();
    if (this.currentId === id && this.chatPage) this.newChat();
    else this.renderRecents();
  },

  clearChats() {
    if (!this.chats.length || !confirm("Bu tarayıcıda saklanan bütün sohbetler silinsin mi?")) return;
    this.chats = [];
    this.saveChats();
    if (this.chatPage) this.newChat();
    else this.renderRecents();
  },

  renderRecents() {
    const term = document.getElementById("side-search").value.trim().toLocaleLowerCase("tr");
    const list = this.chats.filter((c) => c.title.toLocaleLowerCase("tr").includes(term));
    document.getElementById("recents").innerHTML = list.length
      ? list.map((c) => `<div class="rc${c.id === this.currentId ? " on" : ""}" data-id="${escapeHtml(c.id)}">` +
          `<button class="open" type="button" title="${escapeHtml(c.title)}">${escapeHtml(c.title)}` +
          (c.packAd ? `<small>${escapeHtml(c.packAd)}</small>` : "") + `</button>` +
          `<button class="del" type="button" title="Sohbeti sil" aria-label="Sohbeti sil"><svg class="ico"><use href="#i-x"/></svg></button></div>`).join("")
      : `<div class="none">${this.chats.length ? "Sonuç yok" : "Henüz sohbet yok"}</div>`;
  },

  openChat(id) {
    if (!this.chatPage) { location.href = `/?sohbet=${encodeURIComponent(id)}`; return; }
    this.show("sohbet", true);
    this.chatPage.open(id);
  },

  newChat() {
    if (!this.chatPage) { location.href = "/"; return; }
    this.show("sohbet", true);
    this.chatPage.reset();
  },

  // --- Kenar çubuğu ---

  setCollapsed(on) { document.getElementById("app").classList.toggle("collapsed", on); },

  init() {
    const $ = (id) => document.getElementById(id);
    // Dar ekranda kenar çubuğu kapalı başlar (üstüne biner); geniş ekranda açık.
    this.setCollapsed(matchMedia("(max-width:860px)").matches);
    $("close-side").addEventListener("click", () => this.setCollapsed(true));
    $("open-side").addEventListener("click", () => this.setCollapsed(false));
    $("scrim").addEventListener("click", () => this.setCollapsed(true));
    $("theme").addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      storageSet(THEME_KEY, next);
    });

    this.loadChats();
    this.renderRecents();
    $("recents").addEventListener("click", (e) => {
      const row = e.target.closest(".rc");
      if (!row) return;
      if (e.target.closest(".del")) this.deleteChat(row.dataset.id);
      else this.openChat(row.dataset.id);
    });
    $("clear-all").addEventListener("click", () => this.clearChats());
    $("side-search").addEventListener("input", () => this.renderRecents());
    $("new-chat").addEventListener("click", () => this.newChat());
    // Sohbet / Belgeler / Araçlar bağlantıları sayfa yüklemeden görünüm değiştirir (değiştirici tuşlu tıklamalar
    // ve /admin normal bağlantı olarak kalır). Admin sayfasında görünümler yoktur, bağlantılar normal çalışır.
    if (document.getElementById("view-chat")) {
      document.querySelector(".nav").addEventListener("click", (e) => {
        const a = e.target.closest("a[data-nav]");
        if (!a || !this.VIEWS[a.dataset.nav] || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
        e.preventDefault();
        this.show(a.dataset.nav, true);
      });
      addEventListener("popstate", () => this.show(this.viewFromPath(location.pathname)));
      const first = this.viewFromPath(location.pathname);
      history.replaceState({ view: first }, "");
      this.show(first);
    }

    this.pack = storageGet(this.PACK_KEY) || null;
    for (const dd of document.querySelectorAll(".dd")) {
      dd.querySelector(".dd-btn").addEventListener("click", (e) => { e.stopPropagation(); if (this.packs) this.toggleDropdown(dd.dataset.dd); });
      dd.querySelector(".dd-menu").addEventListener("click", (e) => {
        e.stopPropagation();
        const opt = e.target.closest(".dd-opt");
        if (!opt) return;
        if (dd.dataset.dd === "faculty") {
          const changed = opt.dataset.value !== this.faculty;
          this.faculty = opt.dataset.value;
          this.renderPackSelect();
          this.toggleDropdown(changed ? "pack" : null); // yeni fakültede sıradaki adım bölüm seçmek
        } else {
          this.toggleDropdown(null);
          this.setPack(opt.dataset.value);
        }
      });
    }
    document.addEventListener("click", () => this.toggleDropdown(null));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") this.toggleDropdown(null); });
    const modal = $("pack-modal");
    if (modal) modal.addEventListener("click", (e) => {
      const f = e.target.closest("[data-faculty]");
      if (f) { this.modalFaculty = f.dataset.faculty; this.paintPackModal(); return; }
      const b = e.target.closest("[data-pack]");
      if (b) this.setPack(b.dataset.pack);
      if (e.target.closest("[data-retry]")) this.loadPacks();
    });
    this.paintToolCount();
    this.loadStatus();
    this.loadPacks();
  },

  // Sunucu durumu: alt satırda "deney · commit · belge sayısı"; belge sayısı gezinmedeki sayıya da yazılır.
  async loadStatus() {
    try {
      const h = await api("/health");
      document.getElementById("status").textContent = `${h.experiment} · ${h.commit} · ${h.documents} belge`;
      document.getElementById("doc-count").textContent = h.documents;
    } catch {
      document.getElementById("status").textContent = "sunucuya ulaşılamıyor";
    }
  },
};

document.addEventListener("DOMContentLoaded", () => Shell.init());
