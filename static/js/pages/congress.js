(() => {
  function MartyrsCongressView({ martyrs, memorials, initialTab = "martyrs", initialMartyrId, onNavigate }) {
    const tab = initial("page", "tab", initialTab);
    const setTab = change("page", "tab");
    const query = initial("page", "query", "");
    const setQuery = change("page", "query");
    const selectedMartyrId = initial("page", "selectedMartyrId", initialMartyrId ?? null);
    const setSelectedMartyrId = change("page", "selectedMartyrId");
    const lightboxTag = initial("page", "lightboxTag", null);
    const setLightboxTag = change("page", "lightboxTag");

    const selectedMartyr = (() => martyrs.find((m) => m.id === selectedMartyrId) ?? null)();
    const filteredMartyrs = (() => {
      const q = normalizePersian(query);
      if (!q) return martyrs;
      return martyrs.filter((m) =>
        normalizePersian(`${m.fullName} ${m.campus} ${m.city} ${m.shortBio}`).includes(q),
      );
    })();
    const tabs = [
      { id: "martyrs", label: "شهدای دانشجومعلم", count: martyrs.length },
      { id: "about", label: "معرفی کنگره" },
      { id: "memorials", label: "یادواره و اجلاسیه", count: memorials.length },
    ];
    if (selectedMartyr) {
      return cloneBlock(
        "tpl-martyrs-congress-profile",
        [{ onClick: () => setSelectedMartyrId(null) }],
        [
          AmbientBrandBackground({}),
          ArrowRight({ className: "h-4 w-4" }),
          ArchMediaFrame({
            label: selectedMartyr.galleryTags[0] ?? "محل تصویر شهید / ۳:۴",
            accent: "#E1211C",
            secondary: "#3B3B85",
            className: "h-[300px] w-full sm:h-[340px]",
          }),
          TulipEmblem({ className: "h-4 w-4" }),
          TulipEmblem({ className: "h-3.5 w-3.5" }),
          selectedMartyr.title,
          selectedMartyr.fullName,
          selectedMartyr.shortBio,
          [
            { label: "پردیس / دانشسرا", val: selectedMartyr.campus },
            { label: "شهر", val: selectedMartyr.city },
            { label: "تاریخ تولد", val: selectedMartyr.birthYear },
            {
              label: "تاریخ و محل شهادت",
              val: `${selectedMartyr.martyrdomDate} · ${selectedMartyr.martyrdomLocation}`,
            },
          ].map((meta) =>
            cloneBlock("tpl-martyrs-congress-fact", [{ identity: meta.label }], [meta.label, meta.val]),
          ),
          selectedMartyr.id === "m-fadaei" &&
            cloneBlock(
              "tpl-martyrs-congress-fadaei",
              [{ href: routeURL({ name: "fadaei" }) }],
              [ArrowLeft({ className: "h-4 w-4" })],
            ),
          selectedMartyr.biography.map((p, i) =>
            cloneBlock("tpl-martyrs-congress-biography", [{ identity: i }], [p]),
          ),
          selectedMartyr.quotes.map((q, i) =>
            cloneBlock(
              "tpl-martyrs-congress-quote",
              [{ identity: i }],
              [Quote({ className: "h-5 w-5 text-[#F87171]/60" }), q],
            ),
          ),
          selectedMartyr.memories.map((mem, i) =>
            cloneBlock("tpl-martyrs-congress-memory", [{ identity: i }], [mem.title, mem.narrator, mem.text]),
          ),
          Images({ className: "h-4 w-4 text-[#F87171]" }),
          selectedMartyr.galleryTags.map((tag, i) =>
            cloneBlock(
              "tpl-martyrs-congress-photo",
              [{ identity: i, onClick: () => setLightboxTag(tag) }],
              [
                ArchMediaFrame({
                  label: tag,
                  caption: "کلیک برای بزرگ‌نمایی",
                  accent: "#E1211C",
                  secondary: "#236535",
                  className: "h-[180px] w-full sm:h-[210px]",
                }),
              ],
            ),
          ),
          [
            lightboxTag &&
              cloneBlock(
                "tpl-martyrs-congress-lightbox",
                [
                  { onClick: () => setLightboxTag(null) },
                  { onClick: (e) => e.stopPropagation() },
                  { onClick: () => setLightboxTag(null) },
                ],
                [
                  X({ className: "h-4 w-4" }),
                  ArchMediaFrame({
                    label: lightboxTag,
                    caption: `آلبوم تصاویر ${selectedMartyr.fullName}`,
                    accent: "#E1211C",
                    secondary: "#3B3B85",
                    className: "h-[280px] w-full sm:h-[420px]",
                  }),
                ],
              ),
          ],
        ],
      );
    }
    return cloneBlock(
      "tpl-martyrs-congress-congress",
      [{ href: routeURL({ name: "fadaei" }) }],
      [
        AmbientBrandBackground({}),
        TulipEmblem({ className: "h-6 w-6" }),
        CONGRESS_INFO.badgeLabel,
        CONGRESS_INFO.title,
        CONGRESS_INFO.fullTitle,
        CONGRESS_INFO.mission,
        TulipEmblem({ className: "h-5 w-5" }),
        ArrowLeft({ className: "h-4 w-4 text-slate-300 transition-transform group-hover:-translate-x-1" }),
        tabs.map((t) => {
          const active = tab === t.id;
          return cloneBlock(
            "tpl-martyrs-congress-tab",
            [
              {
                identity: t.id,
                "aria-selected": active,
                onClick: () => setTab(t.id),
                class: `relative flex shrink-0 items-center gap-2 px-3 py-3.5 text-xs font-bold whitespace-nowrap transition-colors sm:px-4 sm:py-4 sm:text-[13.5px] ${active ? "text-white" : "text-slate-400 hover:text-white"}`,
              },
            ],
            [
              t.label,
              typeof t.count === "number" &&
                cloneBlock("tpl-martyrs-congress-count", [], [toPersianDigits(t.count)]),
              active && cloneBlock("tpl-martyrs-congress-active"),
            ],
          );
        }),
        [
          tab === "martyrs" &&
            cloneBlock(
              "tpl-martyrs-congress-directory",
              [{ identity: "martyrs" }, { value: query, onChange: (e) => setQuery(e.target.value) }],
              [
                Search({
                  className:
                    "pointer-events-none absolute top-1/2 right-3.5 h-4 w-4 -translate-y-1/2 text-slate-400",
                }),
                filteredMartyrs.length === 0
                  ? cloneBlock("tpl-martyrs-congress-empty")
                  : cloneBlock(
                      "tpl-martyrs-congress-grid",
                      [],
                      [
                        filteredMartyrs.map((m) =>
                          cloneBlock(
                            "tpl-martyrs-congress-card",
                            [{ identity: m.id, onClick: () => setSelectedMartyrId(m.id) }],
                            [
                              ArchMediaFrame({
                                label: m.galleryTags[0] ?? "محل تصویر شهید / ۳:۴",
                                accent: "#E1211C",
                                secondary: "#3B3B85",
                                className: "h-[230px] w-full sm:h-[260px]",
                              }),
                              TulipEmblem({ className: "h-3.5 w-3.5" }),
                              m.city,
                              m.martyrdomDate,
                              m.fullName,
                              m.campus,
                              m.shortBio,
                              ArrowLeft({
                                className: "h-3.5 w-3.5 transition-transform group-hover:-translate-x-1",
                              }),
                            ],
                          ),
                        ),
                      ],
                    ),
              ],
            ),
          tab === "about" &&
            cloneBlock(
              "tpl-martyrs-congress-about",
              [{ identity: "about" }],
              [
                CONGRESS_INFO.mission,
                CONGRESS_INFO.goals.map((goal, i) =>
                  cloneBlock(
                    "tpl-martyrs-congress-goal",
                    [{ identity: i }],
                    [CheckCircle2({ className: "mt-1 h-4 w-4 shrink-0 text-[#F87171]" }), goal],
                  ),
                ),
                Users({ className: "h-4 w-4 text-[#F87171]" }),
                CONGRESS_INFO.committees.map((c, i) =>
                  cloneBlock("tpl-martyrs-congress-committee", [{ identity: i }], [c.title, c.description]),
                ),
              ],
            ),
          tab === "memorials" &&
            cloneBlock(
              "tpl-martyrs-congress-memorials",
              [{ identity: "memorials" }],
              [
                memorials.map((item) =>
                  cloneBlock(
                    "tpl-martyrs-congress-memorial",
                    [
                      { identity: item.id },
                      {
                        class: `rounded-full border px-2.5 py-0.5 font-bold ${item.status === "پیش‌رو" ? "border-[#E1211C]/35 bg-[#E1211C]/12 text-[#FCA5A5]" : "border-white/15 bg-white/[0.06] text-slate-300"}`,
                      },
                    ],
                    [
                      ArchMediaFrame({
                        label: item.aspectTag,
                        accent: item.status === "پیش‌رو" ? "#E1211C" : "#3B3B85",
                        secondary: "#236535",
                        className: "h-[185px] w-full sm:h-[210px]",
                      }),
                      item.status,
                      Calendar({ className: "h-3.5 w-3.5" }),
                      item.dateLabel,
                      item.title,
                      MapPin({ className: "h-3.5 w-3.5" }),
                      item.location,
                      item.summary,
                      item.highlights.map((h, i) =>
                        cloneBlock("tpl-martyrs-congress-highlight", [{ identity: i }], [h]),
                      ),
                      item.linkedFormId &&
                        item.status === "پیش‌رو" &&
                        cloneBlock(
                          "tpl-martyrs-congress-register",
                          [{ href: routeURL({ name: "forms", formId: item.linkedFormId }) }],
                          [ArrowLeft({ className: "h-4 w-4" })],
                        ),
                    ],
                  ),
                ),
              ],
            ),
        ],
      ],
    );
  }

  const initialTab = allowed("tab", ["martyrs", "about", "memorials"]);
  mount(
    "page",
    () =>
      MartyrsCongressView({
        ...store,
        initialTab,
        initialMartyrId: query.get("id") || query.get("martyrId"),
        onNavigate,
      }),
    () => {
      setParam("id", state.page.selectedMartyrId);
      setParam("tab", state.page.tab === "martyrs" ? null : state.page.tab);
    },
  );
})();
