(() => {
  function DeputyDetailView({ deputy, allDeputies, courses, news, onNavigate, onSelectArticle }) {
    const tab = initial("page", "tab", "about");
    const setTab = change("page", "tab");
    const deputyHeroArchId = "deputy-arch";
    const depCourses = courses.filter((c) => c.deputySlug === deputy.slug);
    const depNews = news.filter((n) => n.deputySlug === deputy.slug);
    const tabs = [
      { id: "about", label: "معرفی و ساختار معاونت" },
      { id: "courses", label: "دوره‌ها و کارگاه‌ها", count: depCourses.length },
      { id: "news", label: "اخبار و اطلاعیه‌های معاونت", count: depNews.length },
    ];
    return cloneBlock(
      "deputy-detail-18",
      [{ accent: deputy.accentColor }, { accent: deputy.accentColor }],
      [
        MinimalArchClipDefs({ id: deputyHeroArchId }),
        AmbientBrandBackground({}),
        DeputyIcon({ iconKey: deputy.iconKey, className: "h-6 w-6" }),
        deputy.index,
        deputy.name,
        deputy.mission,
        AnimatedCounter({ value: depCourses.length }),
        AnimatedCounter({ value: depNews.length }),
        AnimatedCounter({ value: deputy.workingGroups.length }),
        MinimalPointedArchSVG({
          animateDraw: true,
          solidColor: deputy.accentColor,
          strokeWidth: 1.6,
          className: "pointer-events-none absolute -inset-1.5 z-20 h-[calc(100%+12px)] w-[calc(100%+12px)]",
        }),
        ArchMediaFrame({
          label: deputy.frameTag,
          accent: deputy.accentColor,
          secondary: deputy.secondaryColor,
          className: "h-[290px] w-full pt-8",
        }),
        tabs.map((t) => {
          const active = tab === t.id;
          return cloneBlock(
            "deputy-detail-3",
            [
              {
                identity: t.id,
                "aria-selected": active,
                onClick: () => setTab(t.id),
                class: `relative flex items-center gap-2 py-4 px-3 text-[13.5px] font-bold whitespace-nowrap transition-colors ${active ? "text-white" : "text-slate-400 hover:text-white"}`,
              },
            ],
            [
              t.label,
              typeof t.count === "number" && cloneBlock("deputy-detail-1", [], [toPersianDigits(t.count)]),
              active && cloneBlock("deputy-detail-2", [{ accent: deputy.accentColor }]),
            ],
          );
        }),
        [
          tab === "about" &&
            cloneBlock(
              "deputy-detail-6",
              [{ identity: "about" }],
              [
                deputy.description,
                deputy.goals.map((goal, i) =>
                  cloneBlock("deputy-detail-4", [{ identity: i }], [toPersianDigits(`0${i + 1}`), goal]),
                ),
                deputy.workingGroups.map((wg, i) =>
                  cloneBlock("deputy-detail-5", [{ identity: i }], [wg.title, wg.description]),
                ),
              ],
            ),
          tab === "courses" &&
            cloneBlock(
              "deputy-detail-12",
              [{ identity: "courses" }],
              [
                depCourses.length === 0
                  ? cloneBlock("deputy-detail-7")
                  : cloneBlock(
                      "deputy-detail-11",
                      [],
                      [
                        depCourses.map((course) => {
                          const isOpen = course.status === "باز";
                          return cloneBlock(
                            "deputy-detail-10",
                            [
                              {
                                identity: course.id,
                                class: `liquid-glass-card border-beam-card flex flex-col rounded-2xl p-5 transition-all hover:-translate-y-1 hover:border-white/25 hover:bg-white/[0.07] sm:p-6 ${course.isFlagship ? "border-[#34D399]/35 bg-[#236535]/[0.09]" : ""}`,
                              },
                              {
                                class: `font-bold ${isOpen ? "text-[#34D399]" : course.status === "تکمیل ظرفیت" ? "text-[#F87171]" : "text-[#7C82F8]"}`,
                              },
                              { href: routeURL({ name: "course", courseId: course.id }) },
                              { href: routeURL({ name: "course", courseId: course.id }) },
                            ],
                            [
                              course.isFlagship &&
                                cloneBlock("deputy-detail-8", [], [Sparkles({ className: "h-3 w-3" })]),
                              course.status,
                              course.mode,
                              course.title,
                              course.summary,
                              MapPin({ className: "h-3.5 w-3.5 shrink-0" }),
                              course.campus,
                              Calendar({ className: "h-3.5 w-3.5 shrink-0" }),
                              course.dateLabel,
                              course.sessions,
                              ArrowLeft({ className: "h-3.5 w-3.5" }),
                              isOpen &&
                                course.linkedFormId &&
                                cloneBlock("deputy-detail-9", [
                                  { href: routeURL({ name: "forms", formId: course.linkedFormId }) },
                                ]),
                            ],
                          );
                        }),
                      ],
                    ),
              ],
            ),
          tab === "news" &&
            cloneBlock(
              "deputy-detail-16",
              [{ identity: "news" }],
              [
                depNews.length === 0
                  ? cloneBlock("deputy-detail-13")
                  : cloneBlock(
                      "deputy-detail-15",
                      [],
                      [
                        depNews.map((item) =>
                          cloneBlock(
                            "deputy-detail-14",
                            [{ identity: item.id }, { onClick: () => onSelectArticle(item) }],
                            [
                              item.category,
                              formatJalaliShort(item.dateISO),
                              item.title,
                              item.excerpt,
                              ArrowLeft({ className: "h-4 w-4" }),
                            ],
                          ),
                        ),
                      ],
                    ),
              ],
            ),
        ],
        allDeputies.map((d) =>
          cloneBlock(
            "deputy-detail-17",
            [
              {
                identity: d.id,
                onClick: () => {
                  setTab("about");
                  onNavigate({ name: "deputy", slug: d.slug });
                },
                class: `rounded-xl border px-4 py-2 text-[13px] font-semibold transition-colors ${d.slug === deputy.slug ? "border-white/30 bg-[linear-gradient(135deg,#3B3B85,#236535)] text-white" : "border-white/12 bg-white/[0.05] text-slate-300 hover:border-white/30 hover:text-white"}`,
              },
            ],
            [d.shortName],
          ),
        ),
      ],
    );
  }

  const slug = query.get("slug");
  const deputy =
    store.deputies.find((d) => d.slug === ({ policy: "political", jahadi: "jihadi" }[slug] || slug)) ||
    store.deputies[0];
  document.title = deputy.name + " | " + document.title;
  state.page.tab = allowed("tab", ["about", "courses", "news"]);
  mount("page", () =>
    DeputyDetailView({
      ...store,
      deputy,
      allDeputies: store.deputies,
      onNavigate,
      onSelectArticle: showArticle,
    }),
  );
})();
