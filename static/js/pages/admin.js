(() => {
  const FIELD_TYPE_LABELS = {
    text: "متن کوتاه",
    textarea: "تشریحی",
    single: "تک‌انتخابی",
    multi: "چندانتخابی",
    rating: "امتیازدهی (۱ تا ۵)",
    file: "آپلود فایل",
  };
  function AdminDashboardView({
    initialTab = "dashboard",
    news,
    deputies,
    courses,
    martyrs,
    memorials,
    forms,
    submissions,
    onUpdateNews,
    onUpdateCourses,
    onUpdateMartyrs,
    onUpdateMemorials,
    onPublishForm,
    onToggleFormStatus,
    onUpdateSubmissionStatus,
    onNavigate,
  }) {
    const entered = page === "admin-dashboard";
    const tab = initial("page", "tab", initialTab);
    const setTab = change("page", "tab");
    const sidebarOpen = initial("page", "sidebarOpen", false);
    const setSidebarOpen = change("page", "sidebarOpen");
    const toast = initial("page", "toast", null);
    const setToast = change("page", "toast");
    const newsModalOpen = initial("page", "newsModalOpen", false);
    const setNewsModalOpen = change("page", "newsModalOpen");
    const editingNewsId = initial("page", "editingNewsId", null);
    const setEditingNewsId = change("page", "editingNewsId");
    const newsTitle = initial("page", "newsTitle", "");
    const setNewsTitle = change("page", "newsTitle");
    const newsExcerpt = initial("page", "newsExcerpt", "");
    const setNewsExcerpt = change("page", "newsExcerpt");
    const newsCategory = initial("page", "newsCategory", "اخبار تشکیلاتی");
    const setNewsCategory = change("page", "newsCategory");
    const newsDeputy = initial("page", "newsDeputy", "media");
    const setNewsDeputy = change("page", "newsDeputy");
    const newsUrgent = initial("page", "newsUrgent", false);
    const setNewsUrgent = change("page", "newsUrgent");
    const newsFilter = initial("page", "newsFilter", "all");
    const setNewsFilter = change("page", "newsFilter");
    const courseTitle = initial("page", "courseTitle", "");
    const setCourseTitle = change("page", "courseTitle");
    const courseDeputy = initial("page", "courseDeputy", "media");
    const setCourseDeputy = change("page", "courseDeputy");
    const courseCampus = initial("page", "courseCampus", CAMPUS_OPTIONS[0]);
    const setCourseCampus = change("page", "courseCampus");
    const courseMode = initial("page", "courseMode", "حضوری");
    const setCourseMode = change("page", "courseMode");
    const martyrName = initial("page", "martyrName", "");
    const setMartyrName = change("page", "martyrName");
    const martyrCampus = initial("page", "martyrCampus", CAMPUS_OPTIONS[0]);
    const setMartyrCampus = change("page", "martyrCampus");
    const martyrCity = initial("page", "martyrCity", "اصفهان");
    const setMartyrCity = change("page", "martyrCity");
    const martyrDate = initial("page", "martyrDate", "");
    const setMartyrDate = change("page", "martyrDate");
    const martyrShortBio = initial("page", "martyrShortBio", "");
    const setMartyrShortBio = change("page", "martyrShortBio");
    const memorialTitle = initial("page", "memorialTitle", "");
    const setMemorialTitle = change("page", "memorialTitle");
    const memorialDate = initial("page", "memorialDate", "");
    const setMemorialDate = change("page", "memorialDate");
    const memorialLocation = initial("page", "memorialLocation", "تالار شهید باهنر اصفهان");
    const setMemorialLocation = change("page", "memorialLocation");
    const memorialStatus = initial("page", "memorialStatus", "پیش‌رو");
    const setMemorialStatus = change("page", "memorialStatus");
    const memorialSummary = initial("page", "memorialSummary", "");
    const setMemorialSummary = change("page", "memorialSummary");
    const builderTitle = initial("page", "builderTitle", "");
    const setBuilderTitle = change("page", "builderTitle");
    const builderSubtitle = initial("page", "builderSubtitle", "");
    const setBuilderSubtitle = change("page", "builderSubtitle");
    const builderKind = initial("page", "builderKind", "registration");
    const setBuilderKind = change("page", "builderKind");
    const builderDeputy = initial("page", "builderDeputy", "media");
    const setBuilderDeputy = change("page", "builderDeputy");
    const builderDeadlineDays = initial("page", "builderDeadlineDays", 14);
    const setBuilderDeadlineDays = change("page", "builderDeadlineDays");
    const builderActive = initial("page", "builderActive", true);
    const setBuilderActive = change("page", "builderActive");
    const builderFields = initial("page", "builderFields", [
      {
        id: "fullName",
        label: "نام و نام خانوادگی",
        type: "text",
        required: true,
        placeholder: "نام کامل",
        step: 1,
      },
      {
        id: "campus",
        label: "پردیس یا مرکز",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS.slice(0, 4),
        step: 1,
      },
    ]);
    const setBuilderFields = change("page", "builderFields");
    const newFieldLabel = initial("page", "newFieldLabel", "");
    const setNewFieldLabel = change("page", "newFieldLabel");
    const newFieldType = initial("page", "newFieldType", "text");
    const setNewFieldType = change("page", "newFieldType");
    const newFieldOptions = initial("page", "newFieldOptions", "");
    const setNewFieldOptions = change("page", "newFieldOptions");
    const newFieldRequired = initial("page", "newFieldRequired", true);
    const setNewFieldRequired = change("page", "newFieldRequired");
    const selectedFormFilter = initial("page", "selectedFormFilter", "all");
    const setSelectedFormFilter = change("page", "selectedFormFilter");
    const drawerSubmission = initial("page", "drawerSubmission", null);
    const setDrawerSubmission = change("page", "drawerSubmission");
    const hoveredChartIdx = initial("page", "hoveredChartIdx", null);
    const setHoveredChartIdx = change("page", "hoveredChartIdx");
    const notify = (msg) => {
      setToast(msg);
      setTimeout(() => setToast(null), 2600);
    };
    const openFormsCount = (() => forms.filter((f) => computePortalFormStatus(f) === "باز").length)();
    const filteredAdminNews = (() => {
      if (newsFilter === "all") return news;
      return news.filter((n) => n.category === newsFilter);
    })();
    const filteredSubmissions = (() => {
      if (selectedFormFilter === "all") return submissions;
      return submissions.filter((s) => s.formId === selectedFormFilter);
    })();
    if (!entered) {
      return cloneBlock(
        "tpl-admin-dashboard-admin-login",
        [{ href: "admin-dashboard.html" }, { href: routeURL({ name: "home" }) }],
        [
          BrandLogo({
            alt: "لوگوی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
            className: "h-full w-auto object-contain",
          }),
          ShieldCheck({ className: "h-4 w-4" }),
          ArrowRight({ className: "h-3.5 w-3.5" }),
        ],
      );
    }
    const openCreateNews = () => {
      setEditingNewsId(null);
      setNewsTitle("");
      setNewsExcerpt("");
      setNewsCategory("اخبار تشکیلاتی");
      setNewsDeputy("media");
      setNewsUrgent(false);
      setNewsModalOpen(true);
    };
    const openEditNews = (item) => {
      setEditingNewsId(item.id);
      setNewsTitle(item.title);
      setNewsExcerpt(item.excerpt);
      setNewsCategory(item.category);
      setNewsDeputy(item.deputySlug);
      setNewsUrgent(Boolean(item.urgent));
      setNewsModalOpen(true);
    };
    const saveNewsItem = () => {
      if (!newsTitle.trim()) return;
      if (editingNewsId) {
        onUpdateNews(
          news.map((n) =>
            n.id === editingNewsId
              ? {
                  ...n,
                  title: newsTitle.trim(),
                  excerpt: newsExcerpt.trim() || n.excerpt,
                  category: newsCategory,
                  deputySlug: newsDeputy,
                  urgent: newsUrgent,
                }
              : n,
          ),
        );
        notify("مطلب با موفقیت ویرایش شد.");
      } else {
        const created = {
          id: `n-${Date.now()}`,
          title: newsTitle.trim(),
          excerpt: newsExcerpt.trim() || "خلاصه خبر ثبت‌شده از طریق پنل مدیریت نمایشی.",
          body: [newsExcerpt.trim() || "متن کامل این مطلب پس از اتصال به بک‌اند در دسترس خواهد بود."],
          category: newsCategory,
          deputySlug: newsDeputy,
          dateISO: new Date().toISOString(),
          readMinutes: 3,
          urgent: newsUrgent,
          aspectTag: "محل تصویر گزارش / ۱۶:۹",
          importance: newsUrgent ? 95 : 75,
        };
        onUpdateNews([created, ...news]);
        notify("خبر جدید در همین نشست منتشر شد.");
      }
      setNewsModalOpen(false);
    };
    const addCourse = () => {
      if (!courseTitle.trim()) return;
      const item = {
        id: `c-${Date.now()}`,
        title: courseTitle.trim(),
        deputySlug: courseDeputy,
        campus: courseCampus,
        mode: courseMode,
        dateLabel: "به‌زودی",
        sessions: "۴ جلسه کارگاهی",
        status: "باز",
        summary: "دوره افزوده‌شده از پنل مدیریت نمایشی.",
      };
      onUpdateCourses([item, ...courses]);
      setCourseTitle("");
      notify("دوره جدید به معاونت مربوطه افزوده شد.");
    };
    const addMartyr = () => {
      if (!martyrName.trim()) return;
      const item = {
        id: `m-${Date.now()}`,
        fullName: martyrName.trim(),
        title: "شهید دانشجومعلم",
        campus: martyrCampus,
        city: martyrCity.trim() || "اصفهان",
        birthYear: "نامشخص",
        martyrdomDate: martyrDate.trim() || "در حال تکمیل",
        martyrdomLocation: martyrCity.trim() || "اصفهان",
        shortBio:
          martyrShortBio.trim() ||
          "اطلاعات زندگینامه این شهید والامقام از پنل دبیرخانه ویژه ثبت شده و در حال تکمیل است.",
        biography: [
          martyrShortBio.trim() ||
            "اطلاعات تفصیلی زندگینامه این شهید دانشجومعلم به‌زودی توسط دبیرخانه ویژه کنگره شهدا تکمیل خواهد شد.",
        ],
        quotes: [],
        memories: [],
        galleryTags: ["تصویر یادمان شهید"],
      };
      onUpdateMartyrs([item, ...martyrs]);
      setMartyrName("");
      setMartyrDate("");
      setMartyrShortBio("");
      notify("نام شهید جدید در گالری کنگره شهدا ثبت شد.");
    };
    const deleteMartyr = (id) => {
      onUpdateMartyrs(martyrs.filter((m) => m.id !== id));
      notify("پرونده از فهرست نمایشی حذف شد.");
    };
    const addMemorial = () => {
      if (!memorialTitle.trim()) return;
      const item = {
        id: `mem-${Date.now()}`,
        title: memorialTitle.trim(),
        status: memorialStatus,
        dateLabel: memorialDate.trim() || "به‌زودی",
        location: memorialLocation.trim() || "پردیس مرکزی اصفهان",
        summary:
          memorialSummary.trim() || "جزئیات کامل برنامه از طریق دبیرخانه ویژه کنگره شهدا اطلاع‌رسانی می‌شود.",
        highlights: ["ثبت‌شده از پنل مدیریت"],
        aspectTag: "یادواره کنگره شهدا",
      };
      onUpdateMemorials([item, ...memorials]);
      setMemorialTitle("");
      setMemorialDate("");
      setMemorialSummary("");
      notify("یادواره یا اجلاسیه جدید به کنگره شهدا افزوده شد.");
    };
    const toggleMemorialStatus = (id) => {
      onUpdateMemorials(
        memorials.map((m) =>
          m.id === id ? { ...m, status: m.status === "پیش‌رو" ? "برگزار شده" : "پیش‌رو" } : m,
        ),
      );
      notify("وضعیت یادواره به‌روزرسانی شد.");
    };
    const deleteMemorial = (id) => {
      onUpdateMemorials(memorials.filter((m) => m.id !== id));
      notify("یادواره از فهرست نمایشی حذف شد.");
    };
    const addBuilderField = () => {
      if (!newFieldLabel.trim()) return;
      const id = `q_${Date.now()}`;
      const opts =
        newFieldType === "single" || newFieldType === "multi"
          ? newFieldOptions
              .split("،")
              .flatMap((s) => s.split(","))
              .map((s) => s.trim())
              .filter(Boolean)
          : void 0;
      setBuilderFields((prev) => [
        ...prev,
        {
          id,
          label: newFieldLabel.trim(),
          type: newFieldType,
          required: newFieldRequired,
          options:
            opts && opts.length > 0
              ? opts
              : newFieldType === "single" || newFieldType === "multi"
                ? ["گزینه اول", "گزینه دوم"]
                : void 0,
          step: Math.max(1, Math.ceil((prev.length + 1) / 2)),
        },
      ]);
      setNewFieldLabel("");
      setNewFieldOptions("");
    };
    const moveField = (idx, delta) => {
      setBuilderFields((prev) => {
        const target = idx + delta;
        if (target < 0 || target >= prev.length) return prev;
        const copy = [...prev];
        const [moved] = copy.splice(idx, 1);
        copy.splice(target, 0, moved);
        return copy.map((f, i) => ({ ...f, step: Math.max(1, Math.ceil((i + 1) / 2)) }));
      });
    };
    const publishBuiltForm = () => {
      if (!builderTitle.trim()) {
        notify("لطفاً عنوان فرم را وارد کنید.");
        return;
      }
      if (builderFields.length === 0) {
        notify("حداقل یک سوال به فرم اضافه کنید.");
        return;
      }
      const created = {
        id: `f-custom-${Date.now()}`,
        title: builderTitle.trim(),
        subtitle: builderSubtitle.trim() || "فرم ساخته‌شده از طریق فرم‌ساز پویا پنل مدیریت",
        kind: builderKind,
        deputySlug: builderDeputy,
        deadlineISO: relativeIsoDays(Math.max(1, builderDeadlineDays)),
        statusOverride: builderActive ? "active" : "ended",
        registeredCount: 0,
        estimatedMinutes: Math.max(1, Math.ceil(builderFields.length / 2)),
        anonymous: builderKind === "survey",
        fields: builderFields.map((f, i) => ({ ...f, step: Math.max(1, Math.ceil((i + 1) / 2)) })),
      };
      onPublishForm(created);
      setBuilderTitle("");
      setBuilderSubtitle("");
      notify("فرم جدید منتشر شد و اکنون در سامانه فرم‌های عمومی فعال است.");
    };
    const handleExportCsv = () => {
      const headers = ["کد رهگیری", "فرم", "نام / برچسب", "پردیس", "وضعیت", "تاریخ ثبت"];
      const fields = answerColumns(filteredSubmissions, forms);
      headers.push(...fields.map((f) => f.label));
      const rows = filteredSubmissions.map((s) => {
        const formTitle = forms.find((f) => f.id === s.formId)?.title ?? s.formId;
        return [
          s.trackingCode,
          formTitle,
          s.respondentLabel,
          s.campus,
          s.status,
          formatJalaliShort(s.submittedAtISO),
          ...fields.map((f) => (f.formId === s.formId ? s.answers[f.id] : "")),
        ];
      });
      const csv = buildCsvDocument(headers, rows);
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = cloneBlock("download-link").firstElementChild;
      a.href = url;
      a.download = "basij-isfahan-submissions-demo.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      notify("فایل خروجی اکسل (CSV) آماده دانلود شد.");
    };
    const navItems = [
      { id: "dashboard", label: "پیشخوان مدیریت", icon: LayoutDashboard },
      { id: "news", label: "مدیریت اخبار و اطلاعیه‌ها", icon: Newspaper },
      { id: "deputies", label: "معاونت‌ها و دوره‌ها", icon: Layers },
      { id: "congress", label: "مدیریت کنگره شهدا", icon: TulipEmblem },
      { id: "forms", label: "فرم‌ساز پویا", icon: ClipboardList },
      { id: "responses", label: "پاسخ‌ها و ثبت‌نامی‌ها", icon: Inbox },
    ];
    const activeNavLabel = navItems.find((n) => n.id === tab)?.label ?? "پیشخوان";
    const maxWeekly = Math.max(...WEEKLY_ACTIVITY_DATA.map((d) => d.count));
    const chartPoints = WEEKLY_ACTIVITY_DATA.map((d, i) => {
      const x = 40 + i * (520 / (WEEKLY_ACTIVITY_DATA.length - 1));
      const y = 170 - (d.count / maxWeekly) * 130;
      return { x, y, ...d };
    });
    const linePath = chartPoints.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`).join(" ");
    const areaPath = `${linePath} L ${chartPoints[chartPoints.length - 1].x} 190 L ${chartPoints[0].x} 190 Z`;
    return cloneBlock(
      "tpl-admin-dashboard-workspace",
      [
        { href: routeURL({ name: "forms" }) },
        { href: routeURL({ name: "home" }) },
        { onClick: () => setSidebarOpen(true) },
        { href: routeURL({ name: "home" }) },
      ],
      [
        BrandLogo({ alt: "لوگو", className: "h-full w-auto object-contain" }),
        navItems.map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return cloneBlock(
            "tpl-admin-dashboard-desktop-tab",
            [
              {
                identity: item.id,
                onClick: () => setTab(item.id),
                class: `flex w-full items-center gap-3 rounded-xl border px-3.5 py-2.5 text-[13.5px] font-medium transition-all ${active ? "border-white/20 bg-[linear-gradient(135deg,rgba(59,59,133,0.85),rgba(35,101,53,0.72))] text-white font-bold shadow-sm" : "border-transparent text-slate-300 hover:bg-white/[0.06] hover:text-white"}`,
              },
            ],
            [Icon({ className: "h-4 w-4 shrink-0" }), item.label],
          );
        }),
        Eye({ className: "h-3.5 w-3.5" }),
        ArrowRight({ className: "h-3.5 w-3.5" }),
        [
          sidebarOpen &&
            cloneBlock(
              "tpl-admin-dashboard-sidebar",
              [
                { onClick: () => setSidebarOpen(false) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setSidebarOpen(false) },
              ],
              [
                X({ className: "h-5 w-5" }),
                navItems.map((item) => {
                  const Icon = item.icon;
                  return cloneBlock(
                    "tpl-admin-dashboard-mobile-tab",
                    [
                      {
                        identity: item.id,
                        onClick: () => {
                          setTab(item.id);
                          setSidebarOpen(false);
                        },
                        class: `flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-[13.5px] ${tab === item.id ? "bg-[linear-gradient(135deg,#3B3B85,#236535)] font-bold text-white" : "text-slate-300 hover:bg-white/[0.06]"}`,
                      },
                    ],
                    [Icon({ className: "h-4 w-4" }), item.label],
                  );
                }),
              ],
            ),
        ],
        Menu({ className: "h-4 w-4" }),
        activeNavLabel,
        ArrowRight({ className: "h-3.5 w-3.5" }),
        [toast && cloneBlock("tpl-admin-dashboard-toast", [], [toast])],
        tab === "dashboard" &&
          cloneBlock(
            "tpl-admin-dashboard-overview",
            [
              { onMouseLeave: () => setHoveredChartIdx(null) },
              { d: areaPath },
              { d: linePath },
              { d: linePath },
              { onClick: () => setTab("responses") },
            ],
            [
              [
                {
                  label: "ثبت‌نام‌ها و پاسخ‌ها",
                  value: submissions.length,
                  gradient: "detail-95",
                  accent: "#7C82F8",
                },
                {
                  label: "فرم‌های فعال عمومی",
                  value: openFormsCount,
                  gradient: "detail-96",
                  accent: "#34D399",
                },
                {
                  label: "اخبار و بیانیه‌ها",
                  value: news.length,
                  gradient: "detail-97",
                  accent: "#F87171",
                },
                {
                  label: "دوره‌های آموزشی",
                  value: courses.length,
                  gradient: "detail-98",
                  accent: "#57D9E4",
                },
              ].map((stat) =>
                cloneBlock(
                  "tpl-admin-dashboard-metric",
                  [{ identity: stat.label }, { extra: stat.gradient }, { tone: stat.accent }],
                  [stat.label, AnimatedCounter({ value: stat.value })],
                ),
              ),
              BarChart3({ className: "h-5 w-5 text-[#7C82F8]" }),
              [50, 100, 150, 190].map((y) =>
                cloneBlock("tpl-admin-dashboard-chart-grid", [{ identity: y, y1: y, y2: y }]),
              ),
              chartPoints.map((p, idx) => {
                const isHovered = hoveredChartIdx === idx;
                return cloneBlock(
                  "tpl-admin-dashboard-chart-point",
                  [
                    { identity: p.day, onMouseEnter: () => setHoveredChartIdx(idx) },
                    { cx: p.x, cy: p.y },
                    { cx: p.x, cy: p.y, r: isHovered ? 8 : 5, fill: isHovered ? "#F87171" : "#34D399" },
                    { x: p.x, "font-weight": isHovered ? 700 : 500, fill: isHovered ? "#FFFFFF" : "#94A3B8" },
                  ],
                  [isHovered && cloneBlock("tpl-admin-dashboard-chart-guide", [{ x1: p.x, x2: p.x }]), p.day],
                );
              }),
              hoveredChartIdx !== null &&
                chartPoints[hoveredChartIdx] &&
                (() => {
                  const hp = chartPoints[hoveredChartIdx];
                  const boxW = 96;
                  const boxX = Math.max(20, Math.min(580 - boxW, hp.x - boxW / 2));
                  const boxY = Math.max(6, hp.y - 46);
                  return cloneBlock(
                    "tpl-admin-dashboard-chart-tooltip",
                    [
                      { x: boxX, y: boxY, width: boxW },
                      { x: boxX + boxW / 2, y: boxY + 15 },
                      { x: boxX + boxW / 2, y: boxY + 29 },
                    ],
                    [hp.day, toPersianDigits(hp.count)],
                  );
                })(),
              submissions
                .slice(0, 5)
                .map((sub) =>
                  cloneBlock(
                    "tpl-admin-dashboard-recent-submission",
                    [
                      { identity: sub.id },
                      {
                        class: `shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${sub.status === "تایید شده" ? "border-[#34D399]/30 bg-[#236535]/25 text-[#34D399]" : "border-[#F87171]/30 bg-[#E1211C]/20 text-[#F87171]"}`,
                      },
                    ],
                    [sub.respondentLabel, sub.campus, sub.status],
                  ),
                ),
            ],
          ),
        tab === "news" &&
          cloneBlock(
            "tpl-admin-dashboard-news-list",
            [
              { value: newsFilter, onChange: (e) => setNewsFilter(e.target.value) },
              { onClick: openCreateNews },
            ],
            [
              Plus({ className: "h-4 w-4" }),
              filteredAdminNews.map((item) =>
                cloneBlock(
                  "tpl-admin-dashboard-news-row",
                  [
                    { identity: item.id },
                    { onClick: () => openEditNews(item), "aria-label": `ویرایش ${item.title}` },
                    {
                      onClick: () => {
                        onUpdateNews(news.filter((n) => n.id !== item.id));
                        notify("مطلب حذف شد.");
                      },
                      "aria-label": `حذف ${item.title}`,
                    },
                  ],
                  [
                    item.title,
                    deputies.find((d) => d.slug === item.deputySlug)?.shortName,
                    item.category,
                    formatJalaliShort(item.dateISO),
                    item.urgent ? "فوری و منتشرشده" : "منتشرشده",
                    Edit3({ className: "h-3.5 w-3.5" }),
                    Trash2({ className: "h-3.5 w-3.5" }),
                  ],
                ),
              ),
            ],
          ),
        tab === "deputies" &&
          cloneBlock(
            "tpl-admin-dashboard-course-manager",
            [
              { value: courseTitle, onChange: (e) => setCourseTitle(e.target.value) },
              { value: courseDeputy, onChange: (e) => setCourseDeputy(e.target.value) },
              { value: courseCampus, onChange: (e) => setCourseCampus(e.target.value) },
              { value: courseMode, onChange: (e) => setCourseMode(e.target.value) },
              { onClick: addCourse },
            ],
            [
              deputies.map((d) =>
                cloneBlock(
                  "tpl-admin-dashboard-course-deputy",
                  [{ identity: d.id, value: d.slug }],
                  [d.name],
                ),
              ),
              CAMPUS_OPTIONS.map((c) =>
                cloneBlock("tpl-admin-dashboard-course-campus", [{ identity: c, value: c }], [c]),
              ),
              Plus({ className: "h-4 w-4" }),
              toPersianDigits(courses.length),
              courses.map((c) =>
                cloneBlock(
                  "tpl-admin-dashboard-course-row",
                  [{ identity: c.id }, { href: routeURL({ name: "course", courseId: c.id }) }],
                  [
                    c.title,
                    c.isFlagship && cloneBlock("tpl-admin-dashboard-featured"),
                    deputies.find((d) => d.slug === c.deputySlug)?.shortName,
                    c.campus,
                    c.mode,
                    Eye({ className: "h-3 w-3" }),
                    c.status,
                  ],
                ),
              ),
            ],
          ),
        tab === "congress" &&
          cloneBlock(
            "tpl-admin-dashboard-congress-manager",
            [
              { href: routeURL({ name: "congress", tab: "martyrs" }) },
              { value: martyrName, onChange: (e) => setMartyrName(e.target.value) },
              { value: martyrCampus, onChange: (e) => setMartyrCampus(e.target.value) },
              { value: martyrCity, onChange: (e) => setMartyrCity(e.target.value) },
              { value: martyrDate, onChange: (e) => setMartyrDate(e.target.value) },
              { value: martyrShortBio, onChange: (e) => setMartyrShortBio(e.target.value) },
              { onClick: addMartyr },
              { value: memorialTitle, onChange: (e) => setMemorialTitle(e.target.value) },
              { value: memorialDate, onChange: (e) => setMemorialDate(e.target.value) },
              { value: memorialStatus, onChange: (e) => setMemorialStatus(e.target.value) },
              { value: memorialLocation, onChange: (e) => setMemorialLocation(e.target.value) },
              { value: memorialSummary, onChange: (e) => setMemorialSummary(e.target.value) },
              { onClick: addMemorial },
            ],
            [
              TulipEmblem({ className: "h-6 w-6" }),
              Eye({ className: "h-3.5 w-3.5" }),
              toPersianDigits(martyrs.length),
              CAMPUS_OPTIONS.map((c) =>
                cloneBlock("tpl-admin-dashboard-campus", [{ identity: c, value: c }], [c]),
              ),
              Plus({ className: "h-4 w-4" }),
              martyrs.map((m) =>
                cloneBlock(
                  "tpl-admin-dashboard-martyr-row",
                  [
                    { identity: m.id },
                    { href: routeURL({ name: "congress", tab: "martyrs", martyrId: m.id }) },
                    { onClick: () => deleteMartyr(m.id), "aria-label": `حذف ${m.fullName}` },
                  ],
                  [
                    m.fullName,
                    m.campus,
                    m.city,
                    m.martyrdomDate,
                    Eye({ className: "h-3 w-3" }),
                    Trash2({ className: "h-3.5 w-3.5" }),
                  ],
                ),
              ),
              toPersianDigits(memorials.length),
              Plus({ className: "h-4 w-4" }),
              memorials.map((mem) =>
                cloneBlock(
                  "tpl-admin-dashboard-memorial-row",
                  [
                    { identity: mem.id },
                    {
                      onClick: () => toggleMemorialStatus(mem.id),
                      class: `rounded-lg border px-2.5 py-1 text-[11px] font-bold transition-colors ${mem.status === "پیش‌رو" ? "border-[#34D399]/35 bg-[#236535]/20 text-[#6EE7B7]" : "border-white/15 bg-white/[0.05] text-slate-300"}`,
                    },
                    { onClick: () => deleteMemorial(mem.id), "aria-label": `حذف ${mem.title}` },
                  ],
                  [mem.title, mem.dateLabel, mem.location, mem.status, Trash2({ className: "h-3.5 w-3.5" })],
                ),
              ),
            ],
          ),
        tab === "forms" &&
          cloneBlock(
            "tpl-admin-dashboard-form-builder",
            [
              { value: builderTitle, onChange: (e) => setBuilderTitle(e.target.value) },
              { value: builderSubtitle, onChange: (e) => setBuilderSubtitle(e.target.value) },
              { value: builderKind, onChange: (e) => setBuilderKind(e.target.value) },
              { value: builderDeputy, onChange: (e) => setBuilderDeputy(e.target.value) },
              { value: builderDeadlineDays, onChange: (e) => setBuilderDeadlineDays(Number(e.target.value)) },
              { checked: builderActive, onChange: (e) => setBuilderActive(e.target.checked) },
              { value: newFieldLabel, onChange: (e) => setNewFieldLabel(e.target.value) },
              { value: newFieldType, onChange: (e) => setNewFieldType(e.target.value) },
              { onClick: addBuilderField },
              { checked: newFieldRequired, onChange: (e) => setNewFieldRequired(e.target.checked) },
              { onClick: publishBuiltForm },
            ],
            [
              deputies.map((d) =>
                cloneBlock(
                  "tpl-admin-dashboard-builder-deputy",
                  [{ identity: d.id, value: d.slug }],
                  [d.shortName],
                ),
              ),
              Object.entries(FIELD_TYPE_LABELS).map(([k, v]) =>
                cloneBlock("tpl-admin-dashboard-question-type", [{ identity: k, value: k }], [v]),
              ),
              (newFieldType === "single" || newFieldType === "multi") &&
                cloneBlock("tpl-admin-dashboard-question-options", [
                  { value: newFieldOptions, onChange: (e) => setNewFieldOptions(e.target.value) },
                ]),
              builderFields.map((field, idx) =>
                cloneBlock(
                  "tpl-admin-dashboard-question-row",
                  [
                    { identity: field.id },
                    { onClick: () => moveField(idx, -1) },
                    { onClick: () => moveField(idx, 1) },
                    {
                      onClick: () => setBuilderFields((prev) => prev.filter((f) => f.id !== field.id)),
                      "aria-label": `حذف سوال ${field.label}`,
                    },
                  ],
                  [
                    toPersianDigits(idx + 1),
                    field.label,
                    field.required && cloneBlock("tpl-admin-dashboard-required"),
                    FIELD_TYPE_LABELS[field.type],
                    ArrowUp({ className: "h-3.5 w-3.5" }),
                    ArrowDown({ className: "h-3.5 w-3.5" }),
                    Trash2({ className: "h-3.5 w-3.5" }),
                  ],
                ),
              ),
              Plus({ className: "h-4 w-4" }),
              toPersianDigits(forms.length),
              forms.map((f) => {
                const status = computePortalFormStatus(f);
                return cloneBlock(
                  "tpl-admin-dashboard-form-row",
                  [
                    { identity: f.id },
                    {
                      class: `shrink-0 text-[11.5px] font-bold ${status === "باز" ? "text-[#34D399]" : "text-slate-400"}`,
                    },
                    { onClick: () => onToggleFormStatus(f.id) },
                    { href: routeURL({ name: "forms", formId: f.id }) },
                  ],
                  [
                    f.title,
                    status,
                    f.kind === "survey" ? "پرسشنامه" : "ثبت‌نام",
                    toPersianDigits(f.fields.length),
                    toPersianDigits(f.registeredCount),
                    status === "باز" ? "تغییر به پایان‌یافته" : "فعال‌سازی مجدد",
                  ],
                );
              }),
            ],
          ),
        tab === "responses" &&
          cloneBlock(
            "tpl-admin-dashboard-submissions",
            [
              { value: selectedFormFilter, onChange: (e) => setSelectedFormFilter(e.target.value) },
              { onClick: handleExportCsv },
            ],
            [
              toPersianDigits(submissions.length),
              forms.map((f) =>
                cloneBlock(
                  "tpl-admin-dashboard-submission-filter",
                  [{ identity: f.id, value: f.id }],
                  [f.title],
                ),
              ),
              Download({ className: "h-4 w-4" }),
              filteredSubmissions.map((sub) =>
                cloneBlock(
                  "tpl-admin-dashboard-submission-row",
                  [
                    { identity: sub.id },
                    {
                      class: `font-bold ${sub.status === "تایید شده" ? "text-[#34D399]" : "text-[#D5BC91]"}`,
                    },
                    { onClick: () => setDrawerSubmission(sub) },
                  ],
                  [
                    sub.trackingCode,
                    sub.respondentLabel,
                    sub.campus,
                    formatJalaliShort(sub.submittedAtISO),
                    sub.status,
                    Eye({ className: "h-3.5 w-3.5" }),
                  ],
                ),
              ),
            ],
          ),
        [
          newsModalOpen &&
            cloneBlock(
              "tpl-admin-dashboard-news-editor",
              [
                { onClick: () => setNewsModalOpen(false) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setNewsModalOpen(false) },
                { value: newsTitle, onChange: (e) => setNewsTitle(e.target.value) },
                { value: newsExcerpt, onChange: (e) => setNewsExcerpt(e.target.value) },
                { value: newsCategory, onChange: (e) => setNewsCategory(e.target.value) },
                { value: newsDeputy, onChange: (e) => setNewsDeputy(e.target.value) },
                { checked: newsUrgent, onChange: (e) => setNewsUrgent(e.target.checked) },
                { onClick: () => setNewsModalOpen(false) },
                { onClick: saveNewsItem },
              ],
              [
                editingNewsId ? "ویرایش مطلب" : "انتشار خبر یا اطلاعیه جدید",
                X({ className: "h-4 w-4" }),
                deputies.map((d) =>
                  cloneBlock(
                    "tpl-admin-dashboard-news-deputy",
                    [{ identity: d.id, value: d.slug }],
                    [d.shortName],
                  ),
                ),
              ],
            ),
        ],
        [
          drawerSubmission &&
            cloneBlock(
              "tpl-admin-dashboard-submission-detail",
              [
                { onClick: () => setDrawerSubmission(null) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setDrawerSubmission(null) },
                {
                  onClick: () => {
                    const nextStatus =
                      drawerSubmission.status === "تایید شده" ? "در انتظار بررسی" : "تایید شده";
                    onUpdateSubmissionStatus(drawerSubmission.id, nextStatus);
                    setDrawerSubmission({ ...drawerSubmission, status: nextStatus });
                    notify(`وضعیت به «${nextStatus}» تغییر یافت.`);
                  },
                },
              ],
              [
                drawerSubmission.trackingCode,
                drawerSubmission.respondentLabel,
                X({ className: "h-5 w-5" }),
                Object.entries(drawerSubmission.answers).map(([k, v]) =>
                  cloneBlock(
                    "tpl-admin-dashboard-answer-row",
                    [{ identity: k }],
                    [k, Array.isArray(v) ? v.join("، ") : String(v)],
                  ),
                ),
                drawerSubmission.status === "تایید شده" ? "در انتظار بررسی" : "تایید شده",
              ],
            ),
        ],
      ],
    );
  }

  function answerColumns(records, forms) {
    const result = [];
    for (const f of forms)
      if (records.some((s) => s.formId === f.id)) {
        for (const field of f.fields)
          result.push({ ...field, formId: f.id, label: f.title + " — " + field.label });
      }
    return result;
  }
  const updateList = (key) => (items) => {
    store[key] = items;
    saveData();
    refresh("page");
    refresh("dock");
  };
  const initialTab = allowed("tab", ["dashboard", "news", "deputies", "congress", "forms", "responses"]);
  mount(
    "page",
    () =>
      AdminDashboardView({
        ...store,
        initialTab,
        onNavigate,
        onUpdateNews: updateList("news"),
        onUpdateCourses: updateList("courses"),
        onUpdateMartyrs: updateList("martyrs"),
        onUpdateMemorials: updateList("memorials"),
        onPublishForm: (form) => updateList("forms")([form, ...store.forms]),
        onToggleFormStatus: (id) =>
          updateList("forms")(
            store.forms.map((f) => {
              if (f.id !== id) return f;
              if (computePortalFormStatus(f) === "باز") return { ...f, statusOverride: "ended" };
              return {
                ...f,
                statusOverride: "active",
                startsAtISO: undefined,
                deadlineISO: Date.parse(f.deadlineISO) < Date.now() ? relativeIsoDays(14) : f.deadlineISO,
              };
            }),
          ),
        onUpdateSubmissionStatus: (id, status) =>
          updateList("submissions")(store.submissions.map((s) => (s.id === id ? { ...s, status } : s))),
      }),
    () => {
      if (page === "admin-dashboard") setParam("tab", state.page.tab === "dashboard" ? null : state.page.tab);
    },
  );
})();
