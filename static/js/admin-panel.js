/* ==========================================================================
   ModularCMS Custom Admin Panel — Shared Interactive Scripts (CSP-Safe)
   ========================================================================== */
(() => {
  "use strict";

  /* ------------------------------------------------------------------
     1. Mobile Sidebar Drawer
     ------------------------------------------------------------------ */
  const drawerOpenBtns = document.querySelectorAll("[data-admin-drawer-open]");
  const drawerCloseBtns = document.querySelectorAll("[data-admin-drawer-close]");
  const drawerPanel = document.querySelector("[data-admin-drawer-panel]");
  const drawerBackdrop = document.querySelector("[data-admin-drawer-backdrop]");
  let lastTrigger = null;

  function setDrawer(open) {
    if (!drawerPanel || !drawerBackdrop) return;
    drawerPanel.classList.toggle("is-open", open);
    drawerBackdrop.classList.toggle("is-open", open);
    drawerPanel.setAttribute("aria-hidden", String(!open));
    document.body.style.overflow = open ? "hidden" : "";
    if (open) {
      drawerPanel.querySelector("a, button")?.focus();
    } else if (lastTrigger) {
      lastTrigger.focus();
      lastTrigger = null;
    }
  }

  drawerOpenBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      lastTrigger = btn;
      setDrawer(true);
    });
  });
  drawerCloseBtns.forEach((btn) => btn.addEventListener("click", () => setDrawer(false)));
  drawerBackdrop?.addEventListener("click", () => setDrawer(false));

  /* ------------------------------------------------------------------
     2. Delete Confirmation Modal
     ------------------------------------------------------------------ */
  const deleteModal = document.getElementById("mcms-delete-modal");
  const deleteForm = document.getElementById("mcms-delete-form");
  const deleteTitle = document.getElementById("mcms-delete-title");
  const deleteMessage = document.getElementById("mcms-delete-message");
  const deleteSubmitLabel = document.getElementById("mcms-delete-submit-label");

  function openDeleteModal(actionUrl, title, message, submitLabel) {
    if (!deleteModal || !deleteForm) return;
    deleteForm.setAttribute("action", actionUrl);
    if (deleteTitle) deleteTitle.textContent = title || "تأیید حذف";
    if (deleteMessage) deleteMessage.textContent = message || "آیا از انجام این عملیات اطمینان دارید؟";
    if (deleteSubmitLabel) deleteSubmitLabel.textContent = submitLabel || "تأیید و حذف";
    deleteModal.hidden = false;
    deleteModal.querySelector("[data-delete-cancel]")?.focus();
  }

  function closeDeleteModal() {
    if (deleteModal) deleteModal.hidden = true;
  }

  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-delete-url]");
    if (trigger) {
      e.preventDefault();
      openDeleteModal(
        trigger.dataset.deleteUrl,
        trigger.dataset.deleteTitle,
        trigger.dataset.deleteMessage,
        trigger.dataset.deleteSubmitLabel
      );
      return;
    }
    if (e.target.closest("[data-delete-cancel]") || e.target === deleteModal) {
      closeDeleteModal();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (deleteModal && !deleteModal.hidden) closeDeleteModal();
      if (drawerPanel?.classList.contains("is-open")) setDrawer(false);
    }
  });

  /* ------------------------------------------------------------------
     3. Auto-dismiss Toast / Alert Messages
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-alert-dismiss]").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.closest("[data-alert-item]")?.remove();
    });
  });

  /* ------------------------------------------------------------------
     4. Slug Auto-Suggestion (supports Persian + Latin safely)
     ------------------------------------------------------------------ */
  const PERSIAN_MAP = {
    "آ": "a", "ا": "a", "أ": "a", "إ": "e", "ب": "b", "پ": "p", "ت": "t",
    "ث": "s", "ج": "j", "چ": "ch", "ح": "h", "خ": "kh", "د": "d", "ذ": "z",
    "ر": "r", "ز": "z", "ژ": "zh", "س": "s", "ش": "sh", "ص": "s", "ض": "z",
    "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f", "ق": "gh", "ک": "k",
    "ك": "k", "گ": "g", "ل": "l", "م": "m", "ن": "n", "و": "v", "ه": "h",
    "ة": "h", "ی": "y", "ي": "y", "ئ": "y", "ء": "", "ؤ": "v",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
  };

  function slugify(value) {
    if (!value) return "";
    let out = "";
    for (const ch of String(value).trim()) {
      out += Object.prototype.hasOwnProperty.call(PERSIAN_MAP, ch) ? PERSIAN_MAP[ch] : ch;
    }
    return out
      .toLowerCase()
      .replace(/[^a-z0-9\s_-]+/g, "")
      .replace(/[\s_]+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^-+|-+$/g, "");
  }

  document.querySelectorAll("[data-slug-target]").forEach((sourceInput) => {
    const targetId = sourceInput.dataset.slugTarget;
    const targetInput = document.getElementById(targetId);
    if (!targetInput) return;

    let manuallyEdited = Boolean(targetInput.value.trim());
    targetInput.addEventListener("input", () => {
      manuallyEdited = Boolean(targetInput.value.trim());
    });
    sourceInput.addEventListener("input", () => {
      if (!manuallyEdited) {
        targetInput.value = slugify(sourceInput.value);
      }
    });
    const regenBtn = document.querySelector(`[data-slug-regen="${targetId}"]`);
    regenBtn?.addEventListener("click", () => {
      targetInput.value = slugify(sourceInput.value);
      manuallyEdited = false;
      targetInput.focus();
    });
  });

  /* ------------------------------------------------------------------
     5. Image Live Preview Before Upload
     ------------------------------------------------------------------ */
  document.addEventListener("change", (e) => {
    const input = e.target.closest("input[type='file'][data-preview-target]");
    if (!input) return;
    const box = document.getElementById(input.dataset.previewTarget);
    if (!box) return;
    const file = input.files && input.files[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      box.innerHTML = `<span class="text-xs text-slate-300">${escapeHtml(file.name)}</span>`;
      return;
    }
    const url = URL.createObjectURL(file);
    box.innerHTML = `<img src="${url}" alt="پیش‌نمایش تصویر انتخاب‌شده" class="max-h-36 w-auto rounded-lg object-contain">`;
    const meta = document.querySelector(`[data-preview-meta="${input.dataset.previewTarget}"]`);
    if (meta) {
      const kb = (file.size / 1024).toFixed(1);
      meta.textContent = `${file.name} — ${kb} کیلوبایت`;
    }
  });

  /* Also attach live preview on Django-rendered image inputs by id convention */
  document.querySelectorAll("[data-auto-preview-for]").forEach((box) => {
    const input = document.getElementById(box.dataset.autoPreviewFor);
    if (input && !input.dataset.previewTarget) {
      input.dataset.previewTarget = box.id;
    }
  });

  /* ------------------------------------------------------------------
     6. Live SEO Preview (Post & Form pages)
     ------------------------------------------------------------------ */
  const seoPreviewRoot = document.querySelector("[data-seo-preview]");
  if (seoPreviewRoot) {
    const titleEl = document.getElementById(seoPreviewRoot.dataset.seoTitleInput);
    const fallbackTitleEl = document.getElementById(seoPreviewRoot.dataset.seoFallbackTitle);
    const descEl = document.getElementById(seoPreviewRoot.dataset.seoDescInput);
    const fallbackDescEl = document.getElementById(seoPreviewRoot.dataset.seoFallbackDesc);
    const slugEl = document.getElementById(seoPreviewRoot.dataset.seoSlugInput);
    const outTitle = seoPreviewRoot.querySelector("[data-seo-out-title]");
    const outDesc = seoPreviewRoot.querySelector("[data-seo-out-desc]");
    const outSlug = seoPreviewRoot.querySelector("[data-seo-out-slug]");

    const syncSeo = () => {
      if (outTitle) outTitle.textContent = (titleEl?.value || fallbackTitleEl?.value || "عنوان پیش‌فرض صفحه").trim();
      if (outDesc) outDesc.textContent = (descEl?.value || fallbackDescEl?.value || "توضیحات متا برای نمایش در نتایج جستجو...").trim();
      if (outSlug) outSlug.textContent = (slugEl?.value || "slug").trim();
    };
    [titleEl, fallbackTitleEl, descEl, fallbackDescEl, slugEl].forEach((el) => {
      el?.addEventListener("input", syncSeo);
    });
    syncSeo();
  }

  /* ------------------------------------------------------------------
     7. Form Submit Loading Feedback (prevents accidental double submit)
     ------------------------------------------------------------------ */
  document.querySelectorAll("form[data-submit-loading]").forEach((form) => {
    form.addEventListener("submit", () => {
      const btn = form.querySelector("button[type='submit'][data-loading-text]");
      if (!btn || btn.disabled) return;
      btn.disabled = true;
      const original = btn.innerHTML;
      btn.dataset.originalHtml = original;
      btn.innerHTML = `<span class="mcms-spinner" aria-hidden="true"></span><span>${escapeHtml(btn.dataset.loadingText || "در حال ذخیره...")}</span>`;
      setTimeout(() => {
        if (btn.disabled) {
          btn.disabled = false;
          btn.innerHTML = btn.dataset.originalHtml || original;
        }
      }, 15000);
    });
  });

  /* ------------------------------------------------------------------
     8. Permissions Search & Group Select-All
     ------------------------------------------------------------------ */
  const permSearch = document.querySelector("[data-perm-search]");
  if (permSearch) {
    permSearch.addEventListener("input", () => {
      const q = permSearch.value.trim().toLowerCase();
      document.querySelectorAll("[data-perm-item]").forEach((item) => {
        const text = (item.dataset.permText || "").toLowerCase();
        item.hidden = Boolean(q && !text.includes(q));
      });
      document.querySelectorAll("[data-perm-model]").forEach((card) => {
        const visible = card.querySelectorAll("[data-perm-item]:not([hidden])").length;
        card.hidden = Boolean(q && visible === 0);
      });
      document.querySelectorAll("[data-perm-app]").forEach((group) => {
        const visible = group.querySelectorAll("[data-perm-model]:not([hidden])").length;
        group.hidden = Boolean(q && visible === 0);
      });
    });
  }

  document.addEventListener("change", (e) => {
    const appToggle = e.target.closest("[data-perm-toggle-app]");
    if (appToggle) {
      const appKey = appToggle.dataset.permToggleApp;
      const checked = appToggle.checked;
      document
        .querySelectorAll(`[data-perm-app="${appKey}"] input[name="permissions"]`)
        .forEach((cb) => {
          cb.checked = checked;
        });
      document
        .querySelectorAll(`[data-perm-app="${appKey}"] [data-perm-toggle-model]`)
        .forEach((cb) => {
          cb.checked = checked;
        });
      return;
    }
    const modelToggle = e.target.closest("[data-perm-toggle-model]");
    if (modelToggle) {
      const modelKey = modelToggle.dataset.permToggleModel;
      const checked = modelToggle.checked;
      document
        .querySelectorAll(`[data-perm-model="${modelKey}"] input[name="permissions"]`)
        .forEach((cb) => {
          cb.checked = checked;
        });
    }
  });

  /* ------------------------------------------------------------------
     9. Settings Internal Navigation Scrollspy
     ------------------------------------------------------------------ */
  const settingsNavLinks = document.querySelectorAll(".mcms-settings-nav-link");
  const settingsSections = document.querySelectorAll(".mcms-settings-section");
  if (settingsNavLinks.length && settingsSections.length && "IntersectionObserver" in window) {
    const linkById = new Map();
    settingsNavLinks.forEach((link) => {
      const id = (link.getAttribute("href") || "").replace(/^#/, "");
      if (id) linkById.set(id, link);
    });
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            settingsNavLinks.forEach((l) => l.classList.remove("is-active"));
            linkById.get(entry.target.id)?.classList.add("is-active");
          }
        });
      },
      { rootMargin: "-15% 0px -65% 0px", threshold: 0.01 }
    );
    settingsSections.forEach((sec) => observer.observe(sec));
  }

  /* ------------------------------------------------------------------
     10. Dynamic Form Builder (FormField + FormFieldOptions)
     ------------------------------------------------------------------ */
  const builderRoot = document.getElementById("mcms-form-builder");
  if (builderRoot) {
    const fieldsList = document.getElementById("mcms-builder-fields");
    const addFieldBtn = document.getElementById("mcms-add-field-btn");
    const fieldTpl = document.getElementById("mcms-field-template");
    const optionTpl = document.getElementById("mcms-option-template");
    const payloadInput = document.getElementById("mcms-builder-payload");
    const parentForm = builderRoot.closest("form");
    let uidSeq = Date.now();

    function nextKey() {
      uidSeq += 1;
      return `k${uidSeq}`;
    }

    function toggleOptionsVisibility(card) {
      const typeSelect = card.querySelector("[data-bf-type]");
      const optionsWrap = card.querySelector("[data-bf-options-wrap]");
      if (!typeSelect || !optionsWrap) return;
      const needsOpts = typeSelect.value === "select" || typeSelect.value === "checkbox";
      optionsWrap.hidden = !needsOpts;
    }

    function renumberCards() {
      const cards = Array.from(fieldsList.querySelectorAll("[data-bf-card]:not([data-bf-deleted='true'])"));
      cards.forEach((card, idx) => {
        const badge = card.querySelector("[data-bf-order-badge]");
        if (badge) badge.textContent = String(idx + 1);
        const sortInput = card.querySelector("[data-bf-sort]");
        if (sortInput) sortInput.value = String(idx + 1);
      });
    }

    function bindCard(card) {
      toggleOptionsVisibility(card);
      const typeSelect = card.querySelector("[data-bf-type]");
      typeSelect?.addEventListener("change", () => toggleOptionsVisibility(card));

      const fileInput = card.querySelector("[data-bf-file]");
      if (fileInput) {
        const key = card.dataset.bfKey;
        fileInput.name = `field_file_${key}`;
      }
    }

    fieldsList.querySelectorAll("[data-bf-card]").forEach(bindCard);
    renumberCards();

    addFieldBtn?.addEventListener("click", () => {
      if (!fieldTpl) return;
      const key = nextKey();
      const html = fieldTpl.innerHTML.replace(/__KEY__/g, key);
      const wrapper = document.createElement("div");
      wrapper.innerHTML = html.trim();
      const card = wrapper.firstElementChild;
      if (!card) return;
      fieldsList.appendChild(card);
      bindCard(card);
      if (typeof enhanceAdminSelects === "function") enhanceAdminSelects(card);
      renumberCards();
      const emptyHint = document.getElementById("mcms-builder-empty");
      if (emptyHint) emptyHint.hidden = true;
      card.querySelector("[data-bf-name]")?.focus();
    });

    fieldsList.addEventListener("click", (e) => {
      const card = e.target.closest("[data-bf-card]");
      if (!card) return;

      if (e.target.closest("[data-bf-remove]")) {
        const idVal = card.dataset.bfId;
        if (idVal) {
          card.dataset.bfDeleted = "true";
          card.hidden = true;
        } else {
          card.remove();
        }
        renumberCards();
        const visibleCount = fieldsList.querySelectorAll("[data-bf-card]:not([data-bf-deleted='true'])").length;
        const emptyHint = document.getElementById("mcms-builder-empty");
        if (emptyHint) emptyHint.hidden = visibleCount > 0;
        return;
      }

      if (e.target.closest("[data-bf-move-up]")) {
        const prev = card.previousElementSibling;
        if (prev) {
          fieldsList.insertBefore(card, prev);
          renumberCards();
        }
        return;
      }

      if (e.target.closest("[data-bf-move-down]")) {
        const next = card.nextElementSibling;
        if (next) {
          fieldsList.insertBefore(next, card);
          renumberCards();
        }
        return;
      }

      if (e.target.closest("[data-bf-add-option]")) {
        const list = card.querySelector("[data-bf-options-list]");
        if (!list || !optionTpl) return;
        const wrapper = document.createElement("div");
        wrapper.innerHTML = optionTpl.innerHTML.trim();
        const row = wrapper.firstElementChild;
        if (row) {
          list.appendChild(row);
          row.querySelector("[data-bo-name]")?.focus();
        }
        return;
      }

      const optRow = e.target.closest("[data-bo-row]");
      if (optRow) {
        if (e.target.closest("[data-bo-remove]")) {
          if (optRow.dataset.boId) {
            optRow.dataset.boDeleted = "true";
            optRow.hidden = true;
          } else {
            optRow.remove();
          }
          return;
        }
        if (e.target.closest("[data-bo-move-up]")) {
          const prev = optRow.previousElementSibling;
          if (prev) optRow.parentElement.insertBefore(optRow, prev);
          return;
        }
        if (e.target.closest("[data-bo-move-down]")) {
          const next = optRow.nextElementSibling;
          if (next) optRow.parentElement.insertBefore(next, optRow);
        }
      }
    });

    parentForm?.addEventListener("submit", () => {
      if (!payloadInput) return;
      const cards = Array.from(fieldsList.querySelectorAll("[data-bf-card]"));
      const fields = cards.map((card, idx) => {
        const key = card.dataset.bfKey;
        const idRaw = card.dataset.bfId;
        const options = Array.from(card.querySelectorAll("[data-bo-row]")).map((row, oIdx) => ({
          id: row.dataset.boId ? Number(row.dataset.boId) : null,
          name: (row.querySelector("[data-bo-name]")?.value || "").trim(),
          sort_number: Number(row.querySelector("[data-bo-sort]")?.value || oIdx),
          is_active: Boolean(row.querySelector("[data-bo-active]")?.checked ?? true),
          is_deleted: row.dataset.boDeleted === "true",
        }));
        const sortInput = card.querySelector("[data-bf-sort]");
        return {
          client_key: key,
          id: idRaw ? Number(idRaw) : null,
          name: (card.querySelector("[data-bf-name]")?.value || "").trim(),
          field_type: card.querySelector("[data-bf-type]")?.value || "text",
          description: card.querySelector("[data-bf-desc]")?.value || "",
          required: Boolean(card.querySelector("[data-bf-required]")?.checked),
          is_active: Boolean(card.querySelector("[data-bf-active]")?.checked ?? true),
          sort_number: sortInput && sortInput.value !== "" ? Number(sortInput.value) : idx,
          is_deleted: card.dataset.bfDeleted === "true",
          options,
        };
      });
      payloadInput.value = JSON.stringify({ fields });
    });
  }

  /* ------------------------------------------------------------------
     11. Unified Settings Compact Payload Packing
         Keeps POST field count well under DATA_UPLOAD_MAX_NUMBER_FIELDS (200)
         without altering config/settings.py.
     ------------------------------------------------------------------ */
  const settingsPackForm = document.querySelector("form[data-pack-settings-payload]");
  if (settingsPackForm) {
    const packedInput = document.getElementById("mcms-settings-payload");
    settingsPackForm.addEventListener("submit", () => {
      if (!packedInput) return;
      const payload = {};
      const toDisable = [];
      Array.from(settingsPackForm.elements).forEach((el) => {
        if (!el.name || el.name === "csrfmiddlewaretoken" || el.name === "settings_payload") return;
        if (el.disabled || el.type === "file" || el.type === "submit" || el.type === "button") return;
        if (el.type === "checkbox" || el.type === "radio") {
          if (el.checked) {
            if (Object.prototype.hasOwnProperty.call(payload, el.name)) {
              if (!Array.isArray(payload[el.name])) payload[el.name] = [payload[el.name]];
              payload[el.name].push(el.value || "on");
            } else {
              payload[el.name] = el.value || "on";
            }
          }
        } else if (el.tagName === "SELECT" && el.multiple) {
          payload[el.name] = Array.from(el.selectedOptions).map((opt) => opt.value);
        } else {
          payload[el.name] = el.value;
        }
        toDisable.push(el);
      });
      packedInput.value = JSON.stringify(payload);
      toDisable.forEach((el) => {
        el.disabled = true;
      });
      setTimeout(() => {
        toDisable.forEach((el) => {
          el.disabled = false;
        });
      }, 15000);
    });
  }

  let closeActiveOverlay = null;
  function registerActiveOverlay(closeFn) {
    if (closeActiveOverlay && closeActiveOverlay !== closeFn) {
      closeActiveOverlay(false);
    }
    closeActiveOverlay = closeFn;
  }
  function clearActiveOverlay(closeFn) {
    if (closeActiveOverlay === closeFn) closeActiveOverlay = null;
  }

  /* ------------------------------------------------------------------
     12. Jalali Date / DateTime Picker (CSP-Safe, Obsidian Dark Glass)
     ------------------------------------------------------------------ */
  const jalaliInputs = document.querySelectorAll("input[data-mcms-jalali-picker]");
  if (jalaliInputs.length) {
    const JALALI_MONTHS = [
      "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
      "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
    ];
    const JALALI_WEEKDAYS = ["ش", "ی", "د", "س", "چ", "پ", "ج"];
    const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
    const AR_DIGITS = "٠١٢٣٤٥٦٧٨٩";
    const LEAP_REMAINDERS = [1, 5, 9, 13, 17, 22, 26, 30];
    const JALALI_YEAR_LIMIT = 1700;
    const PICKER_RE = /^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:(?:\s+-\s+|[T\s]+)(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(?:\s*(Z|[+-]\d{2}:?\d{2}))?)?$/;

    let closeActiveJalali = null;

    function toFarsiDigits(value) {
      return String(value).replace(/\d/g, (d) => FA_DIGITS[Number(d)]);
    }

    function normalizeDigits(value) {
      return String(value || "").replace(/[۰-۹٠-٩]/g, (ch) => {
        const fi = FA_DIGITS.indexOf(ch);
        return fi >= 0 ? String(fi) : String(AR_DIGITS.indexOf(ch));
      });
    }

    function pad2(num) {
      return String(num).padStart(2, "0");
    }

    function isJalaliLeap(year) {
      return LEAP_REMAINDERS.indexOf(((year % 33) + 33) % 33) !== -1;
    }

    function jalaliDaysInMonth(year, month) {
      if (month < 7) return 31;
      if (month < 12) return 30;
      return isJalaliLeap(year) ? 30 : 29;
    }

    // Farvardin 1, 1403 was Wednesday (index 4 where Saturday = 0).
    function jalaliWeekday(year, month, day) {
      let cursor;
      let offset = day - 1;
      if (year >= 1403) {
        for (cursor = 1403; cursor < year; cursor += 1) offset += jalaliDaysInMonth(cursor, 12);
      } else {
        for (cursor = year; cursor < 1403; cursor += 1) offset -= jalaliDaysInMonth(cursor, 12);
      }
      for (cursor = 1; cursor < month; cursor += 1) offset += jalaliDaysInMonth(year, cursor);
      return ((4 + offset) % 7 + 7) % 7;
    }

    function gregorianDateToJalali(dateObj, timeZone) {
      try {
        const parts = new Intl.DateTimeFormat("en-US-u-ca-persian", {
          timeZone,
          year: "numeric",
          month: "numeric",
          day: "numeric",
        }).formatToParts(dateObj);
        const map = {};
        parts.forEach((p) => {
          if (p.type !== "literal") map[p.type] = Number(normalizeDigits(p.value));
        });
        if (Number.isFinite(map.year) && Number.isFinite(map.month) && Number.isFinite(map.day)) {
          return { year: map.year, month: map.month, day: map.day };
        }
      } catch (_) {
        return null;
      }
      return null;
    }

    function tehranNow() {
      const now = new Date();
      const jDate = gregorianDateToJalali(now, "Asia/Tehran") || { year: 1405, month: 1, day: 1 };
      let hour = now.getHours();
      let minute = now.getMinutes();
      try {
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
        // Fallback to local clock if Intl timeZone is unavailable
      }
      return { year: jDate.year, month: jDate.month, day: jDate.day, hour, minute };
    }

    function sameJalaliDate(a, b) {
      return Boolean(a && b && a.year === b.year && a.month === b.month && a.day === b.day);
    }

    function parseOffsetMs(offsetStr) {
      if (!offsetStr) return null;
      if (offsetStr === "Z") return 0;
      const sign = offsetStr[0] === "-" ? -1 : 1;
      const clean = offsetStr.slice(1).replace(":", "");
      return sign * (Number(clean.slice(0, 2)) * 60 + Number(clean.slice(2, 4))) * 60000;
    }

    function parseInputDate(raw) {
      const text = normalizeDigits(raw).trim();
      if (!text) return null;
      const match = PICKER_RE.exec(text);
      if (!match) return null;

      const year = Number(match[1]);
      const month = Number(match[2]);
      const day = Number(match[3]);
      const hasTime = match[4] !== undefined && match[5] !== undefined;
      const hour = hasTime ? Number(match[4]) : 0;
      const minute = hasTime ? Number(match[5]) : 0;
      const second = match[6] !== undefined ? Number(match[6]) : 0;
      const offsetStr = match[7] || "";

      if (month < 1 || month > 12) return null;
      if (hasTime && (hour < 0 || hour > 23 || minute < 0 || minute > 59 || second < 0 || second > 59)) return null;

      if (year < JALALI_YEAR_LIMIT) {
        if (day < 1 || day > jalaliDaysInMonth(year, month)) return null;
        return { year, month, day, hasTime, hour, minute };
      }

      const check = new Date(Date.UTC(year, month - 1, day, 12, 0, 0));
      if (check.getUTCFullYear() !== year || check.getUTCMonth() !== month - 1 || check.getUTCDate() !== day) {
        return null;
      }

      if (hasTime && offsetStr) {
        const offMs = parseOffsetMs(offsetStr);
        if (offMs !== null) {
          const utcMs = Date.UTC(year, month - 1, day, hour, minute, second) - offMs;
          const exactDate = new Date(utcMs);
          const jConverted = gregorianDateToJalali(exactDate, "Asia/Tehran");
          if (!jConverted) return null;
          let tHour = hour;
          let tMin = minute;
          try {
            const tParts = new Intl.DateTimeFormat("en-US", {
              timeZone: "Asia/Tehran",
              hour: "2-digit",
              minute: "2-digit",
              hourCycle: "h23",
            }).formatToParts(exactDate);
            tParts.forEach((p) => {
              if (p.type === "hour") tHour = Number(normalizeDigits(p.value)) % 24;
              if (p.type === "minute") tMin = Number(normalizeDigits(p.value)) % 60;
            });
          } catch (_) {
            // Keep parsed time
          }
          return { year: jConverted.year, month: jConverted.month, day: jConverted.day, hasTime: true, hour: tHour, minute: tMin };
        }
      }

      const jConverted = gregorianDateToJalali(check, "UTC");
      if (!jConverted) return null;
      return { year: jConverted.year, month: jConverted.month, day: jConverted.day, hasTime, hour, minute };
    }

    function attachJalaliPicker(input) {
      if (input.dataset.mcmsJalaliReady === "1") return;
      input.dataset.mcmsJalaliReady = "1";

      const mode = input.dataset.mcmsJalaliPicker || "datetime";
      const optionalTime = mode === "datetime-optional";
      const useFarsi = input.dataset.digits !== "latin";

      function formatDigits(val) {
        return useFarsi ? toFarsiDigits(val) : String(val);
      }

      function formatOutput(dateObj, includeTime, hour, minute) {
        const dateStr = `${String(dateObj.year).padStart(4, "0")}/${pad2(dateObj.month)}/${pad2(dateObj.day)}`;
        const full = includeTime ? `${dateStr} - ${pad2(hour)}:${pad2(minute)}` : dateStr;
        return formatDigits(full);
      }

      const wrap = document.createElement("div");
      wrap.className = "mcms-jalali-wrap";
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);

      const trigger = document.createElement("button");
      trigger.type = "button";
      trigger.className = "mcms-jalali-trigger";
      trigger.setAttribute("aria-label", "باز کردن تقویم شمسی");
      trigger.title = "انتخاب تاریخ شمسی";
      trigger.innerHTML =
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
        '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>' +
        '<line x1="16" y1="2" x2="16" y2="6"/>' +
        '<line x1="8" y1="2" x2="8" y2="6"/>' +
        '<line x1="3" y1="10" x2="21" y2="10"/>' +
        "</svg>";
      wrap.appendChild(trigger);

      const picker = document.createElement("div");
      picker.className = "mcms-jalali-picker";
      picker.setAttribute("role", "dialog");
      picker.setAttribute("aria-label", "تقویم شمسی");
      picker.dir = "rtl";
      picker.hidden = true;
      document.body.appendChild(picker);

      const nowInit = tehranNow();
      let selected = null;
      let viewYear = nowInit.year;
      let viewMonth = nowInit.month;
      let hour = nowInit.hour;
      let minute = nowInit.minute;
      let includeTime = !optionalTime;
      let suppressNextFocus = false;

      const header = document.createElement("div");
      header.className = "mcms-jalali-header";

      const monthCtrl = document.createElement("div");
      monthCtrl.className = "mcms-jalali-control";
      const prevMonthBtn = makeNavBtn("−", "ماه قبل");
      const monthLabel = document.createElement("strong");
      const nextMonthBtn = makeNavBtn("+", "ماه بعد");
      monthCtrl.append(prevMonthBtn, monthLabel, nextMonthBtn);

      const yearCtrl = document.createElement("div");
      yearCtrl.className = "mcms-jalali-control";
      const prevYearBtn = makeNavBtn("−", "سال قبل");
      const yearLabel = document.createElement("strong");
      yearLabel.className = "tabular-nums";
      const nextYearBtn = makeNavBtn("+", "سال بعد");
      yearCtrl.append(prevYearBtn, yearLabel, nextYearBtn);

      header.append(monthCtrl, yearCtrl);

      const weekdaysRow = document.createElement("div");
      weekdaysRow.className = "mcms-jalali-weekdays";
      JALALI_WEEKDAYS.forEach((wd) => {
        const span = document.createElement("span");
        span.textContent = wd;
        weekdaysRow.appendChild(span);
      });

      const daysGrid = document.createElement("div");
      daysGrid.className = "mcms-jalali-days";

      const timeBar = document.createElement("div");
      timeBar.className = "mcms-jalali-time";

      const timeLabel = document.createElement("label");
      timeLabel.className = "mcms-jalali-time-label";
      let timeToggle = null;
      if (optionalTime) {
        timeToggle = document.createElement("input");
        timeToggle.type = "checkbox";
        timeToggle.checked = includeTime;
        timeLabel.appendChild(timeToggle);
      }
      const timeLabelText = document.createElement("span");
      timeLabelText.textContent = optionalTime ? "افزودن ساعت" : "ساعت";
      timeLabel.appendChild(timeLabelText);

      const timeFields = document.createElement("div");
      timeFields.className = "mcms-jalali-time-fields";
      const hourInput = document.createElement("input");
      hourInput.type = "text";
      hourInput.className = "mcms-jalali-time-input";
      hourInput.setAttribute("inputmode", "numeric");
      hourInput.setAttribute("maxlength", "2");
      hourInput.setAttribute("aria-label", "ساعت");
      const colon = document.createElement("span");
      colon.textContent = ":";
      const minuteInput = document.createElement("input");
      minuteInput.type = "text";
      minuteInput.className = "mcms-jalali-time-input";
      minuteInput.setAttribute("inputmode", "numeric");
      minuteInput.setAttribute("maxlength", "2");
      minuteInput.setAttribute("aria-label", "دقیقه");
      timeFields.append(hourInput, colon, minuteInput);
      timeBar.append(timeLabel, timeFields);

      const footer = document.createElement("div");
      footer.className = "mcms-jalali-footer";
      const footerLeft = document.createElement("div");
      footerLeft.className = "mcms-jalali-footer-group";
      const todayBtn = makeFooterBtn("امروز", "mcms-jalali-btn");
      const clearBtn = makeFooterBtn("پاک کردن", "mcms-jalali-btn");
      footerLeft.append(todayBtn, clearBtn);
      const doneBtn = makeFooterBtn("تأیید", "mcms-jalali-btn mcms-jalali-btn-primary");
      footer.append(footerLeft, doneBtn);

      picker.append(header, weekdaysRow, daysGrid, timeBar, footer);

      function makeNavBtn(text, ariaLabel) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "mcms-jalali-nav-btn";
        btn.setAttribute("aria-label", ariaLabel);
        btn.textContent = text;
        return btn;
      }

      function makeFooterBtn(text, className) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = className;
        btn.textContent = text;
        return btn;
      }

      function syncTimeUI() {
        hourInput.value = formatDigits(pad2(hour));
        minuteInput.value = formatDigits(pad2(minute));
        const enabled = !optionalTime || includeTime;
        if (timeToggle) timeToggle.checked = includeTime;
        hourInput.disabled = !enabled;
        minuteInput.disabled = !enabled;
        timeFields.classList.toggle("is-disabled", !enabled);
      }

      function renderCalendar() {
        const currentToday = tehranNow();
        monthLabel.textContent = JALALI_MONTHS[viewMonth - 1];
        yearLabel.textContent = formatDigits(viewYear);
        daysGrid.textContent = "";

        const leading = jalaliWeekday(viewYear, viewMonth, 1);
        for (let b = 0; b < leading; b += 1) {
          const blank = document.createElement("span");
          blank.className = "mcms-jalali-blank";
          daysGrid.appendChild(blank);
        }

        const totalDays = jalaliDaysInMonth(viewYear, viewMonth);
        for (let d = 1; d <= totalDays; d += 1) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "mcms-jalali-day";
          btn.dataset.day = String(d);
          btn.textContent = formatDigits(d);
          const candidate = { year: viewYear, month: viewMonth, day: d };
          if ((leading + d - 1) % 7 === 6) btn.classList.add("is-friday");
          if (sameJalaliDate(candidate, currentToday)) btn.classList.add("is-today");
          if (sameJalaliDate(candidate, selected)) btn.classList.add("is-selected");
          daysGrid.appendChild(btn);
        }
      }

      function positionPicker() {
        if (picker.hidden) return;
        const rect = input.getBoundingClientRect();
        const pw = picker.offsetWidth || 312;
        const ph = picker.offsetHeight || 360;
        const margin = 8;

        let left = rect.right - pw;
        if (left < margin) left = margin;
        if (left + pw > window.innerWidth - margin) {
          left = Math.max(margin, window.innerWidth - pw - margin);
        }

        let top = rect.bottom + 6;
        if (top + ph > window.innerHeight - margin && rect.top - ph - 6 >= margin) {
          top = rect.top - ph - 6;
        } else if (top + ph > window.innerHeight - margin) {
          top = Math.max(margin, window.innerHeight - ph - margin);
        }

        picker.style.left = `${Math.round(left)}px`;
        picker.style.top = `${Math.round(top)}px`;
      }

      function emitValueChange() {
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
      }

      function commitSelection() {
        if (!selected) return;
        input.value = formatOutput(selected, !optionalTime || includeTime, hour, minute);
        emitValueChange();
      }

      function closePicker(returnFocus = false) {
        if (picker.hidden) return;
        picker.hidden = true;
        clearActiveOverlay(closePicker);
        if (closeActiveJalali === closePicker) closeActiveJalali = null;
        if (returnFocus) {
          suppressNextFocus = true;
          input.focus();
        }
      }

      function openPicker() {
        registerActiveOverlay(closePicker);
        if (closeActiveJalali && closeActiveJalali !== closePicker) {
          closeActiveJalali(false);
        }
        const now = tehranNow();
        const parsed = parseInputDate(input.value);
        if (parsed) {
          selected = { year: parsed.year, month: parsed.month, day: parsed.day };
          viewYear = parsed.year;
          viewMonth = parsed.month;
          includeTime = optionalTime ? parsed.hasTime : true;
          if (parsed.hasTime) {
            hour = parsed.hour;
            minute = parsed.minute;
          } else {
            hour = now.hour;
            minute = now.minute;
          }
        } else {
          selected = null;
          viewYear = now.year;
          viewMonth = now.month;
          hour = now.hour;
          minute = now.minute;
          includeTime = !optionalTime;
        }
        syncTimeUI();
        renderCalendar();
        picker.hidden = false;
        closeActiveJalali = closePicker;
        positionPicker();
      }

      function changeMonth(step) {
        viewMonth += step;
        if (viewMonth < 1) {
          viewMonth = 12;
          viewYear -= 1;
        } else if (viewMonth > 12) {
          viewMonth = 1;
          viewYear += 1;
        }
        renderCalendar();
      }

      function parseTimeField(el, maxVal, fallback) {
        const cleaned = normalizeDigits(el.value).replace(/\D/g, "");
        if (cleaned === "") return fallback;
        const num = Number(cleaned);
        if (!Number.isFinite(num)) return fallback;
        return Math.min(maxVal, Math.max(0, num));
      }

      prevMonthBtn.addEventListener("click", () => changeMonth(-1));
      nextMonthBtn.addEventListener("click", () => changeMonth(1));
      prevYearBtn.addEventListener("click", () => {
        viewYear -= 1;
        renderCalendar();
      });
      nextYearBtn.addEventListener("click", () => {
        viewYear += 1;
        renderCalendar();
      });

      daysGrid.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-day]");
        if (!btn) return;
        selected = { year: viewYear, month: viewMonth, day: Number(btn.dataset.day) };
        commitSelection();
        renderCalendar();
      });

      timeToggle?.addEventListener("change", () => {
        includeTime = timeToggle.checked;
        syncTimeUI();
        if (selected) commitSelection();
      });

      hourInput.addEventListener("input", () => {
        const cleaned = normalizeDigits(hourInput.value).replace(/\D/g, "");
        if (cleaned === "") return;
        const num = Number(cleaned);
        if (num >= 0 && num <= 23) {
          hour = num;
          if (selected) commitSelection();
        }
      });
      hourInput.addEventListener("blur", () => {
        hour = parseTimeField(hourInput, 23, hour);
        hourInput.value = formatDigits(pad2(hour));
        if (selected) commitSelection();
      });

      minuteInput.addEventListener("input", () => {
        const cleaned = normalizeDigits(minuteInput.value).replace(/\D/g, "");
        if (cleaned === "") return;
        const num = Number(cleaned);
        if (num >= 0 && num <= 59) {
          minute = num;
          if (selected) commitSelection();
        }
      });
      minuteInput.addEventListener("blur", () => {
        minute = parseTimeField(minuteInput, 59, minute);
        minuteInput.value = formatDigits(pad2(minute));
        if (selected) commitSelection();
      });

      todayBtn.addEventListener("click", () => {
        const now = tehranNow();
        selected = { year: now.year, month: now.month, day: now.day };
        viewYear = now.year;
        viewMonth = now.month;
        hour = now.hour;
        minute = now.minute;
        syncTimeUI();
        commitSelection();
        renderCalendar();
      });

      clearBtn.addEventListener("click", () => {
        selected = null;
        input.value = "";
        emitValueChange();
        renderCalendar();
      });

      doneBtn.addEventListener("click", () => {
        hour = parseTimeField(hourInput, 23, hour);
        minute = parseTimeField(minuteInput, 59, minute);
        syncTimeUI();
        if (selected) commitSelection();
        closePicker(true);
      });

      picker.addEventListener("click", (e) => e.stopPropagation());
      picker.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          e.stopPropagation();
          closePicker(true);
        }
      });

      trigger.addEventListener("click", (e) => {
        e.stopPropagation();
        if (picker.hidden) openPicker();
        else closePicker(false);
      });

      input.addEventListener("focus", () => {
        if (suppressNextFocus) {
          suppressNextFocus = false;
          return;
        }
        openPicker();
      });
      input.addEventListener("click", (e) => {
        e.stopPropagation();
        if (picker.hidden) openPicker();
      });
      input.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !picker.hidden) {
          e.stopPropagation();
          closePicker(false);
        }
      });

      document.addEventListener("click", (e) => {
        if (!picker.hidden && e.target !== input && !trigger.contains(e.target) && !picker.contains(e.target)) {
          closePicker(false);
        }
      });
      window.addEventListener("resize", positionPicker);
      window.addEventListener(
        "scroll",
        (e) => {
          if (!picker.hidden && !picker.contains(e.target)) positionPicker();
        },
        true
      );
    }

    jalaliInputs.forEach(attachJalaliPicker);
  }

  /* ------------------------------------------------------------------
     13. Custom Accessible Select Dropdown (Firefox / RTL / Glass-Safe)
         Portals option panels to document.body so backdrop-filter,
         overflow clipping, and Firefox GTK/Wayland native select popup
         quirks cannot hide or clip dropdown menus at any width.
     ------------------------------------------------------------------ */
  let selectUidSeq = 0;

  function enhanceAdminSelect(select) {
    if (!select || select.dataset.mcmsSelectReady === "1") return;
    if (select.multiple) return;
    if (Number(select.getAttribute("size") || 0) > 1) return;
    if (select.closest(".ck") || select.closest("template")) return;
    select.dataset.mcmsSelectReady = "1";

    selectUidSeq += 1;
    const listboxId = `mcms-select-list-${selectUidSeq}`;

    const wrap = document.createElement("div");
    wrap.className = "mcms-select-wrap";
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(select);

    select.classList.add("mcms-select-native");
    select.setAttribute("tabindex", "-1");
    select.setAttribute("aria-hidden", "true");

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "mcms-select-trigger";
    trigger.setAttribute("role", "combobox");
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute("aria-controls", listboxId);
    trigger.disabled = select.disabled;

    if (select.id) {
      const labelEl = document.querySelector(`label[for="${CSS.escape(select.id)}"]`);
      if (labelEl) {
        if (!labelEl.id) labelEl.id = `mcms-select-label-${selectUidSeq}`;
        trigger.setAttribute("aria-labelledby", `${labelEl.id} ${listboxId}-val`);
      }
    }

    const labelSpan = document.createElement("span");
    labelSpan.id = `${listboxId}-val`;
    labelSpan.className = "mcms-select-label";

    const chevron = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    chevron.setAttribute("viewBox", "0 0 24 24");
    chevron.setAttribute("fill", "none");
    chevron.setAttribute("stroke", "currentColor");
    chevron.setAttribute("stroke-width", "2.2");
    chevron.setAttribute("stroke-linecap", "round");
    chevron.setAttribute("stroke-linejoin", "round");
    chevron.setAttribute("aria-hidden", "true");
    chevron.classList.add("mcms-select-chevron");
    const chevronPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
    chevronPath.setAttribute("d", "m6 9 6 6 6-6");
    chevron.appendChild(chevronPath);

    trigger.append(labelSpan, chevron);
    wrap.appendChild(trigger);

    const panel = document.createElement("div");
    panel.id = listboxId;
    panel.className = "mcms-select-panel";
    panel.setAttribute("role", "listbox");
    panel.dir = getComputedStyle(select).direction || "rtl";
    panel.hidden = true;
    document.body.appendChild(panel);

    let optionItems = [];
    let activeIndex = -1;
    let typeahead = "";
    let typeaheadTimer = null;

    function syncTrigger() {
      const opt = select.selectedIndex >= 0 ? select.options[select.selectedIndex] : null;
      const text = opt ? opt.textContent.trim() : "";
      labelSpan.textContent = text || "انتخاب کنید...";
      trigger.classList.toggle("is-placeholder", !opt || opt.value === "");
      trigger.disabled = select.disabled;
      if (select.value !== "") {
        trigger.classList.remove("is-invalid");
        trigger.removeAttribute("aria-invalid");
      }
    }

    function buildCheckSvg() {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("fill", "none");
      svg.setAttribute("stroke", "currentColor");
      svg.setAttribute("stroke-width", "2.5");
      svg.setAttribute("stroke-linecap", "round");
      svg.setAttribute("stroke-linejoin", "round");
      svg.setAttribute("aria-hidden", "true");
      svg.classList.add("mcms-select-check");
      const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
      p.setAttribute("d", "m20 6-11 11-5-5");
      svg.appendChild(p);
      return svg;
    }

    function setActive(index, scroll = true) {
      optionItems.forEach((item, i) => {
        item.btn.classList.toggle("is-active", i === index);
      });
      activeIndex = index;
      const current = optionItems[index];
      if (current) {
        trigger.setAttribute("aria-activedescendant", current.btn.id);
        if (scroll) current.btn.scrollIntoView({ block: "nearest" });
      } else {
        trigger.removeAttribute("aria-activedescendant");
      }
    }

    function renderOptions() {
      panel.textContent = "";
      optionItems = [];
      let optIdx = 0;

      const appendOption = (opt, groupDisabled) => {
        const idx = optIdx;
        optIdx += 1;
        const isDisabled = Boolean(opt.disabled || groupDisabled);
        const isSelected = opt.index === select.selectedIndex;

        const btn = document.createElement("button");
        btn.type = "button";
        btn.id = `${listboxId}-opt-${idx}`;
        btn.className = "mcms-select-option";
        btn.setAttribute("role", "option");
        btn.setAttribute("aria-selected", String(isSelected));
        btn.setAttribute("tabindex", "-1");
        if (isSelected) btn.classList.add("is-selected");
        if (isDisabled) {
          btn.classList.add("is-disabled");
          btn.setAttribute("aria-disabled", "true");
        }

        const txt = document.createElement("span");
        txt.className = "mcms-select-option-text";
        txt.textContent = opt.textContent.trim();
        btn.append(txt, buildCheckSvg());

        btn.addEventListener("mouseenter", () => {
          if (!isDisabled) setActive(idx, false);
        });
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          e.stopPropagation();
          if (isDisabled) return;
          selectOption(opt.index);
        });

        panel.appendChild(btn);
        optionItems.push({ btn, optIndex: opt.index, disabled: isDisabled, text: opt.textContent.trim().toLowerCase() });
      };

      Array.from(select.children).forEach((child) => {
        if (child.tagName === "OPTGROUP") {
          const gl = document.createElement("div");
          gl.className = "mcms-select-group-label";
          gl.textContent = child.label || "";
          panel.appendChild(gl);
          Array.from(child.children).forEach((sub) => {
            if (sub.tagName === "OPTION") appendOption(sub, child.disabled);
          });
        } else if (child.tagName === "OPTION") {
          appendOption(child, false);
        }
      });

      const selectedItemIdx = optionItems.findIndex((item) => item.optIndex === select.selectedIndex && !item.disabled);
      const firstEnabledIdx = optionItems.findIndex((item) => !item.disabled);
      setActive(selectedItemIdx >= 0 ? selectedItemIdx : firstEnabledIdx, true);
    }

    function positionPanel() {
      if (panel.hidden) return;
      const rect = trigger.getBoundingClientRect();
      const margin = 8;
      const gap = 6;
      const maxAllowed = window.innerWidth - margin * 2;
      const maxWidth = Math.min(Math.max(rect.width, 460), maxAllowed);
      const minWidth = Math.min(Math.max(rect.width, 160), maxWidth);
      panel.style.minWidth = `${Math.round(minWidth)}px`;
      panel.style.maxWidth = `${Math.round(maxWidth)}px`;
      panel.style.width = rect.width >= 320 ? `${Math.round(Math.min(rect.width, maxAllowed))}px` : "auto";
      const renderedWidth = Math.min(panel.offsetWidth || minWidth, maxWidth);

      const spaceBelow = window.innerHeight - rect.bottom - margin - gap;
      const spaceAbove = rect.top - margin - gap;
      const naturalH = Math.min(panel.scrollHeight || 240, 280);

      let top;
      let maxH;
      if (spaceBelow >= Math.min(naturalH, 180) || spaceBelow >= spaceAbove) {
        maxH = Math.max(100, Math.min(280, spaceBelow));
        top = rect.bottom + gap;
      } else {
        maxH = Math.max(100, Math.min(280, spaceAbove));
        const usedH = Math.min(naturalH, maxH);
        top = Math.max(margin, rect.top - gap - usedH);
      }

      let left = rect.right - renderedWidth;
      if (panel.dir === "ltr") left = rect.left;
      if (left < margin) left = margin;
      if (left + renderedWidth > window.innerWidth - margin) {
        left = Math.max(margin, window.innerWidth - renderedWidth - margin);
      }

      panel.style.maxHeight = `${Math.round(maxH)}px`;
      panel.style.left = `${Math.round(left)}px`;
      panel.style.top = `${Math.round(top)}px`;
    }

    function closePanel(returnFocus = false) {
      if (panel.hidden) return;
      panel.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      trigger.removeAttribute("aria-activedescendant");
      clearActiveOverlay(closePanel);
      if (returnFocus) trigger.focus();
    }

    function openPanel() {
      if (select.disabled) return;
      registerActiveOverlay(closePanel);
      renderOptions();
      panel.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      positionPanel();
      if (activeIndex >= 0 && optionItems[activeIndex]) {
        optionItems[activeIndex].btn.scrollIntoView({ block: "nearest" });
      }
    }

    function selectOption(nativeIndex) {
      const changed = select.selectedIndex !== nativeIndex;
      select.selectedIndex = nativeIndex;
      syncTrigger();
      closePanel(true);
      if (changed) {
        select.dispatchEvent(new Event("input", { bubbles: true }));
        select.dispatchEvent(new Event("change", { bubbles: true }));
      }
    }

    function moveActive(step) {
      if (!optionItems.length) return;
      let idx = activeIndex;
      for (let tries = 0; tries < optionItems.length; tries += 1) {
        idx += step;
        if (idx < 0) idx = optionItems.length - 1;
        if (idx >= optionItems.length) idx = 0;
        if (!optionItems[idx].disabled) {
          setActive(idx, true);
          return;
        }
      }
    }

    trigger.addEventListener("click", (e) => {
      e.stopPropagation();
      if (panel.hidden) openPanel();
      else closePanel(false);
    });

    trigger.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        if (!panel.hidden) {
          e.preventDefault();
          e.stopPropagation();
          closePanel(true);
        }
        return;
      }
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (panel.hidden) openPanel();
        else moveActive(e.key === "ArrowDown" ? 1 : -1);
        return;
      }
      if (e.key === "Home" && !panel.hidden) {
        e.preventDefault();
        const first = optionItems.findIndex((i) => !i.disabled);
        if (first >= 0) setActive(first, true);
        return;
      }
      if (e.key === "End" && !panel.hidden) {
        e.preventDefault();
        for (let i = optionItems.length - 1; i >= 0; i -= 1) {
          if (!optionItems[i].disabled) {
            setActive(i, true);
            break;
          }
        }
        return;
      }
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (panel.hidden) {
          openPanel();
        } else if (activeIndex >= 0 && optionItems[activeIndex] && !optionItems[activeIndex].disabled) {
          selectOption(optionItems[activeIndex].optIndex);
        }
        return;
      }
      if (e.key === "Tab" && !panel.hidden) {
        closePanel(false);
        return;
      }
      if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        if (panel.hidden) openPanel();
        typeahead += e.key.toLowerCase();
        clearTimeout(typeaheadTimer);
        typeaheadTimer = setTimeout(() => {
          typeahead = "";
        }, 650);
        const matchIdx = optionItems.findIndex((i) => !i.disabled && i.text.startsWith(typeahead));
        if (matchIdx >= 0) setActive(matchIdx, true);
      }
    });

    select.addEventListener("change", syncTrigger);
    select.addEventListener("focus", () => {
      if (!select.disabled) trigger.focus();
    });
    select.addEventListener("invalid", () => {
      trigger.classList.add("is-invalid");
      trigger.setAttribute("aria-invalid", "true");
    });
    select.form?.addEventListener("reset", () => {
      setTimeout(syncTrigger, 0);
    });

    panel.addEventListener("click", (e) => e.stopPropagation());
    document.addEventListener("click", (e) => {
      if (!panel.hidden && !wrap.contains(e.target) && !panel.contains(e.target)) {
        closePanel(false);
      }
    });
    window.addEventListener("resize", positionPanel);
    window.addEventListener(
      "scroll",
      (e) => {
        if (!panel.hidden && !panel.contains(e.target)) positionPanel();
      },
      true
    );

    syncTrigger();
  }

  function enhanceAdminSelects(scope) {
    const root = scope || document;
    root
      .querySelectorAll(".mcms-admin-form select:not([multiple]), select.mcms-select:not([multiple])")
      .forEach(enhanceAdminSelect);
  }

  enhanceAdminSelects(document);

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }
})();
