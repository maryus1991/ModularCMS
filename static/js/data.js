const PERSIAN_DIGITS = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
const ARABIC_DIGITS = ["٠", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩"];
function toPersianDigits(value) {
  return String(value).replace(/\d/g, (d) => PERSIAN_DIGITS[Number(d)] ?? d);
}
function toLatinDigits(value) {
  let out = String(value);
  for (let i = 0; i < 10; i++) {
    out = out.split(PERSIAN_DIGITS[i]).join(String(i));
    out = out.split(ARABIC_DIGITS[i]).join(String(i));
  }
  return out;
}
function normalizePersian(input) {
  if (!input) return "";
  return toLatinDigits(input)
    .replace(/\u064A/g, "ی")
    .replace(/\u0649/g, "ی")
    .replace(/\u0643/g, "ک")
    .replace(/[\u064B-\u0652\u0670]/g, "")
    .replace(/\u200C/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}
function formatJalaliDate(isoDate) {
  try {
    const date = new Date(isoDate);
    if (Number.isNaN(date.getTime())) return "";
    return new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
      timeZone: "Asia/Tehran",
      day: "numeric",
      month: "long",
      year: "numeric",
    }).format(date);
  } catch {
    return toPersianDigits(isoDate.slice(0, 10));
  }
}
function formatJalaliShort(isoDate) {
  try {
    const date = new Date(isoDate);
    if (Number.isNaN(date.getTime())) return "";
    return new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
      timeZone: "Asia/Tehran",
      day: "numeric",
      month: "short",
    }).format(date);
  } catch {
    return toPersianDigits(isoDate.slice(5, 10));
  }
}
function getDaysRemaining(deadlineISO, now = Date.now()) {
  const target = new Date(deadlineISO).getTime();
  if (Number.isNaN(target)) return 0;
  return Math.ceil((target - now) / (1e3 * 60 * 60 * 24));
}
function computePortalFormStatus(form, now = Date.now()) {
  if (form.statusOverride === "ended") return "پایان‌یافته";
  if (form.statusOverride === "upcoming") return "به‌زودی";
  const deadline = new Date(form.deadlineISO).getTime();
  if (!Number.isNaN(deadline) && deadline < now) return "پایان‌یافته";
  if (form.startsAtISO) {
    const start = new Date(form.startsAtISO).getTime();
    if (!Number.isNaN(start) && start > now) return "به‌زودی";
  }
  if (typeof form.capacity === "number" && form.capacity > 0 && form.registeredCount >= form.capacity) {
    return "پایان‌یافته";
  }
  return "باز";
}
function formatDeadlineCountdown(deadlineISO, now = Date.now()) {
  const days = getDaysRemaining(deadlineISO, now);
  if (days < 0) return "مهلت پایان‌یافته";
  if (days === 0) return "آخرین روز مهلت";
  if (days === 1) return "۱ روز باقی‌مانده";
  return `${toPersianDigits(days)} روز باقی‌مانده`;
}
function escapeCsvCell(value) {
  const raw = Array.isArray(value) ? value.join("، ") : String(value ?? "");
  const trimmed = raw.replace(/\r?\n/g, " ");
  const neutralized = /^[\s]*[=+\-@\t\r]/.test(trimmed) ? `'${trimmed}` : trimmed;
  return `"${neutralized.replace(/"/g, '""')}"`;
}
function buildCsvDocument(headers, rows) {
  const bom = "\uFEFF";
  const headerLine = headers.map(escapeCsvCell).join(",");
  const bodyLines = rows.map((row) => row.map(escapeCsvCell).join(","));
  return bom + [headerLine, ...bodyLines].join("\r\n");
}
function generateTrackingCode(seed) {
  const n = seed ?? Math.floor(1e5 + Math.random() * 899999);
  return `BSJ-${toPersianDigits(n)}`;
}
function relativeIsoDays(offsetDays) {
  const d = new Date();
  d.setHours(18, 0, 0, 0);
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString();
}

function filterNewsItems(items, opts) {
  const q = normalizePersian(opts.query ?? "");
  const filtered = items.filter((item) => {
    if (opts.category && opts.category !== "همه" && item.category !== opts.category) {
      return false;
    }
    if (opts.deputySlug && opts.deputySlug !== "all" && item.deputySlug !== opts.deputySlug) {
      return false;
    }
    if (q) {
      const hay = normalizePersian(`${item.title} ${item.excerpt} ${item.category}`);
      return hay.includes(q);
    }
    return true;
  });
  return [...filtered].sort((a, b) => {
    if (opts.sort === "important") {
      if (b.importance !== a.importance) return b.importance - a.importance;
    }
    return new Date(b.dateISO).getTime() - new Date(a.dateISO).getTime();
  });
}
function validateFormStepFields(fields, answers) {
  const errors = {};
  for (const field of fields) {
    const raw = answers[field.id];
    if (field.required) {
      if (field.type === "multi") {
        if (!Array.isArray(raw) || raw.length === 0) {
          errors[field.id] = "لطفاً حداقل یک گزینه را انتخاب کنید.";
        }
      } else if (field.type === "rating") {
        if (typeof raw !== "number" || raw < 1 || raw > 5) {
          errors[field.id] = "لطفاً یک امتیاز از ۱ تا ۵ انتخاب کنید.";
        }
      } else if (!raw || String(raw).trim() === "") {
        errors[field.id] = "تکمیل این فیلد الزامی است.";
      }
    }
    if (field.id === "phone" && raw && String(raw).trim() !== "") {
      const latinPhone = toLatinDigits(String(raw)).replace(/[\s-]/g, "");
      if (!/^09\d{9}$/.test(latinPhone)) {
        errors[field.id] = "شماره تماس باید ۱۱ رقم و با ۰۹ شروع شود.";
      }
    }
    if (field.id === "studentId" && raw && String(raw).trim() !== "") {
      const latinId = toLatinDigits(String(raw)).replace(/[\s-]/g, "");
      if (!/^\d{7,12}$/.test(latinId)) {
        errors[field.id] = "شماره دانشجویی معتبر نیست.";
      }
    }
  }
  return errors;
}
function groupFieldsByStep(fields) {
  if (fields.length === 0) return [];
  const map = new Map();
  for (const field of fields) {
    const s = Math.max(1, field.step || 1);
    const list = map.get(s) ?? [];
    list.push(field);
    map.set(s, list);
  }
  return Array.from(map.entries())
    .sort((a, b) => a[0] - b[0])
    .map((entry) => entry[1]);
}

const BRAND_ASSETS = {
  basijLogo: "../assets/images/basij-logo.webp",
  baleLogo: "../assets/icons/bale-logo.webp",
  eitaaLogo: "../assets/icons/eitaa-logo.webp",
};
const SOCIAL_LINKS = [
  {
    id: "eitaa",
    label: "ایتا",
    ariaLabel: "کانال رسمی بسیج دانشجویی در ایتا",
    href: "http://eitaa.com/bsofisf",
    brandColor: "#EF7F1A",
    handle: "@bsofisf",
  },
  {
    id: "bale",
    label: "بله",
    ariaLabel: "کانال رسمی بسیج دانشجویی در بله",
    href: "http://ble.ir/bsofisf",
    brandColor: "#00C896",
    handle: "@bsofisf",
  },
  {
    id: "instagram",
    label: "اینستاگرام",
    ariaLabel: "صفحه جریان مدیا در اینستاگرام",
    href: "https://www.instagram.com/jarian.media.ir/",
    brandColor: "#E1211C",
    handle: "@jarian.media.ir",
  },
];
const CAMPUS_OPTIONS = [
  "پردیس شهید باهنر اصفهان",
  "پردیس فاطمة‌الزهرا (س) اصفهان",
  "مرکز آموزش عالی شهید رجایی",
  "مرکز آموزش عالی شهید آیت نجف‌آباد",
  "مرکز آموزش عالی علامه طباطبایی",
  "سایر مراکز استان اصفهان",
];
const INITIAL_DEPUTIES = [
  {
    id: "dep-media",
    index: "۰۱",
    slug: "media",
    name: "معاونت رسانه و فضای مجازی",
    shortName: "رسانه و فضای مجازی",
    mission: "روایت‌گری دقیق، تولید محتوای هویت‌ساز و مدیریت جریان رسانه‌ای دانشجومعلمان استان",
    description:
      "معاونت رسانه و فضای مجازی با تکیه بر شبکه خبرنگاران و تولیدکنندگان محتوای پردیس‌ها، وظیفه روایت اول از کنشگری‌های انقلابی، پوشش تصویری و متنی رویدادها، آموزش سواد رسانه‌ای و صیانت از مرجعیت خبری مجموعه را بر عهده دارد.",
    accentColor: "#3B3B85",
    secondaryColor: "#20B2BF",
    frameTag: "محل تصویر رسانه / ۴:۳",
    iconKey: "radio",
    goals: [
      "راه‌اندازی و تقویت هسته‌های روایت‌گری و گرافیک در تمام پردیس‌ها و مراکز استان",
      "پوشش سریع و دقیق بیانیه‌ها، نشست‌ها و اردوهای جهادی در بستر ایتا، بله و اینستاگرام",
      "برگزاری کارگاه‌های تخصصی مستندسازی، تدوین موبایلی، هوش مصنوعی و نویسندگی رسانه‌ای",
    ],
    workingGroups: [
      {
        title: "کارگروه خبر و روایت اول",
        description: "تنظیم گزارش‌های میدانی، پوشش لحظه‌ای رویدادها و مدیریت درگاه‌های رسمی.",
      },
      {
        title: "استودیو گرافیک و موشن",
        description: "طراحی پوسترهای هویتی، اینفوگرافیک‌های تبیینی و بسته‌های بصری مناسبتی.",
      },
      {
        title: "کارگروه رصد و سواد رسانه‌ای",
        description: "تحلیل فضای مجازی، مقابله با شبهات و آموزش تولید محتوای هدفمند.",
      },
    ],
    activeCoursesCount: 2,
    newsCount: 3,
  },
  {
    id: "dep-cultural",
    index: "۰۲",
    slug: "cultural",
    name: "معاونت فرهنگی و هنری",
    shortName: "فرهنگی و هنری",
    mission: "اعتلای زیست معنوی، هویت اسلامی-ایرانی و جریان‌های اصیل ادبی و هنری در دانشگاه",
    description:
      "این معاونت با طراحی برنامه‌های جریان‌ساز فرهنگی، حلقه‌های کتاب‌خوانی، محافل شعر و ادبیات پایداری و آیین‌های مناسبتی، فضایی زنده و اثرگذار برای رشد فکری و معنوی دانشجومعلمان فراهم می‌آورد.",
    accentColor: "#236535",
    secondaryColor: "#B8975A",
    frameTag: "محل تصویر فرهنگی / ۴:۳",
    iconKey: "feather",
    goals: [
      "تقویت پیوند فرهنگ اسلامی-ایرانی با ساحت تعلیم و تربیت معلم تراز انقلاب",
      "برگزاری جشنواره‌های کتاب، پادکست، عکاسی و هنرهای تجسمی با محوریت امیدآفرینی",
      "حمایت از هیئت‌های دانشجویی، حلقه‌های معرفتی و برنامه‌های زیارتی استان",
    ],
    workingGroups: [
      {
        title: "کارگروه کتاب و اندیشه",
        description: "مسابقات مطالعاتی، نقد کتاب و نشست‌های هم‌خوانی آثار فکری معاصر.",
      },
      {
        title: "کارگروه شعر، هنر و نمایش",
        description: "برپایی محافل ادبی، اجرای تئاتر دانشجویی و نمایشگاه‌های هویتی.",
      },
      {
        title: "کارگروه مناسبت‌ها و آیین‌ها",
        description: "برنامه‌ریزی مراسم ملی، مذهبی و گرامیداشت شهدای دانشجومعلم.",
      },
    ],
    activeCoursesCount: 2,
    newsCount: 2,
  },
  {
    id: "dep-scientific",
    index: "۰۳",
    slug: "scientific",
    name: "معاونت علمی و پژوهشی",
    shortName: "علمی و پژوهشی",
    mission: "پژوهش مسئله‌محور در حوزه تعلیم و تربیت، فناوری‌های نوین آموزشی و توانمندسازی علمی",
    description:
      "معاونت علمی و پژوهشی بر پیوند علم نافع با نیازهای واقعی آموزش و پرورش استان تمرکز دارد و از طریق حلقه‌های علمی، کارگاه‌های مهارت‌آموزی و پروژه‌های پژوهشی، دانشجومعلمان را برای ورود اثربخش به کلاس درس آماده می‌کند.",
    accentColor: "#3B3B85",
    secondaryColor: "#236535",
    frameTag: "محل تصویر علمی / ۴:۳",
    iconKey: "microscope",
    goals: [
      "هدایت پایان‌نامه‌ها و پژوهش‌های دانشجویی به‌سوی مسائل بومی آموزش و پرورش اصفهان",
      "برگزاری رویدادهای ایده‌پردازی، کارگاه‌های روش پژوهش و کاربرد فناوری در تدریس",
      "انتشار نشریات تخصصی، بسته‌های آموزشی و تجارب برتر معلمی",
    ],
    workingGroups: [
      {
        title: "هسته پژوهش‌های تربیتی",
        description: "مطالعه چالش‌های سند تحول بنیادین و ارائه راهکارهای اجرایی برای مدارس.",
      },
      {
        title: "کارگروه فناوری‌های آموزشی",
        description: "آشنایی با ابزارهای نوین تدریس، تولید محتوای تعاملی و هوش مصنوعی.",
      },
      {
        title: "کارگروه نشریات و تألیف",
        description: "تولید گاهنامه‌های علمی و حمایت از مقالات برگزیده دانشجویی.",
      },
    ],
    activeCoursesCount: 2,
    newsCount: 1,
  },
  {
    id: "dep-growth",
    index: "۰۴",
    slug: "growth",
    name: "معاونت رشد و کادرسازی",
    shortName: "رشد و کادرسازی",
    mission: "تربیت تشکیلاتی، شبکه‌سازی نیروهای مومن و انقلابی و کادرسازی برای نظام تعلیم و تربیت",
    description:
      "معاونت رشد و کادرسازی با طراحی سیرهای منظم تربیتی، اردوهای تشکیلاتی و کارگاه‌های مهارت کار گروهی و مدیریت، زمینه پرورش دانشجومعلمان مسئولیت‌پذیر، خوش‌فکر و متعهد را فراهم می‌سازد.",
    accentColor: "#236535",
    secondaryColor: "#20B2BF",
    frameTag: "محل تصویر تشکیلاتی / ۴:۳",
    iconKey: "compass",
    goals: [
      "اجرای سیرهای هدفمند رشد فکری، اخلاقی و تشکیلاتی برای ورودی‌های جدید تا سال‌آخری‌ها",
      "ارتقای توانمندی مدیران حلقه‌های صالحین و مسئولان پایگاه‌های پردیسی",
      "طراحی اردوهای معرفتی و دوره‌های تابستانه کادرسازی استانی",
    ],
    workingGroups: [
      {
        title: "کارگروه سیرهای تربیتی",
        description: "برنامه‌ریزی محتوایی و هدایت حلقه‌های هم‌اندیشی و رشد شخصی.",
      },
      {
        title: "کارگروه مهارت‌های تشکیلاتی",
        description: "آموزش مسئله‌یابی، مدیریت پروژه، فن بیان و کار تیمی منسجم.",
      },
      {
        title: "کارگروه جذب و استقبال",
        description: "معارفه هدفمند دانشجویان جدیدالورود و پیوند آنان با ساختار تشکیلات.",
      },
    ],
    activeCoursesCount: 1,
    newsCount: 2,
  },
  {
    id: "dep-policy",
    index: "۰۵",
    slug: "political",
    name: "معاونت سیاست‌ورزی و مطالبه‌گری",
    shortName: "سیاست‌ورزی و مطالبه‌گری",
    mission: "تحلیل عمیق مسائل روز، جهاد تبیین و مطالبه‌گری عقلانی و قانونمند از دستگاه‌های مرتبط",
    description:
      "معاونت سیاست‌ورزی و مطالبه‌گری به‌عنوان صدای بیدار دانشجومعلمان، با برگزاری کرسی‌های آزاداندیشی، نشست‌های تبیینی و پیگیری کارشناسی دغدغه‌های صنفی و آموزشی، نقشی مؤثر در ارتقای بصیرت و فرهنگ مطالبه‌گری دارد.",
    accentColor: "#E1211C",
    secondaryColor: "#3B3B85",
    frameTag: "محل تصویر نشست / ۴:۳",
    iconKey: "scale",
    goals: [
      "ترویج فرهنگ نقد منصفانه، مستند و مبتنی بر راهکار در موضوعات صنفی و استانی",
      "برگزاری منظم کرسی‌های آزاداندیشی، تریبون‌های آزاد و نشست‌های تحلیل سیاسی",
      "تدوین نامه‌های کارشناسی، بیانیه‌های تحلیلی و پیگیری مطالبات خوابگاهی و آموزشی",
    ],
    workingGroups: [
      {
        title: "میز تحلیل و تبیین",
        description: "بررسی تحولات ملی و منطقه‌ای و تولید یادداشت‌های تحلیلی دانشجویی.",
      },
      {
        title: "کارگروه مطالبه‌گری صنفی",
        description: "رصد مسائل رفاهی، خوابگاهی و آموزشی پردیس‌ها و مکاتبه رسمی با مسئولان.",
      },
      {
        title: "کارگروه کرسی‌های آزاداندیشی",
        description: "برگزاری مناظرات علمی و گفت‌وگوهای صریح با حضور صاحب‌نظران.",
      },
    ],
    activeCoursesCount: 1,
    newsCount: 2,
  },
  {
    id: "dep-jahadi",
    index: "۰۶",
    slug: "jihadi",
    name: "معاونت جهادی و سازندگی",
    shortName: "جهادی و سازندگی",
    mission: "خدمت‌رسانی بی‌منت، محرومیت‌زدایی آموزشی و عمرانی در مناطق کم‌برخوردار استان اصفهان",
    description:
      "گروه‌های جهادی دانشجومعلمان با روحیه ایثار و مسئولیت اجتماعی، در مناطق کم‌برخوردار شرق و غرب استان اصفهان به فعالیت‌های آموزشی، فرهنگی، مشاوره‌ای و مرمت فضاهای مدرسه می‌پردازند.",
    accentColor: "#236535",
    secondaryColor: "#E1211C",
    frameTag: "محل تصویر جهادی / ۴:۳",
    iconKey: "heart-handshake",
    goals: [
      "اعزام منظم تیم‌های جهادی آموزشی و فرهنگی به روستاهای کم‌برخوردار استان",
      "مشارکت در شاداب‌سازی، تجهیز کتابخانه و تعمیر مدارس نیازمند",
      "تقویت پیوند دانشجومعلمان با زیست واقعی دانش‌آموزان در مناطق هدف",
    ],
    workingGroups: [
      {
        title: "گروه جهادی آموزشی",
        description: "برگزاری کلاس‌های جبرانی، تقویتی و کارگاه‌های مهارتی برای دانش‌آموزان.",
      },
      {
        title: "گروه جهادی عمرانی و تجهیز",
        description: "مرمت، رنگ‌آمیزی و تأمین اقلام مورد نیاز فضاهای آموزشی مناطق هدف.",
      },
      {
        title: "کارگروه فرهنگی و مشاوره",
        description: "اجرای برنامه‌های تربیتی، ورزشی و مشاوره تحصیلی ویژه خانواده‌ها.",
      },
    ],
    activeCoursesCount: 1,
    newsCount: 1,
  },
];
const INITIAL_NEWS = [
  {
    id: "n-01",
    title: "فراخوان دوره تشکیلاتی رشد و کادرسازی معلم تراز انقلاب",
    excerpt:
      "ثبت‌نام مرحله استانی دوره تخصصی تربیت تشکیلاتی و مهارت‌های کنشگری دانشجومعلمان ویژه نیمسال جاری آغاز شد.",
    body: [
      "معاونت رشد و کادرسازی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان همزمان با آغاز فصل جدید فعالیت‌های تشکیلاتی، دوره متمرکز «معلم تراز انقلاب» را با محوریت خودسازی، کار جمعی و شناخت منظومه فکری انقلاب اسلامی برگزار می‌کند.",
      "این دوره شامل نشست‌های کارگاهی، کارگروه‌های مسئله‌محور، اردوهای میدانی و ارائه پروژه عملی ویژه پردیس‌ها و مراکز استان خواهد بود. گواهی رسمی شرکت در دوره پس از حضور منظم و ارزیابی پایانی صادر می‌شود.",
      "دانشجومعلمان علاقه‌مند می‌توانند تا پایان مهلت اعلام‌شده از طریق سامانه ثبت‌نام و پرسشنامه‌ها، اطلاعات اولیه خود را ثبت کرده و اولویت کارگروه مورد نظر را انتخاب کنند.",
    ],
    category: "اطلاعیه‌ها",
    deputySlug: "growth",
    dateISO: relativeIsoDays(-1),
    readMinutes: 4,
    urgent: true,
    featured: true,
    aspectTag: "محل تصویر گزارش / ۱۶:۹",
    importance: 100,
    linkedFormId: "f-roshd",
  },
  {
    id: "n-02",
    title: "بیانیه بسیج دانشجویی دانشگاه فرهنگیان اصفهان در روز دانشجو",
    excerpt:
      "جنبش دانشجویی همواره پرچم‌دار استکبارستیزی، بصیرت سیاسی و مطالبه‌گری عدالت‌خواهانه در مسیر اعتلای ایران اسلامی بوده است.",
    body: [
      "شانزدهم آذر یادآور بیداری، استقلال‌خواهی و ایستادگی نسل جوان دانشگاه در برابر سلطه‌طلبی بیگانگان است؛ روزی که دانشگاه ثابت کرد سنگر اندیشه و شجاعت هیچ‌گاه خاموش نمی‌ماند.",
      "بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان با تأکید بر رسالت مضاعف دانشجومعلمان در تربیت نسل آینده، خواستار توجه جدی‌تر به کیفیت آموزش‌های مهارتی، تکریم شأن معلمی و فراهم‌آوری زمینه گفت‌وگوهای صریح و کارشناسی در محیط‌های دانشگاهی است.",
      "بی‌تردید تقویت روحیه امیدآفرینی، نقد منصفانه و کنشگری مسئولانه، کلید حل بسیاری از چالش‌های پیش‌روی جامعه و نظام تعلیم و تربیت کشور خواهد بود.",
    ],
    category: "بیانیه‌ها",
    deputySlug: "political",
    dateISO: relativeIsoDays(-2),
    readMinutes: 5,
    urgent: true,
    featured: true,
    aspectTag: "محل تصویر بیانیه / ۱۶:۹",
    importance: 96,
  },
  {
    id: "n-03",
    title: "آغاز ثبت‌نام اردوی جهادی و فرهنگی مناطق کم‌برخوردار شرق اصفهان",
    excerpt:
      "اعزام گروه‌های جهادی آموزشی، عمرانی و فرهنگی دانشجومعلمان به روستاهای هدف شهرستان‌های شرق استان با محوریت عدالت آموزشی.",
    body: [
      "معاونت جهادی و سازندگی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان در راستای تحقق عدالت آموزشی و خدمت‌رسانی به دانش‌آموزان مناطق کم‌برخوردار، ثبت‌نام اردوی جهادی سه‌روزه شرق استان را آغاز کرد.",
      "در این اردو، تیم‌های داوطلب در سه محور تدریس تقویتی، مرمت و شاداب‌سازی فضاهای مدرسه و اجرای برنامه‌های فرهنگی و مشاوره‌ای فعالیت خواهند کرد. اولویت پذیرش با داوطلبان دارای آمادگی حضور در کارگاه توجیهی پیش از اعزام است.",
      "علاقه‌مندان می‌توانند بدون نیاز به ایجاد حساب کاربری، فرم ثبت‌نام مستقیم را تکمیل کرده و مهارت یا محور فعالیت پیشنهادی خود را اعلام نمایند.",
    ],
    category: "اطلاعیه‌ها",
    deputySlug: "jihadi",
    dateISO: relativeIsoDays(-3),
    readMinutes: 3,
    featured: true,
    aspectTag: "محل تصویر اردو / ۱۶:۹",
    importance: 92,
    linkedFormId: "f-jahadi",
  },
  {
    id: "n-04",
    title: "نشست تبیینی و سیاست‌ورزی دانشجویی در پردیس شهید باهنر",
    excerpt:
      "بررسی نسبت میان معلمی، کنشگری مدنی و مسئولیت‌پذیری اجتماعی با حضور استادان و فعالان تشکیلاتی استان برگزار شد.",
    body: [
      "در این نشست که با استقبال پرشور دانشجومعلمان پردیس شهید باهنر برگزار گردید، ابعاد مختلف نقش‌آفرینی فرهنگی و اجتماعی دانشجویان دانشگاه فرهنگیان در جامعه امروز مورد بحث و بررسی قرار گرفت.",
      "شرکت‌کنندگان در بخش پرسش و پاسخ، دغدغه‌های خود را درباره سازوکار مطالبه‌گری قانونی در حوزه آموزش و پرورش، کیفیت کارورزی‌ها و امکانات رفاهی پردیس‌ها مطرح کردند و مقرر شد جمع‌بندی آن در قالب بسته پیشنهادی به مسئولان استانی ارسال شود.",
    ],
    category: "گزارش رویدادها",
    deputySlug: "political",
    dateISO: relativeIsoDays(-5),
    readMinutes: 4,
    aspectTag: "محل تصویر نشست / ۱۶:۹",
    importance: 85,
  },
  {
    id: "n-05",
    title: "افتتاح کارگاه تخصصی روایت اول و مستندسازی میدانی",
    excerpt:
      "دوره عملی تولید گزارش تصویری، تدوین موبایلی و نگارش تیتر اثرگذار برای اعضای شبکه رسانه‌ای پردیس‌ها کلید خورد.",
    body: [
      "معاونت رسانه و فضای مجازی با هدف ارتقای کیفیت تولیدات خبری و تصویری در سراسر استان، کارگاه فشرده «روایت اول» را با حضور مدرسان مجرب حوزه مستندسازی و رسانه برگزار می‌کند.",
      "تمرکز این کارگاه بر پروژه‌های واقعی، تمرین میدانی در پوشش برنامه‌های دانشگاهی و انتشار آثار منتخب در کانال‌های رسمی بسیج دانشجویی در ایتا، بله و اینستاگرام خواهد بود.",
    ],
    category: "اخبار تشکیلاتی",
    deputySlug: "media",
    dateISO: relativeIsoDays(-6),
    readMinutes: 3,
    aspectTag: "محل تصویر کارگاه / ۱۶:۹",
    importance: 80,
    linkedFormId: "f-media-workshop",
  },
  {
    id: "n-06",
    title: "گزارش تصویری و تحلیلی رویداد کتاب‌خوانی و نقد اندیشه در پردیس فاطمة‌الزهرا (س)",
    excerpt:
      "محفل هم‌خوانی و بررسی کتاب‌های برگزیده در حوزه تربیت دینی و تمدن‌سازی نوین اسلامی با حضور بیش از ۱۲۰ دانشجومعلم.",
    body: [
      "معاونت فرهنگی و هنری در ادامه سلسله‌نشست‌های مطالعاتی، رویداد نقد و گفت‌وگو پیرامون تازه‌ترین آثار تربیتی و فرهنگی را با حضور پژوهشگران و برگزیدگان مسابقات کتاب‌خوانی برگزار کرد.",
      "در پایان این محفل، از سه هسته فعال مطالعاتی تقدیر شد و فراخوان دوره بعدی پویش کتاب‌خوانی ویژه تمام مراکز استان منتشر گردید.",
    ],
    category: "گزارش رویدادها",
    deputySlug: "cultural",
    dateISO: relativeIsoDays(-8),
    readMinutes: 4,
    aspectTag: "محل تصویر رویداد / ۱۶:۹",
    importance: 76,
  },
  {
    id: "n-07",
    title: "فراخوان جمع‌آوری ایده‌ها و پژوهش‌های کاربردی ویژه مدارس اصفهان",
    excerpt:
      "معاونت علمی و پژوهشی از آثار برتر در زمینه روش‌های نوین تدریس، بازی‌وارسازی آموزشی و فناوری‌های تربیتی حمایت می‌کند.",
    body: [
      "با هدف تبدیل ایده‌های خلاقانه دانشجومعلمان به بسته‌های اجرایی قابل استفاده در کلاس درس، فراخوان رویداد ایده‌پردازی علمی و پژوهشی استان منتشر شد.",
      "طرح‌های برگزیده ضمن دریافت حمایت راهنمایی تخصصی از سوی اساتید همکار، در نشست پایانی و نشریه علمی دانشجویی استان معرفی خواهند شد.",
    ],
    category: "اخبار تشکیلاتی",
    deputySlug: "scientific",
    dateISO: relativeIsoDays(-10),
    readMinutes: 4,
    aspectTag: "محل تصویر پژوهش / ۱۶:۹",
    importance: 74,
  },
  {
    id: "n-08",
    title: "پایش استانی نیازهای رفاهی، آموزشی و فرهنگی دانشجومعلمان",
    excerpt:
      "پرسشنامه بی‌نام نظرسنجی جامع با هدف اولویت‌بندی برنامه‌های فصل آینده در تمام پردیس‌ها و مراکز فعال شد.",
    body: [
      "به‌منظور تصمیم‌گیری دقیق‌تر و انعکاس بی‌واسطه دیدگاه‌های دانشجومعلمان، پرسشنامه جامع نیازسنجی فصل جاری به‌صورت کاملاً بدون نام در سامانه فرم‌ها در دسترس قرار گرفته است.",
      "تکمیل این پرسشنامه کمتر از ۴ دقیقه زمان می‌برد و نتایج آن مبنای برنامه‌ریزی معاونت‌های شش‌گانه و پیگیری مطالبات صنفی خواهد بود.",
    ],
    category: "اطلاعیه‌ها",
    deputySlug: "media",
    dateISO: relativeIsoDays(-4),
    readMinutes: 2,
    aspectTag: "محل تصویر نظرسنجی / ۱۶:۹",
    importance: 88,
    linkedFormId: "f-survey-campus",
  },
];
const INITIAL_COURSES = [
  {
    id: "c-01",
    title: "دوره تشکیلاتی رشد و کادرسازی معلم تراز انقلاب",
    deputySlug: "growth",
    campus: "پردیس شهید باهنر اصفهان",
    mode: "حضوری",
    dateLabel: "شروع: دو هفته آینده",
    sessions: "۶ نشست + اردوی پایانی",
    status: "باز",
    summary: "تربیت تشکیلاتی، کار تیمی، مدیریت حلقه و فهم عمیق رسالت معلمی.",
    linkedFormId: "f-roshd",
  },
  {
    id: "c-02",
    title: "کارگاه عملی روایت اول، عکاسی و تدوین موبایلی",
    deputySlug: "media",
    campus: "پردیس شهید باهنر / آنلاین",
    mode: "ترکیبی",
    dateLabel: "پنجشنبه‌ها ساعت ۱۴",
    sessions: "۴ جلسه عملی",
    status: "باز",
    summary: "آموزش پروژه‌محور پوشش خبری، مستندسازی سریع و تدوین حرفه‌ای.",
    linkedFormId: "f-media-workshop",
  },
  {
    id: "c-03",
    title: "کارگاه تولید محتوای آموزشی با ابزارهای هوشمند",
    deputySlug: "media",
    campus: "بستر مجازی",
    mode: "مجازی",
    dateLabel: "دوشنبه‌ها ساعت ۱۸",
    sessions: "۳ جلسه تخصصی",
    status: "به‌زودی",
    summary: "کاربرد اخلاقی و خلاقانه فناوری‌های نوین در تولید بسته‌های رسانه‌ای و تدریس.",
  },
  {
    id: "c-04",
    title: "حلقه کتاب‌خوانی و تحلیل اندیشه معاصر",
    deputySlug: "cultural",
    campus: "پردیس فاطمة‌الزهرا (س)",
    mode: "حضوری",
    dateLabel: "سه‌شنبه‌ها ساعت ۱۶",
    sessions: "۸ نشست هفتگی",
    status: "باز",
    summary: "خوانش جمعی، گفت‌وگو و جمع‌بندی یادداشت‌های دانشجویی پیرامون کتب برگزیده.",
    linkedFormId: "f-cultural-book",
  },
  {
    id: "c-arma",
    title: "دوره جامع علمی و توانمندسازی «آرما»",
    subtitle: "دوره شاخص معاونت علمی و پژوهشی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    deputySlug: "scientific",
    campus: "پردیس شهید باهنر اصفهان",
    mode: "ترکیبی",
    dateLabel: "شروع فصل جدید: دو هفته آینده",
    sessions: "۸ کارگاه تخصصی + پروژه میدانی",
    status: "باز",
    isFlagship: true,
    instructor: "گروه اساتید تعلیم و تربیت و منتورهای پژوهشی استان",
    summary:
      "پرورش توانمندی پژوهشی، حل مسئله در کلاس درس، فناوری‌های آموزشی و نگارش اثرگذار ویژه دانشجومعلمان.",
    description:
      "«دوره آرما» به‌عنوان برنامه شاخص علمی و پژوهشی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان طراحی شده است تا دانشجومعلمان را از مرحله ایده و شناخت دقیق مسائل آموزش و پرورش، تا طراحی پژوهش کاربردی، کاربست ابزارهای نوین تدریس و ارائه نهایی راهکار در کلاس درس همراهی کند.",
    objectives: [
      "مسئله‌شناسی بومی چالش‌های آموزشی و تربیتی مدارس استان اصفهان",
      "تسلط بر روش‌های نوین پژوهش کاربردی، درس‌پژوهی و مستندسازی تجارب معلمی",
      "کاربست هدفمند فناوری‌های آموزشی و ابزارهای هوشمند در طراحی طرح درس",
      "شبکه‌سازی علمی دانشجومعلمان و انتشار آثار برگزیده در نشریه تخصصی استان",
    ],
    syllabus: [
      {
        title: "گام اول: مبانی پژوهش مسئله‌محور در تعلیم و تربیت",
        detail: "آشنایی با نیازهای واقعی مدارس و شیوه‌های دقیق تعریف مسئله پژوهشی.",
        duration: "۲ جلسه",
      },
      {
        title: "گام دوم: کارگاه درس‌پژوهی و طراحی آموزشی نوین",
        detail: "بازآفرینی کلاس درس، یادگیری فعال و تولید سناریوهای تعاملی تدریس.",
        duration: "۲ جلسه",
      },
      {
        title: "گام سوم: فناوری‌های آموزشی و هوش مصنوعی اخلاق‌مدار",
        detail: "معرفی ابزارهای عملی تولید محتوای آموزشی، ارزیابی و شخصی‌سازی یادگیری.",
        duration: "۲ جلسه",
      },
      {
        title: "گام چهارم: نگارش علمی، منتورینگ و ارائه پایانی",
        detail: "ویرایش مقالات دانشجویی، داوری طرح‌ها و معرفی آثار برگزیده به آموزش و پرورش.",
        duration: "۲ جلسه + اختتامیه",
      },
    ],
    announcements: [
      {
        id: "arma-a1",
        title: "انتشار برنامه زمان‌بندی کارگاه‌های مرحله نخست دوره آرما",
        dateISO: relativeIsoDays(-1),
        important: true,
        body: "جلسات حضوری مرحله نخست دوره آرما روزهای پنجشنبه از ساعت ۹ تا ۱۳ در تالار اندیشه پردیس شهید باهنر برگزار می‌شود. لینک جلسات تکمیلی مجازی پیش از هر نشست در کانال رسمی دوره ارسال خواهد شد.",
      },
      {
        id: "arma-a2",
        title: "تمدید مهلت تکمیل فرم ثبت‌نام و ارسال ایده اولیه",
        dateISO: relativeIsoDays(-3),
        body: "با توجه به استقبال دانشجومعلمان پردیس‌ها و مراکز شهرستان‌ها، مهلت ثبت‌نام در دوره جامع «آرما» تا پایان هفته آینده تمدید شد. ارسال ایده اولیه در فرم ثبت‌نام اختیاری است اما امتیاز ویژه در گروه‌بندی منتورینگ دارد.",
      },
      {
        id: "arma-a3",
        title: "اعلام زمان مصاحبه علمی و معارفه هسته‌های پژوهشی",
        dateISO: relativeIsoDays(-6),
        body: "زمان‌بندی گفت‌وگوی کوتاه معارفه پس از پایان مهلت ثبت‌نام از طریق پیامک و ایتا به متقاضیان اطلاع‌رسانی خواهد شد.",
      },
    ],
    stories: [
      {
        id: "arma-s1",
        title: "از یک دغدغه ساده در کارورزی تا طرح برگزیده مدارس",
        author: "محمدحسین نوری",
        role: "دانشجومعلم ورودی ۴۰۱ • پردیس شهید باهنر",
        tag: "روایت شرکت‌کننده",
        excerpt:
          "چطور یک پرسش روزمره سر کلاس کارورزی با راهنمایی منتورهای دوره آرما به یک بسته آموزشی کاربردی تبدیل شد.",
        body: [
          "وقتی برای نخستین‌بار وارد کلاس کارورزی شدم، همیشه حس می‌کردم بین کتاب‌های نظری دانشگاه و نیاز واقعی دانش‌آموزان فاصله وجود دارد. شرکت در دوره آرما نگاه من را به پژوهش عوض کرد.",
          "در کارگاه‌های گام دوم یاد گرفتیم به‌جای انباشتن گزارش‌های تکراری، یک مسئله کوچک اما واقعی از کلاس درس را انتخاب کنیم و روی آن سناریوی آموزشی بسازیم.",
          "امروز همان طرح در سه مدرسه دیگر هم آزمایش شده و مهم‌ترین دستاوردش برای من، باور به اثرگذاری معلم پژوهشگر است.",
        ],
      },
      {
        id: "arma-s2",
        title: "هم‌افزایی پردیس‌ها؛ وقتی پژوهش از تنهایی بیرون می‌آید",
        author: "فاطمه کریمی",
        role: "عضو هسته علمی • پردیس فاطمة‌الزهرا (س)",
        tag: "تجربه تیمی",
        excerpt:
          "تجربه کار گروهی میان دانشجویان شهرهای مختلف استان در کارگاه‌های درس‌پژوهی و نقد و بررسی آثار.",
        body: [
          "یکی از زیباترین بخش‌های دوره آرما شکل‌گیری تیم‌های علمی میان پردیس‌های مختلف استان اصفهان بود. هر گروه دیدگاه و تجربه بومی خود را روی میز می‌گذاشت.",
          "جلسات نقد همتا باعث شد نوشتن یادداشت علمی و دفاع از طرحمان بسیار پخته‌تر و شفاف‌تر شود.",
        ],
      },
      {
        id: "arma-s3",
        title: "گزارش یک روز پُرشور در رویداد ارائه پروژه‌های آرما",
        author: "دبیرخانه دوره آرما",
        role: "گزارش میدانی",
        tag: "داستان رویداد",
        excerpt:
          "مروری بر فضای صمیمی، پرسش و پاسخ‌های چالشی و داوری پروژه‌های دانشجومعلمان در اختتامیه فصل گذشته.",
        body: [
          "تالار از ابتدای صبح میزبان تیم‌هایی بود که با پوسترهای پژوهشی و نمونه‌های آموزشی خود آماده ارائه به داوران و هم‌دانشگاهی‌ها بودند.",
          "بخش ارزشمند رویداد تنها انتخاب آثار برتر نبود، بلکه پیوند میان معلمان باتجربه و دانشجومعلمان تازه‌نفس در فضایی علمی و صمیمی بود.",
        ],
      },
    ],
    galleryTags: [
      "محل تصویر دوره آرما ۱ / ۱۶:۹",
      "محل تصویر کارگاه درس‌پژوهی / ۱۶:۹",
      "محل تصویر ارائه تیم‌ها / ۱۶:۹",
      "محل تصویر اختتامیه آرما / ۱۶:۹",
    ],
    linkedFormId: "f-arma",
  },
  {
    id: "c-05",
    title: "کارگاه طراحی درس‌پژوهی و پژوهش مسئله‌محور",
    deputySlug: "scientific",
    campus: "مرکز شهید آیت نجف‌آباد",
    mode: "ترکیبی",
    dateLabel: "شروع: ماه آینده",
    sessions: "۵ جلسه کاربردی",
    status: "باز",
    summary: "از شناسایی مسئله واقعی کلاس درس تا نگارش مقاله علمی معتبر.",
    linkedFormId: "f-arma",
  },
  {
    id: "c-06",
    title: "کرسی آزاداندیشی و فن بیان در مطالبه‌گری",
    deputySlug: "political",
    campus: "پردیس شهید باهنر اصفهان",
    mode: "حضوری",
    dateLabel: "چهارشنبه‌ها ساعت ۱۵",
    sessions: "۴ نشست تعاملی",
    status: "تکمیل ظرفیت",
    summary: "مناظره حرفه‌ای، مستندسازی مطالبات و اصول گفت‌وگوی اقناعی.",
  },
  {
    id: "c-07",
    title: "دوره توجیهی و اعزام اردوی جهادی شرق اصفهان",
    deputySlug: "jihadi",
    campus: "شهرستان‌های شرق استان",
    mode: "حضوری",
    dateLabel: "اعزام پایان ماه جاری",
    sessions: "۱ جلسه توجیهی + ۳ روز اردو",
    status: "باز",
    summary: "آموزش ایمنی، برنامه‌ریزی کلاس‌های جبرانی و آشنایی با زیست منطقه هدف.",
    linkedFormId: "f-jahadi",
  },
  {
    id: "c-08",
    title: "کارگاه هنرهای تجسمی و طراحی هویت بصری",
    deputySlug: "cultural",
    campus: "پردیس فاطمة‌الزهرا (س)",
    mode: "حضوری",
    dateLabel: "شروع: فصل آینده",
    sessions: "۴ جلسه کارگاهی",
    status: "به‌زودی",
    summary: "مبانی ترکیب‌بندی، خوشنویسی معاصر و طراحی پوسترهای فرهنگی.",
  },
];
const INITIAL_FORMS = [
  {
    id: "f-arma",
    title: "ثبت‌نام دوره جامع علمی و توانمندسازی «آرما»",
    subtitle: "برنامه شاخص معاونت علمی و پژوهشی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
    kind: "registration",
    deputySlug: "scientific",
    deadlineISO: relativeIsoDays(12),
    capacity: 100,
    registeredCount: 62,
    estimatedMinutes: 3,
    fields: [
      {
        id: "fullName",
        label: "نام و نام خانوادگی",
        type: "text",
        required: true,
        placeholder: "مثلاً: امیرمحمد رضوانی",
        step: 1,
      },
      {
        id: "studentId",
        label: "شماره دانشجویی",
        type: "text",
        required: true,
        placeholder: "شماره ۹ یا ۱۰ رقمی",
        step: 1,
      },
      {
        id: "campus",
        label: "پردیس یا مرکز محل تحصیل",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 2,
      },
      {
        id: "phone",
        label: "شماره تماس جهت هماهنگی",
        type: "text",
        required: true,
        placeholder: "۰۹۱۳...",
        step: 2,
      },
      {
        id: "armaTrack",
        label: "محور علاقه‌مندی شما در دوره آرما کدام است؟",
        type: "multi",
        required: true,
        options: [
          "پژوهش مسئله‌محور مدارس",
          "درس‌پژوهی و طراحی آموزشی",
          "فناوری‌های نوین و هوش مصنوعی",
          "تألیف و نشریات علمی",
        ],
        step: 3,
      },
      {
        id: "idea",
        label: "ایده یا مسئله پیشنهادی شما (اختیاری)",
        type: "textarea",
        required: false,
        placeholder: "در صورت داشتن ایده پژوهشی یا آموزشی بنویسید...",
        step: 3,
      },
    ],
  },
  {
    id: "f-roshd",
    title: "ثبت‌نام دوره تشکیلاتی رشد و کادرسازی معلم تراز انقلاب",
    subtitle: "ویژه دانشجومعلمان تمام پردیس‌ها و مراکز دانشگاه فرهنگیان استان اصفهان",
    kind: "registration",
    deputySlug: "growth",
    deadlineISO: relativeIsoDays(9),
    capacity: 120,
    registeredCount: 74,
    estimatedMinutes: 3,
    fields: [
      {
        id: "fullName",
        label: "نام و نام خانوادگی",
        type: "text",
        required: true,
        placeholder: "مثلاً: محمدرضا صادقی",
        step: 1,
      },
      {
        id: "studentId",
        label: "شماره دانشجویی",
        type: "text",
        required: true,
        placeholder: "شماره ۹ یا ۱۰ رقمی",
        step: 1,
      },
      {
        id: "campus",
        label: "پردیس یا مرکز محل تحصیل",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 2,
      },
      {
        id: "phone",
        label: "شماره تماس جهت هماهنگی",
        type: "text",
        required: true,
        placeholder: "۰۹۱۲۳۴۵۶۷۸۹",
        step: 2,
      },
      {
        id: "track",
        label: "محور علاقه‌مندی اصلی شما در دوره چیست؟",
        type: "multi",
        required: true,
        options: [
          "مدیریت و کار تیمی",
          "تحلیل سیاسی و جهاد تبیین",
          "رسانه و روایت‌گری",
          "فعالیت‌های جهادی و تربیتی",
        ],
        step: 3,
      },
      {
        id: "readiness",
        label: "میزان آشنایی شما با فعالیت‌های تشکیلاتی",
        type: "rating",
        required: true,
        step: 3,
      },
      {
        id: "motivation",
        label: "انگیزه و انتظار شما از شرکت در این دوره",
        type: "textarea",
        required: false,
        placeholder: "به‌اختصار بنویسید...",
        step: 4,
      },
      {
        id: "attachment",
        label: "بارگذاری معرفی‌نامه یا رزومه کوتاه (اختیاری)",
        type: "file",
        required: false,
        step: 4,
      },
    ],
  },
  {
    id: "f-jahadi",
    title: "ثبت‌نام اردوی جهادی و فرهنگی شرق اصفهان",
    subtitle: "اعزام تیم‌های آموزشی، عمرانی و مشاوره‌ای به مدارس مناطق کم‌برخوردار",
    kind: "registration",
    deputySlug: "jihadi",
    deadlineISO: relativeIsoDays(14),
    capacity: 80,
    registeredCount: 46,
    estimatedMinutes: 3,
    fields: [
      {
        id: "fullName",
        label: "نام و نام خانوادگی",
        type: "text",
        required: true,
        placeholder: "نام کامل خود را وارد کنید",
        step: 1,
      },
      {
        id: "studentId",
        label: "شماره دانشجویی",
        type: "text",
        required: true,
        placeholder: "شماره دانشجویی",
        step: 1,
      },
      {
        id: "campus",
        label: "پردیس یا مرکز محل تحصیل",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 2,
      },
      {
        id: "team",
        label: "تمایل به حضور در کدام کارگروه جهادی را دارید؟",
        type: "single",
        required: true,
        options: [
          "گروه آموزشی و تقویتی",
          "گروه عمرانی و شاداب‌سازی مدرسه",
          "گروه فرهنگی و مشاوره دانش‌آموزی",
          "گروه مستندسازی و رسانه اردو",
        ],
        step: 2,
      },
      {
        id: "phone",
        label: "شماره تماس (ایتا یا پیامک)",
        type: "text",
        required: true,
        placeholder: "۰۹...",
        step: 3,
      },
      {
        id: "note",
        label: "تجربه قبلی یا مهارت ویژه",
        type: "textarea",
        required: false,
        placeholder: "اگر تجربه جهادی یا تدریس دارید بنویسید",
        step: 3,
      },
    ],
  },
  {
    id: "f-media-workshop",
    title: "ثبت‌نام کارگاه عملی روایت اول و تدوین موبایلی",
    subtitle: "با ارائه گواهی شرکت و امکان عضویت در شبکه خبرنگاران دانشجویی استان",
    kind: "registration",
    deputySlug: "media",
    deadlineISO: relativeIsoDays(6),
    capacity: 60,
    registeredCount: 38,
    estimatedMinutes: 2,
    fields: [
      {
        id: "fullName",
        label: "نام و نام خانوادگی",
        type: "text",
        required: true,
        placeholder: "نام و نام خانوادگی",
        step: 1,
      },
      {
        id: "phone",
        label: "شماره تماس جهت ارسال لینک و هماهنگی",
        type: "text",
        required: true,
        placeholder: "۰۹...",
        step: 1,
      },
      {
        id: "campus",
        label: "پردیس محل تحصیل",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 2,
      },
      { id: "level", label: "سطح فعلی مهارت شما در تولید محتوا", type: "rating", required: true, step: 2 },
      { id: "sample", label: "نمونه کار یا فایل تصویری (اختیاری)", type: "file", required: false, step: 3 },
    ],
  },
  {
    id: "f-survey-campus",
    title: "پرسشنامه جامع نیازسنجی فرهنگی و صنفی پردیس‌ها",
    subtitle: "پاسخ‌گویی کاملاً بدون نام — نظرات شما مبنای برنامه‌ریزی فصل آینده است",
    kind: "survey",
    deputySlug: "media",
    deadlineISO: relativeIsoDays(18),
    registeredCount: 162,
    estimatedMinutes: 3,
    anonymous: true,
    fields: [
      {
        id: "campus",
        label: "پردیس یا مرکز خود را انتخاب کنید",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 1,
      },
      {
        id: "priority",
        label: "مهم‌ترین اولویت برنامه‌های فصل آینده از نظر شما چیست؟",
        type: "multi",
        required: true,
        options: [
          "کارگاه‌های مهارتی معلمی",
          "کرسی‌های آزاداندیشی و مطالبه‌گری",
          "اردوهای جهادی و زیارتی",
          "پایش مسائل رفاهی و خوابگاهی",
          "تولید محتوای رسانه‌ای",
        ],
        step: 1,
      },
      {
        id: "satisfaction",
        label: "میزان رضایت کلی شما از اطلاع‌رسانی رویدادها",
        type: "rating",
        required: true,
        step: 2,
      },
      {
        id: "proposal",
        label: "پیشنهاد یا دغدغه اصلی خود را بنویسید",
        type: "textarea",
        required: false,
        placeholder: "دیدگاه شما به‌صورت کاملاً محرمانه بررسی می‌شود...",
        step: 2,
      },
    ],
  },
  {
    id: "f-cultural-book",
    title: "ثبت‌نام حلقه کتاب‌خوانی و تحلیل اندیشه معاصر",
    subtitle: "به‌همراه بسته مطالعاتی و نشست‌های نقد و بررسی هفتگی",
    kind: "registration",
    deputySlug: "cultural",
    startsAtISO: relativeIsoDays(5),
    statusOverride: "upcoming",
    deadlineISO: relativeIsoDays(25),
    capacity: 50,
    registeredCount: 0,
    estimatedMinutes: 2,
    fields: [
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
        label: "پردیس محل تحصیل",
        type: "single",
        required: true,
        options: CAMPUS_OPTIONS,
        step: 1,
      },
      { id: "phone", label: "شماره تماس", type: "text", required: true, placeholder: "۰۹...", step: 2 },
    ],
  },
  {
    id: "f-archive-survey",
    title: "نظرسنجی ارزیابی آیین گرامیداشت روز معلم",
    subtitle: "مهلت تکمیل این نظرسنجی به پایان رسیده است.",
    kind: "survey",
    deputySlug: "cultural",
    deadlineISO: relativeIsoDays(-12),
    statusOverride: "ended",
    registeredCount: 214,
    estimatedMinutes: 2,
    anonymous: true,
    fields: [
      { id: "score", label: "امتیاز کلی به کیفیت برگزاری", type: "rating", required: true, step: 1 },
      { id: "comment", label: "نقاط قوت و پیشنهادها", type: "textarea", required: false, step: 1 },
    ],
  },
];
const INITIAL_SUBMISSIONS = [
  {
    id: "s-01",
    trackingCode: "BSJ-۴۸۲۱۰۴",
    formId: "f-roshd",
    submittedAtISO: relativeIsoDays(-1),
    status: "تایید شده",
    respondentLabel: "علی‌اصغر مرادی (داده نمایشی)",
    campus: "پردیس شهید باهنر اصفهان",
    answers: {
      fullName: "علی‌اصغر مرادی",
      studentId: "۴۰۱۲۳۴۵۶۷",
      campus: "پردیس شهید باهنر اصفهان",
      phone: "۰۹۱۳۰۰۰۰۱۰۱",
      track: ["مدیریت و کار تیمی", "تحلیل سیاسی و جهاد تبیین"],
      readiness: 4,
      motivation: "تقویت مهارت کار تشکیلاتی برای فعالیت مؤثرتر در پایگاه پردیس.",
    },
  },
  {
    id: "s-02",
    trackingCode: "BSJ-۴۸۲۱۰۹",
    formId: "f-roshd",
    submittedAtISO: relativeIsoDays(-2),
    status: "در انتظار بررسی",
    respondentLabel: "زهرا رحیمی (داده نمایشی)",
    campus: "پردیس فاطمة‌الزهرا (س) اصفهان",
    answers: {
      fullName: "زهرا رحیمی",
      studentId: "۴۰۲۳۴۵۶۷۸",
      campus: "پردیس فاطمة‌الزهرا (س) اصفهان",
      phone: "۰۹۱۳۰۰۰۰۱۰۲",
      track: ["رسانه و روایت‌گری"],
      readiness: 3,
      motivation: "آشنایی با ساختار حلقه‌های تربیتی و تولید محتوای فرهنگی.",
    },
  },
  {
    id: "s-03",
    trackingCode: "BSJ-۵۰۱۹۲۰",
    formId: "f-jahadi",
    submittedAtISO: relativeIsoDays(-1),
    status: "تایید شده",
    respondentLabel: "حسین رضایی (داده نمایشی)",
    campus: "مرکز آموزش عالی شهید رجایی",
    answers: {
      fullName: "حسین رضایی",
      studentId: "۴۰۰۹۸۷۶۵۴",
      campus: "مرکز آموزش عالی شهید رجایی",
      team: "گروه آموزشی و تقویتی",
      phone: "۰۹۱۳۰۰۰۰۱۰۳",
      note: "سابقه دو دوره حضور در اردوی جهادی تابستانه.",
    },
  },
  {
    id: "s-04",
    trackingCode: "BSJ-۵۰۱۹۳۴",
    formId: "f-jahadi",
    submittedAtISO: relativeIsoDays(-3),
    status: "در انتظار بررسی",
    respondentLabel: "مریم کاظمی (داده نمایشی)",
    campus: "پردیس فاطمة‌الزهرا (س) اصفهان",
    answers: {
      fullName: "مریم کاظمی",
      studentId: "۴۰۳۱۱۲۲۳۳",
      campus: "پردیس فاطمة‌الزهرا (س) اصفهان",
      team: "گروه فرهنگی و مشاوره دانش‌آموزی",
      phone: "۰۹۱۳۰۰۰۰۱۰۴",
      note: "علاقه‌مند به برگزاری کارگاه‌های قصه‌گویی و مشاوره.",
    },
  },
  {
    id: "s-05",
    trackingCode: "BSJ-۶۱۱۰۰۲",
    formId: "f-media-workshop",
    submittedAtISO: relativeIsoDays(-2),
    status: "تایید شده",
    respondentLabel: "امیرحسین قاسمی (داده نمایشی)",
    campus: "مرکز آموزش عالی شهید آیت نجف‌آباد",
    answers: {
      fullName: "امیرحسین قاسمی",
      phone: "۰۹۱۳۰۰۰۰۱۰۵",
      campus: "مرکز آموزش عالی شهید آیت نجف‌آباد",
      level: 4,
    },
  },
  {
    id: "s-06",
    trackingCode: "BSJ-۷۲۹۴۰۱",
    formId: "f-survey-campus",
    submittedAtISO: relativeIsoDays(-1),
    status: "تایید شده",
    respondentLabel: "پاسخ‌دهنده بدون نام",
    campus: "پردیس شهید باهنر اصفهان",
    answers: {
      campus: "پردیس شهید باهنر اصفهان",
      priority: ["کارگاه‌های مهارتی معلمی", "پایش مسائل رفاهی و خوابگاهی"],
      satisfaction: 4,
      proposal: "برگزاری منظم‌تر کارگاه‌های آمادگی کارورزی و اطلاع‌رسانی زودهنگام در ایتا.",
    },
  },
];
const WEEKLY_ACTIVITY_DATA = [
  { day: "شنبه", count: 24 },
  { day: "یکشنبه", count: 38 },
  { day: "دوشنبه", count: 31 },
  { day: "سه‌شنبه", count: 52 },
  { day: "چهارشنبه", count: 47 },
  { day: "پنجشنبه", count: 64 },
  { day: "جمعه", count: 41 },
];
const CONGRESS_INFO = {
  title: "کنگره شهدا",
  fullTitle: "کنگره ملی و استانی شهدای دانشجومعلم استان اصفهان",
  badgeLabel: "دبیرخانه ویژه",
  mission:
    "پاسداشت، پژوهش مستند و بازآفرینی سیره عملی و فکری شهدای دانشجومعلم استان اصفهان برای الگوسازی معلم تراز انقلاب در میان نسل امروز.",
  goals: [
    "گردآوری، مستندسازی و دیجیتال‌سازی اسناد، تصاویر و خاطرات شهدای دانشجومعلم استان",
    "تولید آثار ادبی، رسانه‌ای و آموزشی متناسب با زیست دانشجویی و کلاس‌های درس",
    "برگزاری یادواره‌ها و اجلاسیه‌های استانی و پردیسی با محوریت پیوند معلمی و ایثار",
    "ایجاد شبکه پژوهشگران و راویان جوان برای انتقال فرهنگ شهادت در مدارس استان",
  ],
  committees: [
    {
      title: "کمیته پژوهش و اسناد",
      description: "مصاحبه با خانواده‌ها، تدوین زندگینامه‌ها و آرشیو رسمی اسناد و وصیت‌نامه‌ها.",
    },
    {
      title: "کمیته رسانه و روایت‌گری",
      description: "تولید مستندهای کوتاه، پادکست، بسته‌های تصویری و روایت‌های شبکه‌های اجتماعی.",
    },
    {
      title: "کمیته فرهنگی و هنری",
      description: "برگزاری جشنواره‌های شعر، نمایشنامه، پوستر و نمایشگاه‌های یادمان شهدا.",
    },
    {
      title: "کمیته اجرایی یادواره‌ها و اجلاسیه",
      description: "برنامه‌ریزی مراسم استانی و پردیسی، میزبانی خانواده‌های معزز شهدا و دعوت از مهمانان.",
    },
  ],
};
const INITIAL_MARTYRS = [
  {
    id: "m-fadaei",
    fullName: "شهید محمدمهدی فدایی",
    title: "شهید شاخص دانشجومعلم",
    campus: "پردیس شهید باهنر اصفهان",
    city: "اصفهان",
    birthYear: "ثبت سال تولد (قالب نمایشی)",
    martyrdomDate: "ثبت تاریخ شهادت (قالب نمایشی)",
    martyrdomLocation: "ثبت محل شهادت (قالب نمایشی)",
    shortBio: "نماد ایثار، تواضع علمی و روحیه جهادی در میان دانشجومعلمان دانشگاه فرهنگیان استان اصفهان.",
    biography: [
      "این صفحه به‌عنوان قالب اختصاصی و آراسته برای ثبت زندگینامه کامل شهید محمدمهدی فدایی طراحی شده است. پس از تکمیل اطلاعات نهایی، شرح زندگی، سوابق دانشجویی و فعالیت‌های فرهنگی ایشان در این بخش قرار می‌گیرد.",
      "روحیه خدمت‌رسانی بی‌منت، دغدغه تربیت نسل آینده و تواضع در ارتباط با هم‌دوره‌ای‌ها از برجسته‌ترین ویژگی‌های شخصیتی ایشان در روایت دوستان و استادان است.",
    ],
    quotes: [
      "«محل ثبت فراز برگزیده از وصیت‌نامه یا دل‌نوشته شهید محمدمهدی فدایی.»",
      "«مسیر معلمی، تنها انتقال درس نیست؛ ساختن دل‌هایی است که امید را زنده نگه می‌دارند.»",
    ],
    memories: [
      {
        title: "نخستین آشنایی در اردوهای دانشجویی",
        narrator: "از هم‌دوره‌ای‌های دانشگاه (قالب نمایشی)",
        text: "همیشه پیش از آنکه نام خود را برای مسئولیتی معرفی کند، آرام و بی‌صدا سخت‌ترین بخش کار را بر عهده می‌گرفت و لبخندش به کل جمع آرامش می‌داد.",
      },
    ],
    galleryTags: [
      "محل تصویر اصلی شهید فدایی / ۳:۴",
      "محل تصویر یادگاری دانشجویی / ۴:۳",
      "محل تصویر فعالیت جهادی / ۴:۳",
      "محل تصویر دست‌نوشته / ۴:۳",
    ],
  },
  {
    id: "m-02",
    fullName: "شهید دانشجومعلم (نمونه ۲)",
    title: "شهدای دانشجومعلم استان اصفهان",
    campus: "دانشسرای تربیت معلم اصفهان",
    city: "اصفهان",
    birthYear: "۱۳۴۳",
    martyrdomDate: "۱۳۶۵",
    martyrdomLocation: "منطقه عملیاتی جنوب",
    shortBio: "الگوی تعهد علمی و حضور داوطلبانه در جبهه‌های دفاع از میهن و ارزش‌های اسلامی.",
    biography: [
      "قالب آماده برای درج زندگینامه مستند شهید دانشجومعلم استان اصفهان؛ شامل دوران تحصیل در دانشسرا، ویژگی‌های اخلاقی و نحوه شهادت.",
      "اطلاعات این کارت به‌صورت کامل از طریق بخش «مدیریت کنگره شهدا و شهدا» در پنل مدیریت قابل ویرایش و جایگزینی با داده‌های رسمی است.",
    ],
    quotes: ["«در کلاس درس و در میدان ایثار، رسالت ما ساختن آینده‌ای روشن برای این سرزمین است.»"],
    memories: [
      {
        title: "دفتر یادداشت‌های معلمی",
        narrator: "راوی از خانواده شهید (قالب نمایشی)",
        text: "در واپسین دیدار، بخش زیادی از دغدغه‌هایش درباره دانش‌آموزانی بود که قرار بود سال تحصیلی بعد روی نیمکت‌های کلاسش بنشینند.",
      },
    ],
    galleryTags: ["محل تصویر شهید / ۳:۴", "محل سند یا دست‌نوشته / ۴:۳", "محل عکس یادگاری / ۴:۳"],
  },
  {
    id: "m-03",
    fullName: "شهید دانشجومعلم (نمونه ۳)",
    title: "شهدای دانشجومعلم استان اصفهان",
    campus: "پردیس شهید رجایی",
    city: "کاشان",
    birthYear: "۱۳۴۴",
    martyrdomDate: "۱۳۶۶",
    martyrdomLocation: "منطقه عملیاتی غرب",
    shortBio: "از فعالان حلقه‌های فرهنگی و معرفتی دانشسرا با روحیه‌ای خستگی‌ناپذیر در خدمت به مردم.",
    biography: ["قالب آماده برای ثبت روایت رسمی زندگی، آثار و سوابق علمی و تربیتی این شهید بزرگوار."],
    quotes: ["«معلم اگر خود چراغ راه نباشد، در دل دانش‌آموز نوری روشن نمی‌شود.»"],
    memories: [
      {
        title: "حلقه‌های مطالعاتی شبانه",
        narrator: "از همکلاسی‌های سابق (قالب نمایشی)",
        text: "برنامه‌های مطالعاتی و ورزشی خوابگاه با ابتکار و صبوری او همیشه پرنشاط و صمیمی برگزار می‌شد.",
      },
    ],
    galleryTags: ["محل تصویر شهید / ۳:۴", "محل عکس گروهی دانشسرا / ۴:۳"],
  },
  {
    id: "m-04",
    fullName: "شهید دانشجومعلم (نمونه ۴)",
    title: "شهدای دانشجومعلم استان اصفهان",
    campus: "مرکز شهید آیت نجف‌آباد",
    city: "نجف‌آباد",
    birthYear: "۱۳۴۲",
    martyrdomDate: "۱۳۶۴",
    martyrdomLocation: "منطقه عملیاتی جنوب",
    shortBio: "معلم جوانی که قلم و دفتر تدریس را با روحیه فداکاری در راه حفظ استقلال کشور پیوند زد.",
    biography: ["قالب آماده برای نمایش زندگینامه کامل، خاطرات همکاران و تصاویر آرشیوی این شهید معلم."],
    quotes: ["«پاسداری از حقیقت در میدان علم و عمل، زیباترین عبادت یک معلم است.»"],
    memories: [
      {
        title: "تواضع در برابر استادان",
        narrator: "هم‌دوره‌ای (قالب نمایشی)",
        text: "ادب و متانت او در گفت‌وگو و احترام به بزرگ‌ترها زبانزد همه دانشجویان مرکز بود.",
      },
    ],
    galleryTags: ["محل تصویر شهید / ۳:۴", "محل تصویر یادمان / ۴:۳"],
  },
  {
    id: "m-05",
    fullName: "شهید دانشجومعلم (نمونه ۵)",
    title: "شهدای دانشجومعلم استان اصفهان",
    campus: "مرکز علامه طباطبایی",
    city: "اصفهان",
    birthYear: "۱۳۴۵",
    martyrdomDate: "۱۳۶۷",
    martyrdomLocation: "منطقه عملیاتی جنوب",
    shortBio: "دغدغه‌مند عدالت آموزشی و الگوی پشتکار و معنویت در میان دانشجویان تربیت معلم.",
    biography: ["قالب آماده جهت بارگذاری زندگینامه کامل و آثار برگزیده شهید توسط دبیرخانه کنگره شهدا."],
    quotes: ["«نام و یادمان تنها در خاطره‌ها ماندگار است اگر در مسیر خدمت گام برداریم.»"],
    memories: [
      {
        title: "همراهی با دانش‌آموزان روستا",
        narrator: "دوست و همرزم (قالب نمایشی)",
        text: "در تعطیلات تابستان کلاس‌های تقویتی رایگان برای دانش‌آموزان محلات کم‌برخوردار برگزار می‌کرد.",
      },
    ],
    galleryTags: ["محل تصویر شهید / ۳:۴", "محل سند آرشیوی / ۴:۳"],
  },
  {
    id: "m-06",
    fullName: "شهید دانشجومعلم (نمونه ۶)",
    title: "شهدای دانشجومعلم استان اصفهان",
    campus: "پردیس فاطمة‌الزهرا (س)",
    city: "اصفهان",
    birthYear: "۱۳۴۱",
    martyrdomDate: "۱۳۶۵",
    martyrdomLocation: "اصفهان",
    shortBio: "نماد ایثار، تربیت دینی و ایستادگی فرهنگی در سال‌های دفاع مقدس.",
    biography: ["قالب آماده جهت تکمیل اطلاعات رسمی، عکس‌های خانوادگی و خاطرات توسط کمیته پژوهش و اسناد."],
    quotes: ["«ایمان، آگاهی و مسئولیت‌پذیری سه ستون استوار شخصیت یک معلم است.»"],
    memories: [
      {
        title: "نقش‌آفرینی در جلسات فرهنگی",
        narrator: "هم‌دوره‌ای (قالب نمایشی)",
        text: "با آرامش و دقت ویژه محتوای جلسات فرهنگی دانشسرا را آماده می‌کرد و همیشه آماده کمک به دیگران بود.",
      },
    ],
    galleryTags: ["محل تصویر شهید / ۳:۴", "محل تصویر یادمان / ۴:۳"],
  },
];
const INITIAL_MEMORIALS = [
  {
    id: "mem-01",
    title: "اجلاسیه استانی کنگره شهدای دانشجومعلم استان اصفهان",
    status: "پیش‌رو",
    dateLabel: "فصل جاری — تاریخ دقیق اعلام می‌شود",
    location: "تالار مرکزی پردیس شهید باهنر اصفهان",
    summary:
      "گردهمایی استانی خانواده‌های معظم شهدا، دانشجومعلمان و استادان با محوریت رونمایی از آثار پژوهشی و هنری کنگره.",
    highlights: [
      "رونمایی از مجموعه روایت‌های مستند شهدای دانشجومعلم",
      "تجلیل از خانواده‌های معزز شهدا و برگزیدگان جشنواره‌ها",
      "اجرای سرود و روایت‌گری میدانی دانشجویی",
    ],
    aspectTag: "محل پوستر اجلاسیه / ۱۶:۹",
    linkedFormId: "f-roshd",
  },
  {
    id: "mem-02",
    title: "یادواره پردیسی «لاله‌های کلاس درس»",
    status: "پیش‌رو",
    dateLabel: "ماه آینده",
    location: "پردیس فاطمة‌الزهرا (س) اصفهان",
    summary: "آیین بزرگداشت یاد و سیره تربیتی شهدای معلم با حضور راویان دفاع مقدس و محفل شعر پایداری.",
    highlights: [
      "خاطره‌گویی صمیمی از سیره دانشجویی شهدا",
      "نمایشگاه عکس و اسناد دست‌نویس",
      "شعرخوانی و تجلیل از آثار ادبی",
    ],
    aspectTag: "محل پوستر یادواره / ۱۶:۹",
  },
  {
    id: "mem-03",
    title: "شب شعر و روایت «معلمان آسمانی»",
    status: "برگزار شده",
    dateLabel: "پاییز گذشته",
    location: "مرکز آموزش عالی شهید آیت نجف‌آباد",
    summary:
      "محفل ادبی و هنری با حضور بیش از ۱۸۰ دانشجومعلم و قرائت سروده‌های منتخب درباره شهدای تربیت معلم.",
    highlights: [
      "قرائت ۱۵ اثر برگزیده شعر دانشجویی",
      "پخش نماهنگ مستند تولیدی کمیته رسانه",
      "اهدای لوح یادبود به برگزیدگان",
    ],
    aspectTag: "محل گزارش تصویری یادواره / ۱۶:۹",
  },
  {
    id: "mem-04",
    title: "نشست تخصصی تاریخ شفاهی شهدای دانشجومعلم",
    status: "برگزار شده",
    dateLabel: "زمستان گذشته",
    location: "پردیس شهید رجایی",
    summary: "کارگاه آموزشی و نشست تدوین استانداردهای مصاحبه و مستندسازی برای اعضای کمیته پژوهش کنگره شهدا.",
    highlights: [
      "آموزش اصول مصاحبه با خانواده‌های شهدا",
      "آشنایی با آرشیوسازی دیجیتال اسناد",
      "تقسیم کار میدانی شهرستان‌ها",
    ],
    aspectTag: "محل گزارش تصویری نشست / ۱۶:۹",
  },
];
const FADAEI_PROFILE = {
  fullName: "شهید محمدمهدی فدایی",
  subtitle: "یادمان اختصاصی بسیج دانشجویی دانشگاه فرهنگیان استان اصفهان",
  spotlightQuote:
    "«برخی نام‌ها تنها بر سنگ یادمان نوشته نمی‌شوند؛ در مسیر معلمی و خدمت، هر روز زنده می‌مانند.»",
  spotlightIntro:
    "صفحه یادمان شهید محمدمهدی فدایی، ادای احترامی است به روحیه تواضع، ایثار و پیوند عمیق اندیشه، تربیت و خدمت بی‌منت در میان دانشجومعلمان استان اصفهان.",
  timeline: [
    { label: "تولد", value: "در حال تکمیل آرشیو" },
    { label: "مسیر دانشجویی", value: "دانشگاه فرهنگیان اصفهان" },
    { label: "روحیه فعالیت", value: "فرهنگی، تربیتی و جهادی" },
    { label: "شهادت", value: "در حال تکمیل آرشیو" },
  ],
  biography: [
    "این بخش به‌صورت ویژه و با طراحی تحریریه آرام و محترمانه برای ارائه زندگینامه مستند شهید محمدمهدی فدایی آماده شده است. ساختار صفحه به گونه‌ای طراحی شده تا پس از دریافت داده‌های نهایی کمیته پژوهش و اسناد، تمامی جزئیات دوران کودکی، تحصیل، فعالیت‌های دانشجویی و سلوک معنوی ایشان با خوانایی عالی نمایش داده شود.",
    "آنچه در نخستین روایت‌های دوستان و هم‌دوره‌ای‌های ایشان تکرار می‌شود، جمع‌بودن تواضع علمی، آرامش رفتاری و حضور داوطلبانه در عرصه‌های فرهنگی و خدمت‌رسانی است؛ ویژگی‌هایی که الگویی ملموس برای دانشجومعلمان امروز به شمار می‌روند.",
    "این یادمان تلاش دارد به‌جای بزرگ‌نمایی شعارگونه، تصویر واقعی، صمیمی و اثرگذار یک انسان مسئولیت‌پذیر و مؤمن را پیش روی نسل جوان قرار دهد.",
  ],
  memories: [
    {
      title: "حضور بی‌ادعا در فعالیت‌های جمعی",
      narrator: "از هم‌دوره‌ای‌های دانشجویی (قالب روایت)",
      excerpt: "در لحظاتی که کارها پیچیده می‌شد، آرامش و پیش‌قدم شدن بی‌سروصدای او فضا را تغییر می‌داد.",
      body: "محل درج متن کامل خاطره دوستان و هم‌دوره‌ای‌های شهید محمدمهدی فدایی پس از جمع‌آوری و تایید دبیرخانه کنگره شهدا.",
    },
    {
      title: "دغدغه تربیت و آینده دانش‌آموزان",
      narrator: "از استادان و مربیان (قالب روایت)",
      excerpt: "معلمی را فقط یک شغل نمی‌دانست؛ آن را رسالتی اخلاقی برای ساختن امید در دل نوجوانان می‌دید.",
      body: "محل درج متن کامل خاطره استادان و مربیان درباره نگاه تربیتی و علمی شهید محمدمهدی فدایی.",
    },
    {
      title: "نکته سنجی و مهربانی در جمع‌های صمیمی",
      narrator: "از خانواده و نزدیکان (قالب روایت)",
      excerpt: "در سخت‌ترین روزها نیز مراقب بود لبخند و امید از اطرافیانش دریغ نشود.",
      body: "محل درج متن کامل روایت خانواده معزز شهید محمدمهدی فدایی.",
    },
  ],
  quotes: [
    {
      text: "«قالب نمایش فراز برگزیده از وصیت‌نامه یا یادداشت‌های شخصی شهید محمدمهدی فدایی — آماده جایگزینی با متن مستند.»",
      source: "وصیت‌نامه / دست‌نوشته",
    },
    {
      text: "«خدمت بی‌منت زمانی ارزش دارد که هیچ نامی در پی آن نباشد و تنها گره‌ای از کار مردم باز کند.»",
      source: "برگرفته از روایت‌های هم‌دوره‌ای‌ها",
    },
    {
      text: "«معلمی آغاز راهی است که اثرش تا سال‌ها در اندیشه و ایمان یک نسل جاری می‌ماند.»",
      source: "یادمان دانشجویی",
    },
  ],
  albumTags: [
    "محل تصویر اصلی شهید محمدمهدی فدایی / ۳:۴",
    "محل تصویر دوران دانشجویی / ۴:۳",
    "محل تصویر حضور جهادی / ۴:۳",
    "محل تصویر دست‌نوشته / ۴:۳",
    "محل تصویر یادواره / ۱۶:۹",
    "محل تصویر آرشیوی / ۴:۳",
  ],
};
