/* ==========================================================================
   ModularCMS Form Answers Frontend Export (CSV / PDF / Print)
   Pure client-side, CSP-safe (no eval / new Function / inline handlers),
   zero backend changes, native RTL Persian shaping via SVG foreignObject
   with embedded Vazirmatn woff2 fonts + jsPDF.
   ========================================================================== */
(() => {
  "use strict";

  const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
  const AR_DIGITS = "٠١٢٣٤٥٦٧٨٩";
  const MAX_FETCH_CONCURRENCY = 3;
  const MAX_FIELD_COLS_PER_PDF_GROUP = 7;
  const A4_MARGIN_MM = 10;
  const LANDSCAPE_LOGICAL_W = 1180;
  const LANDSCAPE_LOGICAL_H = 809; // matches (297-20)/(210-20) = 1.458 aspect
  const PORTRAIT_LOGICAL_W = 820;
  const PORTRAIT_LOGICAL_H = 1195; // matches (210-20)/(297-20) = 0.686 aspect
  const INVALID_XML_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g;

  const fontCssCache = { promise: null, regularUrl: "", boldUrl: "" };

  /* ------------------------------------------------------------------
     Utility Helpers
     ------------------------------------------------------------------ */
  function toFaDigits(value) {
    return String(value ?? "").replace(/\d/g, (d) => FA_DIGITS[Number(d)]);
  }

  function normalizeDigits(value) {
    return String(value ?? "").replace(/[۰-۹٠-٩]/g, (ch) => {
      const fi = FA_DIGITS.indexOf(ch);
      return fi >= 0 ? String(fi) : String(AR_DIGITS.indexOf(ch));
    });
  }

  function cleanXmlText(value) {
    return String(value ?? "").replace(INVALID_XML_RE, "");
  }

  function normalizeWhitespace(value) {
    return cleanXmlText(value).replace(/\r\n?/g, "\n").trim();
  }

  function pad2(num) {
    return String(num).padStart(2, "0");
  }

  function isSafeHref(raw) {
    if (!raw) return false;
    const trimmed = String(raw).trim();
    if (!trimmed) return false;
    if (trimmed.startsWith("/") && !trimmed.startsWith("//")) return true;
    try {
      const u = new URL(trimmed, window.location.origin);
      return u.protocol === "http:" || u.protocol === "https:";
    } catch (_) {
      return false;
    }
  }

  function absoluteSafeUrl(raw) {
    if (!isSafeHref(raw)) return "";
    try {
      return new URL(String(raw).trim(), window.location.origin).href;
    } catch (_) {
      return "";
    }
  }

  function sanitizeFilenamePart(raw, fallback) {
    const cleaned = String(raw ?? "")
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9_-]+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^-+|-+$/g, "");
    return cleaned || fallback;
  }

  function getJalaliNow() {
    const now = new Date();
    let year = now.getFullYear();
    let month = now.getMonth() + 1;
    let day = now.getDate();
    let hour = now.getHours();
    let minute = now.getMinutes();

    try {
      const dParts = new Intl.DateTimeFormat("en-US-u-ca-persian", {
        timeZone: "Asia/Tehran",
        year: "numeric",
        month: "numeric",
        day: "numeric",
      }).formatToParts(now);
      const dMap = {};
      dParts.forEach((p) => {
        if (p.type !== "literal") dMap[p.type] = Number(normalizeDigits(p.value));
      });
      if (Number.isFinite(dMap.year) && Number.isFinite(dMap.month) && Number.isFinite(dMap.day)) {
        year = dMap.year;
        month = dMap.month;
        day = dMap.day;
      }
      const tParts = new Intl.DateTimeFormat("en-US", {
        timeZone: "Asia/Tehran",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23",
      }).formatToParts(now);
      tParts.forEach((p) => {
        if (p.type === "hour") hour = Number(normalizeDigits(p.value)) % 24;
        if (p.type === "minute") minute = Number(normalizeDigits(p.value)) % 60;
      });
    } catch (_) {
      // Fall back to local date/time when Intl Persian calendar is unavailable
    }

    const fileStamp = `${String(year).padStart(4, "0")}-${pad2(month)}-${pad2(day)}`;
    const displayStamp = toFaDigits(
      `${String(year).padStart(4, "0")}/${pad2(month)}/${pad2(day)} - ${pad2(hour)}:${pad2(minute)}`
    );
    return { fileStamp, displayStamp };
  }

  function el(tag, styleObj, text) {
    const node = document.createElement(tag);
    if (styleObj) {
      Object.assign(node.style, styleObj);
    }
    if (text !== undefined && text !== null) {
      node.textContent = cleanXmlText(text);
    }
    return node;
  }

  function hasMostlyLatin(text) {
    const s = String(text || "").trim();
    if (!s) return false;
    const latin = (s.match(/[A-Za-z0-9@._/:+-]/g) || []).length;
    const persian = (s.match(/[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]/g) || []).length;
    return latin > 0 && persian === 0;
  }

  /* ------------------------------------------------------------------
     CSV Builder (UTF-8 BOM + RFC 4180 + Spreadsheet Formula Guard)
     ------------------------------------------------------------------ */
  function csvCellValue(raw) {
    let val = normalizeWhitespace(raw);
    if (val === "-") return "";
    // Protect spreadsheets from formula injection on untrusted user submissions.
    if (val.length > 0) {
      const first = val[0];
      const isPureNegativeNumber = /^-\d+(\.\d+)?$/.test(val);
      if (
        first === "=" ||
        first === "+" ||
        first === "@" ||
        first === "\t" ||
        first === "\r" ||
        (first === "-" && !isPureNegativeNumber)
      ) {
        val = `'${val}`;
      }
    }
    if (/[",\r\n]/.test(val)) {
      return `"${val.replace(/"/g, '""')}"`;
    }
    return val;
  }

  function buildCsvString(headers, rows) {
    const lines = [headers.map(csvCellValue).join(",")];
    rows.forEach((row) => {
      lines.push(row.map(csvCellValue).join(","));
    });
    return `\uFEFF${lines.join("\r\n")}\r\n`;
  }

  function triggerBlobDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.style.display = "none";
    document.body.appendChild(link);
    link.click();
    setTimeout(() => {
      link.remove();
      URL.revokeObjectURL(url);
    }, 1000);
  }

  /* ------------------------------------------------------------------
     Embedded Vazirmatn Font Loader for SVG foreignObject Rendering
     ------------------------------------------------------------------ */
  async function fetchAsBase64(url) {
    const resp = await fetch(url, { credentials: "same-origin" });
    if (!resp.ok) {
      throw new Error(`Font load failed: ${resp.status}`);
    }
    const buf = await resp.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let binary = "";
    const chunkSize = 0x8000;
    for (let i = 0; i < bytes.length; i += chunkSize) {
      binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunkSize));
    }
    return btoa(binary);
  }

  function loadEmbeddedFontCss(regularUrl, boldUrl) {
    if (
      fontCssCache.promise &&
      fontCssCache.regularUrl === regularUrl &&
      fontCssCache.boldUrl === boldUrl
    ) {
      return fontCssCache.promise;
    }
    fontCssCache.regularUrl = regularUrl || "";
    fontCssCache.boldUrl = boldUrl || "";
    fontCssCache.promise = (async () => {
      const rules = [];
      try {
        if (regularUrl) {
          const b64 = await fetchAsBase64(regularUrl);
          rules.push(
            `@font-face{font-family:'Vazirmatn';src:url('data:font/woff2;base64,${b64}') format('woff2');font-weight:400;font-style:normal;}`
          );
        }
        if (boldUrl) {
          const b64 = await fetchAsBase64(boldUrl);
          rules.push(
            `@font-face{font-family:'Vazirmatn';src:url('data:font/woff2;base64,${b64}') format('woff2');font-weight:700;font-style:normal;}`
          );
        }
      } catch (_) {
        // Fallback to system Persian fonts if local woff2 fetch fails
      }
      return rules.join("");
    })();
    return fontCssCache.promise;
  }

  /* ------------------------------------------------------------------
     Active Filter Summary
     ------------------------------------------------------------------ */
  function readActiveFiltersSummary(doc) {
    const parts = [];
    const params = new URLSearchParams(window.location.search);
    const q = (params.get("q") || "").trim();
    if (q) parts.push(`جستجو: «${q}»`);

    const selects = doc.querySelectorAll("form[method='get'] select[name]");
    selects.forEach((sel) => {
      const val = params.get(sel.name) || sel.value;
      if (!val) return;
      const opt = Array.from(sel.options).find((o) => o.value === val);
      const labelEl = doc.querySelector(`label[for="${CSS.escape(sel.id)}"]`);
      const fieldLabel = labelEl ? labelEl.textContent.trim() : sel.name;
      if (opt && opt.textContent.trim()) {
        parts.push(`${fieldLabel}: ${opt.textContent.trim()}`);
      }
    });

    return parts;
  }

  /* ------------------------------------------------------------------
     DOM Extraction: Per-Form Answers Table
     ------------------------------------------------------------------ */
  function extractAnswerCell(td) {
    if (!td) return { kind: "empty", text: "-", items: [], filename: "", url: "", sizeText: "" };
    const kind = td.dataset.cellKind || "";

    if (kind === "list") {
      const badges = Array.from(td.querySelectorAll(".mcms-badge"))
        .map((b) => normalizeWhitespace(b.textContent))
        .filter(Boolean);
      return {
        kind: "list",
        items: badges,
        text: badges.length ? badges.join("، ") : "-",
        filename: "",
        url: "",
        sizeText: "",
      };
    }

    if (kind === "file") {
      const link = td.querySelector("a[href]");
      const filenameEl = link || td.querySelector("span");
      const filename = normalizeWhitespace(filenameEl?.textContent || "فایل ضمیمه");
      const url = link ? absoluteSafeUrl(link.getAttribute("href")) : "";
      const spans = Array.from(td.querySelectorAll("span"));
      const sizeSpan = spans.find((s) => s.textContent.includes("KB"));
      const sizeText = sizeSpan ? normalizeWhitespace(sizeSpan.textContent) : "";
      return {
        kind: "file",
        items: [],
        text: filename,
        filename,
        url,
        sizeText,
      };
    }

    if (kind === "empty") {
      return { kind: "empty", items: [], text: "-", filename: "", url: "", sizeText: "" };
    }

    const fullTextEl = td.querySelector(".mcms-answer-cell-text");
    const text = normalizeWhitespace(fullTextEl ? fullTextEl.textContent : td.textContent);
    if (!text || text === "-") {
      return { kind: "empty", items: [], text: "-", filename: "", url: "", sizeText: "" };
    }
    return { kind: "text", items: [], text, filename: "", url: "", sizeText: "" };
  }

  function extractAnswersTableFromDoc(doc) {
    const table = doc.querySelector("table.mcms-table-answers");
    if (!table) return { columns: [], rows: [] };

    const headerCells = Array.from(table.querySelectorAll("thead tr th"));
    const dynamicCols = [];
    headerCells.forEach((th, idx) => {
      if (th.dataset.colKey) {
        dynamicCols.push({
          idx,
          key: th.dataset.colKey,
          label: normalizeWhitespace(th.dataset.colLabel || th.textContent),
          typeLabel: normalizeWhitespace(th.dataset.colType || ""),
          isArchived: th.dataset.colArchived === "1",
        });
      }
    });

    const rows = [];
    const bodyRows = Array.from(table.querySelectorAll("tbody tr"));
    bodyRows.forEach((tr) => {
      const tds = Array.from(tr.children).filter((c) => c.tagName === "TD");
      if (!tds.length) return;

      const refCell = tds[0];
      const refLink = refCell.querySelector("a");
      const submissionRef = normalizeWhitespace(refLink ? refLink.textContent : refCell.textContent);
      const isLegacy = refCell.textContent.includes("داده قدیمی");

      const cellMap = {};
      dynamicCols.forEach((col) => {
        cellMap[col.key] = extractAnswerCell(tds[col.idx]);
      });

      const dateCell = tr.querySelector("td[data-export-role='submitted-at']") || tds[tds.length - 3];
      const statusCell = tr.querySelector("td[data-export-role='status']") || tds[tds.length - 2];

      rows.push({
        submissionRef,
        isLegacy,
        cellMap,
        submittedAt: normalizeWhitespace(dateCell?.textContent || "-"),
        status: normalizeWhitespace(statusCell?.textContent || "-"),
      });
    });

    return {
      columns: dynamicCols.map(({ key, label, typeLabel, isArchived }) => ({
        key,
        label,
        typeLabel,
        isArchived,
      })),
      rows,
    };
  }

  function mergeAnswersPages(pageResults) {
    const colMap = new Map();
    const colOrder = [];

    pageResults.forEach((page) => {
      page.columns.forEach((col) => {
        if (!colMap.has(col.key)) {
          colMap.set(col.key, col);
          colOrder.push(col.key);
        }
      });
    });

    const columns = colOrder.map((key) => colMap.get(key));
    const rows = [];
    pageResults.forEach((page) => {
      page.rows.forEach((row) => rows.push(row));
    });
    return { columns, rows };
  }

  /* ------------------------------------------------------------------
     DOM Extraction: Forms List Table
     ------------------------------------------------------------------ */
  function extractFormsListFromDoc(doc) {
    const table = doc.querySelector("table.mcms-table");
    if (!table) return { rows: [] };

    const rows = [];
    Array.from(table.querySelectorAll("tbody tr")).forEach((tr) => {
      const tds = Array.from(tr.children).filter((c) => c.tagName === "TD");
      if (tds.length < 5) return;

      const titleLink = tds[0].querySelector("a");
      const slugEl = tds[0].querySelector("[dir='ltr']");
      const catBadge = tds[1].querySelector(".mcms-badge");
      const deptEl = tds[1].querySelector("[data-export-role='department']");
      const eventEl = tds[1].querySelector("[data-export-role='event']");
      const badges = Array.from(tds[2].querySelectorAll(".mcms-badge")).map((b) =>
        normalizeWhitespace(b.textContent)
      );

      let fieldsCount = "-";
      let answersCount = "-";
      let deletedCount = "۰";
      badges.forEach((txt) => {
        if (txt.includes("فیلد")) fieldsCount = txt.replace("فیلد", "").trim();
        else if (txt.includes("حذف‌شده")) deletedCount = txt.replace("حذف‌شده", "").trim();
        else if (txt.includes("پاسخ")) answersCount = txt.replace("پاسخ", "").trim();
      });

      rows.push({
        name: normalizeWhitespace(titleLink ? titleLink.textContent : tds[0].textContent),
        slug: normalizeWhitespace(slugEl?.textContent || ""),
        category: normalizeWhitespace(catBadge?.textContent || "-"),
        department: normalizeWhitespace(deptEl?.textContent || "-"),
        event: normalizeWhitespace(eventEl?.textContent || "").replace(/^رویداد:\s*/, "") || "-",
        fieldsCount,
        answersCount,
        deletedCount,
        lastAnswerAt: normalizeWhitespace(tds[3]?.textContent || "-"),
        status: normalizeWhitespace(tds[4]?.textContent || "-"),
      });
    });

    return { rows };
  }

  /* ------------------------------------------------------------------
     DOM Extraction: Single Answer Detail
     ------------------------------------------------------------------ */
  function extractAnswerDetail(root) {
    const meta = {
      submissionRef: normalizeWhitespace(root.dataset.submissionRef || ""),
      formName: normalizeWhitespace(root.dataset.formName || ""),
      formSlug: normalizeWhitespace(root.dataset.formSlug || ""),
      submittedAt: normalizeWhitespace(root.dataset.submittedAt || ""),
      status: normalizeWhitespace(root.dataset.statusLabel || ""),
      hasEnvelope: root.dataset.hasEnvelope === "1",
    };

    const extractDetailRow = (node) => {
      const label = normalizeWhitespace(node.querySelector("[data-export-field='label']")?.textContent || "");
      const typeLabel = normalizeWhitespace(node.querySelector("[data-export-field='type']")?.textContent || "");
      const isArchived = node.dataset.exportArchived === "1";
      const valNode = node.querySelector("[data-export-field='value']");
      const kind = valNode?.dataset.cellKind || "text";
      let text = "";
      let url = "";
      let sizeText = "";
      let items = [];

      if (kind === "list") {
        items = Array.from(valNode.querySelectorAll(".mcms-badge"))
          .map((b) => normalizeWhitespace(b.textContent))
          .filter(Boolean);
        text = items.length ? items.join("، ") : normalizeWhitespace(valNode.textContent);
      } else if (kind === "file") {
        const link = valNode.querySelector("a[href]");
        const nameEl = valNode.querySelector("[data-export-field='filename']");
        const sizeEl = valNode.querySelector("[data-export-field='filesize']");
        text = normalizeWhitespace(nameEl?.textContent || link?.textContent || valNode.textContent || "فایل ضمیمه");
        url = link ? absoluteSafeUrl(link.getAttribute("href")) : "";
        sizeText = normalizeWhitespace(sizeEl?.textContent || "");
      } else {
        text = normalizeWhitespace(valNode?.textContent || "-");
      }

      return { label, typeLabel, isArchived, kind, text, items, url, sizeText };
    };

    const mappedRows = Array.from(document.querySelectorAll("[data-export-row='mapped']")).map(extractDetailRow);
    const orphanRows = Array.from(document.querySelectorAll("[data-export-row='orphan']")).map(extractDetailRow);

    const legacyPre = document.querySelector("[data-export-field='legacy-payload']");
    const legacyRaw = legacyPre ? normalizeWhitespace(legacyPre.textContent) : "";

    const extraDescEl = document.querySelector("[data-export-field='record-description']");
    const extraFileLink = document.querySelector("[data-export-field='record-file']");
    const extraDescription = extraDescEl ? normalizeWhitespace(extraDescEl.textContent) : "";
    const extraFileUrl = extraFileLink ? absoluteSafeUrl(extraFileLink.getAttribute("href")) : "";

    return {
      meta,
      mappedRows,
      orphanRows,
      legacyRaw,
      extraDescription,
      extraFileUrl,
    };
  }

  /* ------------------------------------------------------------------
     Multi-Page Fetcher (Same-origin, Preserves Active Search/Filters)
     ------------------------------------------------------------------ */
  async function fetchAllPaginatedPages({
    numPages,
    currentPage,
    extractor,
    tableSelector,
    signal,
    onProgress,
  }) {
    const results = new Array(numPages);
    results[currentPage - 1] = extractor(document);

    const remaining = [];
    for (let p = 1; p <= numPages; p += 1) {
      if (p !== currentPage) remaining.push(p);
    }

    let completed = 1;
    onProgress?.(completed, numPages);

    const parser = new DOMParser();
    let cursor = 0;

    async function worker() {
      while (cursor < remaining.length) {
        if (signal?.aborted) {
          throw new DOMException("Aborted", "AbortError");
        }
        const pageNum = remaining[cursor];
        cursor += 1;

        const targetUrl = new URL(window.location.href);
        targetUrl.searchParams.set("page", String(pageNum));

        const resp = await fetch(targetUrl.toString(), {
          credentials: "same-origin",
          headers: { "X-Requested-With": "mcms-export" },
          signal,
        });

        if (!resp.ok) {
          throw new Error(`خطا در دریافت صفحه ${toFaDigits(pageNum)} (کد ${toFaDigits(resp.status)}).`);
        }
        if (resp.redirected && resp.url.includes("/login")) {
          throw new Error("نشست کاربری شما منقضی شده است. لطفاً صفحه را بازنشانی کنید و دوباره وارد شوید.");
        }

        const html = await resp.text();
        const parsedDoc = parser.parseFromString(html, "text/html");
        if (!parsedDoc.querySelector(tableSelector)) {
          throw new Error("ساختار صفحه دریافت‌شده معتبر نیست یا دسترسی شما تغییر کرده است.");
        }

        results[pageNum - 1] = extractor(parsedDoc);
        completed += 1;
        onProgress?.(completed, numPages);
      }
    }

    const workers = [];
    const count = Math.min(MAX_FETCH_CONCURRENCY, remaining.length);
    for (let i = 0; i < count; i += 1) {
      workers.push(worker());
    }
    await Promise.all(workers);

    return results.filter(Boolean);
  }

  /* ------------------------------------------------------------------
     PDF Rasterizer (SVG foreignObject + Embedded Vazirmatn -> Canvas)
     ------------------------------------------------------------------ */
  async function rasterizeNodeToCanvas(node, logicalWidth, logicalHeight, fontCss) {
    const cloned = node.cloneNode(true);
    cloned.removeAttribute("id");
    cloned.style.position = "static";
    cloned.style.left = "0";
    cloned.style.top = "0";
    cloned.style.visibility = "visible";

    const serialized = new XMLSerializer().serializeToString(cloned);
    const w = Math.ceil(logicalWidth);
    const h = Math.ceil(logicalHeight);

    const svgString =
      `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">` +
      `<defs><style type="text/css">${fontCss}` +
      `*{box-sizing:border-box;}` +
      `table{border-collapse:collapse;}` +
      `</style></defs>` +
      `<foreignObject x="0" y="0" width="${w}" height="${h}">` +
      `<div xmlns="http://www.w3.org/1999/xhtml" dir="rtl" style="width:${w}px;height:${h}px;margin:0;padding:0;background:#ffffff;font-family:'Vazirmatn',Tahoma,sans-serif;letter-spacing:0;">` +
      serialized +
      `</div></foreignObject></svg>`;

    const dataUrl = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgString)}`;
    const img = new Image();
    img.width = w;
    img.height = h;

    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = () => reject(new Error("خطا در آماده‌سازی تصویر صفحه PDF."));
      img.src = dataUrl;
    });

    if (typeof img.decode === "function") {
      try {
        await img.decode();
      } catch (_) {
        // Proceed with onload image
      }
    }
    // Brief yield ensures Firefox completes embedded woff2 face painting on first render.
    await new Promise((resolve) => setTimeout(resolve, 65));

    const maxScaleDim = 4096;
    let scale = 2;
    if (Math.max(w, h) * scale > maxScaleDim) {
      scale = Math.max(1, maxScaleDim / Math.max(w, h));
    }

    const canvas = document.createElement("canvas");
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.scale(scale, scale);
    ctx.drawImage(img, 0, 0, w, h);

    // Detect tainted canvas early (e.g. legacy WebKit).
    const pngDataUrl = canvas.toDataURL("image/png");
    return { pngDataUrl, width: w, height: h };
  }

  function createPdfStage(logicalWidth) {
    const stage = el("div", {
      position: "fixed",
      left: "-20000px",
      top: "0",
      width: `${logicalWidth}px`,
      background: "#ffffff",
      color: "#0f172a",
      fontFamily: "'Vazirmatn', Tahoma, sans-serif",
      direction: "rtl",
      letterSpacing: "0",
      pointerEvents: "none",
      zIndex: "-1",
      boxSizing: "border-box",
    });
    stage.className = "mcms-pdf-stage";
    document.body.appendChild(stage);
    return stage;
  }

  function buildReportPageShell(logicalWidth, isFirstPage, {
    minHeight,
    title,
    subtitle,
    badgeText,
    groupBadge,
    siteName,
    pageNum,
    totalPages,
  }) {
    const page = el("div", {
      width: `${logicalWidth}px`,
      minHeight: minHeight ? `${minHeight}px` : "0",
      padding: "16px 20px 14px 20px",
      background: "#ffffff",
      color: "#0f172a",
      fontFamily: "'Vazirmatn', Tahoma, sans-serif",
      direction: "rtl",
      boxSizing: "border-box",
      letterSpacing: "0",
      display: "flex",
      flexDirection: "column",
      gap: "10px",
    });

    // Top brand stripe
    page.appendChild(
      el("div", {
        height: "4px",
        width: "100%",
        borderRadius: "4px",
        background: "linear-gradient(270deg, #3b3b85 0%, #236535 55%, #e1211c 100%)",
      })
    );

    // Header
    const header = el("div", {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "flex-start",
      gap: "12px",
      paddingBottom: isFirstPage ? "10px" : "7px",
      borderBottom: "1.5px solid #cbd5e1",
    });

    const titleWrap = el("div", { minWidth: "0", flex: "1" });
    titleWrap.appendChild(
      el(
        "div",
        {
          fontSize: isFirstPage ? "16px" : "12.5px",
          fontWeight: "700",
          color: "#0f172a",
          lineHeight: "1.45",
        },
        title
      )
    );
    if (subtitle) {
      titleWrap.appendChild(
        el(
          "div",
          {
            fontSize: isFirstPage ? "10.5px" : "9.5px",
            color: "#475569",
            marginTop: "3px",
            lineHeight: "1.5",
          },
          subtitle
        )
      );
    }
    header.appendChild(titleWrap);

    const badgesWrap = el("div", {
      display: "flex",
      flexWrap: "wrap",
      gap: "6px",
      alignItems: "center",
      justifyContent: "flex-end",
      flexShrink: "0",
    });
    if (badgeText) {
      badgesWrap.appendChild(
        el(
          "div",
          {
            fontSize: "10px",
            fontWeight: "700",
            color: "#3b3b85",
            background: "#eef2ff",
            border: "1px solid #c7d2fe",
            borderRadius: "999px",
            padding: "3px 10px",
            whiteSpace: "nowrap",
          },
          badgeText
        )
      );
    }
    if (groupBadge) {
      badgesWrap.appendChild(
        el(
          "div",
          {
            fontSize: "9.5px",
            fontWeight: "700",
            color: "#0f766e",
            background: "#f0fdfa",
            border: "1px solid #99f6e4",
            borderRadius: "999px",
            padding: "3px 9px",
            whiteSpace: "nowrap",
          },
          groupBadge
        )
      );
    }
    if (badgesWrap.childNodes.length) header.appendChild(badgesWrap);
    page.appendChild(header);

    // Content slot
    const body = el("div", { width: "100%", flex: "1" });
    page.appendChild(body);

    // Footer
    const footer = el("div", {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      gap: "12px",
      paddingTop: "7px",
      borderTop: "1px solid #e2e8f0",
      fontSize: "9.5px",
      color: "#64748b",
      marginTop: "auto",
    });
    footer.appendChild(el("div", null, siteName || "سامانه مدیریت محتوا"));
    const pageLabel = el("div", {
      fontWeight: "700",
      color: "#334155",
      whiteSpace: "nowrap",
    });
    pageLabel.dataset.role = "page-num";
    pageLabel.textContent = totalPages
      ? `صفحه ${toFaDigits(pageNum)} از ${toFaDigits(totalPages)}`
      : `صفحه ${toFaDigits(pageNum)}`;
    footer.appendChild(pageLabel);
    page.appendChild(footer);

    return { page, body, footerPageLabel: pageLabel };
  }

  function buildStyledTable(columnSpecs) {
    const table = el("table", {
      width: "100%",
      borderCollapse: "collapse",
      tableLayout: "fixed",
      fontSize: columnSpecs.length > 8 ? "9px" : "9.8px",
      lineHeight: "1.55",
      direction: "rtl",
      color: "#0f172a",
    });

    const colgroup = document.createElement("colgroup");
    columnSpecs.forEach((col) => {
      const c = document.createElement("col");
      if (col.widthPct) c.style.width = `${col.widthPct}%`;
      colgroup.appendChild(c);
    });
    table.appendChild(colgroup);

    const thead = document.createElement("thead");
    const tr = document.createElement("tr");
    columnSpecs.forEach((col) => {
      const th = el("th", {
        background: "#1e293b",
        color: "#ffffff",
        border: "1px solid #334155",
        padding: "6px 7px",
        textAlign: col.align || "right",
        verticalAlign: "bottom",
        fontWeight: "700",
        fontSize: columnSpecs.length > 8 ? "8.8px" : "9.5px",
        lineHeight: "1.4",
        overflowWrap: "anywhere",
        wordBreak: "break-word",
      });
      th.appendChild(el("div", null, col.header));
      if (col.subHeader) {
        th.appendChild(
          el(
            "div",
            {
              fontSize: "7.8px",
              fontWeight: "400",
              color: "#cbd5e1",
              marginTop: "2px",
            },
            col.subHeader
          )
        );
      }
      tr.appendChild(th);
    });
    thead.appendChild(tr);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    table.appendChild(tbody);
    return { table, tbody };
  }

  function buildTableRow(rowValues, columnSpecs, isEven) {
    const tr = el("tr", {
      background: isEven ? "#f8fafc" : "#ffffff",
    });

    columnSpecs.forEach((col, i) => {
      const val = rowValues[i] ?? { text: "-" };
      const text = typeof val === "string" ? val : val.text || "-";
      const forceLtr = col.ltr || (val.forceLtr ?? hasMostlyLatin(text));
      const td = el("td", {
        border: "1px solid #cbd5e1",
        padding: "5.5px 7px",
        textAlign: forceLtr && col.align !== "center" ? "left" : col.align || "right",
        verticalAlign: "top",
        color: val.muted ? "#94a3b8" : "#0f172a",
        overflowWrap: col.ltr ? "break-word" : "anywhere",
        wordBreak: col.ltr ? "break-word" : "break-word",
        whiteSpace: "pre-wrap",
        fontFamily: col.mono ? "ui-monospace, monospace" : "'Vazirmatn', Tahoma, sans-serif",
        direction: forceLtr ? "ltr" : "rtl",
      });
      if (val.badgeTone) {
        const badgeStyles = {
          success: { bg: "#ecfdf5", fg: "#065f46", bd: "#a7f3d0" },
          danger: { bg: "#fef2f2", fg: "#991b1b", bd: "#fecaca" },
          warning: { bg: "#fffbeb", fg: "#92400e", bd: "#fde68a" },
          info: { bg: "#eef2ff", fg: "#3730a3", bd: "#c7d2fe" },
          muted: { bg: "#f1f5f9", fg: "#475569", bd: "#cbd5e1" },
        };
        const st = badgeStyles[val.badgeTone] || badgeStyles.muted;
        td.style.direction = "rtl";
        td.style.textAlign = "center";
        td.appendChild(
          el(
            "span",
            {
              display: "inline-block",
              padding: "1.5px 7px",
              borderRadius: "999px",
              fontSize: "8.3px",
              fontWeight: "700",
              background: st.bg,
              color: st.fg,
              border: `1px solid ${st.bd}`,
              whiteSpace: "nowrap",
            },
            text
          )
        );
      } else {
        td.textContent = cleanXmlText(text);
        if (val.subText) {
          td.appendChild(
            el(
              "div",
              {
                fontSize: "7.8px",
                color: "#64748b",
                marginTop: "2px",
                direction: "ltr",
                textAlign: forceLtr ? "left" : "right",
              },
              val.subText
            )
          );
        }
      }
      tr.appendChild(td);
    });
    return tr;
  }

  function assignColumnWidths(columnSpecs) {
    const weights = columnSpecs.map((c) => c.weight || 1.4);
    const total = weights.reduce((a, b) => a + b, 0) || 1;
    return columnSpecs.map((c, i) => ({
      ...c,
      widthPct: ((weights[i] / total) * 100).toFixed(2),
    }));
  }

  function statusBadgeTone(statusText) {
    if (!statusText) return "muted";
    if (statusText.includes("حذف")) return "danger";
    if (statusText.includes("غیرفعال")) return "warning";
    if (statusText.includes("فعال")) return "success";
    return "info";
  }

  async function renderTableGroupsToPdf({
    groups,
    orientation,
    title,
    subtitleBase,
    badgeText,
    siteName,
    filename,
    signal,
    onProgress,
  }) {
    if (!window.jspdf || !window.jspdf.jsPDF) {
      throw new Error("کتابخانه jsPDF بارگذاری نشده است.");
    }

    const logicalW = orientation === "landscape" ? LANDSCAPE_LOGICAL_W : PORTRAIT_LOGICAL_W;
    const logicalH = orientation === "landscape" ? LANDSCAPE_LOGICAL_H : PORTRAIT_LOGICAL_H;
    const stage = createPdfStage(logicalW);
    const pagesData = [];

    try {
      await document.fonts.ready;

      // Pass 1: paginate each column group by real measured DOM height
      for (let gIdx = 0; gIdx < groups.length; gIdx += 1) {
        const group = groups[gIdx];
        const colSpecs = assignColumnWidths(group.columnSpecs);
        const groupBadge =
          groups.length > 1
            ? `بخش ${toFaDigits(gIdx + 1)} از ${toFaDigits(groups.length)} ستون‌ها`
            : "";

        let rowIdx = 0;
        let groupPageIdx = 0;

        while (rowIdx < group.rows.length || (group.rows.length === 0 && groupPageIdx === 0)) {
          const isFirst = gIdx === 0 && groupPageIdx === 0;
          const shell = buildReportPageShell(logicalW, isFirst, {
            minHeight: logicalH,
            title: isFirst ? title : `${title} (ادامه)`,
            subtitle: subtitleBase,
            badgeText: isFirst ? badgeText : "",
            groupBadge,
            siteName,
            pageNum: pagesData.length + 1,
            totalPages: 0,
          });
          const { table, tbody } = buildStyledTable(colSpecs);
          shell.body.appendChild(table);
          stage.innerHTML = "";
          stage.appendChild(shell.page);

          let addedCount = 0;
          while (rowIdx < group.rows.length) {
            const tr = buildTableRow(group.rows[rowIdx], colSpecs, rowIdx % 2 === 1);
            tbody.appendChild(tr);
            if (addedCount > 0 && shell.page.scrollHeight > logicalH) {
              tbody.removeChild(tr);
              break;
            }
            addedCount += 1;
            rowIdx += 1;
          }

          if (group.rows.length === 0) {
            const emptyTr = document.createElement("tr");
            const emptyTd = el(
              "td",
              {
                textAlign: "center",
                padding: "18px",
                border: "1px solid #cbd5e1",
                color: "#64748b",
              },
              "رکوردی برای نمایش وجود ندارد."
            );
            emptyTd.colSpan = colSpecs.length;
            emptyTr.appendChild(emptyTd);
            tbody.appendChild(emptyTr);
          }

          const measuredH = Math.max(logicalH, Math.ceil(shell.page.scrollHeight));
          pagesData.push({ pageNode: shell.page, footerPageLabel: shell.footerPageLabel, height: measuredH });
          groupPageIdx += 1;
          if (group.rows.length === 0) break;
        }
      }

      // Update total page numbers before rasterizing
      const totalPages = pagesData.length;
      pagesData.forEach((p, idx) => {
        p.footerPageLabel.textContent = `صفحه ${toFaDigits(idx + 1)} از ${toFaDigits(totalPages)}`;
      });

      const fontCss = await loadEmbeddedFontCss(
        fontCssCache.regularUrl,
        fontCssCache.boldUrl
      );

      const { jsPDF } = window.jspdf;
      const pdf = new jsPDF({
        orientation,
        unit: "mm",
        format: "a4",
        compress: true,
      });
      pdf.setProperties({ title, creator: "ModularCMS" });

      const pageW = pdf.internal.pageSize.getWidth();
      const pageH = pdf.internal.pageSize.getHeight();
      const availW = pageW - A4_MARGIN_MM * 2;
      const availH = pageH - A4_MARGIN_MM * 2;

      for (let i = 0; i < totalPages; i += 1) {
        if (signal?.aborted) {
          throw new DOMException("Aborted", "AbortError");
        }
        onProgress?.(i + 1, totalPages);
        const item = pagesData[i];
        stage.innerHTML = "";
        stage.appendChild(item.pageNode);
        const { pngDataUrl, width, height } = await rasterizeNodeToCanvas(
          item.pageNode,
          logicalW,
          item.height,
          fontCss
        );
        if (i > 0) pdf.addPage("a4", orientation);

        const scaleFit = Math.min(availW / width, availH / height);
        const drawW = width * scaleFit;
        const drawH = height * scaleFit;
        const offsetX = A4_MARGIN_MM + (availW - drawW) / 2;
        pdf.addImage(pngDataUrl, "PNG", offsetX, A4_MARGIN_MM, drawW, drawH, undefined, "FAST");
      }

      pdf.save(filename);
    } finally {
      stage.remove();
    }
  }

  async function renderDetailToPdf({ detail, siteName, exportStamp, filename, signal, onProgress }) {
    if (!window.jspdf || !window.jspdf.jsPDF) {
      throw new Error("کتابخانه jsPDF بارگذاری نشده است.");
    }

    const logicalW = PORTRAIT_LOGICAL_W;
    const logicalH = PORTRAIT_LOGICAL_H;
    const stage = createPdfStage(logicalW);
    const pagesData = [];

    try {
      await document.fonts.ready;

      const blocks = [];
      // Metadata grid block
      const metaGrid = el("div", {
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: "8px",
        padding: "10px 12px",
        background: "#f8fafc",
        border: "1px solid #cbd5e1",
        borderRadius: "8px",
        marginBottom: "10px",
      });
      const addMeta = (label, value, ltr) => {
        const box = el("div");
        box.appendChild(el("div", { fontSize: "9px", color: "#64748b", fontWeight: "700" }, label));
        const valWrap = el("div", {
          fontSize: "11px",
          color: "#0f172a",
          fontWeight: "700",
          marginTop: "2px",
          textAlign: "right",
          overflowWrap: "break-word",
        });
        const valSpan = el(
          "span",
          {
            display: "inline-block",
            direction: ltr ? "ltr" : "rtl",
            fontFamily: ltr ? "ui-monospace, monospace" : "'Vazirmatn', Tahoma, sans-serif",
          },
          value || "-"
        );
        valWrap.appendChild(valSpan);
        box.appendChild(valWrap);
        metaGrid.appendChild(box);
      };
      addMeta("کد پیگیری", detail.meta.submissionRef, true);
      addMeta("فرم مرتبط", detail.meta.formName || "نامشخص", false);
      addMeta("زمان ثبت", detail.meta.submittedAt, false);
      addMeta("وضعیت رکورد", detail.meta.status, false);
      blocks.push(metaGrid);

      const addKeyValueRow = (row, isOrphan, zebra) => {
        const item = el("div", {
          display: "grid",
          gridTemplateColumns: "220px 1fr",
          gap: "12px",
          padding: "8px 10px",
          borderBottom: "1px solid #e2e8f0",
          background: zebra ? "#f8fafc" : "#ffffff",
          borderRight: isOrphan ? "3px solid #d97706" : "3px solid #3b3b85",
        });
        const left = el("div");
        left.appendChild(
          el(
            "div",
            {
              fontSize: "10.5px",
              fontWeight: "700",
              color: "#0f172a",
              direction: isOrphan ? "ltr" : "rtl",
              textAlign: "right",
              overflowWrap: "break-word",
            },
            row.label
          )
        );
        if (row.typeLabel || row.isArchived) {
          const metaLine = [row.typeLabel, row.isArchived ? "بایگانی‌شده" : ""].filter(Boolean).join(" • ");
          left.appendChild(el("div", { fontSize: "8.5px", color: "#64748b", marginTop: "2px" }, metaLine));
        }

        const right = el("div", {
          fontSize: "10.5px",
          color: "#1e293b",
          lineHeight: "1.65",
          whiteSpace: "pre-wrap",
          overflowWrap: "break-word",
          textAlign: "right",
        });
        const forceLtr = row.kind !== "list" && row.kind !== "file" && hasMostlyLatin(row.text);
        const valSpan = el("span", { direction: forceLtr ? "ltr" : "rtl", display: "inline-block" }, row.text || "-");
        right.appendChild(valSpan);
        if (row.kind === "file" && (row.sizeText || row.url)) {
          right.appendChild(
            el(
              "div",
              {
                fontSize: "8.5px",
                color: "#475569",
                marginTop: "3px",
                direction: "ltr",
                textAlign: "right",
                overflowWrap: "anywhere",
              },
              [row.sizeText, row.url].filter(Boolean).join(" — ")
            )
          );
        }
        item.append(left, right);
        return item;
      };

      if (detail.meta.hasEnvelope) {
        if (detail.mappedRows.length) {
          blocks.push(
            el(
              "div",
              {
                fontSize: "11.5px",
                fontWeight: "700",
                color: "#1e293b",
                background: "#eef2ff",
                padding: "6px 10px",
                borderRadius: "6px 6px 0 0",
                border: "1px solid #c7d2fe",
                marginTop: "4px",
              },
              "مقادیر پاسخ‌ها"
            )
          );
          detail.mappedRows.forEach((r, idx) => blocks.push(addKeyValueRow(r, false, idx % 2 === 1)));
        }
        if (detail.orphanRows.length) {
          blocks.push(
            el(
              "div",
              {
                fontSize: "11px",
                fontWeight: "700",
                color: "#92400e",
                background: "#fffbeb",
                padding: "6px 10px",
                borderRadius: "6px 6px 0 0",
                border: "1px solid #fde68a",
                marginTop: "12px",
              },
              "کلیدهای بدون فیلد متناظر (تاریخی / حذف‌شده)"
            )
          );
          detail.orphanRows.forEach((r, idx) => blocks.push(addKeyValueRow(r, true, idx % 2 === 1)));
        }
      } else if (detail.legacyRaw) {
        blocks.push(
          el("div", { fontSize: "11px", fontWeight: "700", color: "#0f172a", marginBottom: "4px" }, "داده خام قدیمی")
        );
        blocks.push(
          el(
            "pre",
            {
              background: "#f1f5f9",
              border: "1px solid #cbd5e1",
              borderRadius: "6px",
              padding: "10px",
              fontSize: "9.5px",
              direction: "ltr",
              textAlign: "left",
              whiteSpace: "pre-wrap",
              overflowWrap: "anywhere",
              fontFamily: "ui-monospace, monospace",
            },
            detail.legacyRaw
          )
        );
      }

      if (detail.extraDescription || detail.extraFileUrl) {
        blocks.push(
          el(
            "div",
            {
              fontSize: "11px",
              fontWeight: "700",
              color: "#0f172a",
              marginTop: "12px",
              paddingBottom: "4px",
              borderBottom: "1px solid #cbd5e1",
            },
            "توضیحات و پیوست مستقیم رکورد"
          )
        );
        if (detail.extraDescription) {
          blocks.push(
            el(
              "div",
              { fontSize: "10.2px", padding: "6px 2px", whiteSpace: "pre-wrap", lineHeight: "1.65" },
              detail.extraDescription
            )
          );
        }
        if (detail.extraFileUrl) {
          blocks.push(
            el(
              "div",
              {
                fontSize: "9px",
                color: "#0369a1",
                direction: "ltr",
                textAlign: "left",
                overflowWrap: "anywhere",
              },
              detail.extraFileUrl
            )
          );
        }
      }

      const title = `گزارش جزئیات پاسخ ${detail.meta.submissionRef}`;
      const subtitle = `${detail.meta.formName ? `فرم: ${detail.meta.formName} • ` : ""}تاریخ خروجی: ${exportStamp}`;

      let idx = 0;
      let pageIdx = 0;
      while (idx < blocks.length || pageIdx === 0) {
        const isFirst = pageIdx === 0;
        const shell = buildReportPageShell(logicalW, isFirst, {
          minHeight: logicalH,
          title: isFirst ? title : `${title} (ادامه)`,
          subtitle,
          badgeText: isFirst ? detail.meta.status : "",
          groupBadge: "",
          siteName,
          pageNum: pageIdx + 1,
          totalPages: 0,
        });
        stage.innerHTML = "";
        stage.appendChild(shell.page);

        let added = 0;
        while (idx < blocks.length) {
          shell.body.appendChild(blocks[idx]);
          if (added > 0 && shell.page.scrollHeight > logicalH) {
            shell.body.removeChild(blocks[idx]);
            break;
          }
          added += 1;
          idx += 1;
        }
        const measuredH = Math.max(logicalH, Math.ceil(shell.page.scrollHeight));
        pagesData.push({ pageNode: shell.page, footerPageLabel: shell.footerPageLabel, height: measuredH });
        pageIdx += 1;
        if (!blocks.length) break;
      }

      const totalPages = pagesData.length;
      pagesData.forEach((p, i) => {
        p.footerPageLabel.textContent = `صفحه ${toFaDigits(i + 1)} از ${toFaDigits(totalPages)}`;
      });

      const fontCss = await loadEmbeddedFontCss(fontCssCache.regularUrl, fontCssCache.boldUrl);
      const { jsPDF } = window.jspdf;
      const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4", compress: true });
      pdf.setProperties({ title, creator: "ModularCMS" });

      const availW = pdf.internal.pageSize.getWidth() - A4_MARGIN_MM * 2;
      const availH = pdf.internal.pageSize.getHeight() - A4_MARGIN_MM * 2;

      for (let i = 0; i < totalPages; i += 1) {
        if (signal?.aborted) throw new DOMException("Aborted", "AbortError");
        onProgress?.(i + 1, totalPages);
        const item = pagesData[i];
        stage.innerHTML = "";
        stage.appendChild(item.pageNode);
        const { pngDataUrl, width, height } = await rasterizeNodeToCanvas(
          item.pageNode,
          logicalW,
          item.height,
          fontCss
        );
        if (i > 0) pdf.addPage("a4", "portrait");
        const fit = Math.min(availW / width, availH / height);
        pdf.addImage(
          pngDataUrl,
          "PNG",
          A4_MARGIN_MM + (availW - width * fit) / 2,
          A4_MARGIN_MM,
          width * fit,
          height * fit,
          undefined,
          "FAST"
        );
      }

      pdf.save(filename);
    } finally {
      stage.remove();
    }
  }

  /* ------------------------------------------------------------------
     Native Print View (Vector Selectable Text Fallback / Print Button)
     ------------------------------------------------------------------ */
  function openNativePrintStage(buildContentFn, { portrait = false } = {}) {
    const existing = document.getElementById("mcms-print-stage");
    if (existing) existing.remove();

    const printStage = document.createElement("div");
    printStage.id = "mcms-print-stage";
    buildContentFn(printStage);
    document.body.appendChild(printStage);
    document.body.classList.add("mcms-export-printing");
    if (portrait) document.body.classList.add("mcms-export-print-portrait");

    let cleaned = false;
    const cleanup = () => {
      if (cleaned) return;
      cleaned = true;
      document.body.classList.remove("mcms-export-printing", "mcms-export-print-portrait");
      printStage.remove();
      window.removeEventListener("afterprint", cleanup);
    };
    window.addEventListener("afterprint", cleanup);
    setTimeout(() => window.print(), 60);
    setTimeout(cleanup, 60000);
  }

  /* ------------------------------------------------------------------
     Controller Setup per Page Mode
     ------------------------------------------------------------------ */
  function initExportBar(root) {
    const mode = root.dataset.mcmsExport;
    if (!mode) return;

    const regularFontUrl = root.dataset.fontRegularUrl || "";
    const boldFontUrl = root.dataset.fontBoldUrl || "";
    fontCssCache.regularUrl = regularFontUrl;
    fontCssCache.boldUrl = boldFontUrl;

    const numPages = Math.max(1, Number(root.dataset.numPages || 1));
    const currentPage = Math.max(1, Number(root.dataset.currentPage || 1));
    let scope = "page";
    let activeController = null;

    const statusBox = root.querySelector("[data-export-status]");
    const statusText = root.querySelector("[data-export-status-text]");
    const progressWrap = root.querySelector("[data-export-progress]");
    const progressFill = root.querySelector("[data-export-progress-fill]");
    const cancelBtn = root.querySelector("[data-export-cancel]");
    const actionButtons = Array.from(root.querySelectorAll("[data-export-action]"));
    const scopeButtons = Array.from(root.querySelectorAll("[data-export-scope]"));

    let statusTimer = null;

    function setBusy(busy) {
      actionButtons.forEach((btn) => {
        btn.disabled = busy;
      });
      scopeButtons.forEach((btn) => {
        btn.disabled = busy;
      });
    }

    function showStatus(message, { variant = "info", progress = null, showCancel = false, autoHideMs = 0 } = {}) {
      if (!statusBox || !statusText) return;
      if (statusTimer) {
        clearTimeout(statusTimer);
        statusTimer = null;
      }
      statusBox.hidden = false;
      statusBox.classList.toggle("is-success", variant === "success");
      statusBox.classList.toggle("is-error", variant === "error");
      statusText.textContent = message;

      if (progressWrap && progressFill) {
        if (typeof progress === "number") {
          progressWrap.hidden = false;
          progressFill.style.width = `${Math.max(4, Math.min(100, Math.round(progress)))}%`;
        } else {
          progressWrap.hidden = true;
          progressFill.style.width = "0%";
        }
      }
      if (cancelBtn) cancelBtn.hidden = !showCancel;

      if (autoHideMs > 0) {
        statusTimer = setTimeout(() => {
          statusBox.hidden = true;
        }, autoHideMs);
      }
    }

    cancelBtn?.addEventListener("click", () => {
      activeController?.abort();
    });

    scopeButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        scope = btn.dataset.exportScope === "all" ? "all" : "page";
        scopeButtons.forEach((b) => {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", String(active));
        });
      });
    });

    async function gatherAnswersData(signal) {
      if (scope === "all" && numPages > 1) {
        const pages = await fetchAllPaginatedPages({
          numPages,
          currentPage,
          extractor: extractAnswersTableFromDoc,
          tableSelector: "table.mcms-table-answers",
          signal,
          onProgress: (done, total) => {
            showStatus(
              `در حال دریافت صفحات پاسخ‌ها... (${toFaDigits(done)} از ${toFaDigits(total)})`,
              { progress: (done / total) * 55, showCancel: true }
            );
          },
        });
        return mergeAnswersPages(pages);
      }
      return extractAnswersTableFromDoc(document);
    }

    async function gatherFormsListData(signal) {
      if (scope === "all" && numPages > 1) {
        const pages = await fetchAllPaginatedPages({
          numPages,
          currentPage,
          extractor: extractFormsListFromDoc,
          tableSelector: "table.mcms-table",
          signal,
          onProgress: (done, total) => {
            showStatus(
              `در حال دریافت صفحات لیست فرم‌ها... (${toFaDigits(done)} از ${toFaDigits(total)})`,
              { progress: (done / total) * 55, showCancel: true }
            );
          },
        });
        return { rows: pages.flatMap((p) => p.rows) };
      }
      return extractFormsListFromDoc(document);
    }

    function buildAnswersColumnGroups(columns, rows) {
      const refCol = { header: "کد پیگیری", key: "__ref", weight: 1.55, mono: true, ltr: true };
      const idxCol = { header: "ردیف", key: "__idx", weight: 0.48, align: "center" };
      const dateCol = { header: "تاریخ ثبت", key: "__date", weight: 1.25 };
      const statusCol = { header: "وضعیت", key: "__status", weight: 0.78, align: "center" };

      const makeFieldCol = (col) => {
        const isEmailOrWide =
          col.typeLabel.includes("ایمیل") ||
          col.label.includes("ایمیل") ||
          col.label.includes("پست الکترونیک");
        const isLongText = col.typeLabel.includes("متن بلند");
        return {
          header: col.label,
          subHeader: [col.typeLabel, col.isArchived ? "بایگانی‌شده" : ""].filter(Boolean).join(" • "),
          key: col.key,
          weight: isEmailOrWide ? 2.2 : isLongText ? 2.0 : col.label.length > 22 ? 1.75 : 1.35,
          ltr: isEmailOrWide,
        };
      };

      const formatRowForSpecs = (specs) =>
        rows.map((row, idx) =>
          specs.map((spec) => {
            if (spec.key === "__idx") return { text: toFaDigits(idx + 1) };
            if (spec.key === "__ref") {
              return {
                text: row.submissionRef,
                subText: row.isLegacy ? "داده قدیمی" : "",
                forceLtr: true,
              };
            }
            if (spec.key === "__date") return { text: row.submittedAt };
            if (spec.key === "__status") {
              return { text: row.status, badgeTone: statusBadgeTone(row.status) };
            }
            const cell = row.cellMap[spec.key];
            if (!cell || cell.kind === "empty") return { text: "-", muted: true };
            if (cell.kind === "file") {
              return {
                text: cell.filename,
                subText: cell.sizeText || "",
                forceLtr: hasMostlyLatin(cell.filename),
              };
            }
            return { text: cell.text };
          })
        );

      const chunks = [];
      if (columns.length <= MAX_FIELD_COLS_PER_PDF_GROUP) {
        chunks.push(columns);
      } else {
        for (let i = 0; i < columns.length; i += MAX_FIELD_COLS_PER_PDF_GROUP) {
          chunks.push(columns.slice(i, i + MAX_FIELD_COLS_PER_PDF_GROUP));
        }
      }

      return chunks.map((chunk, cIdx) => {
        const isLast = cIdx === chunks.length - 1;
        const specs = [idxCol, refCol, ...chunk.map(makeFieldCol)];
        if (isLast) specs.push(dateCol, statusCol);
        return {
          columnSpecs: specs,
          rows: formatRowForSpecs(specs),
        };
      });
    }

    async function handleExport(action) {
      if (activeController) return;
      activeController = new AbortController();
      const signal = activeController.signal;
      setBusy(true);

      const { fileStamp, displayStamp } = getJalaliNow();
      const siteName = normalizeWhitespace(root.dataset.siteName || document.title.split("|")[1] || "");

      try {
        if (mode === "answers-table") {
          const formName = normalizeWhitespace(root.dataset.formName || "فرم");
          const formSlug = sanitizeFilenamePart(root.dataset.formSlug, "form-answers");
          const showDeleted = root.dataset.showDeleted === "1";
          const suffix = showDeleted ? "-deleted" : "";
          const scopeTag = scope === "all" && numPages > 1 ? "-all" : "";
          const filters = readActiveFiltersSummary(document);
          const metaParts = [
            root.dataset.formCategory ? `دسته‌بندی: ${root.dataset.formCategory}` : "",
            root.dataset.formDepartment ? `معاونت: ${root.dataset.formDepartment}` : "",
            root.dataset.formEvent ? `رویداد: ${root.dataset.formEvent}` : "",
            showDeleted ? "بخش: سطل بازیافت" : "",
            ...filters,
            `تاریخ خروجی: ${displayStamp}`,
          ].filter(Boolean);

          const data = await gatherAnswersData(signal);
          if (!data.rows.length) {
            showStatus("پاسخی برای خروجی گرفتن یافت نشد.", { variant: "error", autoHideMs: 4000 });
            return;
          }

          if (action === "csv") {
            const headers = [
              "ردیف",
              "کد پیگیری",
              ...data.columns.map((c) => (c.isArchived ? `${c.label} (بایگانی‌شده)` : c.label)),
              "تاریخ ثبت",
              "وضعیت",
            ];
            const csvRows = data.rows.map((row, idx) => [
              idx + 1,
              row.submissionRef,
              ...data.columns.map((c) => {
                const cell = row.cellMap[c.key];
                if (!cell || cell.kind === "empty") return "";
                if (cell.kind === "file") {
                  return cell.url ? `${cell.filename} (${cell.url})` : cell.filename;
                }
                return cell.text;
              }),
              row.submittedAt,
              row.status,
            ]);
            const csv = buildCsvString(headers, csvRows);
            const filename = `answers-${formSlug}${suffix}${scopeTag}-${fileStamp}.csv`;
            triggerBlobDownload(new Blob([csv], { type: "text/csv;charset=utf-8;" }), filename);
            showStatus(
              `فایل CSV با ${toFaDigits(data.rows.length)} پاسخ با موفقیت دانلود شد.`,
              { variant: "success", autoHideMs: 4500 }
            );
            return;
          }

          const groups = buildAnswersColumnGroups(data.columns, data.rows);
          const totalCols = data.columns.length + 4;
          const orientation = totalCols >= 5 ? "landscape" : "portrait";
          const title = `گزارش پاسخ‌های فرم «${formName}»`;
          const badgeText = `${toFaDigits(data.rows.length)} پاسخ${showDeleted ? " حذف‌شده" : ""}`;

          if (action === "print") {
            openNativePrintStage((container) => {
              const hdr = el("div", { marginBottom: "10px" });
              hdr.className = "mcms-print-header";
              hdr.appendChild(el("div", { fontSize: "14pt", fontWeight: "700" }, title));
              hdr.appendChild(
                el("div", { fontSize: "8.5pt", color: "#475569", marginTop: "3px" }, metaParts.join(" • "))
              );
              container.appendChild(hdr);
              groups.forEach((group, gIdx) => {
                if (groups.length > 1) {
                  container.appendChild(
                    el(
                      "div",
                      { fontSize: "9pt", fontWeight: "700", margin: "8px 0 4px" },
                      `بخش ${toFaDigits(gIdx + 1)} از ${toFaDigits(groups.length)} ستون‌ها`
                    )
                  );
                }
                const tbl = document.createElement("table");
                tbl.className = "mcms-print-table";
                const thead = document.createElement("thead");
                const htr = document.createElement("tr");
                group.columnSpecs.forEach((s) => htr.appendChild(el("th", null, s.header)));
                thead.appendChild(htr);
                tbl.appendChild(thead);
                const tbody = document.createElement("tbody");
                group.rows.forEach((r) => {
                  const tr = document.createElement("tr");
                  r.forEach((cell, cIdx) => {
                    const td = el("td", null, cell.text);
                    if (group.columnSpecs[cIdx].ltr) {
                      td.style.direction = "ltr";
                      td.style.textAlign = "left";
                    }
                    tr.appendChild(td);
                  });
                  tbody.appendChild(tr);
                });
                tbl.appendChild(tbody);
                container.appendChild(tbl);
              });
            }, { portrait: orientation === "portrait" });
            showStatus("پنجره چاپ آماده شد.", { variant: "success", autoHideMs: 3000 });
            return;
          }

          showStatus("در حال ساخت فایل PDF...", { progress: 60, showCancel: true });
          const filename = `answers-${formSlug}${suffix}${scopeTag}-${fileStamp}.pdf`;
          await renderTableGroupsToPdf({
            groups,
            orientation,
            title,
            subtitleBase: metaParts.join(" • "),
            badgeText,
            siteName,
            filename,
            signal,
            onProgress: (done, total) => {
              showStatus(
                `در حال تولید صفحات PDF... (${toFaDigits(done)} از ${toFaDigits(total)})`,
                { progress: 60 + (done / total) * 38, showCancel: true }
              );
            },
          });
          showStatus(
            `فایل PDF با ${toFaDigits(data.rows.length)} پاسخ با موفقیت دانلود شد.`,
            { variant: "success", autoHideMs: 4500 }
          );
          return;
        }

        if (mode === "answer-detail") {
          const detail = extractAnswerDetail(root);
          const refSlug = sanitizeFilenamePart(detail.meta.submissionRef, "answer-detail");

          if (action === "csv") {
            const headers = ["بخش", "عنوان فیلد", "نوع فیلد", "مقدار", "آدرس فایل"];
            const csvRows = [
              ["مشخصات", "کد پیگیری", "-", detail.meta.submissionRef, ""],
              ["مشخصات", "فرم مرتبط", "-", detail.meta.formName || "نامشخص", ""],
              ["مشخصات", "زمان ثبت", "-", detail.meta.submittedAt, ""],
              ["مشخصات", "وضعیت رکورد", "-", detail.meta.status, ""],
            ];
            if (detail.meta.hasEnvelope) {
              detail.mappedRows.forEach((r) => {
                csvRows.push([
                  r.isArchived ? "پاسخ (بایگانی‌شده)" : "پاسخ",
                  r.label,
                  r.typeLabel,
                  r.text,
                  r.url || "",
                ]);
              });
              detail.orphanRows.forEach((r) => {
                csvRows.push(["کلید تاریخی / حذف‌شده", r.label, r.typeLabel, r.text, r.url || ""]);
              });
            } else if (detail.legacyRaw) {
              csvRows.push(["داده خام قدیمی", "JSON", "-", detail.legacyRaw, ""]);
            }
            if (detail.extraDescription) {
              csvRows.push(["پیوست مستقیم", "توضیحات", "-", detail.extraDescription, ""]);
            }
            if (detail.extraFileUrl) {
              csvRows.push(["پیوست مستقیم", "فایل ضمیمه", "فایل", detail.extraFileUrl, detail.extraFileUrl]);
            }

            const csv = buildCsvString(headers, csvRows);
            triggerBlobDownload(
              new Blob([csv], { type: "text/csv;charset=utf-8;" }),
              `answer-${refSlug}-${fileStamp}.csv`
            );
            showStatus("فایل CSV جزئیات پاسخ با موفقیت دانلود شد.", { variant: "success", autoHideMs: 4000 });
            return;
          }

          if (action === "print") {
            openNativePrintStage((container) => {
              const hdr = el("div", { marginBottom: "10px" });
              hdr.className = "mcms-print-header";
              hdr.appendChild(
                el("div", { fontSize: "14pt", fontWeight: "700" }, `جزئیات پاسخ ${detail.meta.submissionRef}`)
              );
              hdr.appendChild(
                el(
                  "div",
                  { fontSize: "9pt", color: "#475569" },
                  `فرم: ${detail.meta.formName || "نامشخص"} • زمان ثبت: ${detail.meta.submittedAt} • وضعیت: ${detail.meta.status}`
                )
              );
              container.appendChild(hdr);
              const tbl = document.createElement("table");
              tbl.className = "mcms-print-table";
              const thead = document.createElement("thead");
              const htr = document.createElement("tr");
              htr.append(el("th", null, "فیلد"), el("th", null, "نوع"), el("th", null, "پاسخ"));
              thead.appendChild(htr);
              tbl.appendChild(thead);
              const tbody = document.createElement("tbody");
              const pushRow = (r) => {
                const tr = document.createElement("tr");
                tr.append(
                  el("td", null, r.label),
                  el("td", null, r.typeLabel || "-"),
                  el("td", null, r.url ? `${r.text} (${r.url})` : r.text)
                );
                tbody.appendChild(tr);
              };
              detail.mappedRows.forEach(pushRow);
              detail.orphanRows.forEach(pushRow);
              tbl.appendChild(tbody);
              container.appendChild(tbl);
            }, { portrait: true });
            showStatus("پنجره چاپ آماده شد.", { variant: "success", autoHideMs: 3000 });
            return;
          }

          showStatus("در حال ساخت فایل PDF...", { progress: 50, showCancel: true });
          await renderDetailToPdf({
            detail,
            siteName,
            exportStamp: displayStamp,
            filename: `answer-${refSlug}-${fileStamp}.pdf`,
            signal,
            onProgress: (done, total) => {
              showStatus(
                `در حال تولید صفحات PDF... (${toFaDigits(done)} از ${toFaDigits(total)})`,
                { progress: 50 + (done / total) * 48, showCancel: true }
              );
            },
          });
          showStatus("فایل PDF جزئیات پاسخ با موفقیت دانلود شد.", { variant: "success", autoHideMs: 4000 });
          return;
        }

        if (mode === "forms-list") {
          const data = await gatherFormsListData(signal);
          if (!data.rows.length) {
            showStatus("فرمی برای خروجی گرفتن یافت نشد.", { variant: "error", autoHideMs: 4000 });
            return;
          }
          const filters = readActiveFiltersSummary(document);
          const subtitle = [...filters, `تاریخ خروجی: ${displayStamp}`].join(" • ");
          const scopeTag = scope === "all" && numPages > 1 ? "-all" : "";

          if (action === "csv") {
            const headers = [
              "ردیف",
              "عنوان فرم",
              "نامک",
              "دسته‌بندی",
              "معاونت",
              "رویداد",
              "تعداد فیلدها",
              "تعداد پاسخ‌ها",
              "پاسخ‌های حذف‌شده",
              "آخرین پاسخ",
              "وضعیت",
            ];
            const csvRows = data.rows.map((r, idx) => [
              idx + 1,
              r.name,
              r.slug,
              r.category,
              r.department,
              r.event,
              r.fieldsCount,
              r.answersCount,
              r.deletedCount,
              r.lastAnswerAt,
              r.status,
            ]);
            triggerBlobDownload(
              new Blob([buildCsvString(headers, csvRows)], { type: "text/csv;charset=utf-8;" }),
              `forms-answers-summary${scopeTag}-${fileStamp}.csv`
            );
            showStatus(
              `فایل CSV خلاصه ${toFaDigits(data.rows.length)} فرم با موفقیت دانلود شد.`,
              { variant: "success", autoHideMs: 4000 }
            );
            return;
          }

          const colSpecs = [
            { header: "ردیف", weight: 0.55, align: "center" },
            { header: "عنوان فرم", weight: 2.3 },
            { header: "نامک", weight: 1.5, mono: true, ltr: true },
            { header: "دسته‌بندی", weight: 1.1 },
            { header: "معاونت", weight: 1.15 },
            { header: "رویداد", weight: 1.15 },
            { header: "فیلد", weight: 0.65, align: "center" },
            { header: "پاسخ", weight: 0.65, align: "center" },
            { header: "حذف‌شده", weight: 0.75, align: "center" },
            { header: "آخرین پاسخ", weight: 1.35 },
            { header: "وضعیت", weight: 0.9, align: "center" },
          ];
          const formattedRows = data.rows.map((r, idx) => [
            { text: toFaDigits(idx + 1) },
            { text: r.name },
            { text: r.slug, forceLtr: true },
            { text: r.category },
            { text: r.department },
            { text: r.event },
            { text: r.fieldsCount },
            { text: r.answersCount },
            { text: r.deletedCount },
            { text: r.lastAnswerAt },
            { text: r.status, badgeTone: statusBadgeTone(r.status) },
          ]);

          if (action === "print") {
            openNativePrintStage((container) => {
              const hdr = el("div", { marginBottom: "10px" });
              hdr.className = "mcms-print-header";
              hdr.appendChild(el("div", { fontSize: "14pt", fontWeight: "700" }, "گزارش خلاصه پاسخ‌های فرم‌ها"));
              hdr.appendChild(el("div", { fontSize: "8.5pt", color: "#475569" }, subtitle));
              container.appendChild(hdr);
              const tbl = document.createElement("table");
              tbl.className = "mcms-print-table";
              const thead = document.createElement("thead");
              const htr = document.createElement("tr");
              colSpecs.forEach((c) => htr.appendChild(el("th", null, c.header)));
              thead.appendChild(htr);
              tbl.appendChild(thead);
              const tbody = document.createElement("tbody");
              formattedRows.forEach((r) => {
                const tr = document.createElement("tr");
                r.forEach((cell, cIdx) => {
                  const td = el("td", null, cell.text);
                  if (colSpecs[cIdx].ltr) {
                    td.style.direction = "ltr";
                    td.style.textAlign = "left";
                  }
                  tr.appendChild(td);
                });
                tbody.appendChild(tr);
              });
              tbl.appendChild(tbody);
              container.appendChild(tbl);
            });
            showStatus("پنجره چاپ آماده شد.", { variant: "success", autoHideMs: 3000 });
            return;
          }

          showStatus("در حال ساخت فایل PDF...", { progress: 60, showCancel: true });
          await renderTableGroupsToPdf({
            groups: [{ columnSpecs: colSpecs, rows: formattedRows }],
            orientation: "landscape",
            title: "گزارش خلاصه پاسخ‌های فرم‌ها",
            subtitleBase: subtitle,
            badgeText: `${toFaDigits(data.rows.length)} فرم`,
            siteName,
            filename: `forms-answers-summary${scopeTag}-${fileStamp}.pdf`,
            signal,
            onProgress: (done, total) => {
              showStatus(
                `در حال تولید صفحات PDF... (${toFaDigits(done)} از ${toFaDigits(total)})`,
                { progress: 60 + (done / total) * 38, showCancel: true }
              );
            },
          });
          showStatus(
            `فایل PDF خلاصه ${toFaDigits(data.rows.length)} فرم با موفقیت دانلود شد.`,
            { variant: "success", autoHideMs: 4000 }
          );
        }
      } catch (err) {
        if (err && err.name === "AbortError") {
          showStatus("عملیات خروجی گرفتن لغو شد.", { autoHideMs: 3000 });
        } else if (err && err.name === "SecurityError" && action === "pdf") {
          showStatus(
            "مرورگر اجازه تبدیل مستقیم به PDF را نداد؛ در حال باز کردن نمای چاپ برای ذخیره PDF...",
            { variant: "error", autoHideMs: 5000 }
          );
          setTimeout(() => window.print(), 300);
        } else {
          showStatus(err?.message || "خطا در تولید فایل خروجی.", { variant: "error" });
        }
      } finally {
        activeController = null;
        setBusy(false);
      }
    }

    actionButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const action = btn.dataset.exportAction;
        if (action) handleExport(action);
      });
    });
  }

  document.querySelectorAll("[data-mcms-export]").forEach(initExportBar);
})();
