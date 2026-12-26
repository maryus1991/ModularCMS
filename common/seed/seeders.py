import os
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.storage import default_storage
from django.db.models import Q
from django.utils import timezone

from common.path import UploadPath
from common.seed.data import (
    DEMO_DEPARTMENTS,
    DEMO_EVENTS,
    DEMO_FORM_CATEGORIES,
    DEMO_FORMS,
    DEMO_GROUPS,
    DEMO_POST_CATEGORIES,
    DEMO_POSTS,
    DEMO_SEED_PREFIX,
    DEMO_SITE_SETTINGS,
    DEMO_SITE_TAG,
    DEMO_USERS,
)
from common.seed.media import build_demo_attachment, build_demo_image
from department.models import (
    Department,
    DepartmentCoreObjective,
    DepartmentSpecializedWorkingGroup,
)
from event.models import (
    Event,
    EventComment,
    EventGallery,
    EventGoals,
    EventModules,
    EventNotification,
)
from form.models import (
    Form,
    FormAnswer,
    FormCategory,
    FormField,
    FormFieldOptions,
)
from post.models import Post, PostCategory
from settings.defaults import SITE_DEFAULTS, SOCIAL_MEDIA_DEFAULTS
from settings.models import (
    Site,
    SiteFooter,
    SiteHeader,
    SiteSocialMedia,
)
from settings.services import (
    PAGE_MODEL_REGISTRY,
    get_footer_instance,
    get_header_instance,
    get_page_instance,
)

User = get_user_model()


def _field_file_exists(field_file) -> bool:
    if not field_file or not getattr(field_file, "name", ""):
        return False
    try:
        return field_file.storage.exists(field_file.name)
    except (ValueError, OSError):
        return False


def _delete_storage_path(path: str) -> None:
    if not path:
        return
    try:
        if default_storage.exists(path):
            default_storage.delete(path)
    except (ValueError, OSError):
        pass


def _delete_field_file(field_file) -> None:
    if field_file and getattr(field_file, "name", ""):
        storage = field_file.storage
        name = field_file.name
        try:
            if storage.exists(name):
                storage.delete(name)
        except (ValueError, OSError):
            pass


def _get_or_create_group(spec: dict) -> tuple[Group, bool]:
    group, created = Group.objects.get_or_create(name=spec["name"])
    perms = []
    for app_label, actions in spec["perms"]:
        for action in actions:
            perms.extend(
                Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename__startswith=f"{action}_",
                )
            )
    if perms:
        group.permissions.set(perms)
    return group, created


# =========================================================
# Reset Helpers (Strictly scoped to demo records only)
# =========================================================

def reset_forms() -> dict[str, int]:
    demo_form_slugs = [f["slug"] for f in DEMO_FORMS]
    demo_cat_slugs = [c["slug"] for c in DEMO_FORM_CATEGORIES]

    answers_qs = FormAnswer.objects.filter(json__seed_key__startswith=DEMO_SEED_PREFIX)
    answers_deleted = 0
    for ans in list(answers_qs):
        _delete_field_file(ans.file)
        payload = ans.json if isinstance(ans.json, dict) else {}
        answers_map = payload.get("answers") if isinstance(payload.get("answers"), dict) else {}
        for val in answers_map.values():
            if isinstance(val, dict) and val.get("file_path"):
                _delete_storage_path(str(val["file_path"]))
        ans.delete()
        answers_deleted += 1

    # Never cascade-delete demo forms that still hold non-demo submissions.
    forms_qs = Form.objects.filter(slug__in=demo_form_slugs)
    forms_deleted = 0
    forms_skipped = 0
    for form in list(forms_qs):
        has_non_demo_answers = (
            FormAnswer.objects.filter(field__form=form)
            .filter(
                Q(json__seed_key__isnull=True)
                | ~Q(json__seed_key__startswith=DEMO_SEED_PREFIX)
            )
            .exists()
        )
        if has_non_demo_answers:
            forms_skipped += 1
            continue
        for field in form.fields.all():
            _delete_field_file(field.file)
        form.delete()
        forms_deleted += 1

    # Form.category uses PROTECT; skip categories still referenced by any form.
    cats_qs = FormCategory.objects.filter(slug__in=demo_cat_slugs)
    cats_deleted = 0
    for cat in list(cats_qs):
        if cat.forms.exists():
            continue
        cat.delete()
        cats_deleted += 1

    result = {"form_answers": answers_deleted, "forms": forms_deleted, "form_categories": cats_deleted}
    if forms_skipped:
        result["forms_skipped"] = forms_skipped
    return result


def reset_events() -> dict[str, int]:
    demo_event_names = [e["name"] for e in DEMO_EVENTS]
    events_qs = Event.objects.filter(name__in=demo_event_names)
    for ev in events_qs:
        for item in ev.gallery.all():
            _delete_field_file(item.image)
        _delete_field_file(ev.logo)
    events_deleted = events_qs.count()
    events_qs.delete()

    demo_dept_names = [d["name"] for d in DEMO_DEPARTMENTS]
    goal_names = [g[0] for d in DEMO_DEPARTMENTS for g in d["event_goals"]]
    mod_titles = [m[0] for d in DEMO_DEPARTMENTS for m in d["event_modules"]]
    goals_deleted, _ = EventGoals.objects.filter(
        department__name__in=demo_dept_names, name__in=goal_names
    ).delete()
    mods_deleted, _ = EventModules.objects.filter(
        department__name__in=demo_dept_names, title__in=mod_titles
    ).delete()

    return {"events": events_deleted, "event_goals": goals_deleted, "event_modules": mods_deleted}


def reset_content() -> dict[str, int]:
    demo_post_slugs = [p["slug"] for p in DEMO_POSTS]
    demo_cat_slugs = [c["slug"] for c in DEMO_POST_CATEGORIES]

    posts_qs = Post.objects.filter(slug__in=demo_post_slugs)
    for post in posts_qs:
        _delete_field_file(post.logo)
        _delete_field_file(post.image)
        _delete_field_file(post.file)
    posts_deleted = posts_qs.count()
    posts_qs.delete()

    # Post.category uses PROTECT; skip categories still referenced by any post.
    cats_qs = PostCategory.objects.filter(slug__in=demo_cat_slugs)
    cats_deleted = 0
    for cat in list(cats_qs):
        if cat.posts.exists():
            continue
        cat.delete()
        cats_deleted += 1

    # Never cascade-delete SiteHeader/SiteFooter if they reference the demo Site.
    site_qs = Site.objects.filter(tag=DEMO_SITE_TAG)
    sites_deleted = 0
    for site in list(site_qs):
        _delete_field_file(site.logo)
        _delete_field_file(site.favicon)
        if site.header.exists() or site.footer.exists():
            site.logo = ""
            site.favicon = ""
            site.save(update_fields=["logo", "favicon", "updated_at"])
        else:
            site.delete()
            sites_deleted += 1

    return {"posts": posts_deleted, "post_categories": cats_deleted, "site_settings": sites_deleted}


def reset_users() -> dict[str, int]:
    demo_usernames = [u["username"] for u in DEMO_USERS]
    users_deleted, _ = User.objects.filter(username__in=demo_usernames).delete()
    demo_group_names = [g["name"] for g in DEMO_GROUPS]
    groups_deleted, _ = Group.objects.filter(name__in=demo_group_names).delete()
    return {"users": users_deleted, "groups": groups_deleted}


def reset_departments() -> dict[str, int]:
    demo_dept_names = [d["name"] for d in DEMO_DEPARTMENTS]
    # Remove children first and never cascade-delete departments still referenced by non-demo records
    deleted = 0
    for pass_children in (True, False):
        qs = Department.objects.filter(
            name__in=demo_dept_names,
            parent__isnull=not pass_children,
        )
        for dept in list(qs):
            has_refs = (
                dept.users.exists()
                or dept.events.exists()
                or dept.posts.exists()
                or dept.forms.exists()
                or dept.children.exists()
            )
            if has_refs:
                continue
            _delete_field_file(dept.logo)
            dept.delete()
            deleted += 1
    return {"departments": deleted}


# =========================================================
# Seed Helpers (Idempotent)
# =========================================================

def seed_departments() -> tuple[dict[str, Department], dict[str, int]]:
    stats = {"departments_created": 0, "departments_updated": 0, "working_groups": 0, "objectives": 0}
    dept_map: dict[str, Department] = {}

    # Pass 1: root departments, Pass 2: child departments
    for pass_children in (False, True):
        for spec in DEMO_DEPARTMENTS:
            has_parent = "parent_name" in spec
            if has_parent != pass_children:
                continue
            parent = dept_map.get(spec["parent_name"]) if has_parent else None
            dept, created = Department.objects.update_or_create(
                name=spec["name"],
                defaults={
                    "short_description": spec["short_description"],
                    "description": spec["description"],
                    "parent": parent,
                    "show_in_main_page": spec["show_in_main_page"],
                    "sort_number": spec["sort_number"],
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if not _field_file_exists(dept.logo):
                slug_hint = f"dept-{dept.pk}.jpg"
                dept.logo.save(
                    slug_hint,
                    build_demo_image(slug_hint, spec["accent"], spec["secondary"], max_kb=48),
                    save=True,
                )
            dept_map[spec["name"]] = dept
            if created:
                stats["departments_created"] += 1
            else:
                stats["departments_updated"] += 1

            for idx, (wg_name, wg_desc) in enumerate(spec["working_groups"], start=1):
                _, wg_created = DepartmentSpecializedWorkingGroup.objects.update_or_create(
                    department=dept,
                    name=wg_name,
                    defaults={
                        "short_description": wg_desc,
                        "sort_number": (10 - idx) * 10,
                        "is_active": True,
                        "is_deleted": False,
                    },
                )
                if wg_created:
                    stats["working_groups"] += 1

            for idx, (obj_title, obj_desc) in enumerate(spec["objectives"], start=1):
                _, obj_created = DepartmentCoreObjective.objects.update_or_create(
                    department=dept,
                    title=obj_title,
                    defaults={
                        "description": obj_desc,
                        "sort_number": (10 - idx) * 10,
                        "is_active": True,
                        "is_deleted": False,
                    },
                )
                if obj_created:
                    stats["objectives"] += 1

    return dept_map, stats


def seed_users(dept_map: dict[str, Department]) -> tuple[dict[str, int], str | None]:
    """
    Create demo users without ever modifying existing users or overwriting passwords.
    Password comes from DEMO_SEED_PASSWORD env var; when unset, a fresh random
    development password is generated for newly created demo accounts only.
    """
    stats = {"groups_created": 0, "users_created": 0, "users_skipped": 0}
    group_map: dict[str, Group] = {}
    for g_spec in DEMO_GROUPS:
        group, created = _get_or_create_group(g_spec)
        group_map[g_spec["name"]] = group
        if created:
            stats["groups_created"] += 1

    env_password = os.environ.get("DEMO_SEED_PASSWORD")
    generated_password: str | None = None
    needs_password = any(not User.objects.filter(username=u["username"]).exists() for u in DEMO_USERS)
    if needs_password and not env_password:
        generated_password = secrets.token_urlsafe(16)
    password_to_use = env_password or generated_password

    for spec in DEMO_USERS:
        if User.objects.filter(username=spec["username"]).exists():
            stats["users_skipped"] += 1
            continue
        dept = dept_map.get(spec["department_name"]) if spec["department_name"] else None
        user = User.objects.create_user(
            username=spec["username"],
            email=spec["email"],
            password=password_to_use,
            first_name=spec["first_name"],
            last_name=spec["last_name"],
            type_of_user=spec["type_of_user"],
            is_staff=spec["is_staff"],
            is_superuser=spec["is_superuser"],
            is_active=spec["is_active"],
            department=dept,
        )
        if spec["group_name"]:
            user.groups.add(group_map[spec["group_name"]])
        stats["users_created"] += 1

    return stats, generated_password


def _seed_site_settings() -> dict[str, int]:
    """
    Safely seed the demo Site singleton (only when missing or already tagged as
    demo) and ensure all 8 remaining settings singletons exist without
    overwriting admin-edited records.
    """
    stats = {"site_created": 0, "site_updated": 0, "site_skipped": 0, "singletons_ensured": 0}
    demo_site_fields = {
        "name": DEMO_SITE_SETTINGS["name"],
        "brand_title": DEMO_SITE_SETTINGS["brand_title"],
        "brand_subtitle": DEMO_SITE_SETTINGS["brand_subtitle"],
        "tag": DEMO_SITE_TAG,
        "short_description": DEMO_SITE_SETTINGS["short_description"],
        "description": DEMO_SITE_SETTINGS["description"],
        "seo_title": DEMO_SITE_SETTINGS["seo_title"],
        "seo_description": DEMO_SITE_SETTINGS["seo_description"],
        "logo_static_path": DEMO_SITE_SETTINGS["logo_static_path"],
        "favicon_static_path": DEMO_SITE_SETTINGS["favicon_static_path"],
        "logo_alt": DEMO_SITE_SETTINGS["logo_alt"],
        "footer_logo_alt": DEMO_SITE_SETTINGS["footer_logo_alt"],
        "storage_warning_text": DEMO_SITE_SETTINGS["storage_warning_text"],
        "is_active": True,
        "is_deleted": False,
        "sort_number": 100,
    }

    site = Site.objects.filter(singleton_key=1).first()
    if site is None:
        site = Site.objects.create(
            singleton_key=1,
            **{
                **SITE_DEFAULTS,
                **demo_site_fields,
                "logo": "",
                "favicon": "",
            },
        )
        stats["site_created"] += 1
        ensure_site_media = True
    elif site.tag == DEMO_SITE_TAG:
        for attr, value in demo_site_fields.items():
            setattr(site, attr, value)
        site.save()
        stats["site_updated"] += 1
        ensure_site_media = True
    else:
        stats["site_skipped"] += 1
        ensure_site_media = False

    if ensure_site_media:
        if not _field_file_exists(site.logo):
            site.logo.save(
                "site-logo.jpg",
                build_demo_image("site-logo.jpg", "#3B3B85", "#236535", max_kb=80),
                save=True,
            )
        if not _field_file_exists(site.favicon):
            site.favicon.save(
                "site-favicon.png",
                build_demo_image(
                    "site-favicon.png",
                    "#3B3B85",
                    "#236535",
                    width=256,
                    height=256,
                    max_kb=48,
                ),
                save=True,
            )

    social = SiteSocialMedia.objects.filter(singleton_key=1).first()
    if social is None:
        social = SiteSocialMedia.objects.create(
            singleton_key=1,
            **{
                **SOCIAL_MEDIA_DEFAULTS,
                "social_media_icon_1": "",
                "social_media_icon_2": "",
                "social_media_icon_3": "",
            },
        )
        stats["singletons_ensured"] += 1

    if not SiteHeader.objects.filter(singleton_key=1).exists():
        get_header_instance(site=site, social=social)
        stats["singletons_ensured"] += 1

    if not SiteFooter.objects.filter(singleton_key=1).exists():
        get_footer_instance(site=site, social=social)
        stats["singletons_ensured"] += 1

    for page_key, (page_model, _defaults) in PAGE_MODEL_REGISTRY.items():
        if not page_model.objects.filter(singleton_key=1).exists():
            get_page_instance(page_key)
            stats["singletons_ensured"] += 1

    return stats


def seed_content(dept_map: dict[str, Department]) -> dict[str, int]:
    stats = {
        "post_categories_created": 0,
        "posts_created": 0,
        "posts_updated": 0,
        "site_created": 0,
        "site_updated": 0,
        "site_skipped": 0,
        "singletons_ensured": 0,
    }
    cat_map: dict[str, PostCategory] = {}
    for spec in DEMO_POST_CATEGORIES:
        cat, created = PostCategory.objects.update_or_create(
            slug=spec["slug"],
            defaults={
                "name": spec["name"],
                "sort_number": spec["sort_number"],
                "is_active": True,
                "is_deleted": False,
            },
        )
        cat_map[spec["slug"]] = cat
        if created:
            stats["post_categories_created"] += 1

    now = timezone.now()
    for spec in DEMO_POSTS:
        pub_at = now - timedelta(days=spec["days_ago"]) if spec["days_ago"] is not None else None
        post, created = Post.objects.update_or_create(
            slug=spec["slug"],
            defaults={
                "name": spec["name"],
                "tag": spec["tag"],
                "category": cat_map[spec["category_slug"]],
                "department": dept_map.get(spec["department_name"]),
                "short_description": spec["short_description"],
                "description": spec["description"],
                "reading_time": spec["reading_time"],
                "published_at": pub_at,
                "seo_title": spec["seo_title"],
                "seo_description": spec["seo_description"],
                "focus_keyword": spec["focus_keyword"],
                "schema_type": spec["schema_type"],
                "link": spec.get("link"),
                "link_name": spec.get("link_name"),
                "link_description": spec.get("link_description"),
                "logo_alt": f"لوگوی مقاله {spec['name']}",
                "image_alt": f"تصویر شاخص {spec['name']}",
                "sort_number": spec["sort_number"],
                "is_active": spec["is_active"],
                "is_deleted": False,
            },
        )
        if not _field_file_exists(post.logo):
            name = f"{spec['slug']}-logo.jpg"
            post.logo.save(name, build_demo_image(name, spec["accent"], spec["secondary"]), save=True)
        if not _field_file_exists(post.image):
            name = f"{spec['slug']}-cover.jpg"
            post.image.save(
                name,
                build_demo_image(name, spec["accent"], spec["secondary"], include_logo=False),
                save=True,
            )
        if "attachment" in spec and not _field_file_exists(post.file):
            att_name, att_content = spec["attachment"]
            post.file.save(att_name, build_demo_attachment(att_name, att_content), save=True)
        if created:
            stats["posts_created"] += 1
        else:
            stats["posts_updated"] += 1

    stats.update(_seed_site_settings())
    return stats


def seed_events(dept_map: dict[str, Department]) -> tuple[dict[str, Event], dict[str, int]]:
    stats = {
        "events_created": 0,
        "events_updated": 0,
        "event_goals": 0,
        "event_modules": 0,
        "event_notifications": 0,
        "event_comments": 0,
        "event_gallery": 0,
    }
    # EventGoals and EventModules belong to Department in the existing schema
    for d_spec in DEMO_DEPARTMENTS:
        dept = dept_map.get(d_spec["name"])
        if not dept:
            continue
        for idx, (g_name, g_desc) in enumerate(d_spec["event_goals"], start=1):
            _, g_created = EventGoals.objects.update_or_create(
                department=dept,
                name=g_name,
                defaults={
                    "short_description": g_desc,
                    "sort_number": (10 - idx) * 10,
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if g_created:
                stats["event_goals"] += 1
        for idx, (m_title, m_desc) in enumerate(d_spec["event_modules"], start=1):
            _, m_created = EventModules.objects.update_or_create(
                department=dept,
                title=m_title,
                defaults={
                    "description": m_desc,
                    "sort_number": (10 - idx) * 10,
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if m_created:
                stats["event_modules"] += 1

    event_map: dict[str, Event] = {}
    today = timezone.localdate()
    for idx, spec in enumerate(DEMO_EVENTS, start=1):
        start_dt = today + timedelta(days=spec["offset_days"])
        start_time = spec.get("start_time")
        start_label = f"{start_dt.isoformat()} {start_time}" if start_time else start_dt.isoformat()
        description_html = spec["description"]
        if spec.get("duration_note"):
            description_html += f"<p><strong>زمان‌بندی:</strong> {spec['duration_note']}</p>"
        event, created = Event.objects.update_or_create(
            name=spec["name"],
            defaults={
                "short_description": spec["short_description"],
                "description": description_html,
                "location": spec["location"],
                "start_date": start_label,
                "presenter": spec["presenter"],
                "department": dept_map.get(spec["department_name"]),
                "sort_number": spec["sort_number"],
                "is_active": spec["is_active"],
                "is_deleted": False,
            },
        )
        if not _field_file_exists(event.logo):
            fname = f"event-{idx}-logo.jpg"
            event.logo.save(fname, build_demo_image(fname, spec["accent"], spec["secondary"]), save=True)
        event_map[spec["name"]] = event
        if created:
            stats["events_created"] += 1
        else:
            stats["events_updated"] += 1

        for n_idx, (n_name, n_text, n_imp) in enumerate(spec["notifications"], start=1):
            _, n_created = EventNotification.objects.update_or_create(
                event=event,
                name=n_name,
                defaults={
                    "text": n_text,
                    "importance": n_imp,
                    "sort_number": (10 - n_idx) * 10,
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if n_created:
                stats["event_notifications"] += 1

        for c_idx, (c_name, c_text, c_person, c_title) in enumerate(spec["comments"], start=1):
            _, c_created = EventComment.objects.update_or_create(
                event=event,
                name=c_name,
                person=c_person,
                defaults={
                    "text": c_text,
                    "person_title": c_title,
                    "sort_number": (10 - c_idx) * 10,
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if c_created:
                stats["event_comments"] += 1

        # Add 2 crisp gallery images per active event only if gallery is empty (idempotent!)
        if spec["is_active"] and not event.gallery.exists():
            for g_num in (1, 2):
                gal = EventGallery(event=event, sort_number=30 - g_num * 10, is_active=True, is_deleted=False)
                g_file = f"event-{idx}-gallery-{g_num}.jpg"
                gal.image.save(
                    g_file,
                    build_demo_image(
                        g_file,
                        spec["accent"] if g_num == 1 else spec["secondary"],
                        spec["secondary"] if g_num == 1 else spec["accent"],
                        width=800,
                        height=500,
                        include_logo=False,
                    ),
                    save=True,
                )
                stats["event_gallery"] += 1

    return event_map, stats


def seed_forms(
    dept_map: dict[str, Department],
    event_map: dict[str, Event],
) -> dict[str, int]:
    stats = {
        "form_categories_created": 0,
        "forms_created": 0,
        "forms_updated": 0,
        "form_fields_created": 0,
        "form_options_created": 0,
        "form_answers_created": 0,
    }
    cat_map: dict[str, FormCategory] = {}
    for spec in DEMO_FORM_CATEGORIES:
        cat, created = FormCategory.objects.update_or_create(
            slug=spec["slug"],
            defaults={
                "name": spec["name"],
                "sort_number": spec["sort_number"],
                "is_active": True,
                "is_deleted": False,
            },
        )
        cat_map[spec["slug"]] = cat
        if created:
            stats["form_categories_created"] += 1

    now = timezone.now()
    today = timezone.localdate()
    upload_path_builder = UploadPath("form/answers/")
    for spec in DEMO_FORMS:
        event = event_map.get(spec["event_name"]) if spec["event_name"] else None
        if spec["event_name"] and event is None:
            event = Event.objects.filter(name=spec["event_name"]).first()

        form, created = Form.objects.update_or_create(
            slug=spec["slug"],
            defaults={
                "name": spec["name"],
                "tag": spec["tag"],
                "category": cat_map[spec["category_slug"]],
                "department": dept_map.get(spec["department_name"]),
                "event": event,
                "short_description": spec["short_description"],
                "description": spec["description"],
                "complication_time": spec["complication_time"],
                "published_at": now + timedelta(days=spec["pub_offset_days"]),
                "finished_at": now + timedelta(days=spec["fin_offset_days"]),
                "seo_title": spec["seo_title"],
                "seo_description": spec["seo_description"],
                "focus_keyword": spec["focus_keyword"],
                "sort_number": spec["sort_number"],
                "is_active": spec["is_active"],
                "is_deleted": False,
            },
        )
        if created:
            stats["forms_created"] += 1
        else:
            stats["forms_updated"] += 1

        field_map: dict[str, FormField] = {}
        for f_idx, f_spec in enumerate(spec["fields"], start=1):
            field, f_created = FormField.objects.update_or_create(
                form=form,
                name=f_spec["name"],
                defaults={
                    "field_type": f_spec["field_type"],
                    "required": f_spec["required"],
                    "description": f_spec["description"],
                    "sort_number": f_idx * 10,
                    "is_active": True,
                    "is_deleted": False,
                },
            )
            if "file_attachment" in f_spec and not _field_file_exists(field.file):
                att_name, att_content = f_spec["file_attachment"]
                field.file.save(att_name, build_demo_attachment(att_name, att_content), save=True)
            field_map[f_spec["key"]] = field
            if f_created:
                stats["form_fields_created"] += 1

            for o_idx, opt_name in enumerate(f_spec["options"], start=1):
                _, o_created = FormFieldOptions.objects.update_or_create(
                    field=field,
                    name=opt_name,
                    defaults={
                        "sort_number": o_idx * 10,
                        "is_active": True,
                        "is_deleted": False,
                    },
                )
                if o_created:
                    stats["form_options_created"] += 1

        active_fields = sorted(field_map.values(), key=lambda f: (f.sort_number, f.pk))
        if not active_fields:
            continue
        anchor_field = active_fields[0]

        for sub in spec["submissions"]:
            seed_key = f"{DEMO_SEED_PREFIX}{spec['slug']}:{sub['ref']}"
            if FormAnswer.objects.filter(field__form=form, json__seed_key=seed_key).exists():
                continue

            submitted_dt = now - timedelta(days=sub["days_ago"])
            submitted_at = submitted_dt.isoformat()
            submission_ref = f"form-{form.pk}-demo-{sub['ref']}"

            answers_map: dict[str, object] = {}
            saved_paths: list[str] = []
            primary_file_path: str | None = None
            try:
                for f_key, raw_val in sub["answers"].items():
                    field = field_map[f_key]
                    if raw_val is None or raw_val == "" or raw_val == []:
                        continue
                    if field.field_type == "file" and isinstance(raw_val, tuple):
                        att_name, att_content = raw_val
                        att_file = build_demo_attachment(att_name, att_content)
                        target_path = upload_path_builder(None, att_name)
                        saved_path = default_storage.save(target_path, att_file)
                        saved_paths.append(saved_path)
                        if primary_file_path is None:
                            primary_file_path = saved_path
                        answers_map[str(field.pk)] = {
                            "filename": att_name,
                            "file_path": saved_path,
                            "file_url": default_storage.url(saved_path),
                            "size": att_file.size,
                        }
                    elif field.field_type == "date" and isinstance(raw_val, dict) and "date_offset" in raw_val:
                        answers_map[str(field.pk)] = (
                            today + timedelta(days=int(raw_val["date_offset"]))
                        ).isoformat()
                    else:
                        answers_map[str(field.pk)] = raw_val

                ans = FormAnswer(
                    field=anchor_field,
                    json={
                        "form_id": form.pk,
                        "submission_ref": submission_ref,
                        "submitted_at": submitted_at,
                        "answers": answers_map,
                        "seed_key": seed_key,
                    },
                    description=f"پاسخ کامل فرم «{form.name}» — {sub['respondent']} ({submission_ref})",
                    is_active=True,
                    is_deleted=False,
                    sort_number=0,
                )
                if primary_file_path is not None:
                    ans.file.name = primary_file_path
                ans.save()
                FormAnswer.objects.filter(pk=ans.pk).update(created_at=submitted_dt)
            except Exception:
                for orphan_path in saved_paths:
                    _delete_storage_path(orphan_path)
                raise

            stats["form_answers_created"] += 1

    return stats
