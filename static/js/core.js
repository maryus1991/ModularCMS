"use strict";
const byId = (id) => document.getElementById(id);
const page = document.body.dataset.page;
const route = { name: document.body.dataset.section };
const query = new URLSearchParams(location.search);
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const fine = matchMedia("(pointer: fine)");
const moveToTop = () => window.scrollTo({ top: 0, behavior: reduced.matches ? "instant" : "smooth" });
const onNavigate = (next) => location.assign(routeURL(next));
const openFormCount = () => store.forms.filter((f) => computePortalFormStatus(f) === "باز").length;

// Persist the demo only for the lifetime of this tab.
const storeKey = "bsofisf.portal.v1";
function loadData() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(storeKey));
    if (saved) return saved;
  } catch {}
  return {
    news: INITIAL_NEWS,
    deputies: INITIAL_DEPUTIES,
    courses: INITIAL_COURSES,
    martyrs: INITIAL_MARTYRS,
    memorials: INITIAL_MEMORIALS,
    forms: INITIAL_FORMS,
    submissions: INITIAL_SUBMISSIONS,
  };
}
const store = loadData();
function saveData() {
  try {
    sessionStorage.setItem(storeKey, JSON.stringify(store));
  } catch {
    byId("storage-warning").hidden = false;
  }
}
saveData();
addEventListener("pageshow", (event) => {
  if (event.persisted) {
    Object.assign(store, loadData());
    refresh("page");
    refresh("header");
    refresh("dock");
  }
});

const state = { page: {}, header: {}, dock: {}, reader: {}, search: {} };
const renderers = {},
  pending = new Set();
function initial(area, key, value) {
  if (!(key in state[area])) state[area][key] = value;
  return state[area][key];
}
function change(area, key) {
  return (value) => {
    const current = state[area][key];
    const next = typeof value === "function" ? value(current) : value;
    if (Object.is(current, next)) return;
    state[area][key] = next;
    refresh(area);
  };
}
function refresh(area) {
  if (pending.has(area)) return;
  pending.add(area);
  queueMicrotask(() => {
    pending.delete(area);
    renderers[area]?.();
  });
}
let svgId = 0;
function nextId() {
  return "arch-" + ++svgId;
}

// Templates contain all markup. Only trusted page code supplies event callbacks.
function addClasses(el, value) {
  if (value) el.classList.add(...String(value).trim().split(/\s+/).filter(Boolean));
}
function populate(el, fields) {
  for (const [key, value] of Object.entries(fields)) {
    if (value == null) continue;
    if (key.startsWith("on")) {
      const event =
        key === "onChange" && !el.matches("select,[type=checkbox],[type=radio],[type=file]")
          ? "oninput"
          : key.toLowerCase();
      (el.events ??= {})[event] = value;
      el[event] = value;
    } else if (key === "class" || key === "extra") addClasses(el, value);
    else if (["accent", "secondary", "tone"].includes(key)) addClasses(el, key + "-" + value.slice(1));
    else if (key === "identity") el.dataset.key = value;
    else if (key === "progress" || key === "capacity" || key === "line") {
      el.dataset[key] = value;
      el.style.setProperty("--" + key, value + (key === "line" ? "px" : "%"));
    } else if (key === "centered" && value) el.classList.add("centered");
    else if (key === "step") el.classList.add(value > 0 ? "next-step" : "previous-step");
    else if (key === "checked" || key === "disabled" || key === "required") el.toggleAttribute(key, !!value);
    else if (key === "value" && el.matches("textarea,select,input")) el.value = value;
    else el.setAttribute(key, value);
  }
}
function fillSlot(marker, content) {
  for (const part of [content].flat(Infinity)) {
    if (part == null || typeof part === "boolean") continue;
    if (part instanceof Node) marker.before(part);
    else {
      const field = document.createTextNode("");
      field.textContent = String(part);
      marker.before(field);
    }
  }
  marker.remove();
}
function cloneBlock(id, bindings = [], values = []) {
  const template = byId(id);
  const fragment = template.content.cloneNode(true);
  const targets = Array.from(fragment.querySelectorAll("[data-bind]"));
  if (values.length) {
    const walker = document.createTreeWalker(fragment, NodeFilter.SHOW_COMMENT);
    const markers = [];
    while (walker.nextNode()) markers.push(walker.currentNode);
    for (const marker of markers)
      if (marker.data.startsWith("slot:")) fillSlot(marker, values[Number(marker.data.slice(5))]);
  }
  for (const target of targets) {
    populate(target, bindings[target.dataset.bind]);
    target.removeAttribute("data-bind");
  }
  if (fragment.firstElementChild?.hasAttribute("data-fragment"))
    fragment.firstChild.replaceWith(...fragment.firstChild.childNodes);
  if (fragment.firstElementChild) fragment.firstElementChild.dataset.block = id;
  return fragment;
}
function symbol(id, options) {
  const fragment = cloneBlock(id),
    svg = fragment.firstElementChild;
  for (const [name, value] of Object.entries(options)) {
    if (name === "className") addClasses(svg, value);
    else if (name !== "key") svg.setAttribute(name === "strokeWidth" ? "stroke-width" : name, value);
  }
  return fragment;
}

// Keep live DOM controls, scroll positions and focus while updating a changed section.
function updateNode(node, fresh) {
  if (
    !node ||
    node.nodeName !== fresh.nodeName ||
    (node.nodeType === 1 &&
      (node.dataset.key !== fresh.dataset.key || node.dataset.block !== fresh.dataset.block))
  ) {
    if (node) node.replaceWith(fresh);
    return;
  }
  if (node.nodeType !== 1) {
    if (node.data !== fresh.data) node.data = fresh.data;
    return;
  }
  if (node.classList.contains("is-visible")) fresh.classList.add("is-visible");
  for (const attr of Array.from(node.attributes)) {
    if (attr.name !== "style" && !fresh.hasAttribute(attr.name)) node.removeAttribute(attr.name);
  }
  for (const attr of fresh.attributes) {
    if (node.getAttribute(attr.name) !== attr.value) node.setAttribute(attr.name, attr.value);
  }
  for (const ev in node.events) if (!fresh.events?.[ev]) node[ev] = null;
  node.events = fresh.events;
  for (const ev in fresh.events) node[ev] = fresh.events[ev];
  if (node.matches("[data-count]") && node.animated && node.animated === node.dataset.count) return;
  if (node.matches(".phrase") && node.rolling) return;
  if (node.matches("input,textarea,select")) {
    const value = fresh.value;
    if (node.matches("select")) syncChildren(node, fresh);
    if (node.type !== "file" && node.value !== value) node.value = value;
    if (node.type === "checkbox" || node.type === "radio") node.checked = fresh.checked;
    return;
  }
  syncChildren(node, fresh);
}
function syncChildren(host, fragment) {
  const incoming = Array.from(fragment.childNodes);
  incoming.forEach((next, i) => {
    const prior = host.childNodes[i];
    if (!prior) host.append(next);
    else updateNode(prior, next);
  });
  while (host.childNodes.length > incoming.length) host.lastChild.remove();
}
function mount(area, make, after) {
  const host = byId(area);
  if (!host) return;
  renderers[area] = () => {
    if (area === "page") svgId = 0;
    const content = make(),
      fragment = document.createDocumentFragment();
    for (const node of [content].flat(Infinity)) if (node instanceof Node) fragment.append(node);
    fragment.normalize();
    syncChildren(host, fragment);
    enhance(host);
    after?.(host);
  };
  renderers[area]();
}
function countUp(el) {
  const { count, prefix, suffix, duration } = el.dataset;
  el.animated = count;
  const start = performance.now();
  function frame(now) {
    if (!el.isConnected || el.dataset.count !== count) return;
    const p = reduced.matches ? 1 : Math.min(1, Math.max(0, (now - start) / Number(duration)));
    el.textContent = prefix + toPersianDigits(Math.round(Number(count) * (1 - (1 - p) ** 3))) + suffix;
    if (p < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
const visibility = new IntersectionObserver(
  (entries) => {
    for (const entry of entries)
      if (entry.isIntersecting) {
        const el = entry.target;
        visibility.unobserve(el);
        if (el.hasAttribute("data-count")) countUp(el);
        else el.classList.add("is-visible");
      }
  },
  { threshold: 0.08 },
);
function enhance(root) {
  for (const el of root.querySelectorAll(".reveal-on-scroll:not(.is-visible),[data-count]")) {
    if (el.hasAttribute("data-count") && el.animated === el.dataset.count) continue;
    if (el.dataset.delay) el.style.setProperty("--delay", Number(el.dataset.delay) + "s");
    visibility.observe(el);
  }
}
const bridge = byId("bridge");
if (bridge) {
  const illuminate = (x, y) => {
    bridge.style.setProperty("--bridge-x", x + "px");
    bridge.style.setProperty("--bridge-y", y + "px");
  };
  bridge.addEventListener("pointermove", (e) => {
    const box = bridge.getBoundingClientRect();
    illuminate(e.clientX - box.left, e.clientY - box.top);
  });
  bridge.addEventListener("pointerleave", () => illuminate(-420, -420));
}
document.querySelector("[data-top]")?.addEventListener("click", moveToTop);
function readerProgress(e) {
  const el = e.currentTarget,
    max = el.scrollHeight - el.clientHeight;
  byId("reader").style.setProperty("--read", max > 0 ? Math.min(1, el.scrollTop / max) : 1);
}
let currentArticle = null,
  searchOpen = false,
  restoreFocus;
function showSearch(open = true) {
  if (open && !searchOpen) restoreFocus = document.activeElement;
  searchOpen = open;
  if (!open) state.search.query = "";
  refresh("search");
  refresh("dock");
  if (!open) restoreFocus?.focus({ preventScroll: true });
}
function showArticle(item) {
  if (item) restoreFocus = document.activeElement;
  currentArticle = item;
  state.reader.copied = false;
  byId("reader").style.setProperty("--read", 0);
  refresh("reader");
  if (!item) restoreFocus?.focus({ preventScroll: true });
}
function dialogFocus(host) {
  const dialog = host.querySelector('[role="dialog"]');
  if (dialog && !dialog.contains(document.activeElement))
    dialog.querySelector("input,button")?.focus({ preventScroll: true });
  document.documentElement.classList.toggle("modal-open", !!(currentArticle || searchOpen));
}
mount(
  "search",
  () =>
    QuickSearchModal({
      ...store,
      open: searchOpen,
      onClose: () => showSearch(false),
      onNavigate,
      onSelectArticle: showArticle,
    }),
  dialogFocus,
);
mount(
  "reader",
  () =>
    ArticleReaderModal({
      article: currentArticle,
      deputy: store.deputies.find((d) => d.slug === currentArticle?.deputySlug),
      onClose: () => showArticle(null),
      onNavigate,
    }),
  dialogFocus,
);
addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    if (currentArticle) showArticle(null);
    showSearch(!searchOpen);
  }
  if ((event.key === "Enter" || event.key === " ") && event.target.matches(`article[role="button"]`)) {
    event.preventDefault();
    event.target.click();
  }
  if (event.key === "Escape") {
    if (currentArticle) showArticle(null);
    else if (searchOpen) showSearch(false);
    else
      for (const key of [
        "lightboxTag",
        "activeNotice",
        "activeStory",
        "drawerSubmission",
        "newsModalOpen",
        "sidebarOpen",
      ]) {
        if (state.page[key]) {
          change("page", key)(null);
          break;
        }
      }
  }
  if (event.key === "Tab" && (searchOpen || currentArticle)) {
    const buttons = byId(searchOpen ? "search" : "reader").querySelectorAll(
      "button:not([disabled]),a[href],input",
    );
    const first = buttons[0],
      last = buttons[buttons.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }
});

function routeURL(next) {
  const page = { home: "index", admin: "admin-login", congress: "martyrs-congress" }[next.name] || next.name;
  const args = new URLSearchParams();
  if (next.slug) args.set("slug", next.slug);
  const id = next.courseId || next.formId || next.martyrId || next.articleId;
  if (id) args.set("id", id === "c-arma" ? "arma" : id);
  for (const key of ["category", "filter", "tab"]) if (next[key]) args.set(key, next[key]);
  return (
    page +
    ".html" +
    (args.size ? "?" + args : "") +
    (next.name === "home" ? "#" + (next.section || "home-hero") : "")
  );
}

const BookOpenText = (options) => symbol("symbol-bookopentext", options);
const GraduationCap = (options) => symbol("symbol-graduationcap", options);
const HeartHandshake = (options) => symbol("symbol-hearthandshake", options);
const Layers = (options) => symbol("symbol-layers", options);
const Radio = (options) => symbol("symbol-radio", options);
const Scale = (options) => symbol("symbol-scale", options);
const ArrowLeft = (options) => symbol("symbol-arrowleft", options);
const ClipboardCheck = (options) => symbol("symbol-clipboardcheck", options);
const Newspaper = (options) => symbol("symbol-newspaper", options);
const Search = (options) => symbol("symbol-search", options);
const X = (options) => symbol("symbol-x", options);
const Check = (options) => symbol("symbol-check", options);
const Clock = (options) => symbol("symbol-clock", options);
const Link2 = (options) => symbol("symbol-link2", options);
const ChevronDown = (options) => symbol("symbol-chevrondown", options);
const Menu = (options) => symbol("symbol-menu", options);
const ShieldCheck = (options) => symbol("symbol-shieldcheck", options);
const Sparkles = (options) => symbol("symbol-sparkles", options);
const ArrowUp = (options) => symbol("symbol-arrowup", options);
const Home = (options) => symbol("symbol-home", options);
const ChevronLeft = (options) => symbol("symbol-chevronleft", options);
const ChevronRight = (options) => symbol("symbol-chevronright", options);
const LayoutGrid = (options) => symbol("symbol-layoutgrid", options);
const List = (options) => symbol("symbol-list", options);
const Calendar = (options) => symbol("symbol-calendar", options);
const MapPin = (options) => symbol("symbol-mappin", options);
const ArrowRight = (options) => symbol("symbol-arrowright", options);
const Bell = (options) => symbol("symbol-bell", options);
const BookOpen = (options) => symbol("symbol-bookopen", options);
const CheckCircle2 = (options) => symbol("symbol-checkcircle2", options);
const Images = (options) => symbol("symbol-images", options);
const UserCheck = (options) => symbol("symbol-usercheck", options);
const Quote = (options) => symbol("symbol-quote", options);
const Users = (options) => symbol("symbol-users", options);
const ScrollText = (options) => symbol("symbol-scrolltext", options);
const FileUp = (options) => symbol("symbol-fileup", options);
const Lock = (options) => symbol("symbol-lock", options);
const ArrowDown = (options) => symbol("symbol-arrowdown", options);
const BarChart3 = (options) => symbol("symbol-barchart3", options);
const ClipboardList = (options) => symbol("symbol-clipboardlist", options);
const Download = (options) => symbol("symbol-download", options);
const Edit3 = (options) => symbol("symbol-edit3", options);
const Eye = (options) => symbol("symbol-eye", options);
const Inbox = (options) => symbol("symbol-inbox", options);
const LayoutDashboard = (options) => symbol("symbol-layoutdashboard", options);
const Plus = (options) => symbol("symbol-plus", options);
const Trash2 = (options) => symbol("symbol-trash2", options);

function AmbientBrandBackground({ className = "" }) {
  return cloneBlock("ambient-brand-background-1", [
    { class: `pointer-events-none absolute inset-0 overflow-hidden select-none ${className}` },
  ]);
}

function ArchMediaFrame({ label, accent = "#3B3B85", secondary = "#236535", className = "", caption }) {
  return cloneBlock(
    "arch-media-frame-2",
    [
      {
        class: `relative overflow-hidden select-none rounded-2xl bg-[#0B0E18] border border-white/12 ${className}`,
      },
      { accent: accent, secondary: secondary },
    ],
    [label, caption && cloneBlock("arch-media-frame-1", [], [caption])],
  );
}

function BrandLogo({
  alt = "لوگوی رسمی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
  className = "h-9 w-auto object-contain",
}) {
  return cloneBlock("social-icons-1", [{ src: BRAND_ASSETS.basijLogo, alt: alt, class: className }]);
}
function DeputyIcon({ iconKey, className = "h-6 w-6" }) {
  return DeputyEmblem({ iconKey, className });
}
function InstagramGlyph({ className = "h-4 w-4" }) {
  return cloneBlock("social-icons-2", [{ class: className }]);
}
function SafeSocialIcon({ id, src, alt }) {
  return cloneBlock("social-icons-3", [{ src: src, alt: alt || "آیکون شبکه اجتماعی" }]);
}
function SocialIconLinks({ variant = "light", showLabels = false, className = "" }) {
  const isDark = variant === "dark";
  return cloneBlock(
    "social-icons-6",
    [{ class: `flex items-center gap-1.5 ${className}` }],
    [
      SOCIAL_LINKS.map((link) =>
        cloneBlock(
          "social-icons-5",
          [
            {
              identity: link.id,
              href: link.href,
              "aria-label": link.ariaLabel,
              title: `${link.label} (${link.handle})`,
              class: `group inline-flex items-center gap-2 rounded-lg transition-all duration-200 ${showLabels ? "px-3 py-2 text-xs font-medium" : "h-9 w-9 justify-center"} ${isDark ? "border border-white/12 bg-white/[0.06] text-white/80 hover:border-white/30 hover:bg-white/[0.12] hover:text-white" : "border border-white/40 bg-white/30 text-[#3B4156] backdrop-blur-md hover:border-white/80 hover:bg-white/65 hover:text-[#0F121B]"}`,
            },
          ],
          [
            link.id === "eitaa" && SafeSocialIcon({ id: "eitaa", src: BRAND_ASSETS.eitaaLogo, alt: `لوگوی ${link.label || "ایتا"}` }),
            link.id === "bale" && SafeSocialIcon({ id: "bale", src: BRAND_ASSETS.baleLogo, alt: `لوگوی ${link.label || "بله"}` }),
            link.id === "instagram" &&
              InstagramGlyph({
                className: "h-4 w-4 transition-colors duration-200 group-hover:text-[#E1211C]",
              }),
            showLabels && cloneBlock("social-icons-4", [], [link.label]),
          ],
        ),
      ),
    ],
  );
}

function DeputyEmblem({ iconKey, className = "h-5 w-5" }) {
  switch (iconKey) {
    case "radio":
      return Radio({ className, strokeWidth: 1.5, "aria-hidden": "true" });
    case "feather":
      return BookOpenText({ className, strokeWidth: 1.5, "aria-hidden": "true" });
    case "microscope":
      return GraduationCap({ className, strokeWidth: 1.5, "aria-hidden": "true" });
    case "compass":
      return Layers({ className, strokeWidth: 1.5, "aria-hidden": "true" });
    case "scale":
      return Scale({ className, strokeWidth: 1.5, "aria-hidden": "true" });
    case "heart-handshake":
      return HeartHandshake({ className, strokeWidth: 1.5, "aria-hidden": "true" });
  }
}
function TulipEmblem({ className = "h-5 w-5" }) {
  return cloneBlock("deputy-emblems-1", [{ class: className }]);
}

const MINIMAL_ARCH_D =
  "M 12 496 V 208 C 12 118, 92 64, 200 10 C 308 64, 388 118, 388 208 V 496 Q 388 498 386 498 H 14 Q 12 498 12 496 Z";
const MINIMAL_ARCH_CLIP_D =
  "M 0.03 1 V 0.416 C 0.03 0.236, 0.23 0.128, 0.5 0.02 C 0.77 0.128, 0.97 0.236, 0.97 0.416 V 1 Z";
function MinimalArchClipDefs({ id }) {
  return cloneBlock("minimal-isfahan-accents-1", [{ id: id }, { d: MINIMAL_ARCH_CLIP_D }]);
}
function MinimalPointedArchSVG({
  className = "",
  strokeStart = "#7C82F8",
  strokeMid = "#34D399",
  strokeEnd = "#F87171",
  solidColor,
  animateDraw = false,
  strokeWidth = 1.4,
}) {
  const gradId = nextId();
  const sStart = solidColor ?? strokeStart;
  const sMid = solidColor ?? strokeMid;
  const sEnd = solidColor ?? strokeEnd;
  return cloneBlock(
    "minimal-isfahan-accents-4",
    [
      { class: `pointer-events-none select-none ${className}` },
      { id: gradId },
      { "stop-color": sStart },
      { "stop-color": sMid },
      { "stop-color": sEnd },
    ],
    [
      animateDraw
        ? cloneBlock("minimal-isfahan-accents-2", [
            { d: MINIMAL_ARCH_D, stroke: `url(#${gradId})`, "stroke-width": strokeWidth },
          ])
        : cloneBlock("minimal-isfahan-accents-3", [
            { d: MINIMAL_ARCH_D, stroke: `url(#${gradId})`, "stroke-width": strokeWidth },
          ]),
    ],
  );
}

function QuickSearchModal({ open, onClose, news, deputies, forms, onNavigate, onSelectArticle }) {
  const query = initial("search", "query", "");
  const setQuery = change("search", "query");
  const results = (() => {
    const q = normalizePersian(query);
    const matchedNews = q
      ? news.filter((n) => normalizePersian(`${n.title} ${n.excerpt} ${n.category}`).includes(q))
      : news.slice(0, 3);
    const matchedDeputies = q
      ? deputies.filter((d) => normalizePersian(`${d.name} ${d.mission}`).includes(q))
      : deputies.slice(0, 3);
    const matchedForms = q
      ? forms.filter((f) => normalizePersian(`${f.title} ${f.subtitle}`).includes(q))
      : forms.slice(0, 2);
    return {
      news: matchedNews.slice(0, 5),
      deputies: matchedDeputies.slice(0, 4),
      forms: matchedForms.slice(0, 4),
    };
  })();
  const hasResults = results.news.length > 0 || results.deputies.length > 0 || results.forms.length > 0;
  return [
    open &&
      cloneBlock(
        "tpl-quick-search-dialog",
        [
          { onClick: onClose },
          { onClick: (e) => e.stopPropagation() },
          { value: query, onChange: (e) => setQuery(e.target.value) },
          { onClick: onClose },
          {
            onClick: () => {
              onClose();
              onNavigate({ name: "congress", tab: "martyrs" });
            },
          },
          {
            onClick: () => {
              onClose();
              onNavigate({ name: "fadaei" });
            },
          },
          {
            onClick: () => {
              onClose();
              onNavigate({ name: "course", courseId: "c-arma" });
            },
          },
        ],
        [
          Search({ className: "h-5 w-5 shrink-0 text-[#7C82F8]" }),
          X({ className: "h-4 w-4" }),
          !hasResults
            ? cloneBlock("tpl-quick-search-empty", [], [query])
            : [
                results.forms.length > 0 &&
                  cloneBlock(
                    "tpl-quick-search-forms",
                    [],
                    [
                      ClipboardCheck({ className: "h-3.5 w-3.5" }),
                      results.forms.map((form) =>
                        cloneBlock(
                          "tpl-quick-search-form-result",
                          [
                            {
                              identity: form.id,
                              onClick: () => {
                                onClose();
                                onNavigate({ name: "forms", formId: form.id });
                              },
                            },
                          ],
                          [form.title, ArrowLeft({ className: "h-4 w-4 shrink-0 text-slate-400" })],
                        ),
                      ),
                    ],
                  ),
                results.deputies.length > 0 &&
                  cloneBlock(
                    "tpl-quick-search-deputies",
                    [],
                    [
                      Layers({ className: "h-3.5 w-3.5" }),
                      results.deputies.map((dep) =>
                        cloneBlock(
                          "tpl-quick-search-deputy-result",
                          [
                            {
                              identity: dep.id,
                              onClick: () => {
                                onClose();
                                onNavigate({ name: "deputy", slug: dep.slug });
                              },
                            },
                          ],
                          [dep.shortName, dep.index],
                        ),
                      ),
                    ],
                  ),
                results.news.length > 0 &&
                  cloneBlock(
                    "tpl-quick-search-news",
                    [],
                    [
                      Newspaper({ className: "h-3.5 w-3.5" }),
                      results.news.map((item) =>
                        cloneBlock(
                          "tpl-quick-search-news-result",
                          [
                            {
                              identity: item.id,
                              onClick: () => {
                                onClose();
                                onSelectArticle(item);
                              },
                            },
                          ],
                          [item.title, formatJalaliShort(item.dateISO)],
                        ),
                      ),
                    ],
                  ),
              ],
        ],
      ),
  ];
}

function ArticleReaderModal({ article, deputy, onClose, onNavigate }) {
  const copied = initial("reader", "copied", false);
  const setCopied = change("reader", "copied");
  const handleScroll = readerProgress;
  const handleCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(
        `${new URL(routeURL({ name: "news", articleId: article.id }), location.href).href}`,
      );
      setCopied(true);
      setTimeout(() => setCopied(false), 2200);
    } catch {
      window.prompt(
        "پیوند خبر",
        new URL(routeURL({ name: "news", articleId: article.id }), location.href).href,
      );
    }
  };
  return [
    article &&
      cloneBlock(
        "tpl-article-reader-dialog",
        [
          { onClick: onClose },
          { onClick: (e) => e.stopPropagation() },
          { onClick: handleCopyLink },
          { onClick: onClose },
          { onScroll: handleScroll },
        ],
        [
          article.category,
          deputy?.shortName,
          copied ? Check({ className: "h-3.5 w-3.5 text-[#34D399]" }) : Link2({ className: "h-3.5 w-3.5" }),
          copied ? "کپی شد" : "کپی پیوند",
          X({ className: "h-4 w-4" }),
          formatJalaliDate(article.dateISO),
          Clock({ className: "h-3.5 w-3.5" }),
          toPersianDigits(article.readMinutes),
          article.title,
          article.excerpt,
          ArchMediaFrame({
            label: article.aspectTag,
            caption: "فضای اختصاصی تصویر گزارش یا بیانیه",
            accent: deputy?.accentColor,
            secondary: deputy?.secondaryColor,
            className: "h-[230px] w-full sm:h-[260px]",
          }),
          article.body.map((paragraph, idx) =>
            cloneBlock("tpl-article-reader-paragraph", [{ identity: idx }], [paragraph]),
          ),
          article.linkedFormId &&
            cloneBlock(
              "tpl-article-reader-registration",
              [
                {
                  onClick: () => {
                    onClose();
                    onNavigate({ name: "forms", formId: article.linkedFormId });
                  },
                },
              ],
              [ArrowLeft({ className: "h-4 w-4" })],
            ),
        ],
      ),
  ];
}

function ScrollReveal({ children, className = "", mode = "lift", delay = 0 }) {
  return cloneBlock(
    "accents-1",
    [{ class: "reveal-on-scroll " + mode + " " + className, "data-delay": delay }],
    [children],
  );
}
function KineticHeading({ children, className = "", underlineWidth = 152, center = false }) {
  return cloneBlock(
    "accents-2",
    [
      { class: "block w-full overflow-hidden " + (center ? "flex flex-col items-center" : "") },
      { class: "reveal-on-scroll curtain text-white " + className },
      { line: underlineWidth, centered: center },
    ],
    [children],
  );
}
function AnimatedCounter({ value, prefix = "", suffix = "", durationMs = 1100, className = "" }) {
  return cloneBlock(
    "accents-3",
    [
      {
        class: "tabular-nums " + className,
        "data-count": value,
        "data-prefix": prefix,
        "data-suffix": suffix,
        "data-duration": durationMs,
      },
    ],
    [prefix + toPersianDigits(value) + suffix],
  );
}
function Tilt3DCard({
  children,
  className = "",
  maxTilt = 5,
  sheen = true,
  borderBeam = false,
  glareOpacity = 0.14,
  onClick,
}) {
  return cloneBlock(
    "accents-5",
    [
      {
        "data-tilt": maxTilt,
        onClick: onClick,
        class:
          "tilt relative h-full transition-shadow duration-300 " +
          (borderBeam ? "border-beam-card " : "") +
          className,
      },
    ],
    [children, sheen && cloneBlock("accents-4")],
  );
}
function RotatingPhraseSlot({ phrases, className = "" }) {
  return cloneBlock(
    "accents-6",
    [{ class: "phrase relative inline-flex items-center h-7 overflow-hidden align-middle " + className }],
    [phrases[0]],
  );
}
function MagneticButton({
  children,
  onClick,
  type = "button",
  className = "",
  strength = 0.2,
  disabled = false,
  "aria-label": ariaLabel,
}) {
  return cloneBlock(
    "accents-7",
    [
      {
        type: type,
        disabled: disabled,
        "aria-label": ariaLabel,
        "data-magnet": strength,
        onClick: onClick,
        class: "kinetic-sheen-btn " + className,
      },
    ],
    [children],
  );
}

function allowed(key, options) {
  const value = query.get(key);
  return options.includes(value) ? value : options[0];
}
function setParam(key, value) {
  const url = new URL(location.href);
  if (value) url.searchParams.set(key, value);
  else url.searchParams.delete(key);
  if (url.href !== location.href) history.replaceState(null, "", url);
}
