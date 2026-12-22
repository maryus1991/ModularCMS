import os
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.utils import timezone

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
from settings.models import Site

User = get_user_model()


def _delete_field_file(field_file) -> None:
    if field_file and getattr(field_file, "name", ""):
        storage = field_file.storage
        name = field_file.name
        if storage.exists(name):
            storage.delete(name)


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
    for ans in answers_qs:
        _delete_field_file(ans.file)
    answers_deleted = answers_qs.count()
    answers_qs.delete()

    forms_qs = Form.objects.filter(slug__in=demo_form_slugs)
    forms_deleted = forms_qs.count()
    forms_qs.delete()

    cats_qs = FormCategory.objects.filter(slug__in=demo_cat_slugs)
    cats_deleted = cats_qs.count()
    cats_qs.delete()

    return {"form_answers": answers_deleted, "forms": forms_deleted, "form_categories": cats_deleted}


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

    cats_qs = PostCategory.objects.filter(slug__in=demo_cat_slugs)
    cats_deleted = cats_qs.count()
    cats_qs.delete()

    site_qs = Site.objects.filter(tag=DEMO_SITE_TAG)
    for site in site_qs:
        _delete_field_file(site.logo)
    sites_deleted = site_qs.count()
    site_qs.delete()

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
            if not dept.logo:
                slug_hint = f"dept-{dept.pk}.jpg"
                dept.logo.save(
                    slug_hint,
                    build_demo_image(slug_hint, spec["accent"], spec["secondary"]),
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


def seed_content(dept_map: dict[str, Department]) -> dict[str, int]:
    stats = {"post_categories_created": 0, "posts_created": 0, "posts_updated": 0, "site_created": 0}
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
        if not post.logo:
            name = f"{spec['slug']}-logo.jpg"
            post.logo.save(name, build_demo_image(name, spec["accent"], spec["secondary"]), save=True)
        if not post.image:
            name = f"{spec['slug']}-cover.jpg"
            post.image.save(
                name,
                build_demo_image(name, spec["accent"], spec["secondary"], include_logo=False),
                save=True,
            )
        if "attachment" in spec and not post.file:
            att_name, att_content = spec["attachment"]
            post.file.save(att_name, build_demo_attachment(att_name, att_content), save=True)
        if created:
            stats["posts_created"] += 1
        else:
            stats["posts_updated"] += 1

    site, site_created = Site.objects.update_or_create(
        tag=DEMO_SITE_TAG,
        defaults={
            "name": DEMO_SITE_SETTINGS["name"],
            "short_description": DEMO_SITE_SETTINGS["short_description"],
            "description": DEMO_SITE_SETTINGS["description"],
            "seo_title": DEMO_SITE_SETTINGS["seo_title"],
            "seo_description": DEMO_SITE_SETTINGS["seo_description"],
            "logo_alt": DEMO_SITE_SETTINGS["logo_alt"],
            "is_active": True,
            "is_deleted": False,
            "sort_number": 100,
        },
    )
    if not site.logo:
        site.logo.save("site-logo.jpg", build_demo_image("site-logo.jpg", "#3B3B85", "#236535"), save=True)
    if site_created:
        stats["site_created"] += 1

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
        start_label = f"{start_dt.isoformat()} ({spec['duration_note']})"
        event, created = Event.objects.update_or_create(
            name=spec["name"],
            defaults={
                "short_description": spec["short_description"],
                "description": spec["description"],
                "location": spec["location"],
                "start_date": start_label,
                "presenter": spec["presenter"],
                "department": dept_map.get(spec["department_name"]),
                "sort_number": spec["sort_number"],
                "is_active": spec["is_active"],
                "is_deleted": False,
            },
        )
        if not event.logo:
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

        for sub in spec["submissions"]:
            submitted_at = (now - timedelta(days=sub["days_ago"])).isoformat()
            sub_ref = f"{spec['slug']}-{sub['ref']}"
            for f_key, raw_val in sub["answers"].items():
                field = field_map[f_key]
                seed_key = f"{DEMO_SEED_PREFIX}{spec['slug']}:{sub['ref']}:{f_key}"
                if FormAnswer.objects.filter(field=field, json__seed_key=seed_key).exists():
                    continue

                att_tuple = None
                if field.field_type == "file" and isinstance(raw_val, tuple):
                    att_tuple = raw_val
                    json_val = raw_val[0]
                    desc_text = f"پاسخ فایل برای «{field.name}» توسط {sub['respondent']}"
                elif raw_val is None or raw_val == "":
                    json_val = ""
                    desc_text = f"بدون پاسخ ({sub['respondent']})"
                elif isinstance(raw_val, list):
                    json_val = raw_val
                    desc_text = "، ".join(str(v) for v in raw_val)
                else:
                    json_val = raw_val
                    desc_text = str(raw_val)

                ans = FormAnswer.objects.create(
                    field=field,
                    json={
                        "seed_key": seed_key,
                        "submission_ref": sub_ref,
                        "respondent": sub["respondent"],
                        "field_type": field.field_type,
                        "value": json_val,
                        "submitted_at": submitted_at,
                    },
                    description=desc_text,
                    is_active=True,
                    is_deleted=False,
                    sort_number=0,
                )
                if att_tuple:
                    att_name, att_content = att_tuple
                    ans.file.save(att_name, build_demo_attachment(att_name, att_content), save=True)
                stats["form_answers_created"] += 1

    return stats
