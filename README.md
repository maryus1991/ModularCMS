<div align="center">

# ModularCMS

**Build, manage, and scale organizational content with a modular Django CMS.**

A modular, domain-driven content management system built on Django for organizational websites, hierarchical departments, events, dynamic forms, and centralized site configuration—featuring Persian (RTL) localization, Jalali calendar display, and a Rust-backed template renderer.

[![Python](https://img.shields.io/badge/Python-%3E%3D3.14-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.1.4%20(%3E%3D5.2)-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![License](https://img.shields.io/badge/License-BSD--3--Clause%20%2B%20Proprietary%20Templates-blue)](./LICENSE)
[![Last Commit](https://img.shields.io/github/last-commit/maryus1991/ModularCMS/master)](https://github.com/maryus1991/ModularCMS/commits/master)
[![GitHub Issues](https://img.shields.io/github/issues/maryus1991/ModularCMS)](https://github.com/maryus1991/ModularCMS/issues)

[Repository](https://github.com/maryus1991/ModularCMS) · [Report Bug](https://github.com/maryus1991/ModularCMS/issues) · [Request Feature](https://github.com/maryus1991/ModularCMS/issues)

</div>

---

## Table of Contents

- [About ModularCMS](#about-modularcms)
- [Features](#features)
  - [Content Management](#content-management)
  - [Department Management](#department-management)
  - [Event Management](#event-management)
  - [Dynamic Form Builder](#dynamic-form-builder)
  - [User and Access Management](#user-and-access-management)
  - [Website Settings and Caching](#website-settings-and-caching)
  - [Localization and Rich Text Editing](#localization-and-rich-text-editing)
- [Technology Stack](#technology-stack)
- [Project Architecture](#project-architecture)
  - [Directory Structure](#directory-structure)
  - [Application Responsibilities](#application-responsibilities)
  - [Architecture Diagram](#architecture-diagram)
  - [URL Routes](#url-routes)
- [Installation and Setup](#installation-and-setup)
- [Configuration and Environment Variables](#configuration-and-environment-variables)
- [Database and Core Models](#database-and-core-models)
- [Development Workflow](#development-workflow)
- [Security Considerations](#security-considerations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgments and Links](#acknowledgments-and-links)

---

## About ModularCMS

**ModularCMS** organizes an institution's web presence into independent, focused Django applications—each owning its own models, admin configuration, views, URLs, and tests. Instead of cramming editorial publishing, organizational hierarchies, events, forms, and site chrome into a single monolithic app, every domain stays isolated and builds on shared conventions provided by `common/`.

### Problems It Solves

- **Fragmented organizational publishing:** Connects articles, events, and forms directly to hierarchical departments without duplicating structure.
- **Rigid data collection:** Provides a database-driven dynamic form builder with server-side validation, Jalali date normalization, file upload inspection, and nested Django Admin editing.
- **N+1 query bottlenecks:** Public detail and list views use explicit `select_related`, scoped `Prefetch`, `.only()` / `.defer()`, and single-query `FilteredRelation` lookups.
- **Scattered configuration:** Consolidates nine singleton site-settings models behind a single atomic Django Admin page with targeted cache invalidation.
- **Persian/RTL readiness:** Ships with `LANGUAGE_CODE = 'fa'`, `TIME_ZONE = 'Asia/Tehran'`, Jalali display formatting (keeping UTC/Gregorian storage intact), RTL CKEditor 5 styling, and bundled `Vazirmatn` webfonts.

### Common Use Cases

- Organizational and institutional portals.
- Multi-department websites with parent-child hierarchies, working groups, and core objectives.
- Editorial, blog, and news publishing with SEO metadata and downloadable attachments.
- Event publishing with schedules, galleries, announcements, and testimonial/comment entries.
- Dynamic registration forms, surveys, and document submission workflows.
- Role-aware user management using Django groups, permissions, custom user types, and account lockout protection.
- Centralized branding, header, footer, social links, and per-section page configuration.

---

## Features

### Content Management

Implemented in [`post/`](./post/):

- **Categorized publishing:** `PostCategory` and `Post` models with unique slugs, reading time (`reading_time`), tags, `published_at` timestamps, and soft-delete/activation flags inherited from `BaseModel`.
- **Department linking:** Optional `ForeignKey` (`on_delete=SET_NULL`) connecting posts to a `Department`; `category` uses `PROTECT` to prevent accidental orphan deletion.
- **SEO & structured-data metadata:** `seo_title`, `seo_description`, `focus_keyword`, and `schema_type` (`Article`, `BlogPosting`, `NewsArticle`). The Django Admin displays a live search-result snippet preview and completion status badge (`کامل` / `نیازمند تکمیل`).
- **Media, links, and attachments:** Resized `logo` and `image` fields (with `logo_alt` and `image_alt` accessibility text), optional external link fields (`link`, `link_name`, `link_description`), and an optional downloadable file attachment (`file`).
- **Indexed queries:** Composite database indexes on `(is_active, published_at)` and `(category, is_active)` keep list filtering fast.
- **Optimized public views:** Paginated listing (18 items/page), category filtering, and eager-loaded detail pages with heavy `description` fields deferred on list views.

### Department Management

Implemented in [`department/`](./department/):

- **Hierarchical structure:** Self-referential `parent` `ForeignKey` supports parent-child organizational trees (`children` reverse relation).
- **Rich department profiles:** `name`, `short_description`, CKEditor 5 `description`, `logo`, and a `show_in_main_page` flag that controls homepage visibility.
- **Sub-entities:**
  - `DepartmentSpecializedWorkingGroup` — specialized committees/working groups linked to a department.
  - `DepartmentCoreObjective` — strategic goals and priorities linked to a department.
- **Aggregated department detail page:** [`department/views.py`](./department/views.py) loads a department's parent, children, working groups, objectives, active events, and active posts (with categories) via scoped `Prefetch` queries, deriving summary counts in memory to avoid expensive multi-join `COUNT(DISTINCT)` queries.
- **Inline admin editing:** Working groups and core objectives are editable directly inside `DepartmentAdmin`, with eager-loaded parent selectors to prevent N+1 dropdowns.

### Event Management

Implemented in [`event/`](./event/):

- **Event records:** `name`, `short_description`, CKEditor 5 `description`, `location`, `start_date` (`CharField` supporting free-form or parseable Jalali/Gregorian dates via `common.jalali.parse_and_format_start_date`), `presenter`, `logo`, and optional `department` `ForeignKey`.
- **Event sub-entities:**
  - `EventComment` — titled comment/testimonial entries with author name and title (`person`, `person_title`).
  - `EventGallery` — event photo gallery items using `ResizedImageField`.
  - `EventNotification` — rich-text announcements with an `importance` flag.
- **Department-linked event metadata:** `EventGoals` and `EventModules` are linked to `Department` (`related_name="goals"` and `"modules"`) rather than directly to `Event`, and are prefetched through `department__goals` and `department__modules` on the event detail page.
- **Linked forms:** Active `Form` records referencing an event are automatically prefetched on its detail page.
- **Admin management:** `EventAdmin` embeds comments, gallery items, and notifications as inlines; all six models are also registered individually.

### Dynamic Form Builder

Implemented in [`form/`](./form/) — one of the core highlights of ModularCMS:

- **Form management & scheduling:** `FormCategory` and `Form` support unique slugs, tags, optional links to a `Department` and/or `Event`, completion time estimate (`complication_time`), SEO fields, and enforced submission windows (`published_at` / `finished_at`).
- **Nested Admin builder:** Uses [`django-nested-admin`](https://github.com/theatlantic/django-nested-admin) (`FormAdmin` → `FormFieldInline` → `FormFieldOptionsInline`) so administrators can create a form, define ordered fields, and manage choice options on a single screen.
- **9 supported dynamic field types** (`FormField.FIELD_TYPES`):

| Type Key | Description | Server-Side Validation Highlights |
|---|---|---|
| `text` | Short single-line text | Trimmed string, max 500 chars |
| `textarea` | Multi-line text | Max 10,000 chars |
| `number` | Numeric value | Parsed finite number (no `NaN`/`Infinity`) |
| `email` | Email address | Validated with Django's `validate_email` |
| `ID` | National / student / custom ID | Normalized digits, matches `^[A-Za-z0-9_-]{3,50}$` |
| `date` | Jalali date input | Accepts Persian/Arabic/English digits, validates Jalali calendar, stores normalized ISO `YYYY-MM-DD` |
| `select` | Single choice | Matched against active `FormFieldOptions` by ID or name |
| `checkbox` | Multiple choice | Matched against active options, max 50 selected items |
| `file` | File upload | Extension allowlist, 5 MB max, magic-byte / image / archive / UTF-8 content inspection |

- **Field ordering & attachments:** Fields are ordered by `("sort_number", "id")`, support `required` enforcement, rich CKEditor 5 instructions, and an optional reference file attachment (`FormField.file`).
- **Single-query rendering:** `FormDetailView.get()` loads the form, all active fields, and all active options in **1 SQL query** via Django `FilteredRelation`, passing an `nh3`-sanitized payload serialized safely for `<script>` embedding (`serialize_json_for_script`).
- **JSON-based answer storage (no separate `Submission` model):** ModularCMS intentionally has **no** separate `Submission` table. Because `FormAnswer.field` is a non-nullable `ForeignKey` to `FormField`, `FormDetailView.post()` saves an entire form submission in **one `FormAnswer` record** anchored to the form's first active `FormField`:

```json
{
  "form_id": 12,
  "submission_ref": "form-12-a1b2c3d4e5f6",
  "submitted_at": "2026-12-25T12:00:00+00:00",
  "answers": {
    "41": "Ali Rezaei",
    "42": "2026-03-21",
    "43": {
      "filename": "resume.pdf",
      "file_path": "form/answers/2026/12/25/12/00/<uuid>_resume.pdf",
      "file_url": "/media/form/answers/2026/12/25/12/00/<uuid>_resume.pdf",
      "size": 104857
    }
  }
}
```

- **How field values and files map back:** Every key inside `json["answers"]` is the stringified `FormField.id`. In a `multipart/form-data` submission (up to 10 files per submit), the first uploaded file is attached to `FormAnswer.file` directly, while additional files are written to `default_storage` using `UploadPath("form/answers/")` and referenced inside `json["answers"]` with automatic orphan cleanup if saving fails.
- **Submission endpoints:**
  - `POST /forms/<int:pk>/detail` — primary unified endpoint accepting `multipart/form-data` or `application/json` (256 KB max JSON body, 20 requests/min rate limit per form + IP).
  - `POST /forms/<int:pk>/upload` — legacy standalone file-upload endpoint (`FormFileUploadView`, 10 requests/min rate limit) kept for backward compatibility; creates an individual `FormAnswer` row that `FormDetailView.post()` verifies for strict form/field ownership before referencing.
- **Admin inspection:** `FormAnswerAdmin` provides form/field filtering, Jalali date previews for date fields, truncated JSON previews, and safe download links.

### User and Access Management

Implemented in [`user/`](./user/):

- **Custom user model (`AUTH_USER_MODEL = 'user.User'`):** Extends Django's `AbstractUser` with:
  - `type_of_user` (`TypeOfUser` choices: `M` = Manager, `W` = Writer [default], `I` = Inspector).
  - `department` — optional `ForeignKey` (`on_delete=CASCADE`) linking users to their organizational department.
  - `login_temp` — tracks consecutive failed login attempts.
- **Custom manager (`CustomUserManager`):** Provides `managers()`, `writers()`, `inspectors()`, `active_users()`, and `locked_accounts()`, and automatically assigns `TypeOfUser.MANAGER` when creating superusers.
- **Automatic failed-login lockout:** Signal handlers in [`user/signals.py`](./user/signals.py) increment `login_temp` atomically via `F()` expressions on `user_login_failed` and deactivate accounts at **3 failed attempts**. **Superusers are excluded** from automatic lockout to prevent admin DoS attacks. Successful login resets `login_temp` to `0`.
- **Permission-aware admin actions:** `UserAdmin` exposes `lock_selected_accounts` and `unlock_selected_accounts` gated by `change` permission. Non-superuser staff cannot lock or unlock superusers or lock themselves.
- **Standard Django RBAC:** Works natively with Django's built-in `Group` and `Permission` models. The `seed_demo` command illustrates group-based roles in development.

### Website Settings and Caching

Implemented in [`settings/`](./settings/):

- **9 singleton configuration models** (all inheriting `SingletonSettingsMixin` + `BaseModel`):

| Model | Purpose |
|---|---|
| `Site` | Global identity, branding title/subtitle, logos, favicons, general metadata |
| `SiteSocialMedia` | Social network links and icons |
| `SiteHeader` | Navigation aria label, header layout & links (FK to `Site`, `SiteSocialMedia`) |
| `SiteFooter` | Footer copy, links, contact details (FK to `Site`, `SiteSocialMedia`) |
| `SiteMainPage` | Homepage sections, headings, hero/editorial copy |
| `SitePostPages` | Labels and presentation settings for `/posts/` pages |
| `SiteDepartmentPages` | Labels and presentation settings for `/departments/` pages |
| `SiteFormsPages` | Labels and presentation settings for `/forms/` pages |
| `SiteEventPages` | Labels and presentation settings for `/events/` pages |

- **Unified single-screen Admin:** Only `Site` is registered in Django Admin; opening its changelist redirects straight to the unified tabbed/sectioned form (`templates/admin/settings/unified_settings.html`) where all 9 models are validated and saved atomically (all-or-nothing transaction). Add and delete actions are disabled on `SiteAdmin`.
- **Targeted versioned caching:** [`settings/cache.py`](./settings/cache.py) stores each settings snapshot under a namespaced key (`modularcms:settings:v1:*`) with a 7-day TTL. `post_save` and `post_delete` signals invalidate only affected keys inside `transaction.on_commit(...)`—never calling `cache.clear()`.
- **Homepage output cache:** `MainView` caches the rendered homepage HTML under `KEY_HOME_PAGE_HTML` for **24 hours (`86400`s)** and automatically invalidates it whenever settings or `Department`, `Post`, `Event`, `Form`, `PostCategory`, or `FormCategory` records change.
- **Shared CBV mixin:** `SitePageSettingsMixin` attaches cached site chrome, nav departments, and page-specific settings to views via `page_settings_key` (`main`, `post`, `department`, `forms`, `event`).
- **Input validators:** `validate_safe_svg` (strict XML parsing, max 120 KB, rejects active elements/event handlers/external refs/XXE) and `validate_safe_link_url`.

### Localization and Rich Text Editing

- **Persian & RTL defaults:** `LANGUAGE_CODE = 'fa'`, `TIME_ZONE = 'Asia/Tehran'`, `USE_I18N = True`, `USE_TZ = True`.
- **Jalali calendar display:** `django-jalali-suite` converts dates in Django Admin lists/filters/widgets (`%Y/%m/%d` and `%Y/%m/%d - %H:%M`) and frontend templates (`jalali_filters` template tags) while **database storage remains standard Gregorian/UTC**.
- **Rich text editing (CKEditor 5):** Configured in [`config/settings.py`](./config/settings.py) with Persian UI (`language = "fa"`), custom RTL stylesheet (`static/css/ckeditor_rtl.css`), callout/marker styles, code blocks, tables, image resizing, word count, staff-only uploads (`jpg`, `jpeg`, `png`, `webp`, max 5 MB), and image cleanup enabled.
- **Dual template engines:** Public CBVs inheriting `BaseTemplateView` use [`django-rust-templates`](https://pypi.org/project/django-rust-templates/) (`template_engine = "rust"`), configured as `FORM_RENDERER`, alongside Django's default template backend (`"default"`) for admin and third-party apps.

---

## Technology Stack

Versions are sourced directly from [`pyproject.toml`](./pyproject.toml) and [`uv.lock`](./uv.lock).

| Category | Technology | Constraint (`pyproject.toml`) | Locked (`uv.lock`) |
|---|---|---|---|
| Language | [Python](https://www.python.org/) | `>=3.14` | — |
| Web Framework | [Django](https://www.djangoproject.com/) | `>=5.2` | `6.1.4` |
| Database (default) | [SQLite](https://www.sqlite.org/) | Built-in (`db.sqlite3`) | — |
| Template Engine | [Django Rust Templates](https://pypi.org/project/django-rust-templates/) / Django Templates | `>=0.4.3` | `0.4.3` |
| Rich Text Editor | [Django CKEditor 5](https://pypi.org/project/django-ckeditor-5/) | `>=0.2.20` | `0.2.20` |
| Jalali Calendar | [Django Jalali Suite](https://pypi.org/project/django-jalali-suite/) | `==4.2.0` | `4.2.0` |
| Nested Admin | [Django Nested Admin](https://pypi.org/project/django-nested-admin/) | `>=4.1.6` | `4.1.6` |
| Image Resizing | [Django Resized](https://pypi.org/project/django-resized/) | `>=1.0.3` | `1.0.3` |
| Image Processing | [Pillow](https://python-pillow.org/) | `>=13.0.0` | `13.0.0` |
| HTML Sanitization | [nh3](https://pypi.org/project/nh3/) | `>=0.3.8` | `0.3.8` |
| Dev Profiling | [Django Debug Toolbar](https://django-debug-toolbar.readthedocs.io/) | `>=9.0.0` | `9.0.0` |
| Dependency Manager | [uv](https://docs.astral.sh/uv/) | `pyproject.toml` + `uv.lock` | — |
| Cache (default / optional) | Django `LocMemCache` / optional `RedisCache` via `REDIS_URL`\* | Built-in | — |

> \* Note: `config/settings.py` supports switching to `django.core.cache.backends.redis.RedisCache` when `REDIS_URL` is set, but a Python Redis client package (e.g. `redis`) is **not** currently declared in `pyproject.toml`. No PostgreSQL, Celery, or Docker configuration is included in the repository.

Notable transitive packages locked in `uv.lock`: `asgiref 3.14.0`, `jalali-core 1.0.1`, `jdatetime 6.1.1`, `python-monkey-business 1.1.0`, `sqlparse 0.6.1`, `tzdata 2026.6`.

---

## Project Architecture

### Directory Structure

```text
ModularCMS/
├── config/                    # Project settings, root URLs, ASGI/WSGI entry points
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── common/                    # Shared base model, managers, admin mixins, security & Jalali helpers
│   ├── management/commands/
│   │   └── seed_demo.py       # Idempotent Persian demo data seeder
│   ├── seed/                  # Demo fixtures, generated media, and seeders
│   ├── templatetags/          # jalali_filters, pagination_tags, sanitize_filters
│   ├── admin.py               # BaseModelAdmin & Department FK N+1 optimization
│   ├── jalali.py              # Jalali formatting & input parsing helpers
│   ├── managers.py            # ActiveManager & AllObjectsManager
│   ├── models.py              # Abstract BaseModel (soft-delete, sort, timestamps)
│   ├── path.py                # UploadPath filename sanitizer + UUID prefixer
│   ├── ratelimit.py           # Cache-backed IP/scope rate limiter
│   ├── sanitizer.py           # nh3 HTML sanitizer, safe URL checker, strict SVG XML validator
│   ├── validators.py          # validate_image_size (100 KB), validate_image_content
│   ├── views.py               # BaseTemplateView (template_engine = "rust")
│   └── tests.py
├── department/                # Hierarchical departments, working groups, core objectives
├── event/                     # Events, comments, gallery, notifications, dept goals & modules
├── form/                      # Dynamic form builder, fields, options, JSON answers, file checks
├── post/                      # Categorized posts/articles with SEO metadata & attachments
├── settings/                  # 9 singleton settings models, unified admin, cache & signals
├── user/                      # Custom User model, manager, lockout signals, login view
├── static/                    # CSS, JS, Vazirmatn webfonts (OFL), icons, images, SVG patterns
├── templates/                 # Base layout, public pages, admin unified settings, login
├── manage.py
├── pyproject.toml
├── uv.lock
├── .gitignore
├── LICENSE
└── README.md
```

### Application Responsibilities

| App / Module | Responsibility | Key Exports |
|---|---|---|
| [`config/`](./config/) | Django configuration, CSP/security headers, CKEditor 5, ResizedImage, cache, URL wiring | `settings.py`, `urls.py`, `wsgi.py`, `asgi.py` |
| [`common/`](./common/) | Cross-cutting primitives, sanitization, rate limiting, Jalali utilities, demo seeding | `BaseModel`, `ActiveManager`, `BaseModelAdmin`, `BaseTemplateView`, `UploadPath`, `sanitize_html`, `is_rate_limited`, `seed_demo` |
| [`department/`](./department/) | Organizational hierarchy and department sub-units | `Department`, `DepartmentSpecializedWorkingGroup`, `DepartmentCoreObjective` |
| [`post/`](./post/) | Editorial posts, categories, SEO previews, attachments | `PostCategory`, `Post` |
| [`event/`](./event/) | Events, comments, gallery, notifications, department goals/modules | `Event`, `EventComment`, `EventGallery`, `EventNotification`, `EventGoals`, `EventModules` |
| [`form/`](./form/) | Dynamic form builder, nested admin, single-query rendering, JSON answers, upload validation | `FormCategory`, `Form`, `FormField`, `FormFieldOptions`, `FormAnswer`, `validate_dynamic_submission`, `validate_uploaded_file` |
| [`settings/`](./settings/) | Centralized singleton site/page settings, unified admin, targeted cache invalidation, homepage view | `Site`, `SiteSocialMedia`, `SiteHeader`, `SiteFooter`, `Site*Page(s)`, `SitePageSettingsMixin`, `MainView` |
| [`user/`](./user/) | Custom user model, role types, failed-login lockout signals, login view | `User`, `CustomUserManager`, `UserLoginView` |

### Architecture Diagram

Actual module dependencies, model foreign keys, and cache-invalidation signals across the seven Django apps:

```mermaid
flowchart TB
    config["config<br/>(settings, urls, wsgi/asgi)"]
    common["common<br/>(BaseModel, BaseModelAdmin,<br/>BaseTemplateView, sanitizer,<br/>ratelimit, jalali, UploadPath)"]
    settings["settings<br/>(9 Singleton models, MainView,<br/>SitePageSettingsMixin, cache/signals)"]
    user["user<br/>(Custom User, lockout signals,<br/>UserLoginView)"]
    department["department<br/>(Department tree, WorkingGroup,<br/>CoreObjective)"]
    post["post<br/>(Post, PostCategory)"]
    event["event<br/>(Event, Comment, Gallery,<br/>Notification, Goals, Modules)"]
    form["form<br/>(Form, FormCategory, FormField,<br/>FormFieldOptions, FormAnswer)"]

    config --> settings
    config --> user
    config --> department
    config --> post
    config --> event
    config --> form

    user -->|"FK: department"| department
    post -->|"FK: department (SET_NULL)"| department
    event -->|"FK: department (CASCADE)"| department
    form -->|"FK: department (SET_NULL)"| department
    form -->|"FK: event (SET_NULL)"| event

    department -.->|"detail prefetches"| post
    department -.->|"detail prefetches"| event
    event -.->|"detail prefetches"| form

    settings -.->|"MainView + signals"| department
    settings -.->|"MainView + signals"| post
    settings -.->|"MainView + signals"| event
    settings -.->|"MainView + signals"| form

    department --> common
    post --> common
    event --> common
    form --> common
    settings --> common
    user -->|"admin mixin"| common
```

### URL Routes

Defined in [`config/urls.py`](./config/urls.py) and each app's `urls.py`:

| Pattern | Name | View | Notes |
|---|---|---|---|
| `/` | `settings:main` | `MainView` | Homepage with 24h cached HTML output |
| `/login/` | `user:login` | `UserLoginView` | Custom login template |
| `/admin/login/` | `user:login` | `UserLoginView` | Registered before `admin.site.urls` |
| `/<DJANGO_ADMIN_URL>` | `admin:index` | Django Admin | Default: `/admin/` |
| `/_nested_admin/` | — | `nested_admin.urls` | Inline builder endpoints |
| `/ckeditor5/` | — | `django_ckeditor_5.urls` | Rich-text upload endpoint (`staff` only) |
| `/departments/` | `department:list` | `DepartmentListView` | Paginated (`33`/page) |
| `/departments/<int:pk>` | `department:detail` | `DepartmentDetailView` | Profile, sub-units, posts, events |
| `/posts/` | `post:list` | `PostListView` | Paginated (`18`/page) |
| `/posts/category/<int:pk>` | `post:list-by-category` | `PostListView` | Filtered by `PostCategory` |
| `/posts/<int:pk>/detail` | `post:detail` | `PostDetailView` | Full post content & SEO |
| `/events/` | `event:list` | `EventListView` | Paginated (`18`/page) |
| `/events/<int:pk>` | `event:detail` | `EventDetailView` | Event, gallery, comments, notifications, forms |
| `/forms/` | `form:list` | `FormListView` | Paginated (`18`/page) |
| `/forms/category/<int:pk>` | `form:list-by-category` | `FormListView` | Filtered by `FormCategory` |
| `/forms/<int:pk>/detail` | `form:detail` | `FormDetailView` | `GET` renders dynamic form; `POST` submits all answers + files |
| `/forms/<int:pk>/upload` | `form:upload` | `FormFileUploadView` | Legacy standalone file upload (`POST`) |
| `/__debug__/` | — | `debug_toolbar.urls` | Mounted only when `DJANGO_DEBUG=True` |

Media files (`MEDIA_URL = '/media/'`) are served by Django only when `DJANGO_DEBUG=True`.

---

## Installation and Setup

### Prerequisites

- **Python `>=3.14`** (required by [`pyproject.toml`](./pyproject.toml)).
- **[uv](https://docs.astral.sh/uv/)** (recommended — matches the committed `uv.lock`).
- **Database:** SQLite is preconfigured out of the box (no external database service required).
- **Optional:** Redis server (plus installing a Python Redis client package) if you want distributed caching instead of `LocMemCache`.

### 1. Clone the Repository

```bash
git clone https://github.com/maryus1991/ModularCMS.git
cd ModularCMS
```

### 2. Install Dependencies

Using `uv` (reproducible from `uv.lock`):

```bash
uv sync
```

*(Optional: activate the created environment with `source .venv/bin/activate`, or prefix commands with `uv run`.)*

### 3. Configure Environment Variables

In local development, **no `.env` file is required**—`config/settings.py` automatically defaults to `DEBUG=True`, persists a random development secret key in `.dev_secret_key` (mode `0600`), and allows `localhost` and `127.0.0.1`.

Note that `config/settings.py` reads directly from process environment variables (`os.environ`); it does **not** load `.env` files automatically via `python-dotenv`. Export variables in your shell, process manager, or container runtime (see [Configuration and Environment Variables](#configuration-and-environment-variables)).

### 4. Generate and Apply Migrations

> **Important:** None of the app `migrations/` directories currently contain committed migration files (only `__init__.py`). On a fresh clone, run `makemigrations` before `migrate`.

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
```

### 5. Create a Superuser

```bash
uv run python manage.py createsuperuser
```

`CustomUserManager.create_superuser()` automatically sets `type_of_user = "M"` (Manager).

### 6. (Optional) Seed Persian Demo Data

Populate realistic departments, demo user groups/accounts, posts, settings, events, and dynamic forms:

```bash
# Optionally specify a password for newly created demo accounts
export DEMO_SEED_PASSWORD="change-me-local-only"
uv run python manage.py seed_demo --all
```

If `DEMO_SEED_PASSWORD` is unset, `seed_demo` generates a random temporary password and prints it once to stdout.

### 7. Run the Development Server

```bash
uv run python manage.py runserver
```

- Public site: `http://127.0.0.1:8000/`
- Django Admin: `http://127.0.0.1:8000/admin/`
- Debug Toolbar: enabled automatically while `DJANGO_DEBUG=True` on `127.0.0.1` / `localhost`.

### 8. Collecting Static Files (Production Note)

```bash
DJANGO_DEBUG=False \
DJANGO_SECRET_KEY="<strong-random-secret>" \
DJANGO_ALLOWED_HOSTS="example.com" \
uv run python manage.py collectstatic
```

> **Caveat:** In [`config/settings.py`](./config/settings.py), when `DEBUG=False`, `STATIC_ROOT` is set to `BASE_DIR / 'static'`—the same directory used as `STATICFILES_DIRS` when `DEBUG=True`. Review or adjust `STATIC_ROOT` before serving in production if you need source and collected static assets separated.

---

## Configuration and Environment Variables

All environment variables read across the repository (verified from [`config/settings.py`](./config/settings.py), [`common/seed/seeders.py`](./common/seed/seeders.py), `manage.py`, `config/asgi.py`, and `config/wsgi.py`):

| Variable | Required | Default | Description |
|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | No | `config.settings` | Django settings module path |
| `DJANGO_DEBUG` | No | `True` | Accepts `1`, `true`, `yes`, `on` (case-insensitive). Must be `False` in production |
| `DJANGO_SECRET_KEY` | **When `DEBUG=False`** | Auto-generated `.dev_secret_key` (dev only) | Rejects empty values or `django-insecure-` prefixes when `DEBUG=False` |
| `DJANGO_ALLOWED_HOSTS` | Recommended when `DEBUG=False` | `localhost,127.0.0.1` (dev) / `[]` (prod) | Comma-separated allowed hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | No | `[]` | Comma-separated trusted origins (e.g. `https://example.com`) |
| `DJANGO_ADMIN_URL` | No | `admin/` | Custom admin URL prefix (normalized with trailing `/`) |
| `REDIS_URL` | No | `""` (uses `LocMemCache`) | Enables `RedisCache` with `KEY_PREFIX = "modularcms"` (requires installing a Redis client package separately) |
| `DJANGO_SECURE_SSL_REDIRECT` | No | `True` (when `DEBUG=False`) | Controls HTTPS redirect in production |
| `DJANGO_SECURE_HSTS_SECONDS` | No | `31536000` (when `DEBUG=False`) | HSTS `max-age` header value in production |
| `DJANGO_EMAIL_BACKEND` | No | `console` (dev) / `smtp` (prod) | Dotted path to Django email backend |
| `DEMO_SEED_PASSWORD` | No | Random temporary password | Password assigned to newly created demo users by `seed_demo` |

### Reference `.env.example` Template

*(This repository does not include a `.env.example` file or `.env` loader; the template below lists only verified variables for use with your shell or deployment platform.)*

```dotenv
# Core Django
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=replace-with-a-strong-random-secret
DJANGO_ALLOWED_HOSTS=example.com,www.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
DJANGO_ADMIN_URL=admin/

# Security (applied when DJANGO_DEBUG=False)
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SECURE_HSTS_SECONDS=31536000

# Optional cache backend (install a Redis client package before enabling)
# REDIS_URL=redis://127.0.0.1:6379/1

# Email
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend

# Optional local demo seeding only
# DEMO_SEED_PASSWORD=replace-with-dev-only-password
```

### Non-Environment-Driven Settings

The following settings are currently defined directly in [`config/settings.py`](./config/settings.py):

- **Database:** `django.db.backends.sqlite3` at `BASE_DIR / 'db.sqlite3'`.
- **Templates & Forms:** Dual engines — `rust` (`django_rust_templates.RustTemplates`, also set as `FORM_RENDERER`) and `default` (`DjangoTemplates`).
- **Localization:** `LANGUAGE_CODE = 'fa'`, `TIME_ZONE = 'Asia/Tehran'`, `JALALI_SUITE` defaults (`%Y/%m/%d`, `%Y/%m/%d - %H:%M`, `LIST_DISPLAY_AUTO_CONVERT = True`).
- **Static & Media:** `STATIC_URL = '/static/'`, `MEDIA_URL = '/media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`.
- **Image Resizing (`django-resized`):** Default max `1920x1080`, quality `82`, `WEBP` output, metadata stripped (`KEEP_META = False`), rotation normalized.
- **Upload / Request Caps:** `DATA_UPLOAD_MAX_MEMORY_SIZE = 10 MB`, `FILE_UPLOAD_MAX_MEMORY_SIZE = 5 MB`, `DATA_UPLOAD_MAX_NUMBER_FIELDS = 200`.
- **Cookies & Sessions:** `SESSION_COOKIE_AGE = 60 * 60 * 12` (12 hours; inline comment currently reads `# 24 hours`—see [Security Considerations](#security-considerations)), `HttpOnly` and `SameSite=Lax` on both session and CSRF cookies, `Secure` flags enabled when `DEBUG=False`.
- **Content Security Policy:** Uses Django 6.1's built-in `ContentSecurityPolicyMiddleware` with `SECURE_CSP` (`default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `frame-ancestors 'none'`, `form-action 'self'`; currently permits `'unsafe-inline'` for `script-src` and `style-src` for existing templates).
- **CKEditor 5:** Persian RTL editor config shared under `"default"` and `"extends"`, staff-only upload permission, allowed types `["jpg", "jpeg", "png", "webp"]`, max 5 MB, image cleanup enabled.

---

## Database and Core Models

### Shared Base Classes

- **`common.models.BaseModel`** (abstract): Inherited by all domain and settings models (except `user.User`). Provides `created_at`, `updated_at`, `is_active` (`True`), `is_deleted` (`False`), and `sort_number` (`0`), ordered by `("-sort_number", "-id", "-created_at")`.
- **Managers:**
  - `objects = AllObjectsManager()` — returns every record including inactive/soft-deleted rows (used in Django Admin).
  - `active = ActiveManager()` — filters `is_active=True, is_deleted=False` (used in public views).
- **`settings.models.SingletonSettingsMixin`** (abstract): Adds a `singleton_key` (`default=1`, non-editable) so each settings model maintains a single active record.

### Entity-Relationship Diagram

```mermaid
erDiagram
    DEPARTMENT ||--o{ DEPARTMENT : "parent / children"
    DEPARTMENT ||--o{ DEPARTMENT_WORKING_GROUP : "specialized_working_group"
    DEPARTMENT ||--o{ DEPARTMENT_CORE_OBJECTIVE : "core_objective"
    DEPARTMENT ||--o{ USER : "users (CASCADE)"
    DEPARTMENT ||--o{ POST : "posts (SET_NULL)"
    DEPARTMENT ||--o{ EVENT : "events (CASCADE)"
    DEPARTMENT ||--o{ EVENT_GOALS : "goals (CASCADE)"
    DEPARTMENT ||--o{ EVENT_MODULES : "modules (CASCADE)"
    DEPARTMENT ||--o{ FORM : "forms (SET_NULL)"

    POST_CATEGORY ||--o{ POST : "posts (PROTECT)"

    EVENT ||--o{ EVENT_COMMENT : "comments (CASCADE)"
    EVENT ||--o{ EVENT_GALLERY : "gallery (CASCADE)"
    EVENT ||--o{ EVENT_NOTIFICATION : "notifications (CASCADE)"
    EVENT ||--o{ FORM : "forms (SET_NULL)"

    FORM_CATEGORY ||--o{ FORM : "forms (PROTECT)"
    FORM ||--o{ FORM_FIELD : "fields (CASCADE)"
    FORM_FIELD ||--o{ FORM_FIELD_OPTIONS : "options (CASCADE)"
    FORM_FIELD ||--o{ FORM_ANSWER : "answers (CASCADE)"

    SITE ||--o{ SITE_HEADER : "header (CASCADE)"
    SITE ||--o{ SITE_FOOTER : "footer (CASCADE)"
    SITE_SOCIAL_MEDIA ||--o{ SITE_HEADER : "header (CASCADE)"
    SITE_SOCIAL_MEDIA ||--o{ SITE_FOOTER : "footer (CASCADE)"
```

> Standalone singleton settings models (inheriting `SingletonSettingsMixin` + `BaseModel` with no foreign keys): `SiteMainPage`, `SitePostPages`, `SiteDepartmentPages`, `SiteFormsPages`, and `SiteEventPages`.

---

## Development Workflow

### Daily Commands

```bash
# Run Django system checks
uv run python manage.py check

# Deployment checks with production settings
DJANGO_DEBUG=False \
DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')" \
DJANGO_ALLOWED_HOSTS="example.com" \
uv run python manage.py check --deploy

# Create and apply migrations after model changes
uv run python manage.py makemigrations
uv run python manage.py migrate

# Inspect URL configuration (via Django shell)
uv run python manage.py shell -c "
from django.urls import get_resolver
def show(patterns, prefix=''):
    for p in patterns:
        if hasattr(p, 'url_patterns'):
            show(p.url_patterns, prefix + str(p.pattern))
        else:
            print(f'/{prefix}{p.pattern} -> {p.name}')
show(get_resolver().url_patterns)
"
```

### Demo Data Seeding (`seed_demo`)

[`common/management/commands/seed_demo.py`](./common/management/commands/seed_demo.py) supports scoped flags and safe resets (removes **only** demo-tagged records, leaving non-demo data untouched):

```bash
uv run python manage.py seed_demo --all        # Seed everything (default if no flag given)
uv run python manage.py seed_demo --users      # Groups and demo users only
uv run python manage.py seed_demo --content    # Departments, categories, posts, and settings
uv run python manage.py seed_demo --events     # Events, comments, gallery, notifications, goals, modules
uv run python manage.py seed_demo --forms      # Dynamic forms, fields, options, and sample answers
uv run python manage.py seed_demo --reset --all  # Delete only demo records and recreate them
```

### Automated Tests

Test suites are present in all seven Django apps (**34 test methods total**):

| App | Test File | Test Methods | Focus Areas |
|---|---|---|---|
| `common` | [`common/tests.py`](./common/tests.py) | 5 | Safe URL checks, `nh3` HTML sanitization, SVG XML/XXE rejection, `UploadPath` traversal safety, real PNG image verification |
| `department` | [`department/tests.py`](./department/tests.py) | 2 | Constant query count (no N+1), XSS sanitization, hiding inactive records |
| `event` | [`event/tests.py`](./event/tests.py) | 3 | Constant query count with/without department, XSS sanitization, hiding inactive records |
| `form` | [`form/tests.py`](./form/tests.py) | 7 | Sanitized payloads, cross-form field/file forgery rejection, submission windows, spoofed file rejection, CSRF enforcement, rate limiting |
| `post` | [`post/tests.py`](./post/tests.py) | 2 | CKEditor 5 config validity (no `null` resize values), admin assets rendering |
| `settings` | [`settings/tests.py`](./settings/tests.py) | 9 | Singleton defaults, zero-query warm cache, targeted `on_commit` invalidation, unified admin atomic validation, 24h homepage cache, SVG/URL validators, Rust template engine |
| `user` | [`user/tests.py`](./user/tests.py) | 6 | Auto-lockout (excluding superusers), reset on login, lock/unlock RBAC, session expiry check, dev secret key persistence |

Run the suite:

```bash
uv run python manage.py test
# Or target a single app:
uv run python manage.py test form
```

> **Known test discrepancy:** `user.tests` (`test_session_expires_at_24_hours_and_persists_across_requests`) expects `SESSION_COOKIE_AGE == 86400` (24 hours), while `config/settings.py` currently sets `SESSION_COOKIE_AGE = 60 * 60 * 12` (12 hours) with a `# 24 hours` comment.

### Adding a New Django Application

1. Scaffold the app:
   ```bash
   uv run python manage.py startapp my_module
   ```
2. Register `"my_module"` in `INSTALLED_APPS` in [`config/settings.py`](./config/settings.py).
3. Inherit models from `common.models.BaseModel` to gain `objects` / `active` managers, soft deletion, ordering, and timestamps.
4. Inherit admin classes from `common.admin.BaseModelAdmin` for Jalali date widgets/filters, RTL CKEditor assets, and Department FK optimization.
5. Inherit public class-based views from `settings.mixins.SitePageSettingsMixin` and `common.views.BaseTemplateView` to attach cached site chrome and render with the Rust template engine.
6. Mount `path("my-module/", include("my_module.urls"))` in [`config/urls.py`](./config/urls.py).
7. Add tests in `my_module/tests.py` and run `uv run python manage.py makemigrations && uv run python manage.py migrate`.

---

## Security Considerations

> **Disclaimer:** ModularCMS has **not** undergone a formal third-party security audit. Review all settings and conduct your own assessment before deploying to production.

### Implemented Protections

- **Production secret enforcement:** Refuses startup when `DJANGO_DEBUG=False` if `DJANGO_SECRET_KEY` is missing or starts with `django-insecure-`. Dev keys are created atomically with `0o600` permissions.
- **Brute-force account lockout:** Regular user accounts auto-lock after 3 failed logins via `user_login_failed` signal (atomic `F()` counter); superuser accounts are excluded from auto-lockout to prevent admin DoS.
- **Authorization & admin safety:** `UserAdmin` lock/unlock actions require `change` permission and prevent non-superuser staff from acting on superusers or themselves. CKEditor 5 uploads require `staff` permission.
- **CSRF & browser headers:** `CsrfViewMiddleware`, `X_FRAME_OPTIONS = "DENY"`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"`, `SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"`, `HttpOnly` + `SameSite=Lax` cookies, and Django 6.1 `ContentSecurityPolicyMiddleware`.
- **HTTPS hardening (when `DEBUG=False`):** `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, HSTS (`includeSubDomains`, `preload`), and `SECURE_PROXY_SSL_HEADER`.
- **XSS, URL & SVG sanitization:** `nh3` allowlist HTML cleaning (`sanitize_html` filter and form payload sanitization), safe URL scheme validation (`is_safe_url` / `safe_url`, blocking `javascript:`, `data:`, protocol-relative URLs, control chars, and backslashes), and strict XML SVG validation rejecting `DOCTYPE`/`ENTITY` (XXE), active tags, `on*` handlers, and external URL references.
- **Strict dynamic form upload validation:** Sanitizes filenames against path traversal, prefixes stored files with UUIDs (`UploadPath`), caps uploads at 5 MB (10 files max per submit), ignores untrusted `Content-Type` headers, and inspects actual file contents:
  - Images (`png`/`jpg`/`jpeg`/`webp`): verified with Pillow and matched to declared extension.
  - PDFs: `%PDF-` signature check.
  - DOC: OLE compound header check.
  - DOCX / ZIP: ZIP header check, max 200 entries, max 25 MB uncompressed (ZIP-bomb guard), encrypted archive rejection, archive path traversal rejection, `[Content_Types].xml` + `word/` check for DOCX, and forbidden executable/script/HTML/SVG extension check inside `.zip`.
  - TXT: rejects null bytes and verifies UTF-8 decoding.
- **Rate limiting:** Cache-backed IP/scope rate limiting (`common/ratelimit.py`) enforces 20 submissions/min on `FormDetailView.post()` and 10 uploads/min on `FormFileUploadView.post()`.
- **Cross-form integrity:** Rejects manipulated field IDs, mismatched `form_id` payloads, out-of-window submissions, and forged `file_answer_id` references belonging to other forms.

### Known Caveats & Production Recommendations

- **Session age mismatch:** `config/settings.py` sets `SESSION_COOKIE_AGE = 60 * 60 * 12` (12h) despite its `# 24 hours` comment and the test expecting 24h. Decide on the intended TTL and align both.
- **Image content validator on models:** `common.validators.validate_image_content` is implemented and unit-tested, but model `ImageField` / `ResizedImageField` declarations currently attach only `FileExtensionValidator` and `validate_image_size` (which enforces **100 KB**, even though `Department.logo`'s label mentions 50 KB). Consider adding `validate_image_content` to model fields as defense-in-depth.
- **CSP `'unsafe-inline'`:** `SECURE_CSP` currently allows `'unsafe-inline'` for `script-src` and `style-src` to stay compatible with existing templates; migrating inline code to nonces or external files will tighten XSS mitigation.
- **Custom admin URL:** Because `user/urls.py` registers `admin/login/` before `config/urls.py` mounts `settings.ADMIN_URL`, changing `DJANGO_ADMIN_URL` still leaves `/admin/login/` accessible unless `user/urls.py` is updated.
- **Distributed rate limiting:** With the default `LocMemCache`, rate-limit counters are per-process. Configure a shared cache backend (e.g. Redis) behind multi-worker deployments, and note that `get_client_ip()` reads `REMOTE_ADDR` directly (configure trusted proxy handling carefully if behind a reverse proxy).
- **Database & media serving:** Migrate from SQLite to a production RDBMS (e.g. PostgreSQL) for concurrent writes, serve `static/` and `media/` through a reverse proxy or object storage, and separate `STATIC_ROOT` from `STATICFILES_DIRS`.
- **File downloads:** Ensure uploaded user attachments served from `media/` are configured with safe headers (e.g., `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`) at the web server / proxy layer.
- **HTTPS & WSGI/ASGI server:** Run behind a production server (e.g. Gunicorn/Uvicorn) and reverse proxy with TLS termination, setting `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, and `DJANGO_CSRF_TRUSTED_ORIGINS`.

---
 
## Roadmap

### Implemented

- [x] Modular 7-app Django architecture (`common`, `department`, `event`, `form`, `post`, `settings`, `user`).
- [x] Hierarchical departments with working groups and core objectives.
- [x] Categorized posts with SEO fields, schema types, admin previews, and DB indexes.
- [x] Events with comments, galleries, notifications, and department-linked goals/modules.
- [x] Dynamic form builder with 9 field types, nested admin, single-query rendering, Jalali normalization, single-`FormAnswer` JSON storage, and deep file-content validation.
- [x] Custom `User` model with role types, failed-login lockout (superuser-safe), and permission-gated admin actions.
- [x] Unified single-screen admin for 9 singleton settings models with atomic validation and targeted `on_commit` cache invalidation.
- [x] Dual template rendering (`django-rust-templates` + `DjangoTemplates`), Persian RTL CKEditor 5, and Jalali display utilities.
- [x] Demo data seeding command (`seed_demo`) and 34 unit/integration tests across all apps.

### Planned Improvements

- [ ] Commit initial database migration files for reproducible first-time setups.
- [ ] Resolve `SESSION_COOKIE_AGE` (12h vs. 24h) mismatch and `Department.logo` label (50 KB vs. 100 KB validator).
- [ ] Separate `STATIC_ROOT` from `STATICFILES_DIRS` for production `collectstatic` runs.
- [ ] Attach `validate_image_content` to model image fields.
- [ ] Add `.env.example`, automated CI workflow, and project screenshots.
- [ ] Wire or clean up unrouted templates (`admin-dashboard.html`, `form/detail.html`, `special-deparment/*`).

### Potential Extensions

- [ ] Environment-driven database configuration (e.g., PostgreSQL via `DATABASE_URL`).
- [ ] Optional Redis dependency extra in `pyproject.toml` for multi-worker caching and rate limiting.
- [ ] Form answer CSV/Excel export and dedicated response viewer inside Django Admin.
- [ ] Tighter nonce-based Content Security Policy removing `'unsafe-inline'`.
- [ ] REST API layer (e.g., for headless frontends or mobile apps).

---

## Contributing

Contributions to the open-source components of ModularCMS are welcome. Please review the [License](#license) section first—templates, themes, layouts, frontend designs, and template-related assets are **proprietary** and require explicit prior written permission before modification or redistribution.

1. **Fork** the repository on GitHub.
2. **Create a feature branch** from `master`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
3. **Follow project conventions:**
   - Keep domain logic isolated within its Django app.
   - Reuse `common.models.BaseModel`, `common.admin.BaseModelAdmin`, `common.views.BaseTemplateView`, and `common.sanitizer` helpers where appropriate.
   - Avoid introducing N+1 queries; use `select_related`, scoped `Prefetch`, and `.only()` / `.defer()`.
4. **Make focused commits** with clear, descriptive messages.
5. **Run checks and tests** before opening a PR:
   ```bash
   uv run python manage.py check
   uv run python manage.py test
   ```
6. **Open a Pull Request** targeting `master`, describing the problem, solution, and any migration or configuration impacts.

---

## License

ModularCMS uses a **dual license** as defined in [`LICENSE`](./LICENSE):

- **Open Source Components — BSD 3-Clause License:** Source code and binary forms of the project (excluding the proprietary templates described below) are licensed under the BSD 3-Clause License. Copyright © 2026, Mostafa EbrahimZadeh.
- **Proprietary Templates — All Rights Reserved:** All templates, themes, layouts, frontend designs, template-related assets, and their associated source code included in this project are **proprietary** and are **NOT** covered by the BSD 3-Clause License. Copying, reproducing, modifying, distributing, publishing, sublicensing, commercially exploiting, or creating derivative works of those templates requires explicit prior written permission from the copyright holder.

Bundled third-party static asset licenses remain in their respective folders:
- `static/fonts/OFL.txt` — Vazirmatn webfonts (SIL Open Font License).
- `static/icons/LICENSE-Lucide.txt` — Lucide icons.

See the full text in [`LICENSE`](./LICENSE).

---

## Acknowledgments and Links

- **ModularCMS Repository:** [https://github.com/maryus1991/ModularCMS](https://github.com/maryus1991/ModularCMS)
- [Python Documentation](https://docs.python.org/3/)
- [Django Documentation](https://docs.djangoproject.com/)
- [Django CKEditor 5](https://github.com/hvlads/django-ckeditor-5)
- [Django Jalali Suite](https://pypi.org/project/django-jalali-suite/)
- [Django Nested Admin](https://github.com/theatlantic/django-nested-admin)
- [Django Resized](https://github.com/un1t/django-resized)
- [Django Rust Templates](https://pypi.org/project/django-rust-templates/)
- [nh3 HTML Sanitizer](https://nh3.readthedocs.io/)
- [Pillow](https://pillow.readthedocs.io/)
- [uv Documentation](https://docs.astral.sh/uv/)
