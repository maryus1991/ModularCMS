(() => {
  function FadaeiView({ onNavigate }) {
    const tab = initial("page", "tab", "bio");
    const setTab = change("page", "tab");
    const lightboxTag = initial("page", "lightboxTag", null);
    const setLightboxTag = change("page", "lightboxTag");
    const tabs = [
      { id: "bio", label: "زندگینامه و شخصیت", icon: BookOpen },
      { id: "memories", label: "خاطرات و روایت‌ها", icon: ScrollText },
      { id: "quotes", label: "دل‌نوشته‌ها و وصیت", icon: Quote },
      { id: "album", label: "آلبوم تصاویر", icon: Images },
    ];
    return cloneBlock(
      "fadaei-13",
      [{ href: routeURL({ name: "congress", tab: "martyrs" }) }],
      [
        AmbientBrandBackground({}),
        ArchMediaFrame({
          label: FADAEI_PROFILE.albumTags[0],
          caption: "قاب اختصاصی یادمان",
          accent: "#E1211C",
          secondary: "#D5BC91",
          className: "h-[310px] w-full sm:h-[360px]",
        }),
        TulipEmblem({ className: "h-4.5 w-4.5" }),
        TulipEmblem({ className: "h-3.5 w-3.5" }),
        FADAEI_PROFILE.fullName,
        FADAEI_PROFILE.subtitle,
        FADAEI_PROFILE.spotlightQuote,
        FADAEI_PROFILE.timeline.map((t) =>
          cloneBlock("fadaei-1", [{ identity: t.label }], [t.label, t.value]),
        ),
        tabs.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return cloneBlock(
            "fadaei-3",
            [
              {
                identity: t.id,
                "aria-selected": active,
                onClick: () => setTab(t.id),
                class: `relative flex shrink-0 items-center gap-2 px-3 py-3.5 text-xs font-bold whitespace-nowrap transition-colors sm:px-4 sm:py-4 sm:text-[13.5px] ${active ? "text-white" : "text-slate-400 hover:text-white"}`,
              },
            ],
            [Icon({ className: "h-3.5 w-3.5 sm:h-4 sm:w-4" }), t.label, active && cloneBlock("fadaei-2")],
          );
        }),
        [
          tab === "bio" &&
            cloneBlock(
              "fadaei-5",
              [{ identity: "bio" }],
              [FADAEI_PROFILE.biography.map((p, i) => cloneBlock("fadaei-4", [{ identity: i }], [p]))],
            ),
          tab === "memories" &&
            cloneBlock(
              "fadaei-7",
              [{ identity: "memories" }],
              [
                FADAEI_PROFILE.memories.map((m, i) =>
                  cloneBlock("fadaei-6", [{ identity: i }], [m.narrator, m.title, m.excerpt, m.body]),
                ),
              ],
            ),
          tab === "quotes" &&
            cloneBlock(
              "fadaei-9",
              [{ identity: "quotes" }],
              [
                FADAEI_PROFILE.quotes.map((q, i) =>
                  cloneBlock(
                    "fadaei-8",
                    [{ identity: i }],
                    [Quote({ className: "h-5 w-5 text-[#F87171]/60" }), q.text, q.source],
                  ),
                ),
              ],
            ),
          tab === "album" &&
            cloneBlock(
              "fadaei-11",
              [{ identity: "album" }],
              [
                FADAEI_PROFILE.albumTags.map((tag, i) =>
                  cloneBlock(
                    "fadaei-10",
                    [{ identity: i, onClick: () => setLightboxTag(tag) }],
                    [
                      ArchMediaFrame({
                        label: tag,
                        caption: "کلیک برای بزرگ‌نمایی",
                        accent: "#E1211C",
                        secondary: "#D5BC91",
                        className: "h-[190px] w-full sm:h-[220px]",
                      }),
                    ],
                  ),
                ),
              ],
            ),
        ],
        [
          lightboxTag &&
            cloneBlock(
              "fadaei-12",
              [
                { onClick: () => setLightboxTag(null) },
                { onClick: (e) => e.stopPropagation() },
                { onClick: () => setLightboxTag(null) },
              ],
              [
                X({ className: "h-4 w-4" }),
                ArchMediaFrame({
                  label: lightboxTag,
                  caption: `آلبوم تصاویر ${FADAEI_PROFILE.fullName}`,
                  accent: "#E1211C",
                  secondary: "#D5BC91",
                  className: "h-[280px] w-full sm:h-[420px]",
                }),
              ],
            ),
        ],
      ],
    );
  }

  state.page.tab = allowed("tab", ["bio", "memories", "quotes", "album"]);
  mount("page", () => FadaeiView({ onNavigate }));
})();
