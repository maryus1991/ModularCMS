(() => {
  const CATEGORIES = ["همه", "اخبار تشکیلاتی", "اطلاعیه‌ها", "بیانیه‌ها", "گزارش رویدادها"];
  const PAGE_SIZE = 6;
  function NewsArchiveView({ news, deputies, initialCategory = "همه", onSelectArticle }) {
    const query = initial("page", "query", "");
    const setQuery = change("page", "query");
    const category = initial("page", "category", initialCategory);
    const setCategory = change("page", "category");
    const deputySlug = initial("page", "deputySlug", "all");
    const setDeputySlug = change("page", "deputySlug");
    const sort = initial("page", "sort", "newest");
    const setSort = change("page", "sort");
    const layout = initial("page", "layout", "grid");
    const setLayout = change("page", "layout");
    const page = initial("page", "page", 1);
    const setPage = change("page", "page");
    const filtered = (() => filterNewsItems(news, { query, category, deputySlug, sort }))();
    const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
    const safePage = Math.min(page, totalPages);
    const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);
    const updateFilter = (fn) => {
      fn();
      setPage(1);
    };
    return cloneBlock(
      "tpl-news-archive-archive",
      [
        { value: query, onChange: (e) => updateFilter(() => setQuery(e.target.value)) },
        { value: deputySlug, onChange: (e) => updateFilter(() => setDeputySlug(e.target.value)) },
        { value: sort, onChange: (e) => updateFilter(() => setSort(e.target.value)) },
        {
          onClick: () => setLayout("grid"),
          "aria-pressed": layout === "grid",
          class: `flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${layout === "grid" ? "bg-white/15 text-white" : "text-slate-400 hover:text-white"}`,
        },
        {
          onClick: () => setLayout("list"),
          "aria-pressed": layout === "list",
          class: `flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${layout === "list" ? "bg-white/15 text-white" : "text-slate-400 hover:text-white"}`,
        },
      ],
      [
        ScrollReveal({ children: [cloneBlock("tpl-news-archive-heading")] }),
        Search({
          className: "pointer-events-none absolute right-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400",
        }),
        deputies.map((d) =>
          cloneBlock("tpl-news-archive-deputy", [{ identity: d.id, value: d.slug }], [d.shortName]),
        ),
        LayoutGrid({ className: "h-4 w-4" }),
        List({ className: "h-4 w-4" }),
        CATEGORIES.map((cat) => {
          const active = category === cat;
          return cloneBlock(
            "tpl-news-archive-category",
            [
              {
                identity: cat,
                "aria-selected": active,
                onClick: () => updateFilter(() => setCategory(cat)),
                class: `relative rounded-lg px-3.5 py-1.5 text-[12.5px] font-semibold transition-colors whitespace-nowrap ${active ? "text-white" : "text-slate-300 hover:bg-white/[0.06] hover:text-white"}`,
              },
            ],
            [active && cloneBlock("tpl-news-archive-active"), cat],
          );
        }),
        toPersianDigits(filtered.length),
        pageItems.length === 0
          ? cloneBlock("tpl-news-archive-empty", [
              {
                onClick: () =>
                  updateFilter(() => {
                    setQuery("");
                    setCategory("همه");
                    setDeputySlug("all");
                  }),
              },
            ])
          : layout === "grid"
            ? cloneBlock(
                "tpl-news-archive-grid",
                [],
                [
                  pageItems.map((item) => {
                    const dep = deputies.find((d) => d.slug === item.deputySlug);
                    return cloneBlock(
                      "tpl-news-archive-card",
                      [{ identity: item.id }, { onClick: () => onSelectArticle(item) }],
                      [
                        ArchMediaFrame({
                          label: item.aspectTag,
                          accent: dep?.accentColor,
                          secondary: dep?.secondaryColor,
                          className: "h-[168px] w-full",
                        }),
                        item.category,
                        formatJalaliShort(item.dateISO),
                        item.title,
                        item.excerpt,
                        ArrowLeft({ className: "h-4 w-4" }),
                        dep?.shortName,
                      ],
                    );
                  }),
                ],
              )
            : cloneBlock(
                "tpl-news-archive-list",
                [],
                [
                  pageItems.map((item) => {
                    const dep = deputies.find((d) => d.slug === item.deputySlug);
                    return cloneBlock(
                      "tpl-news-archive-row",
                      [{ identity: item.id }, { onClick: () => onSelectArticle(item) }],
                      [
                        item.category,
                        dep?.shortName,
                        formatJalaliDate(item.dateISO),
                        item.title,
                        item.excerpt,
                        Clock({ className: "h-3.5 w-3.5" }),
                        toPersianDigits(item.readMinutes),
                        ArrowLeft({ className: "h-3.5 w-3.5" }),
                      ],
                    );
                  }),
                ],
              ),
        totalPages > 1 &&
          cloneBlock(
            "tpl-news-archive-pagination",
            [],
            [
              Array.from({ length: totalPages }, (_, i) => i + 1).map((p) =>
                cloneBlock(
                  "tpl-news-archive-page-button",
                  [
                    {
                      identity: p,
                      onClick: () => setPage(p),
                      class: `flex h-10 min-w-10 items-center justify-center rounded-xl border px-3 text-[13px] font-bold tabular-nums transition-colors ${p === safePage ? "border-white/30 bg-[linear-gradient(135deg,#3B3B85,#236535)] text-white" : "border-white/12 bg-white/[0.05] text-slate-300 hover:border-white/30 hover:text-white"}`,
                    },
                  ],
                  [toPersianDigits(p)],
                ),
              ),
            ],
          ),
      ],
    );
  }

  mount("page", () =>
    NewsArchiveView({
      ...store,
      initialCategory: CATEGORIES.includes(query.get("category")) ? query.get("category") : "همه",
      onSelectArticle: showArticle,
    }),
  );
  const linked = store.news.find((n) => n.id === query.get("id"));
  if (linked) showArticle(linked);
})();
