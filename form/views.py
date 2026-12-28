import json
import uuid

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import FilteredRelation, Q
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import ListView
from django.views.generic.base import ContextMixin

from common.path import UploadPath
from common.ratelimit import is_rate_limited
from common.seo import (
    build_canonical_url,
    build_page_seo,
    resolve_canonical_origin,
)
from common.views import BaseTemplateView
from settings.mixins import SitePageSettingsMixin

from .forms import (
    ALLOWED_UPLOAD_EXTENSIONS,
    MAX_UPLOAD_SIZE_BYTES,
    dynamic_field_generator,
    serialize_json_for_script,
    validate_dynamic_submission,
    validate_uploaded_file,
)
from .models import Form, FormAnswer, FormCategory, FormField


_MAX_JSON_BODY_BYTES = 256 * 1024  # 256 KB
_MAX_UPLOAD_FILES_PER_SUBMIT = 10
_SUBMIT_RATE_LIMIT = 20
_UPLOAD_RATE_LIMIT = 10


def _check_form_submission_window(published_at, finished_at, now=None) -> str | None:
    """Return an error message if a form is outside its active submission window."""
    current = now or timezone.now()
    if published_at is not None and current < published_at:
        return "زمان تکمیل این فرم هنوز آغاز نشده است."
    if finished_at is not None and current > finished_at:
        return "مهلت تکمیل این فرم به پایان رسیده است."
    return None


def _fetch_form_bundle_single_query(pk: int) -> dict | None:
    """Fetch form metadata, active fields, and active options in exactly 1 SQL query."""
    rows = list(
        Form.active.filter(pk=pk)
        .annotate(
            active_field=FilteredRelation(
                "fields",
                condition=Q(fields__is_active=True, fields__is_deleted=False),
            ),
            active_option=FilteredRelation(
                "active_field__options",
                condition=Q(
                    active_field__options__is_active=True,
                    active_field__options__is_deleted=False,
                ),
            ),
        )
        .order_by(
            "active_field__sort_number",
            "active_field__id",
            "-active_option__sort_number",
            "-active_option__id",
        )
        .values(
            "id",
            "name",
            "slug",
            "tag",
            "short_description",
            "description",
            "complication_time",
            "published_at",
            "finished_at",
            "seo_title",
            "seo_description",
            "category_id",
            "category__name",
            "department_id",
            "department__name",
            "event_id",
            "event__name",
            "active_field__id",
            "active_field__name",
            "active_field__field_type",
            "active_field__description",
            "active_field__required",
            "active_field__sort_number",
            "active_field__file",
            "active_option__id",
            "active_option__name",
            "active_option__sort_number",
        )
    )
    return dynamic_field_generator(rows)


class FormListView(SitePageSettingsMixin, BaseTemplateView, ListView):
    """Return all active forms without loading full CKEditor bodies."""

    paginate_by = 18
    page_settings_key = "forms"
    queryset = (
        Form.active.select_related("category", "department", "event")
        .defer("description")
        .order_by("-sort_number", "-pk")
    )
    context_object_name = "items"
    template_name = "form/list.html"

    def get_queryset(self):
        if pk := self.kwargs.get("pk"):
            return self.queryset.filter(category__id=pk)
        return self.queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categories = list(FormCategory.active.only("id", "name", "slug").order_by("-sort_number", "-pk"))
        context["categories"] = categories

        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(self.request, site_settings)
        page_obj = context.get("page_obj")
        page_num = page_obj.number if page_obj is not None else 1
        forms_list = list(context["items"])
        context["items"] = forms_list

        cat_pk = self.kwargs.get("pk")
        if cat_pk is not None:
            active_cat = next((c for c in categories if c.pk == cat_pk), None)
            title = (
                f"{active_cat.name} | {page_settings.get('list_seo_title', '')}".strip(" |")
                if active_cat
                else page_settings.get("list_seo_title", "")
            )
            robots_override = None if active_cat else "noindex, follow"
            route_name = "form:list-by-category"
            route_kwargs = {"pk": cat_pk}
            page_type = "form_category"
            about_name = active_cat.name if active_cat else ""
        else:
            active_cat = None
            title = page_settings.get("list_seo_title") or page_settings.get("list_title", "")
            robots_override = None
            route_name = "form:list"
            route_kwargs = None
            page_type = "form_list"
            about_name = ""

        breadcrumbs = []
        rich_items = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "فرم‌ها و ثبت‌نام‌ها", build_canonical_url(origin, "form:list")))
            if active_cat:
                breadcrumbs.append((active_cat.name, build_canonical_url(origin, "form:list-by-category", route_kwargs={"pk": active_cat.pk})))
            for fm in forms_list:
                rich_items.append(
                    {
                        "@type": "WebPage",
                        "name": fm.name,
                        "url": build_canonical_url(origin, "form:detail", route_kwargs={"pk": fm.pk}),
                        "description": fm.short_description,
                    }
                )

        context["seo"] = build_page_seo(
            self.request,
            page_type=page_type,
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=title,
            description=page_settings.get("list_seo_description") or site_settings.get("seo_description"),
            route_name=route_name,
            route_kwargs=route_kwargs,
            page_number=page_num,
            robots_override=robots_override,
            breadcrumbs=breadcrumbs,
            rich_items=rich_items,
            about_name=about_name,
        )
        return context


class FormDetailView(SitePageSettingsMixin, BaseTemplateView, ContextMixin, View):
    """Unified single view for rendering the dynamic form (GET) and saving ALL answers + files (POST).

    POST accepts ``multipart/form-data`` (recommended when files are attached so
    everything is uploaded in ONE single request) or ``application/json``.
    All submitted answers — including uploaded file metadata — are stored together
    in ONE ``FormAnswer`` record (1 SQL ``INSERT``), anchored to the form's first
    active ``FormField`` because ``FormAnswer.field`` is non-nullable in the
    unmodified schema.
    """

    page_settings_key = "forms"
    template_name = "form/dynamic_form.html"

    def get(self, request, pk: int, *args, **kwargs):
        bundle = _fetch_form_bundle_single_query(pk)
        if bundle is None:
            raise Http404("فرم موردنظر یافت نشد یا غیرفعال است.")

        form_data = bundle["form"]
        fields_data = bundle["fields"]
        context = self.get_context_data(
            items=form_data,
            fields=fields_data,
            submit_url=reverse("form:detail", kwargs={"pk": pk}),
            upload_url=reverse("form:upload", kwargs={"pk": pk}),
            form_payload_json=serialize_json_for_script(
                {
                    "form": {
                        "id": form_data["id"],
                        "name": form_data["name"],
                        "short_description": form_data["short_description"],
                        "complication_time": form_data["complication_time"],
                    },
                    "fields": fields_data,
                    "endpoints": {
                        "submit": reverse("form:detail", kwargs={"pk": pk}),
                    },
                    "upload": {
                        "allowed_extensions": sorted(ALLOWED_UPLOAD_EXTENSIONS),
                        "max_size_bytes": MAX_UPLOAD_SIZE_BYTES,
                    },
                }
            ),
        )
        site_settings = context["site_settings"]
        page_settings = context["page_settings"]
        origin = resolve_canonical_origin(request, site_settings)
        breadcrumbs = []
        if origin:
            breadcrumbs.append((site_settings.get("brand_title") or site_settings.get("name"), build_canonical_url(origin, "settings:main")))
            breadcrumbs.append((page_settings.get("list_title") or "فرم‌ها و ثبت‌نام‌ها", build_canonical_url(origin, "form:list")))
            if form_data.get("category_id") and form_data.get("category_name"):
                breadcrumbs.append((form_data["category_name"], build_canonical_url(origin, "form:list-by-category", route_kwargs={"pk": form_data["category_id"]})))
            breadcrumbs.append((form_data["name"], build_canonical_url(origin, "form:detail", route_kwargs={"pk": pk})))

        context["seo"] = build_page_seo(
            request,
            page_type="form_detail",
            site_settings=site_settings,
            social_media=context.get("social_media"),
            title=form_data.get("seo_title") or form_data["name"],
            description=form_data.get("seo_description") or form_data.get("short_description", ""),
            route_name="form:detail",
            route_kwargs={"pk": pk},
            breadcrumbs=breadcrumbs,
            form_obj=form_data,
        )
        return render(
            request,
            self.template_name,
            context,
            using=self.template_engine,
        )

    def _parse_request(self, request):
        content_type = (request.content_type or "").lower()
        if "multipart/form-data" in content_type or request.FILES:
            raw_form_id = request.POST.get("form_id")
            raw_answers_str = request.POST.get("answers", "{}")
            if len(raw_answers_str) > _MAX_JSON_BODY_BYTES:
                return None, None, "حجم پاسخ‌های ارسالی بیش از حد مجاز است."
            try:
                raw_answers = json.loads(raw_answers_str)
            except (TypeError, json.JSONDecodeError):
                return None, None, "ساختار JSON فیلد پاسخ‌ها نامعتبر است."
            return raw_form_id, raw_answers, None

        if len(request.body or b"") > _MAX_JSON_BODY_BYTES:
            return None, None, "حجم درخواست بیش از حد مجاز است."
        try:
            payload = json.loads((request.body or b"").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, None, "بدنه درخواست باید یک JSON معتبر باشد."

        if not isinstance(payload, dict):
            return None, None, "ساختار JSON ارسالی نامعتبر است."

        return payload.get("form_id"), payload.get("answers"), None

    def post(self, request, pk: int, *args, **kwargs):
        if is_rate_limited(request, scope=f"form_submit:{pk}", limit=_SUBMIT_RATE_LIMIT, window_seconds=60):
            return JsonResponse(
                {"ok": False, "error": "تعداد درخواست‌های شما بیش از حد مجاز است. لطفاً کمی بعد دوباره تلاش کنید."},
                status=429,
            )

        raw_form_id, raw_answers, parse_error = self._parse_request(request)
        if parse_error:
            return JsonResponse({"ok": False, "error": parse_error}, status=400)

        if raw_form_id is not None and str(raw_form_id).strip() != "":
            if isinstance(raw_form_id, bool) or not str(raw_form_id).strip().isdigit() or int(str(raw_form_id).strip()) != pk:
                return JsonResponse(
                    {"ok": False, "error": "شناسه فرم با آدرس درخواست مطابقت ندارد."},
                    status=400,
                )

        bundle = _fetch_form_bundle_single_query(pk)
        if bundle is None:
            return JsonResponse(
                {"ok": False, "error": "فرم موردنظر یافت نشد یا غیرفعال است."},
                status=404,
            )

        window_error = _check_form_submission_window(
            bundle["form"].get("_published_at"),
            bundle["form"].get("_finished_at"),
        )
        if window_error:
            return JsonResponse({"ok": False, "error": window_error}, status=403)

        if len(request.FILES) > _MAX_UPLOAD_FILES_PER_SUBMIT:
            return JsonResponse(
                {"ok": False, "error": "تعداد فایل‌های ارسالی بیش از حد مجاز است."},
                status=400,
            )

        fields_by_id = {f["id"]: f for f in bundle["fields"]}
        uploaded_files: dict[int, tuple[object, str]] = {}
        file_errors: dict[str, str] = {}

        for key, uploaded in request.FILES.items():
            fid_str = key[5:] if key.startswith("file_") else key
            if not fid_str.isdigit() or int(fid_str) not in fields_by_id:
                file_errors[key] = "فیلد فایل نامعتبر است یا متعلق به این فرم نیست."
                continue
            fid = int(fid_str)
            if fields_by_id[fid]["type"] != "file":
                file_errors[str(fid)] = "این فیلد از نوع فایل نیست."
                continue
            safe_name, validation_error = validate_uploaded_file(uploaded)
            if validation_error:
                file_errors[str(fid)] = validation_error
                continue
            uploaded.name = safe_name
            uploaded_files[fid] = (uploaded, safe_name)

        if file_errors:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "لطفاً فایل‌های پیوست را بررسی کنید.",
                    "field_errors": file_errors,
                },
                status=400,
            )

        cleaned_map, errors = validate_dynamic_submission(
            bundle["fields"],
            raw_answers,
            uploaded_file_field_ids=set(uploaded_files.keys()),
        )
        if errors:
            return JsonResponse(
                {
                    "ok": False,
                    "error": "لطفاً خطاهای واردشده را بررسی و اصلاح کنید.",
                    "field_errors": errors,
                },
                status=400,
            )

        if not cleaned_map and not uploaded_files:
            return JsonResponse(
                {"ok": False, "error": "هیچ پاسخی برای ثبت ارسال نشده است."},
                status=400,
            )

        if not bundle["fields"]:
            return JsonResponse(
                {"ok": False, "error": "این فرم هیچ فیلد فعالی ندارد."},
                status=400,
            )

        # Verify any legacy pre-uploaded file answer_id belongs strictly to this form & field.
        file_ref_ids = {
            fid: item["file_answer_id"]
            for fid, item in cleaned_map.items()
            if item.get("file_answer_id") is not None
        }
        if file_ref_ids:
            existing_rows = {
                row["id"]: row
                for row in FormAnswer.active.filter(
                    id__in=file_ref_ids.values(),
                    field_id__in=file_ref_ids.keys(),
                    field__form_id=pk,
                    field__field_type="file",
                    json__field_type="file",
                    json__status="uploaded",
                ).values("id", "field_id", "file")
            }
            ref_errors: dict[str, str] = {}
            for fid, aid in file_ref_ids.items():
                row = existing_rows.get(aid)
                if row is None or row["field_id"] != fid or not row["file"]:
                    ref_errors[str(fid)] = "فایل پیوست‌شده یافت نشد یا متعلق به این فرم و فیلد نیست."
                else:
                    cleaned_map[fid]["value"] = {
                        "answer_id": row["id"],
                        "file_path": row["file"],
                    }
                    cleaned_map[fid]["description"] = row["file"]
            if ref_errors:
                return JsonResponse(
                    {
                        "ok": False,
                        "error": "لطفاً فایل‌های پیوست را بررسی کنید.",
                        "field_errors": ref_errors,
                    },
                    status=400,
                )

        submission_ref = f"form-{pk}-{uuid.uuid4().hex[:12]}"
        submitted_at = timezone.now().isoformat()

        # Combine ALL non-file answers into one single JSON dictionary.
        full_answers_json: dict[str, object] = {}
        for fid, item in cleaned_map.items():
            full_answers_json[str(fid)] = item["value"]

        # Store files inside the SAME submission request (NO separate pre-upload request).
        # The first uploaded file uses FormAnswer.file directly; any extra file fields
        # are saved via default_storage with the exact same UploadPath("form/answers/")
        # and 0 extra SQL queries.
        upload_path_builder = UploadPath("form/answers/")
        saved_paths: list[str] = []
        primary_file_tuple = None
        ordered_file_items = list(uploaded_files.items())
        try:
            if ordered_file_items:
                first_fid, (first_file, first_safe_name) = ordered_file_items[0]
                primary_file_tuple = (first_fid, first_file, first_safe_name)
                for extra_fid, (extra_file, extra_safe_name) in ordered_file_items[1:]:
                    target_path = upload_path_builder(None, extra_safe_name)
                    saved_path = default_storage.save(target_path, extra_file)
                    saved_paths.append(saved_path)
                    full_answers_json[str(extra_fid)] = {
                        "filename": extra_safe_name,
                        "file_path": saved_path,
                        "file_url": default_storage.url(saved_path),
                        "size": extra_file.size,
                    }

            anchor_field_id = bundle["fields"][0]["id"]
            submission = FormAnswer(
                field_id=anchor_field_id,
                json={
                    "form_id": pk,
                    "submission_ref": submission_ref,
                    "submitted_at": submitted_at,
                    "answers": full_answers_json,
                },
                description=f"پاسخ کامل فرم «{bundle['form']['name']}» ({submission_ref})",
                is_active=True,
                is_deleted=False,
                sort_number=0,
            )

            if primary_file_tuple is not None:
                first_fid, first_file, first_safe_name = primary_file_tuple
                # Save primary file path before INSERT so everything commits in ONE single SQL INSERT
                target_path = upload_path_builder(submission, first_safe_name)
                saved_path = default_storage.save(target_path, first_file)
                saved_paths.append(saved_path)
                submission.file.name = saved_path
                full_answers_json[str(first_fid)] = {
                    "filename": first_safe_name,
                    "file_path": saved_path,
                    "file_url": default_storage.url(saved_path),
                    "size": first_file.size,
                }
                submission.json["answers"] = full_answers_json

            with transaction.atomic():
                submission.save()
        except Exception:
            for orphan_path in saved_paths:
                try:
                    default_storage.delete(orphan_path)
                except OSError:
                    pass
            raise

        return JsonResponse(
            {
                "ok": True,
                "submission_id": submission.id,
                "submission_ref": submission_ref,
                "form_id": pk,
                "saved_count": len(full_answers_json),
                "message": "تمامی پاسخ‌ها و فایل‌های شما در یک درخواست و یک JSON ثبت شد.",
            },
            status=201,
        )


class FormFileUploadView(View):
    """Legacy standalone file-upload endpoint kept for URL backwards compatibility."""

    def post(self, request, pk: int, *args, **kwargs):
        if is_rate_limited(request, scope=f"form_upload:{pk}", limit=_UPLOAD_RATE_LIMIT, window_seconds=60):
            return JsonResponse(
                {"ok": False, "error": "تعداد درخواست‌های آپلود بیش از حد مجاز است. لطفاً کمی بعد دوباره تلاش کنید."},
                status=429,
            )

        raw_field_id = (request.POST.get("field_id") or "").strip()
        if not raw_field_id.isdigit():
            return JsonResponse(
                {"ok": False, "error": "شناسه فیلد نامعتبر است."},
                status=400,
            )
        field_id = int(raw_field_id)

        uploaded_file = request.FILES.get("file")
        safe_name, validation_error = validate_uploaded_file(uploaded_file)
        if validation_error:
            return JsonResponse(
                {"ok": False, "error": validation_error},
                status=400,
            )

        field_row = (
            FormField.active.filter(
                id=field_id,
                form_id=pk,
                field_type="file",
                form__is_active=True,
                form__is_deleted=False,
            )
            .values("id", "name", "form__published_at", "form__finished_at")
            .first()
        )
        if field_row is None:
            return JsonResponse(
                {"ok": False, "error": "فیلد فایل موردنظر یافت نشد یا متعلق به این فرم نیست."},
                status=404,
            )

        window_error = _check_form_submission_window(
            field_row.get("form__published_at"),
            field_row.get("form__finished_at"),
        )
        if window_error:
            return JsonResponse({"ok": False, "error": window_error}, status=403)

        uploaded_file.name = safe_name
        answer = FormAnswer.objects.create(
            field_id=field_row["id"],
            file=uploaded_file,
            json={
                "form_id": pk,
                "field_type": "file",
                "status": "uploaded",
                "original_name": safe_name,
                "size": uploaded_file.size,
                "uploaded_at": timezone.now().isoformat(),
            },
            description=f"آپلود فایل برای «{field_row['name']}»: {safe_name}",
            is_active=True,
            is_deleted=False,
            sort_number=0,
        )

        return JsonResponse(
            {
                "ok": True,
                "answer_id": answer.id,
                "field_id": field_row["id"],
                "file_path": answer.file.name,
                "file_url": answer.file.url,
                "filename": safe_name,
                "size": uploaded_file.size,
            },
            status=201,
        )
