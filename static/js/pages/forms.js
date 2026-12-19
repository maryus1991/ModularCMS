/* ==========================================================================
   Basij Isfahan MPA — Forms & Surveys Portal Controller
   Filter by kind, multi-step studio, validation, file selection,
   tracking code generation, sessionStorage persistence, and <template>
   cloning for custom forms published from Admin Dashboard.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;
  var STORAGE_SUBMISSIONS = "basij-demo-submissions";
  var STORAGE_CUSTOM_FORMS = "basij-demo-forms";

  function initCustomFormsFromSession(grid) {
    if (!Core || !grid) return;
    var tpl = document.getElementById("tpl-custom-form-card");
    if (!tpl || !("content" in tpl)) return;

    var customForms = Core.readSessionJson(STORAGE_CUSTOM_FORMS, []);
    if (!Array.isArray(customForms) || !customForms.length) return;

    customForms.forEach(function (form) {
      var frag = tpl.content.cloneNode(true);
      var card = frag.querySelector("[data-form-card]");
      if (card) {
        card.setAttribute("data-kind", form.kind || "survey");
        card.setAttribute("data-custom-id", form.id || "");
      }
      var titleEl = frag.querySelector("[data-tpl-title]");
      if (titleEl) titleEl.textContent = form.title || "فرم جدید";
      var descEl = frag.querySelector("[data-tpl-desc]");
      if (descEl) descEl.textContent = form.description || "فرم ایجادشده در پنل مدیریت دمو";
      var kindEl = frag.querySelector("[data-tpl-kind]");
      if (kindEl) kindEl.textContent = form.kind === "registration" ? "ثبت‌نام" : "نظرسنجی";
      var countEl = frag.querySelector("[data-tpl-count]");
      if (countEl) {
        var cnt = Array.isArray(form.fields) ? form.fields.length : 0;
        countEl.textContent = Core.toPersianDigits(cnt) + " پرسش";
      }
      var btn = frag.querySelector("[data-open-custom-form]");
      if (btn) {
        btn.addEventListener("click", function () {
          openDynamicCustomForm(form);
        });
      }
      grid.appendChild(frag);
    });
  }

  function openDynamicCustomForm(form) {
    var indexView = document.getElementById("forms-index-view");
    var studioWrap = document.getElementById("forms-studio-view");
    var customPanel = document.getElementById("custom-form-studio");
    var fieldContainer = document.getElementById("custom-form-fields");
    var fieldTpl = document.getElementById("tpl-custom-field");
    var titleEl = document.getElementById("custom-form-title");
    var descEl = document.getElementById("custom-form-desc");
    var submitBtn = document.getElementById("custom-form-submit");
    var successBox = document.getElementById("custom-form-success");
    var formEl = document.getElementById("custom-form-el");
    var codeEl = document.getElementById("custom-tracking-code");
    if (!customPanel || !fieldContainer || !fieldTpl) return;

    document.querySelectorAll("[data-form-studio]").forEach(function (p) {
      p.hidden = true;
    });
    if (indexView) indexView.hidden = true;
    if (studioWrap) studioWrap.hidden = false;
    customPanel.hidden = false;
    if (successBox) successBox.hidden = true;
    if (formEl) formEl.hidden = false;

    if (titleEl) titleEl.textContent = form.title || "فرم جدید";
    if (descEl) descEl.textContent = form.description || "";

    while (fieldContainer.firstChild) {
      fieldContainer.removeChild(fieldContainer.firstChild);
    }

    (form.fields || []).forEach(function (f, idx) {
      var frag = fieldTpl.content.cloneNode(true);
      var label = frag.querySelector("label");
      var input = frag.querySelector("input");
      var inputId = "custom-q-" + idx;
      if (label) {
        label.setAttribute("for", inputId);
        label.textContent = f.label || "پرسش " + Core.toPersianDigits(idx + 1);
      }
      if (input) {
        input.id = inputId;
        input.name = f.label || inputId;
        input.required = Boolean(f.required);
        input.type = f.type === "phone" ? "tel" : f.type === "number" ? "number" : "text";
        input.placeholder = f.placeholder || "پاسخ خود را وارد کنید";
      }
      fieldContainer.appendChild(frag);
    });

    if (submitBtn && formEl) {
      formEl.onsubmit = function (e) {
        e.preventDefault();
        var answers = {};
        fieldContainer.querySelectorAll("input").forEach(function (inp) {
          answers[inp.name] = inp.value.trim();
        });
        var code = Core.generateTrackingCode("FRM");
        var list = Core.readSessionJson(STORAGE_SUBMISSIONS, []);
        list.unshift({
          id: "sub-" + Date.now(),
          formId: form.id,
          formTitle: form.title,
          applicant: answers["نام و نام خانوادگی"] || Object.values(answers)[0] || "کاربر مهمان",
          code: code,
          date: Core.formatJalaliDate(new Date().toISOString()),
          status: "بررسی‌نشده",
          answers: answers
        });
        Core.writeSessionJson(STORAGE_SUBMISSIONS, list);
        if (codeEl) codeEl.textContent = code;
        formEl.hidden = true;
        if (successBox) successBox.hidden = false;
        Core.showToast("پاسخ شما با موفقیت ثبت شد.");
      };
    }

    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function validateStep(stepEl) {
    var alertBox = stepEl.closest("[data-form-studio]").querySelector("[data-studio-alert]");
    var errors = [];
    stepEl.querySelectorAll("[data-field-group]").forEach(function (group) {
      var errEl = group.querySelector("[data-field-error]");
      if (errEl) {
        errEl.textContent = "";
        errEl.hidden = true;
      }
      var rule = group.getAttribute("data-validate") || "";
      var required = group.getAttribute("data-required") === "true";
      var controls = Array.prototype.slice.call(
        group.querySelectorAll("input, select, textarea")
      );
      var msg = "";

      var first = controls[0];
      if (!first) return;

      if (first.type === "radio") {
        var checkedRadio = controls.some(function (c) { return c.checked; });
        if (required && !checkedRadio) msg = "انتخاب یکی از گزینه‌ها الزامی است.";
      } else if (first.type === "checkbox") {
        var checkedBox = controls.some(function (c) { return c.checked; });
        if (required && !checkedBox) msg = "حداقل یک گزینه را انتخاب کنید.";
      } else if (first.type === "hidden" && group.hasAttribute("data-rating-group")) {
        if (required && !first.value) msg = "لطفاً امتیاز خود را انتخاب کنید.";
      } else if (first.type === "file") {
        if (required && (!first.files || !first.files.length)) {
          msg = "بارگذاری فایل الزامی است.";
        }
      } else {
        var val = first.value.trim();
        if (required && !val) {
          msg = "تکمیل این فیلد الزامی است.";
        } else if (val && rule === "phone" && Core && !Core.validateIranianPhone(val)) {
          msg = "شماره همراه باید ۱۱ رقم و با ۰۹ شروع شود.";
        } else if (val && rule === "studentId" && Core && !Core.validateStudentId(val)) {
          msg = "شماره دانشجویی باید بین ۷ تا ۱۲ رقم باشد.";
        }
      }

      if (msg) {
        errors.push(msg);
        if (errEl) {
          errEl.textContent = msg;
          errEl.hidden = false;
        }
        first.classList.add("is-error");
      } else {
        first.classList.remove("is-error");
      }
    });

    if (alertBox) {
      if (errors.length) {
        alertBox.textContent =
          "لطفاً " + (Core ? Core.toPersianDigits(errors.length) : errors.length) +
          " مورد مشخص‌شده را اصلاح کنید.";
        alertBox.hidden = false;
      } else {
        alertBox.hidden = true;
      }
    }
    return errors.length === 0;
  }

  function bindStudio(studio) {
    var form = studio.querySelector("form");
    var steps = Array.prototype.slice.call(studio.querySelectorAll("[data-step]"));
    var progressFill = studio.querySelector("[data-progress-fill]");
    var stepLabel = studio.querySelector("[data-step-label]");
    var pctLabel = studio.querySelector("[data-pct-label]");
    var nextBtns = studio.querySelectorAll("[data-step-next]");
    var prevBtns = studio.querySelectorAll("[data-step-prev]");
    var successBox = studio.querySelector("[data-studio-success]");
    var trackingEl = studio.querySelector("[data-tracking-code]");
    var currentStep = 0;

    function updateStepView() {
      steps.forEach(function (s, idx) {
        s.hidden = idx !== currentStep;
      });
      var pct = Math.round(((currentStep + 1) / Math.max(1, steps.length)) * 100);
      if (progressFill) progressFill.style.width = pct + "%";
      if (stepLabel && Core) {
        stepLabel.textContent =
          "گام " + Core.toPersianDigits(currentStep + 1) +
          " از " + Core.toPersianDigits(steps.length);
      }
      if (pctLabel && Core) {
        pctLabel.textContent = Core.toPersianDigits(pct) + "٪";
      }
    }

    /* Rating Buttons */
    studio.querySelectorAll("[data-rating-group]").forEach(function (group) {
      var hiddenInput = group.querySelector("input[type='hidden']");
      var buttons = Array.prototype.slice.call(group.querySelectorAll("[data-rating-val]"));
      buttons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var val = btn.getAttribute("data-rating-val") || "";
          if (hiddenInput) hiddenInput.value = val;
          buttons.forEach(function (b) {
            b.classList.toggle("is-selected", b === btn);
          });
        });
      });
    });

    /* File Input Display */
    studio.querySelectorAll("input[type='file']").forEach(function (input) {
      input.addEventListener("change", function () {
        var box = input.closest(".file-drop");
        var nameEl = box ? box.querySelector("[data-file-name]") : null;
        if (nameEl) {
          nameEl.textContent =
            input.files && input.files.length
              ? "فایل انتخاب‌شده: " + input.files[0].name
              : "هنوز فایلی انتخاب نشده است";
        }
      });
    });

    nextBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (validateStep(steps[currentStep])) {
          currentStep = Math.min(steps.length - 1, currentStep + 1);
          updateStepView();
          window.scrollTo({ top: 120, behavior: "smooth" });
        }
      });
    });

    prevBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentStep = Math.max(0, currentStep - 1);
        updateStepView();
      });
    });

    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        if (!validateStep(steps[currentStep])) return;

        var data = new FormData(form);
        var answers = {};
        data.forEach(function (v, k) {
          if (v instanceof File) {
            answers[k] = v.name || "بدون فایل";
          } else if (answers[k]) {
            answers[k] = answers[k] + "، " + String(v);
          } else {
            answers[k] = String(v);
          }
        });

        var prefix = studio.getAttribute("data-form-prefix") || "BSJ";
        var code = Core ? Core.generateTrackingCode(prefix) : prefix + "-100420";
        if (trackingEl) trackingEl.textContent = code;

        if (Core) {
          var existing = Core.readSessionJson(STORAGE_SUBMISSIONS, []);
          existing.unshift({
            id: "sub-" + Date.now(),
            formId: studio.getAttribute("data-form-studio"),
            formTitle: studio.getAttribute("data-form-title") || "فرم ثبت‌نام",
            applicant: answers["fullName"] || answers["name"] || "دانشجوی شرکت‌کننده",
            code: code,
            date: Core.formatJalaliDate(new Date().toISOString()),
            status: "بررسی‌نشده",
            answers: answers
          });
          Core.writeSessionJson(STORAGE_SUBMISSIONS, existing);
          Core.showToast("اطلاعات شما با موفقیت ثبت شد. کد رهگیری: " + code);
        }

        form.hidden = true;
        if (successBox) successBox.hidden = false;
        window.scrollTo({ top: 120, behavior: "smooth" });
      });
    }

    updateStepView();
  }

  function initFormsPortal() {
    var indexView = document.getElementById("forms-index-view");
    var studioView = document.getElementById("forms-studio-view");
    var grid = document.getElementById("portal-forms-grid");
    var filterTabs = Array.prototype.slice.call(document.querySelectorAll("[data-forms-filter]"));
    var studios = Array.prototype.slice.call(document.querySelectorAll("[data-form-studio]"));

    initCustomFormsFromSession(grid);

    function applyFilter(kind) {
      filterTabs.forEach(function (t) {
        t.classList.toggle("is-active", t.getAttribute("data-forms-filter") === kind);
      });
      if (!grid) return;
      grid.querySelectorAll("[data-form-card]").forEach(function (card) {
        var cKind = card.getAttribute("data-kind") || "";
        card.hidden = !(kind === "all" || cKind === kind);
      });
    }

    function openStudio(formId) {
      var target = studios.find(function (s) {
        return s.getAttribute("data-form-studio") === formId;
      });
      if (!target) return;
      if (indexView) indexView.hidden = true;
      if (studioView) studioView.hidden = false;
      studios.forEach(function (s) {
        s.hidden = s !== target;
      });
      var custom = document.getElementById("custom-form-studio");
      if (custom) custom.hidden = true;
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    function backToIndex() {
      if (studioView) studioView.hidden = true;
      if (indexView) indexView.hidden = false;
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    filterTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        applyFilter(tab.getAttribute("data-forms-filter") || "all");
      });
    });

    document.querySelectorAll("[data-open-form]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        openStudio(btn.getAttribute("data-open-form"));
      });
    });

    document.querySelectorAll("[data-back-forms]").forEach(function (btn) {
      btn.addEventListener("click", backToIndex);
    });

    studios.forEach(bindStudio);

    var params = new URLSearchParams(window.location.search);
    var filterParam = params.get("filter");
    if (filterParam) applyFilter(filterParam);
    var formParam = params.get("form");
    if (formParam) openStudio(formParam);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initFormsPortal);
  } else {
    initFormsPortal();
  }
})();
