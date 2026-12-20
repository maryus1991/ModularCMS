(() => {
  function CourseDetailView({ course, deputy, onNavigate }) {
    const tab = initial("page", "tab", "about");
    const setTab = change("page", "tab");
    const activeNotice = initial("page", "activeNotice", null);
    const setActiveNotice = change("page", "activeNotice");
    const activeStory = initial("page", "activeStory", null);
    const setActiveStory = change("page", "activeStory");
    const isOpen = course.status === "باز";
    const accent = deputy?.accentColor ?? "#3B3B85";
    const secondary = deputy?.secondaryColor ?? "#236535";
    const objectives = (() =>
      course.objectives ?? [
        "ارتقای دانش کاربردی و مهارت‌های عملی متناسب با نیازهای واقعی دانشجومعلمان",
        "هم‌افزایی و شبکه‌سازی تخصصی میان دانشجویان پردیس‌ها و مراکز استان اصفهان",
        "تولید خروجی‌های ملموس، پروژه‌محور و قابل ارائه در فضاهای آموزشی و دانشگاهی",
      ])();
    const syllabus = (() =>
      course.syllabus ?? [
        {
          title: "بخش اول: معارفه و مبانی نظری",
          detail: "آشنایی با چارچوب دوره، انتظارات و ترسیم مسیر یادگیری گام‌به‌گام.",
          duration: "۱ جلسه",
        },
        {
          title: "بخش دوم: کارگاه‌های تخصصی و مهارتی",
          detail: "آموزش عملی سرفصل‌های اصلی به همراه بررسی مثال‌های عینی و مسئله‌محور.",
          duration: "۲ تا ۴ جلسه",
        },
        {
          title: "بخش سوم: تمرین گروهی و جمع‌بندی نهایی",
          detail: "ارائه خروجی شرکت‌کنندگان، دریافت بازخورد منتورها و معرفی آثار برگزیده.",
          duration: "نشست پایانی",
        },
      ])();
    const announcements = (() =>
      course.announcements ?? [
        {
          id: `${course.id}-a1`,
          title: `اطلاعیه برنامه برگزاری «${course.title}»`,
          dateISO: new Date().toISOString(),
          important: true,
          body: `این دوره در ${course.campus} به‌صورت ${course.mode} (${course.dateLabel}) برگزار می‌شود. جزئیات تکمیلی زمان‌بندی و مکان کلاس‌ها پس از تکمیل ثبت‌نام از طریق کانال رسمی در ایتا و بله اعلام می‌گردد.`,
        },
      ])();
    const stories = (() =>
      course.stories ?? [
        {
          id: `${course.id}-s1`,
          title: "تجربه‌ای متفاوت از یادگیری عملی و کار تیمی",
          author: "راوی شرکت‌کننده (قالب نمایشی)",
          role: deputy?.shortName ?? "بسیج دانشجویی استان اصفهان",
          tag: "روایت دوره",
          excerpt: `مروری کوتاه بر دستاوردهای شرکت‌کنندگان در دوره‌های قبلی ${course.title} و فضای تعاملی کارگاه‌ها.`,
          body: [
            "شرکت در کارگاه‌های عملی و تعاملی این دوره فرصت مناسبی بود تا مفاهیم نظری دانشگاه در کنار پروژه‌های واقعی محک بخورند.",
            "بخش‌های گفت‌وگو و هم‌اندیشی گروهی با حضور اساتید و منتورها، نگاه تازه‌ای به مسیر حرفه‌ای و تشکیلاتی دانشجومعلمان بخشید.",
          ],
        },
      ])();
    const galleryTags = (() =>
      course.galleryTags ?? [
        `محل تصویر ${course.title} / ۱۶:۹`,
        "محل تصویر فضای کارگاه / ۱۶:۹",
        "محل تصویر جمعی شرکت‌کنندگان / ۱۶:۹",
      ])();
    const tabs = [
      { id: "about", label: "معرفی و سرفصل‌ها", icon: BookOpen },
      { id: "announcements", label: "اطلاعیه‌های دوره", icon: Bell, count: announcements.length },
      { id: "stories", label: "داستان‌ها و روایت‌ها", icon: Sparkles, count: stories.length },
      { id: "gallery", label: "گزارش و مستندات", icon: Images, count: galleryTags.length },
    ];
    return cloneBlock(
      "course-detail-23",
      [
        { accent: accent },
        {
          class: `rounded-full border px-3 py-1 font-bold ${isOpen ? "border-[#34D399]/35 bg-[#34D399]/10 text-[#34D399]" : course.status === "تکمیل ظرفیت" ? "border-[#F87171]/35 bg-[#F87171]/10 text-[#F87171]" : "border-[#7C82F8]/35 bg-[#7C82F8]/10 text-[#7C82F8]"}`,
        },
        { onClick: () => setTab("announcements") },
      ],
      [
        AmbientBrandBackground({}),
        deputy &&
          cloneBlock(
            "course-detail-1",
            [{ href: routeURL({ name: "deputy", slug: deputy.slug }) }],
            [ArrowRight({ className: "h-4 w-4" }), deputy.name],
          ),
        deputy &&
          cloneBlock(
            "course-detail-2",
            [],
            [DeputyIcon({ iconKey: deputy.iconKey, className: "h-3.5 w-3.5" }), deputy.shortName],
          ),
        course.isFlagship && cloneBlock("course-detail-3", [], [Sparkles({ className: "h-3 w-3" })]),
        isOpen ? "در حال ثبت‌نام" : course.status,
        course.title,
        course.subtitle ?? course.summary,
        MapPin({ className: "h-4 w-4 text-[#57D9E4]" }),
        course.campus,
        Calendar({ className: "h-4 w-4 text-[#D5BC91]" }),
        course.dateLabel,
        course.sessions,
        course.instructor &&
          cloneBlock(
            "course-detail-4",
            [],
            [UserCheck({ className: "h-4 w-4 text-[#34D399]" }), course.instructor],
          ),
        isOpen && course.linkedFormId
          ? cloneBlock(
              "course-detail-5",
              [{ href: routeURL({ name: "forms", formId: course.linkedFormId }) }],
              [ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1" })],
            )
          : cloneBlock(
              "course-detail-6",
              [{ disabled: true }],
              [course.status === "تکمیل ظرفیت" ? "ظرفیت تکمیل شده" : "زمان ثبت‌نام اعلام می‌شود"],
            ),
        Bell({ className: "h-4 w-4 text-[#D5BC91]" }),
        ArchMediaFrame({
          label: galleryTags[0],
          caption: course.isFlagship ? "تصویر شاخص دوره آرما" : "قالب تصویر اختصاصی دوره",
          accent,
          secondary,
          className: "h-[200px] w-full sm:h-[260px]",
        }),
        tabs.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return cloneBlock(
            "course-detail-9",
            [
              {
                identity: t.id,
                "aria-selected": active,
                onClick: () => setTab(t.id),
                class: `relative flex shrink-0 items-center gap-2 px-3 py-3.5 text-xs font-bold whitespace-nowrap transition-colors sm:px-4 sm:py-4 sm:text-[13.5px] ${active ? "text-white" : "text-slate-400 hover:text-white"}`,
              },
            ],
            [
              Icon({ className: "h-3.5 w-3.5 sm:h-4 sm:w-4" }),
              t.label,
              typeof t.count === "number" && cloneBlock("course-detail-7", [], [toPersianDigits(t.count)]),
              active && cloneBlock("course-detail-8"),
            ],
          );
        }),
        [
          tab === "about" &&
            cloneBlock(
              "course-detail-12",
              [{ identity: "about" }],
              [
                course.description ?? course.summary,
                objectives.map((obj, i) =>
                  cloneBlock(
                    "course-detail-10",
                    [{ identity: i }],
                    [CheckCircle2({ className: "mt-1 h-4 w-4 shrink-0 text-[#34D399]" }), obj],
                  ),
                ),
                syllabus.map((mod, i) =>
                  cloneBlock(
                    "course-detail-11",
                    [{ identity: i }],
                    [toPersianDigits(`0${i + 1}`), mod.duration, mod.title, mod.detail],
                  ),
                ),
              ],
            ),
          tab === "announcements" &&
            cloneBlock(
              "course-detail-15",
              [{ identity: "announcements" }],
              [
                announcements.map((item) =>
                  cloneBlock(
                    "course-detail-14",
                    [{ identity: item.id, onClick: () => setActiveNotice(item) }],
                    [
                      item.important && cloneBlock("course-detail-13"),
                      formatJalaliDate(item.dateISO),
                      item.title,
                      item.body,
                    ],
                  ),
                ),
              ],
            ),
          tab === "stories" &&
            cloneBlock(
              "course-detail-17",
              [{ identity: "stories" }],
              [
                stories.map((story) =>
                  cloneBlock(
                    "course-detail-16",
                    [{ identity: story.id, onClick: () => setActiveStory(story) }],
                    [story.tag, story.title, story.excerpt, story.author, story.role],
                  ),
                ),
              ],
            ),
          tab === "gallery" &&
            cloneBlock(
              "course-detail-19",
              [{ identity: "gallery" }],
              [
                galleryTags.map((tag, i) =>
                  cloneBlock(
                    "course-detail-18",
                    [{ identity: i }],
                    [
                      ArchMediaFrame({
                        label: tag,
                        caption: "آماده جایگزینی با تصویر مستند دوره",
                        accent,
                        secondary,
                        className: "h-[190px] w-full sm:h-[240px]",
                      }),
                    ],
                  ),
                ),
              ],
            ),
        ],
        [
          activeNotice &&
            cloneBlock(
              "course-detail-20",
              [
                { onClick: () => setActiveNotice(null) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setActiveNotice(null) },
              ],
              [
                formatJalaliShort(activeNotice.dateISO),
                activeNotice.title,
                X({ className: "h-5 w-5" }),
                activeNotice.body,
              ],
            ),
        ],
        [
          activeStory &&
            cloneBlock(
              "course-detail-22",
              [
                { onClick: () => setActiveStory(null) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setActiveStory(null) },
              ],
              [
                activeStory.tag,
                activeStory.title,
                activeStory.author,
                activeStory.role,
                X({ className: "h-5 w-5" }),
                activeStory.body.map((para, i) => cloneBlock("course-detail-21", [{ identity: i }], [para])),
              ],
            ),
        ],
      ],
    );
  }

  const requested = query.get("id") || "arma";
  const course =
    store.courses.find((c) => c.id === requested || c.id === "c-" + requested) ||
    store.courses.find((c) => c.id === "c-arma") ||
    store.courses[0];
  document.title = course.title + " | " + document.title;
  state.page.tab = allowed("tab", ["about", "announcements", "stories", "gallery"]);
  mount("page", () =>
    CourseDetailView({
      course,
      deputy: store.deputies.find((d) => d.slug === course.deputySlug),
      onNavigate,
    }),
  );
})();
