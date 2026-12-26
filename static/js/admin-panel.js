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

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }
})();
