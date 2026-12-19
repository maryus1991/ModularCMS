/* ==========================================================================
   Basij Isfahan MPA — Admin Dashboard Controller (Demo Environment)
   Login gate, sidebar tabs, mobile drawer, SVG chart tooltip, CRUD tables
   via <template> cloning, Form Builder, Submissions drawer & CSV export.
   ZERO innerHTML / NO HTML generation in JS.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;
  var STORAGE_AUTH = "basij-demo-admin-auth";
  var STORAGE_SUBMISSIONS = "basij-demo-submissions";
  var STORAGE_CUSTOM_FORMS = "basij-demo-forms";

  function initAdminDashboard() {
    var loginWrap = document.getElementById("admin-login-screen");
    var loginForm = document.getElementById("admin-login-form");
    var shell = document.getElementById("admin-shell");
    var logoutBtns = document.querySelectorAll("[data-admin-logout]");
    if (!shell) return;

    function setAuthenticated(ok) {
      if (loginWrap) loginWrap.hidden = ok;
      shell.hidden = !ok;
      try {
        if (ok) window.sessionStorage.setItem(STORAGE_AUTH, "1");
        else window.sessionStorage.removeItem(STORAGE_AUTH);
      } catch (_e) {
        // ignore storage errors
      }
    }

    var wasAuth = false;
    try {
      wasAuth = window.sessionStorage.getItem(STORAGE_AUTH) === "1";
    } catch (_e) {
      wasAuth = false;
    }
    setAuthenticated(wasAuth);

    if (loginForm) {
      loginForm.addEventListener("submit", function (e) {
        e.preventDefault();
        setAuthenticated(true);
        if (Core) Core.showToast("ورود دمو به پیشخوان مدیریت انجام شد.");
      });
    }

    logoutBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setAuthenticated(false);
      });
    });

    /* Sidebar Tabs & Mobile Drawer */
    var navBtns = Array.prototype.slice.call(document.querySelectorAll("[data-admin-tab]"));
    var sections = Array.prototype.slice.call(document.querySelectorAll("[data-admin-section]"));
    var pageTitle = document.getElementById("admin-topbar-title");
    var mobileDrawer = document.getElementById("admin-mobile-drawer");
    var mobileMenuBtn = document.getElementById("admin-mobile-menu-btn");

    function switchSection(name, label) {
      navBtns.forEach(function (b) {
        b.classList.toggle("is-active", b.getAttribute("data-admin-tab") === name);
      });
      sections.forEach(function (s) {
        s.classList.toggle("is-active", s.getAttribute("data-admin-section") === name);
      });
      if (pageTitle && label) pageTitle.textContent = label;
      if (mobileDrawer) mobileDrawer.classList.remove("is-open");
    }

    navBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        switchSection(
          btn.getAttribute("data-admin-tab") || "overview",
          btn.getAttribute("data-tab-label") || btn.textContent.trim()
        );
      });
    });

    if (mobileMenuBtn && mobileDrawer) {
      mobileMenuBtn.addEventListener("click", function () {
        mobileDrawer.classList.toggle("is-open");
      });
      mobileDrawer.addEventListener("click", function (e) {
        if (e.target === mobileDrawer) mobileDrawer.classList.remove("is-open");
      });
    }

    /* Interactive Weekly Activity SVG Chart Tooltip */
    var tooltip = document.getElementById("chart-tooltip");
    document.querySelectorAll(".chart-bar").forEach(function (bar) {
      bar.addEventListener("pointerenter", function () {
        if (!tooltip) return;
        var day = bar.getAttribute("data-day") || "";
        var val = bar.getAttribute("data-val") || "";
        tooltip.textContent = day + ": " + val + " ثبت‌نام";
        tooltip.classList.add("is-visible");
      });
      bar.addEventListener("pointermove", function (e) {
        if (!tooltip) return;
        var wrap = bar.closest(".chart-svg-wrap");
        if (!wrap) return;
        var rect = wrap.getBoundingClientRect();
        var x = Math.min(rect.width - 130, Math.max(8, e.clientX - rect.left - 48));
        var y = Math.max(0, e.clientY - rect.top - 42);
        tooltip.style.transform = "translate3d(" + x.toFixed(0) + "px," + y.toFixed(0) + "px,0)";
      });
      bar.addEventListener("pointerleave", function () {
        if (tooltip) tooltip.classList.remove("is-visible");
      });
    });

    /* Delete row helper for pre-rendered & added rows */
    document.addEventListener("click", function (e) {
      var delBtn = e.target.closest("[data-delete-row]");
      if (delBtn) {
        var row = delBtn.closest("tr");
        if (row) {
          row.remove();
          if (Core) Core.showToast("ردیف از جدول نمایشی حذف شد.");
        }
      }
    });

    /* News Create Modal */
    var newsForm = document.getElementById("admin-news-form");
    var newsTbody = document.getElementById("admin-news-tbody");
    var newsTpl = document.getElementById("tpl-news-row");
    var openNewsBtn = document.getElementById("btn-open-news-modal");

    if (openNewsBtn) {
      openNewsBtn.addEventListener("click", function () {
        if (Core) Core.openModal("admin-news-modal");
      });
    }

    if (newsForm && newsTbody && newsTpl) {
      newsForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var title = document.getElementById("news-input-title").value.trim();
        var category = document.getElementById("news-input-cat").value;
        var deputy = document.getElementById("news-input-deputy").value;
        if (!title) return;

        var frag = newsTpl.content.cloneNode(true);
        frag.querySelector("[data-tpl-title]").textContent = title;
        frag.querySelector("[data-tpl-cat]").textContent = category;
        frag.querySelector("[data-tpl-deputy]").textContent = deputy;
        frag.querySelector("[data-tpl-date]").textContent = Core
          ? Core.formatJalaliDate(new Date().toISOString())
          : "امروز";
        newsTbody.prepend(frag);
        newsForm.reset();
        if (Core) {
          Core.closeModal("admin-news-modal");
          Core.showToast("خبر جدید به جدول پیشخوان اضافه شد.");
        }
      });
    }

    /* Course Add Form */
    var courseForm = document.getElementById("admin-course-form");
    var courseTbody = document.getElementById("admin-courses-tbody");
    var courseTpl = document.getElementById("tpl-course-row");

    if (courseForm && courseTbody && courseTpl) {
      courseForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var title = document.getElementById("course-input-title").value.trim();
        var deputy = document.getElementById("course-input-deputy").value;
        var cap = document.getElementById("course-input-cap").value || "60";
        if (!title) return;

        var frag = courseTpl.content.cloneNode(true);
        frag.querySelector("[data-tpl-title]").textContent = title;
        frag.querySelector("[data-tpl-deputy]").textContent = deputy;
        frag.querySelector("[data-tpl-cap]").textContent = Core
          ? Core.toPersianDigits(cap) + " نفر"
          : cap;
        courseTbody.prepend(frag);
        courseForm.reset();
        if (Core) Core.showToast("دوره جدید ثبت شد.");
      });
    }

    /* Martyr Add Form */
    var martyrForm = document.getElementById("admin-martyr-form");
    var martyrTbody = document.getElementById("admin-martyrs-tbody");
    var martyrTpl = document.getElementById("tpl-martyr-row");

    if (martyrForm && martyrTbody && martyrTpl) {
      martyrForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var name = document.getElementById("martyr-input-name").value.trim();
        var unit = document.getElementById("martyr-input-unit").value.trim() || "دانشگاه اصفهان";
        var year = document.getElementById("martyr-input-year").value.trim() || "۱۴۰۴";
        if (!name) return;

        var frag = martyrTpl.content.cloneNode(true);
        frag.querySelector("[data-tpl-name]").textContent = name;
        frag.querySelector("[data-tpl-unit]").textContent = unit;
        frag.querySelector("[data-tpl-year]").textContent = Core
          ? Core.toPersianDigits(year)
          : year;
        martyrTbody.prepend(frag);
        martyrForm.reset();
        if (Core) Core.showToast("نام شهید به فهرست کنگره اضافه شد.");
      });
    }

    /* Memorial Add Form */
    var memorialForm = document.getElementById("admin-memorial-form");
    var memorialTbody = document.getElementById("admin-memorials-tbody");
    var memorialTpl = document.getElementById("tpl-memorial-row");

    if (memorialForm && memorialTbody && memorialTpl) {
      memorialForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var title = document.getElementById("memorial-input-title").value.trim();
        var place = document.getElementById("memorial-input-place").value.trim() || "تالار شریعتی";
        if (!title) return;

        var frag = memorialTpl.content.cloneNode(true);
        frag.querySelector("[data-tpl-title]").textContent = title;
        frag.querySelector("[data-tpl-place]").textContent = place;
        memorialTbody.prepend(frag);
        memorialForm.reset();
        if (Core) Core.showToast("یادواره جدید ثبت شد.");
      });
    }

    /* Dynamic Form Builder */
    var builderFields = [
      { label: "نام و نام خانوادگی", type: "text", required: true },
      { label: "شماره تماس", type: "phone", required: true }
    ];
    var builderList = document.getElementById("builder-fields-list");
    var builderRowTpl = document.getElementById("tpl-builder-field");
    var addFieldBtn = document.getElementById("builder-add-field");
    var publishFormBtn = document.getElementById("builder-publish-form");

    function renderBuilderFields() {
      if (!builderList || !builderRowTpl) return;
      while (builderList.firstChild) builderList.removeChild(builderList.firstChild);

      builderFields.forEach(function (f, idx) {
        var frag = builderRowTpl.content.cloneNode(true);
        frag.querySelector("[data-tpl-label]").textContent = f.label;
        var typeText = f.type === "phone" ? "شماره تماس" : f.type === "number" ? "عدد" : "متن کوتاه";
        frag.querySelector("[data-tpl-meta]").textContent =
          typeText + (f.required ? " • الزامی" : " • اختیاری");

        var upBtn = frag.querySelector("[data-move-up]");
        var downBtn = frag.querySelector("[data-move-down]");
        var remBtn = frag.querySelector("[data-remove-field]");

        if (upBtn) {
          upBtn.disabled = idx === 0;
          upBtn.addEventListener("click", function () {
            if (idx === 0) return;
            var tmp = builderFields[idx - 1];
            builderFields[idx - 1] = builderFields[idx];
            builderFields[idx] = tmp;
            renderBuilderFields();
          });
        }
        if (downBtn) {
          downBtn.disabled = idx === builderFields.length - 1;
          downBtn.addEventListener("click", function () {
            if (idx === builderFields.length - 1) return;
            var tmp = builderFields[idx + 1];
            builderFields[idx + 1] = builderFields[idx];
            builderFields[idx] = tmp;
            renderBuilderFields();
          });
        }
        if (remBtn) {
          remBtn.addEventListener("click", function () {
            builderFields.splice(idx, 1);
            renderBuilderFields();
          });
        }
        builderList.appendChild(frag);
      });
    }

    if (addFieldBtn) {
      addFieldBtn.addEventListener("click", function () {
        var lblInput = document.getElementById("builder-field-label");
        var typeSelect = document.getElementById("builder-field-type");
        var reqCheck = document.getElementById("builder-field-req");
        var lbl = lblInput ? lblInput.value.trim() : "";
        if (!lbl) {
          if (Core) Core.showToast("عنوان پرسش را وارد کنید.");
          return;
        }
        builderFields.push({
          label: lbl,
          type: typeSelect ? typeSelect.value : "text",
          required: reqCheck ? reqCheck.checked : false
        });
        if (lblInput) lblInput.value = "";
        renderBuilderFields();
      });
    }

    if (publishFormBtn) {
      publishFormBtn.addEventListener("click", function () {
        var titleEl = document.getElementById("builder-form-title");
        var descEl = document.getElementById("builder-form-desc");
        var kindEl = document.getElementById("builder-form-kind");
        var title = titleEl ? titleEl.value.trim() : "";
        if (!title) {
          if (Core) Core.showToast("عنوان فرم را وارد کنید.");
          return;
        }
        var created = {
          id: "custom-" + Date.now(),
          title: title,
          description: descEl ? descEl.value.trim() : "",
          kind: kindEl ? kindEl.value : "survey",
          fields: builderFields.slice()
        };
        if (Core) {
          var existing = Core.readSessionJson(STORAGE_CUSTOM_FORMS, []);
          existing.unshift(created);
          Core.writeSessionJson(STORAGE_CUSTOM_FORMS, existing);
          Core.showToast("فرم در پورتال فرم‌ها منتشر شد (نشست جاری).");
        }
        if (titleEl) titleEl.value = "";
        if (descEl) descEl.value = "";
      });
    }

    renderBuilderFields();

    /* Submissions Table, Session Sync, Drawer & CSV Export */
    var subTbody = document.getElementById("admin-submissions-tbody");
    var subTpl = document.getElementById("tpl-submission-row");
    var subFilter = document.getElementById("submissions-filter-select");
    var drawer = document.getElementById("submission-drawer");
    var drawerClose = document.getElementById("drawer-close-btn");
    var drawerApplicant = document.getElementById("drawer-applicant");
    var drawerForm = document.getElementById("drawer-form-title");
    var drawerCode = document.getElementById("drawer-tracking-code");
    var drawerStatus = document.getElementById("drawer-status-badge");
    var drawerToggleBtn = document.getElementById("drawer-toggle-status");
    var drawerKvList = document.getElementById("drawer-kv-list");
    var drawerKvTpl = document.getElementById("tpl-drawer-kv");
    var csvBtn = document.getElementById("btn-export-csv");
    var activeDrawerRow = null;

    function openSubmissionDrawer(row) {
      activeDrawerRow = row;
      if (drawerApplicant) drawerApplicant.textContent = row.getAttribute("data-applicant") || "";
      if (drawerForm) drawerForm.textContent = row.getAttribute("data-form") || "";
      if (drawerCode) drawerCode.textContent = row.getAttribute("data-code") || "";
      if (drawerStatus) drawerStatus.textContent = row.getAttribute("data-status") || "بررسی‌نشده";

      if (drawerKvList && drawerKvTpl) {
        while (drawerKvList.firstChild) drawerKvList.removeChild(drawerKvList.firstChild);
        var rawAnswers = row.getAttribute("data-answers") || "{}";
        var parsed = {};
        try { parsed = JSON.parse(rawAnswers); } catch (_e) { parsed = {}; }
        Object.keys(parsed).forEach(function (k) {
          var frag = drawerKvTpl.content.cloneNode(true);
          frag.querySelector("[data-tpl-k]").textContent = k;
          frag.querySelector("[data-tpl-v]").textContent = String(parsed[k]);
          drawerKvList.appendChild(frag);
        });
      }

      if (drawer) {
        drawer.classList.add("is-open");
        drawer.setAttribute("aria-hidden", "false");
      }
    }

    function appendSessionSubmissions() {
      if (!Core || !subTbody || !subTpl) return;
      var saved = Core.readSessionJson(STORAGE_SUBMISSIONS, []);
      if (!Array.isArray(saved) || !saved.length) return;
      saved.forEach(function (item) {
        var frag = subTpl.content.cloneNode(true);
        var tr = frag.querySelector("tr");
        if (tr) {
          tr.setAttribute("data-applicant", item.applicant || "دانشجو");
          tr.setAttribute("data-form", item.formTitle || "");
          tr.setAttribute("data-code", item.code || "");
          tr.setAttribute("data-status", item.status || "بررسی‌نشده");
          tr.setAttribute("data-answers", JSON.stringify(item.answers || {}));
        }
        frag.querySelector("[data-tpl-applicant]").textContent = item.applicant || "دانشجو";
        frag.querySelector("[data-tpl-form]").textContent = item.formTitle || "";
        frag.querySelector("[data-tpl-code]").textContent = item.code || "";
        frag.querySelector("[data-tpl-date]").textContent = item.date || "امروز";
        frag.querySelector("[data-tpl-status]").textContent = item.status || "بررسی‌نشده";
        subTbody.prepend(frag);
      });
    }

    appendSessionSubmissions();

    if (subTbody) {
      subTbody.addEventListener("click", function (e) {
        var viewBtn = e.target.closest("[data-view-submission]");
        if (viewBtn) {
          var row = viewBtn.closest("tr");
          if (row) openSubmissionDrawer(row);
        }
      });
    }

    if (drawerClose && drawer) {
      drawerClose.addEventListener("click", function () {
        drawer.classList.remove("is-open");
        drawer.setAttribute("aria-hidden", "true");
      });
      drawer.addEventListener("click", function (e) {
        if (e.target === drawer) {
          drawer.classList.remove("is-open");
          drawer.setAttribute("aria-hidden", "true");
        }
      });
    }

    if (drawerToggleBtn) {
      drawerToggleBtn.addEventListener("click", function () {
        if (!activeDrawerRow) return;
        var current = activeDrawerRow.getAttribute("data-status") || "بررسی‌نشده";
        var next = current === "بررسی‌شده" ? "بررسی‌نشده" : "بررسی‌شده";
        activeDrawerRow.setAttribute("data-status", next);
        var badge = activeDrawerRow.querySelector("[data-status-badge]");
        if (badge) {
          badge.textContent = next;
          badge.classList.toggle("badge--emerald", next === "بررسی‌شده");
          badge.classList.toggle("badge--gold", next !== "بررسی‌شده");
        }
        if (drawerStatus) drawerStatus.textContent = next;
        if (Core) Core.showToast("وضعیت پرونده به «" + next + "» تغییر یافت.");
      });
    }

    if (subFilter && subTbody) {
      subFilter.addEventListener("change", function () {
        var val = subFilter.value;
        subTbody.querySelectorAll("tr").forEach(function (tr) {
          var formTitle = tr.getAttribute("data-form") || "";
          tr.hidden = !(val === "all" || formTitle.indexOf(val) !== -1);
        });
      });
    }

    if (csvBtn && subTbody && Core) {
      csvBtn.addEventListener("click", function () {
        var rows = [];
        subTbody.querySelectorAll("tr").forEach(function (tr) {
          if (tr.hidden) return;
          rows.push([
            tr.getAttribute("data-applicant") || "",
            tr.getAttribute("data-form") || "",
            tr.getAttribute("data-code") || "",
            tr.getAttribute("data-status") || ""
          ]);
        });
        var csv = Core.buildCsvDocument(
          ["متقاضی", "فرم", "کد رهگیری", "وضعیت"],
          rows
        );
        var blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = "basij-submissions.csv";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        Core.showToast("فایل CSV با رمزنگاری UTF-8 دانلود شد.");
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAdminDashboard);
  } else {
    initAdminDashboard();
  }
})();
