(() => {
  function FormsPortalView({
    forms,
    deputies,
    initialFormId,
    initialFilter = "all",
    onNavigate,
    onSubmitForm,
  }) {
    const selectedFormId = initial("page", "selectedFormId", initialFormId ?? null);
    const setSelectedFormId = change("page", "selectedFormId");
    const filterKind = initial("page", "filterKind", initialFilter);
    const setFilterKind = change("page", "filterKind");
    const stepIdx = initial("page", "stepIdx", 0);
    const setStepIdx = change("page", "stepIdx");
    const direction = initial("page", "direction", 1);
    const setDirection = change("page", "direction");
    const answers = initial("page", "answers", {});
    const setAnswers = change("page", "answers");
    const errors = initial("page", "errors", {});
    const setErrors = change("page", "errors");
    const submittedCode = initial("page", "submittedCode", null);
    const setSubmittedCode = change("page", "submittedCode");

    const activeForm = (() => forms.find((f) => f.id === selectedFormId) ?? null)();
    const stepGroups = (() => (activeForm ? groupFieldsByStep(activeForm.fields) : []))();
    const visibleForms = (() => {
      return forms.filter((f) => (filterKind === "all" ? true : f.kind === filterKind));
    })();
    const openForm = (form) => {
      const status = computePortalFormStatus(form);
      if (status !== "باز") return;
      selectForm(form.id);
      setSelectedFormId(form.id);
      setStepIdx(0);
      setDirection(1);
      setAnswers({});
      setErrors({});
      setSubmittedCode(null);
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    const setAnswerValue = (fieldId, value) => {
      setAnswers((prev) => ({ ...prev, [fieldId]: value }));
      if (errors[fieldId]) {
        setErrors((prev) => {
          const next = { ...prev };
          delete next[fieldId];
          return next;
        });
      }
    };
    const toggleMultiOption = (fieldId, option) => {
      const current = Array.isArray(answers[fieldId]) ? answers[fieldId] : [];
      const next = current.includes(option) ? current.filter((v) => v !== option) : [...current, option];
      setAnswerValue(fieldId, next);
    };
    const handleNextOrSubmit = () => {
      if (!activeForm || computePortalFormStatus(activeForm) !== "باز") return;
      const currentFields = stepGroups[stepIdx] ?? [];
      const stepErrors = validateFormStepFields(currentFields, answers);
      if (Object.keys(stepErrors).length > 0) {
        setErrors(stepErrors);
        return;
      }
      if (stepIdx < stepGroups.length - 1) {
        setDirection(1);
        setStepIdx((s) => s + 1);
        return;
      }
      const code = generateTrackingCode();
      const respondentLabel = activeForm.anonymous
        ? "پاسخ‌دهنده بدون نام"
        : String(answers.fullName || "ثبت‌نامی جدید");
      const campus = String(answers.campus || "تعیین‌نشده");
      onSubmitForm({
        formId: activeForm.id,
        trackingCode: code,
        respondentLabel,
        campus,
        answers: canonicalAnswers(answers),
      });
      setSubmittedCode(code);
      setAnswers({});
    };
    const handleBackStep = () => {
      if (stepIdx === 0) return;
      setDirection(-1);
      setStepIdx((s) => s - 1);
    };
    const renderField = (field) => {
      const val = answers[field.id];
      const error = errors[field.id];
      return cloneBlock(
        "tpl-forms-portal-field",
        [{ identity: field.id }, { for: `field-${field.id}` }],
        [
          field.label,
          field.required && cloneBlock("tpl-forms-portal-required"),
          !field.required && cloneBlock("tpl-forms-portal-optional"),
          field.type === "text" &&
            cloneBlock("tpl-forms-portal-text", [
              {
                id: `field-${field.id}`,
                value: String(val ?? ""),
                onChange: (e) => setAnswerValue(field.id, e.target.value),
                placeholder: field.placeholder ?? "پاسخ خود را بنویسید...",
                class: `obsidian-input h-12 w-full rounded-xl px-4 text-[14.5px] ${error ? "!border-[#F87171]" : ""}`,
              },
            ]),
          field.type === "textarea" &&
            cloneBlock("tpl-forms-portal-textarea", [
              {
                id: `field-${field.id}`,
                value: String(val ?? ""),
                onChange: (e) => setAnswerValue(field.id, e.target.value),
                placeholder: field.placeholder ?? "توضیحات خود را وارد کنید...",
                class: `obsidian-input w-full rounded-xl p-4 text-[14.5px] leading-[1.85] ${error ? "!border-[#F87171]" : ""}`,
              },
            ]),
          field.type === "single" &&
            cloneBlock(
              "tpl-forms-portal-single",
              [{ "aria-label": field.label }],
              [
                (field.options ?? []).map((opt) => {
                  const selected = val === opt;
                  return cloneBlock(
                    "tpl-forms-portal-radio",
                    [
                      {
                        identity: opt,
                        "aria-checked": selected,
                        onClick: () => setAnswerValue(field.id, opt),
                        class: `flex items-center justify-between gap-3 rounded-xl border px-4 py-3.5 text-right text-[13.5px] font-semibold transition-all duration-200 hover:-translate-y-0.5 ${selected ? "border-[#7C82F8] bg-[linear-gradient(135deg,rgba(59,59,133,0.9)_0%,rgba(35,101,53,0.85)_100%)] text-white shadow-[0_14px_30px_-14px_rgba(59,59,133,0.65)]" : "border-white/12 bg-white/[0.05] text-slate-200 hover:border-white/30 hover:bg-white/[0.09] hover:text-white"}`,
                      },
                      {
                        class: `flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${selected ? "border-white bg-white text-[#3B3B85]" : "border-white/30"}`,
                      },
                    ],
                    [opt, selected && Check({ className: "h-3 w-3 stroke-[3]" })],
                  );
                }),
              ],
            ),
          field.type === "multi" &&
            cloneBlock(
              "tpl-forms-portal-multi",
              [{ "aria-label": field.label }],
              [
                (field.options ?? []).map((opt) => {
                  const selected = Array.isArray(val) && val.includes(opt);
                  return cloneBlock(
                    "tpl-forms-portal-checkbox",
                    [
                      {
                        identity: opt,
                        "aria-checked": selected,
                        onClick: () => toggleMultiOption(field.id, opt),
                        class: `flex items-center justify-between gap-3 rounded-xl border px-4 py-3.5 text-right text-[13.5px] font-semibold transition-all duration-200 hover:-translate-y-0.5 ${selected ? "border-[#34D399] bg-[linear-gradient(135deg,rgba(35,101,53,0.9)_0%,rgba(59,59,133,0.85)_100%)] text-white shadow-[0_14px_30px_-14px_rgba(35,101,53,0.6)]" : "border-white/12 bg-white/[0.05] text-slate-200 hover:border-white/30 hover:bg-white/[0.09] hover:text-white"}`,
                      },
                      {
                        class: `flex h-5 w-5 shrink-0 items-center justify-center rounded-md border ${selected ? "border-white bg-white text-[#236535]" : "border-white/30"}`,
                      },
                    ],
                    [opt, selected && Check({ className: "h-3 w-3 stroke-[3]" })],
                  );
                }),
              ],
            ),
          field.type === "rating" &&
            cloneBlock(
              "tpl-forms-portal-rating",
              [{ "aria-label": field.label }],
              [
                [1, 2, 3, 4, 5].map((num) => {
                  const selected = val === num;
                  return cloneBlock(
                    "tpl-forms-portal-score",
                    [
                      {
                        identity: num,
                        "aria-checked": selected,
                        onClick: () => setAnswerValue(field.id, num),
                        class: `flex h-12 flex-1 items-center justify-center rounded-xl border text-[15px] font-extrabold tabular-nums transition-all ${selected ? "border-[#7C82F8] bg-[linear-gradient(135deg,#3B3B85,#236535)] text-white shadow-md -translate-y-0.5" : "border-white/12 bg-white/[0.05] text-slate-200 hover:border-white/35 hover:text-white"}`,
                      },
                    ],
                    [toPersianDigits(num)],
                  );
                }),
              ],
            ),
          field.type === "file" &&
            cloneBlock(
              "tpl-forms-portal-attachment",
              [
                { for: `field-${field.id}` },
                {
                  id: `field-${field.id}`,
                  onChange: (e) => {
                    const file = e.target.files?.[0];
                    if (file) setAnswerValue(field.id, file.name);
                  },
                },
              ],
              [
                FileUp({ className: "h-6 w-6 text-[#7C82F8]" }),
                val ? `فایل انتخاب‌شده: ${String(val)}` : "برای انتخاب فایل کلیک کنید (حالت نمایشی)",
              ],
            ),
          error && cloneBlock("tpl-forms-portal-error", [], [error]),
        ],
      );
    };
    const progressPct = stepGroups.length > 0 ? Math.round(((stepIdx + 1) / stepGroups.length) * 100) : 0;
    return cloneBlock(
      "tpl-forms-portal-portal",
      [],
      [
        !activeForm
          ? /* PORTAL INDEX */
            cloneBlock(
              "tpl-forms-portal-catalog",
              [],
              [
                Lock({ className: "h-3.5 w-3.5" }),
                [
                  { id: "all", label: "همه" },
                  { id: "registration", label: "ثبت‌نام دوره و اردو" },
                  { id: "survey", label: "پرسشنامه و نظرسنجی" },
                ].map((tab) => {
                  const active = filterKind === tab.id;
                  return cloneBlock(
                    "tpl-forms-portal-filter",
                    [
                      {
                        identity: tab.id,
                        onClick: () => setFilterKind(tab.id),
                        class: `relative rounded-lg px-4 py-2 text-[12.5px] font-semibold transition-colors whitespace-nowrap ${active ? "text-white" : "text-slate-300 hover:text-white"}`,
                      },
                    ],
                    [active && cloneBlock("tpl-forms-portal-highlight"), tab.label],
                  );
                }),
                visibleForms.map((form) => {
                  const status = computePortalFormStatus(form);
                  const dep = deputies.find((d) => d.slug === form.deputySlug);
                  const isOpen = status === "باز";
                  return cloneBlock(
                    "tpl-forms-portal-card",
                    [
                      {
                        identity: form.id,
                        class: `border-beam-card liquid-glass-card flex h-full flex-col rounded-2xl p-4 sm:p-6 transition-all duration-200 ${isOpen ? "hover:-translate-y-1 hover:border-white/25 hover:bg-white/[0.07]" : "opacity-65"}`,
                      },
                      {
                        class: `font-bold ${status === "باز" ? "text-[#34D399]" : status === "به‌زودی" ? "text-[#7C82F8]" : "text-slate-400"}`,
                      },
                      {
                        disabled: !isOpen,
                        onClick: () => openForm(form),
                        class: `inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl text-[13px] font-bold transition-colors ${isOpen ? "bg-[linear-gradient(135deg,#3B3B85,#236535)] text-white hover:brightness-110" : "border border-white/10 bg-white/[0.04] text-slate-400 cursor-not-allowed"}`,
                      },
                    ],
                    [
                      status,
                      form.kind === "survey" ? "پرسشنامه" : "ثبت‌نام",
                      form.title,
                      form.subtitle,
                      dep?.shortName,
                      Clock({ className: "h-3 w-3" }),
                      toPersianDigits(form.estimatedMinutes),
                      isOpen
                        ? form.kind === "survey"
                          ? "شروع پرسشنامه"
                          : "تکمیل فرم ثبت‌نام"
                        : status === "به‌زودی"
                          ? "به‌زودی فعال می‌شود"
                          : "مهلت به پایان رسیده",
                      isOpen && ArrowLeft({ className: "h-4 w-4" }),
                      isOpen &&
                        cloneBlock(
                          "tpl-forms-portal-status",
                          [],
                          [formatDeadlineCountdown(form.deadlineISO)],
                        ),
                    ],
                  );
                }),
              ],
            )
          : submittedCode
            ? /* SUCCESS CONFIRMATION SCREEN */
              cloneBlock(
                "tpl-forms-portal-receipt",
                [
                  {
                    onClick: () => {
                      selectForm(null);
                      setSelectedFormId(null);
                      setSubmittedCode(null);
                    },
                  },
                  { href: routeURL({ name: "home" }) },
                ],
                [
                  MinimalPointedArchSVG({
                    animateDraw: true,
                    solidColor: "#34D399",
                    strokeWidth: 1.2,
                    className:
                      "pointer-events-none absolute inset-2 h-[calc(100%-16px)] w-[calc(100%-16px)] opacity-35",
                  }),
                  submittedCode,
                ],
              )
            : cloneBlock(
                "tpl-forms-portal-wizard",
                [
                  {
                    onClick: () => {
                      selectForm(null);
                      setSelectedFormId(null);
                    },
                  },
                  { progress: progressPct },
                  {
                    disabled: stepIdx === 0,
                    onClick: handleBackStep,
                    class: `inline-flex h-11 items-center gap-1.5 rounded-xl px-4 text-[13.5px] font-semibold transition-colors ${stepIdx === 0 ? "text-slate-600 cursor-not-allowed" : "border border-white/15 bg-white/[0.06] text-white hover:border-white/35 hover:bg-white/[0.12]"}`,
                  },
                  { onClick: handleNextOrSubmit },
                ],
                [
                  ArrowRight({ className: "h-4 w-4" }),
                  activeForm.kind === "survey" ? "پرسشنامه بدون نام" : "ثبت‌نام مستقیم",
                  toPersianDigits(stepIdx + 1),
                  toPersianDigits(stepGroups.length),
                  activeForm.title,
                  activeForm.subtitle,
                  [
                    cloneBlock(
                      "tpl-forms-portal-step",
                      [{ identity: stepIdx, step: direction }],
                      [(stepGroups[stepIdx] ?? []).map(renderField)],
                    ),
                  ],
                  ArrowRight({ className: "h-4 w-4" }),
                  stepIdx < stepGroups.length - 1
                    ? [cloneBlock("tpl-forms-portal-next"), ArrowLeft({ className: "h-4 w-4" })]
                    : [Sparkles({ className: "h-4 w-4" }), cloneBlock("tpl-forms-portal-submit")],
                ],
              ),
      ],
    );
  }

  function canonicalAnswers(answers) {
    const clean = (s) => String(s).trim().replace(/[يى]/g, "ی").replace(/ك/g, "ک");
    return Object.fromEntries(
      Object.entries(answers).map(([key, v]) => [
        key,
        typeof v === "string"
          ? ["studentId", "phone"].includes(key)
            ? toLatinDigits(clean(v))
            : clean(v)
          : v,
      ]),
    );
  }
  function onSubmitForm(payload) {
    const now = new Date();
    store.submissions.unshift({
      ...payload,
      id: "s-" + now.getTime(),
      submittedAtISO: now.toISOString(),
      status: "در انتظار بررسی",
    });
    store.forms.find((f) => f.id === payload.formId).registeredCount++;
    saveData();
    refresh("dock");
    refresh("header");
  }
  function selectForm(id) {
    setParam("id", id);
  }
  const requested = query.get("id");
  const initialFormId = store.forms.find(
    (f) => (f.id === requested || f.id === "f-" + requested) && computePortalFormStatus(f) === "باز",
  )?.id;
  mount("page", () =>
    FormsPortalView({
      ...store,
      initialFormId,
      initialFilter: allowed("filter", ["all", "registration", "survey"]),
      onNavigate,
      onSubmitForm,
    }),
  );
  byId("page").addEventListener("submit", (event) => {
    event.preventDefault();
    event.target.querySelector("button.kinetic-sheen-btn")?.click();
  });
  byId("page").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.isComposing && event.target.matches("input[type=text]")) {
      event.preventDefault();
      event.target.closest("form")?.requestSubmit();
    }
  });
})();
