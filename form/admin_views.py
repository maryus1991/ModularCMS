"""Custom admin panel views for FormCategory, Form, dynamic Form Builder, and FormAnswer."""

from __future__ import annotations

from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from common.admin_mixins import (
    AdminPanelContextMixin,
    AdminPanelPermissionMixin,
    build_filter_field,
    restore_instance,
    safe_int,
    soft_delete_instance,
)
from common.jalali import parse_and_format_start_date
from common.sanitizer import is_safe_url
from department.models import Department
from event.models import Event
from form.admin_forms import (
    FormAdminForm,
    FormCategoryAdminForm,
    parse_and_validate_builder_payload,
)
from form.models import Form, FormAnswer, FormCategory, FormField, FormFieldOptions


def _ckeditor_media() -> forms.Media:
    return forms.Media(
        css={"all": ("css/ckeditor_rtl.css",)},
        js=("django_ckeditor_5/dist/translations/fa.js",),
    )


def _safe_media_url(raw_url: str | None) -> str:
    url = (raw_url or "").strip()
    if not url:
        return ""
    return url if is_safe_url(url, allow_relative=True, allow_mailto_tel=False) else ""


def _serialize_builder_fields_from_db(form_obj: Form) -> list[dict]:
    fields_qs = (
        form_obj.fields.filter(is_deleted=False)
        .prefetch_related("options")
        .order_by("sort_number", "id")
    )
    items = []
    for f in fields_qs:
        file_url = ""
        if f.file and getattr(f.file, "name", ""):
            try:
                file_url = _safe_media_url(f.file.url)
            except ValueError:
                file_url = ""
        options = [
            {
                "id": opt.pk,
                "name": opt.name,
                "sort_number": opt.sort_number,
                "is_active": opt.is_active,
                "is_deleted": False,
            }
            for opt in sorted(
                (o for o in f.options.all() if not o.is_deleted),
                key=lambda o: (o.sort_number, o.pk),
            )
        ]
        items.append(
            {
                "client_key": f"f{f.pk}",
                "id": f.pk,
                "name": f.name,
                "field_type": f.field_type,
                "description": f.description or "",
                "required": f.required,
                "is_active": f.is_active,
                "sort_number": f.sort_number,
                "is_deleted": False,
                "file_url": file_url,
                "file_name": f.file.name.split("/")[-1] if f.file and f.file.name else "",
                "options": options,
            }
        )
    return items


def _save_builder_fields(form_obj: Form, parsed_fields: list[dict]) -> None:
    """Persist FormField & FormFieldOptions in-place preserving existing IDs and soft-deleting removals."""
    existing_fields = {f.pk: f for f in form_obj.fields.all()}

    for fdata in parsed_fields:
        fid = fdata["id"]
        if fid is not None:
            field_obj = existing_fields.get(fid)
            if field_obj is None:
                # Ignore foreign/tampered field IDs outside this form
                continue
            if fdata["is_deleted"]:
                field_obj.is_deleted = True
                field_obj.is_active = False
                field_obj.save(update_fields=["is_deleted", "is_active", "updated_at"])
                continue
            field_obj.name = fdata["name"]
            field_obj.field_type = fdata["field_type"]
            field_obj.description = fdata["description"]
            field_obj.required = fdata["required"]
            field_obj.is_active = fdata["is_active"]
            field_obj.sort_number = fdata["sort_number"]
            field_obj.is_deleted = False
            if fdata["uploaded_file"]:
                field_obj.file = fdata["uploaded_file"]
            field_obj.save()
        else:
            if fdata["is_deleted"]:
                continue
            field_obj = FormField.objects.create(
                form=form_obj,
                name=fdata["name"],
                field_type=fdata["field_type"],
                description=fdata["description"],
                required=fdata["required"],
                is_active=fdata["is_active"],
                sort_number=fdata["sort_number"],
                file=fdata["uploaded_file"] or "",
            )

        existing_options = {opt.pk: opt for opt in field_obj.options.all()}
        for odata in fdata["options"]:
            oid = odata["id"]
            if oid is not None:
                opt_obj = existing_options.get(oid)
                if opt_obj is None:
                    continue
                if odata["is_deleted"]:
                    opt_obj.is_deleted = True
                    opt_obj.is_active = False
                    opt_obj.save(update_fields=["is_deleted", "is_active", "updated_at"])
                    continue
                opt_obj.name = odata["name"]
                opt_obj.sort_number = odata["sort_number"]
                opt_obj.is_active = odata["is_active"]
                opt_obj.is_deleted = False
                opt_obj.save()
            else:
                if odata["is_deleted"]:
                    continue
                FormFieldOptions.objects.create(
                    field=field_obj,
                    name=odata["name"],
                    sort_number=odata["sort_number"],
                    is_active=odata["is_active"],
                )


class AdminFormCategoryListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/form-categories/list.html"
    context_object_name = "categories"
    paginate_by = 20
    required_perms = (
        "form.view_formcategory",
        "form.add_formcategory",
        "form.change_formcategory",
        "form.delete_formcategory",
    )
    require_all_perms = False
    panel_active_nav = "form_categories"
    panel_page_title = "دسته‌بندی فرم‌ها"
    panel_page_subtitle = "مدیریت و سازماندهی دسته‌بندی‌های فرم‌ها و ثبت‌نام‌ها"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        qs = FormCategory.objects.annotate(
            forms_count=Count("forms", filter=Q(forms__is_deleted=False), distinct=True)
        )
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(slug__icontains=q))

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        return qs.order_by("-sort_number", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["show_deleted"] = self.request.GET.get("deleted", "") == "1"
        context["filter_fields"] = [
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد فعال/موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:form_category_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("form.add_formcategory")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("form.change_formcategory")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("form.delete_formcategory")
        return context


class AdminFormCategoryCreateView(AdminPanelContextMixin, AdminPanelPermissionMixin, CreateView):
    model = FormCategory
    form_class = FormCategoryAdminForm
    template_name = "admin-panel/form-categories/form.html"
    success_url = reverse_lazy("admin_panel:form_category_list")
    required_perms = ("form.add_formcategory",)
    panel_active_nav = "form_categories"
    panel_page_title = "ایجاد دسته‌بندی فرم"
    panel_page_subtitle = "افزودن دسته‌بندی جدید برای فرم‌ها و ثبت‌نام‌ها"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "دسته‌بندی فرم‌ها", "url": reverse("admin_panel:form_category_list")},
            {"label": "ایجاد دسته‌بندی", "url": ""},
        ]

    def form_valid(self, form):
        messages.success(self.request, "دسته‌بندی فرم با موفقیت ایجاد شد.")
        return super().form_valid(form)


class AdminFormCategoryUpdateView(AdminPanelContextMixin, AdminPanelPermissionMixin, UpdateView):
    model = FormCategory
    form_class = FormCategoryAdminForm
    template_name = "admin-panel/form-categories/form.html"
    success_url = reverse_lazy("admin_panel:form_category_list")
    required_perms = ("form.change_formcategory",)
    panel_active_nav = "form_categories"
    panel_page_title = "ویرایش دسته‌بندی فرم"
    panel_page_subtitle = "به‌روزرسانی مشخصات و وضعیت دسته‌بندی"

    def get_queryset(self):
        return FormCategory.objects.all()

    def get_panel_breadcrumbs(self):
        return [
            {"label": "دسته‌بندی فرم‌ها", "url": reverse("admin_panel:form_category_list")},
            {"label": self.object.name, "url": ""},
        ]

    def form_valid(self, form):
        messages.success(self.request, "دسته‌بندی فرم با موفقیت ویرایش شد.")
        return super().form_valid(form)


class AdminFormCategoryDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("form.delete_formcategory",)

    def post(self, request, pk):
        obj = get_object_or_404(FormCategory.objects, pk=pk)
        active_forms = obj.forms.filter(is_deleted=False).count()
        if active_forms > 0:
            messages.warning(
                request,
                f"این دسته‌بندی دارای {active_forms} فرم فعال/موجود است. دسته‌بندی به‌صورت نرم حذف شد تا یکپارچگی داده‌ها حفظ شود.",
            )
        else:
            messages.success(request, "دسته‌بندی فرم با موفقیت حذف شد.")
        soft_delete_instance(obj)
        return redirect("admin_panel:form_category_list")


class AdminFormCategoryRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("form.change_formcategory",)

    def post(self, request, pk):
        obj = get_object_or_404(FormCategory.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "دسته‌بندی فرم با موفقیت بازیابی شد.")
        return redirect("admin_panel:form_category_list")


class AdminFormListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/forms/list.html"
    context_object_name = "forms_list"
    paginate_by = 20
    required_perms = ("form.view_form", "form.add_form", "form.change_form", "form.delete_form")
    require_all_perms = False
    panel_active_nav = "forms"
    panel_page_title = "مدیریت فرم‌ها"
    panel_page_subtitle = "طراحی فرم‌های پویا، مدیریت بازه انتشار و پایش تعداد پاسخ‌ها"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        now = timezone.now()
        qs = (
            Form.objects.select_related("category", "department", "event")
            .annotate(
                fields_count=Count("fields", filter=Q(fields__is_deleted=False), distinct=True),
                answers_count=Count(
                    "fields__answers",
                    filter=Q(fields__answers__is_deleted=False)
                    & (Q(fields__answers__json__status__isnull=True) | ~Q(fields__answers__json__status="uploaded")),
                    distinct=True,
                ),
            )
            .defer("description")
        )
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(slug__icontains=q) | Q(tag__icontains=q))

        cat_id = safe_int(self.request.GET.get("category"))
        if cat_id:
            qs = qs.filter(category_id=cat_id)

        dept_id = safe_int(self.request.GET.get("department"))
        if dept_id:
            qs = qs.filter(department_id=dept_id)

        event_id = safe_int(self.request.GET.get("event"))
        if event_id:
            qs = qs.filter(event_id=event_id)

        window = self.request.GET.get("window", "")
        if window == "open":
            qs = qs.filter(is_active=True).filter(
                Q(published_at__isnull=True) | Q(published_at__lte=now)
            ).filter(
                Q(finished_at__isnull=True) | Q(finished_at__gte=now)
            )
        elif window == "upcoming":
            qs = qs.filter(published_at__gt=now)
        elif window == "expired":
            qs = qs.filter(finished_at__lt=now)

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        return qs.order_by("-sort_number", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categories = list(FormCategory.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        departments = list(Department.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        events = list(Event.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["filter_fields"] = [
            build_filter_field("category", "دسته‌بندی", [(str(k), v) for k, v in categories], self.request.GET.get("category", "")),
            build_filter_field("department", "معاونت", [(str(k), v) for k, v in departments], self.request.GET.get("department", "")),
            build_filter_field("event", "رویداد", [(str(k), v) for k, v in events], self.request.GET.get("event", "")),
            build_filter_field("window", "بازه زمانی", [("open", "در حال پذیرش"), ("upcoming", "آینده"), ("expired", "پایان‌یافته")], self.request.GET.get("window", "")),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:form_list")
        context["can_add"] = self.request.user.is_superuser or self.request.user.has_perm("form.add_form")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("form.change_form")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("form.delete_form")
        context["can_view_answers"] = self.request.user.is_superuser or self.request.user.has_perm("form.view_formanswer")
        return context


class _BaseFormBuilderView(AdminPanelContextMixin, AdminPanelPermissionMixin, TemplateView):
    template_name = "admin-panel/forms/form.html"
    panel_active_nav = "forms"
    is_create = True

    def _get_form_object(self):
        return None

    def _build_context(self, form_instance, admin_form, builder_fields, builder_errors=None):
        context = self.get_context_data()
        context["form"] = admin_form
        context["form_obj"] = form_instance
        context["is_create"] = self.is_create
        context["builder_fields"] = builder_fields
        context["builder_errors"] = builder_errors or []
        context["field_type_choices"] = FormField.FIELD_TYPES
        context["media"] = admin_form.media + _ckeditor_media()
        return context

    def get(self, request, *args, **kwargs):
        form_obj = self._get_form_object()
        admin_form = FormAdminForm(instance=form_obj)
        builder_fields = _serialize_builder_fields_from_db(form_obj) if form_obj else []
        return self.render_to_response(self._build_context(form_obj, admin_form, builder_fields))

    def post(self, request, *args, **kwargs):
        form_obj = self._get_form_object()
        admin_form = FormAdminForm(request.POST, request.FILES, instance=form_obj)
        parsed_fields, builder_errors = parse_and_validate_builder_payload(
            request.POST.get("builder_payload"),
            request.FILES,
        )
        form_valid = admin_form.is_valid()
        if form_valid and not builder_errors:
            with transaction.atomic():
                saved_form = admin_form.save()
                _save_builder_fields(saved_form, parsed_fields)
            msg = "فرم جدید و فیلدهای آن با موفقیت ایجاد شد." if self.is_create else "فرم و فیلدهای آن با موفقیت به‌روزرسانی شد."
            messages.success(request, msg)
            return redirect("admin_panel:form_edit", pk=saved_form.pk)

        messages.error(request, "ذخیره‌سازی انجام نشد. لطفاً خطاهای فرم یا فرم‌ساز را اصلاح کنید.")
        # Keep non-deleted submitted fields visible for correction
        visible_fields = []
        for f in parsed_fields:
            if f["is_deleted"]:
                continue
            item = dict(f)
            item["file_url"] = ""
            item["file_name"] = ""
            item["options"] = [o for o in f["options"] if not o["is_deleted"]]
            visible_fields.append(item)
        return self.render_to_response(
            self._build_context(form_obj, admin_form, visible_fields, builder_errors=builder_errors)
        )


class AdminFormCreateView(_BaseFormBuilderView):
    required_perms = ("form.add_form",)
    panel_page_title = "ایجاد فرم جدید"
    panel_page_subtitle = "تعریف مشخصات فرم و طراحی فیلدهای پویا"
    is_create = True

    def get_panel_breadcrumbs(self):
        return [
            {"label": "مدیریت فرم‌ها", "url": reverse("admin_panel:form_list")},
            {"label": "ایجاد فرم", "url": ""},
        ]


class AdminFormUpdateView(_BaseFormBuilderView):
    required_perms = ("form.change_form",)
    panel_page_title = "ویرایش فرم و فرم‌ساز"
    panel_page_subtitle = "ویرایش فیلدها با حفظ شناسه‌ها برای جلوگیری از آسیب به پاسخ‌های قبلی"
    is_create = False

    def _get_form_object(self):
        return get_object_or_404(Form.objects, pk=self.kwargs["pk"])

    def get_panel_breadcrumbs(self):
        form_obj = self._get_form_object()
        return [
            {"label": "مدیریت فرم‌ها", "url": reverse("admin_panel:form_list")},
            {"label": form_obj.name, "url": ""},
        ]


class AdminFormDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("form.delete_form",)

    def post(self, request, pk):
        obj = get_object_or_404(Form.objects, pk=pk)
        soft_delete_instance(obj)
        messages.success(request, "فرم با موفقیت به سطل بازیافت منتقل شد.")
        return redirect("admin_panel:form_list")


class AdminFormRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("form.change_form",)

    def post(self, request, pk):
        obj = get_object_or_404(Form.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "فرم با موفقیت بازیابی شد.")
        return redirect("admin_panel:form_list")


class AdminFormAnswerListView(AdminPanelContextMixin, AdminPanelPermissionMixin, ListView):
    template_name = "admin-panel/form-answers/list.html"
    context_object_name = "answers"
    paginate_by = 20
    required_perms = ("form.view_formanswer", "form.change_formanswer", "form.delete_formanswer")
    require_all_perms = False
    panel_active_nav = "form_answers"
    panel_page_title = "پاسخ‌های فرم‌ها"
    panel_page_subtitle = "مرور، جستجو و بررسی جزئیات پاسخ‌های ثبت‌شده (بدون فایل‌های موقت)"

    def get_queryset(self):
        deleted_flag = self.request.GET.get("deleted", "")
        qs = (
            FormAnswer.objects.select_related("field", "field__form")
            .filter(Q(json__status__isnull=True) | ~Q(json__status="uploaded"))
        )
        qs = qs.filter(is_deleted=True) if deleted_flag == "1" else qs.filter(is_deleted=False)

        form_id = safe_int(self.request.GET.get("form"))
        if form_id:
            qs = qs.filter(Q(field__form_id=form_id) | Q(json__form_id=form_id))

        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(
                Q(field__form__name__icontains=q)
                | Q(json__submission_ref__icontains=q)
                | Q(description__icontains=q)
            )

        active = self.request.GET.get("is_active", "")
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)

        return qs.order_by("-sort_number", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rows = []
        for ans in context["answers"]:
            payload = ans.json if isinstance(ans.json, dict) else {}
            answers_map = payload.get("answers") if isinstance(payload.get("answers"), dict) else {}
            rows.append(
                {
                    "obj": ans,
                    "form_name": ans.field.form.name if ans.field_id and ans.field.form_id else "فرم نامشخص",
                    "submission_ref": payload.get("submission_ref") or f"#{ans.pk}",
                    "submitted_at_raw": payload.get("submitted_at") or "",
                    "answers_count": len(answers_map),
                }
            )
        context["answer_rows"] = rows
        forms_choices = list(Form.objects.filter(is_deleted=False).order_by("name").values_list("id", "name"))
        context["search_query"] = (self.request.GET.get("q") or "").strip()
        context["filter_fields"] = [
            build_filter_field("form", "فرم", [(str(k), v) for k, v in forms_choices], self.request.GET.get("form", "")),
            build_filter_field("is_active", "وضعیت", [("1", "فعال"), ("0", "غیرفعال")], self.request.GET.get("is_active", "")),
            build_filter_field("deleted", "سطل بازیافت", [("0", "موارد موجود"), ("1", "حذف‌شده")], self.request.GET.get("deleted", "")),
        ]
        context["reset_url"] = reverse("admin_panel:form_answer_list")
        context["can_change"] = self.request.user.is_superuser or self.request.user.has_perm("form.change_formanswer")
        context["can_delete"] = self.request.user.is_superuser or self.request.user.has_perm("form.delete_formanswer")
        return context


def _resolve_answer_value(field_type: str, raw_val, legacy_files_by_id: dict[int, FormAnswer]) -> dict:
    """Normalize a single field answer from FormAnswer.json['answers'] for safe display."""
    if raw_val is None or raw_val == "":
        return {"kind": "empty", "text": "-"}
    if isinstance(raw_val, bool):
        return {"kind": "text", "text": "بله" if raw_val else "خیر"}
    if isinstance(raw_val, list):
        return {"kind": "list", "items": [str(item) for item in raw_val]}
    if isinstance(raw_val, dict):
        # New file upload dict: {"filename", "file_path", "file_url", "size"}
        file_url = _safe_media_url(raw_val.get("file_url"))
        filename = str(raw_val.get("filename") or raw_val.get("file_path") or "فایل ضمیمه")
        size_val = raw_val.get("size")
        if not file_url and raw_val.get("answer_id"):
            legacy_id = safe_int(raw_val.get("answer_id"))
            legacy_row = legacy_files_by_id.get(legacy_id) if legacy_id else None
            if legacy_row and legacy_row.file and legacy_row.file.name:
                try:
                    file_url = _safe_media_url(legacy_row.file.url)
                    if not raw_val.get("filename"):
                        filename = legacy_row.file.name.split("/")[-1]
                except ValueError:
                    file_url = ""
        if file_url or raw_val.get("file_path") or raw_val.get("answer_id"):
            return {
                "kind": "file",
                "filename": filename,
                "file_url": file_url,
                "size_kb": round(size_val / 1024, 1) if isinstance(size_val, (int, float)) and size_val > 0 else None,
            }
        return {"kind": "text", "text": str(raw_val)}
    if field_type == "date":
        return {"kind": "text", "text": parse_and_format_start_date(str(raw_val))}
    return {"kind": "text", "text": str(raw_val)}


class AdminFormAnswerDetailView(AdminPanelContextMixin, AdminPanelPermissionMixin, TemplateView):
    template_name = "admin-panel/form-answers/detail.html"
    required_perms = ("form.view_formanswer", "form.change_formanswer", "form.delete_formanswer")
    require_all_perms = False
    panel_active_nav = "form_answers"
    panel_page_title = "جزئیات پاسخ فرم"
    panel_page_subtitle = "نگاشت دقیق کلیدهای پاسخ به فیلدهای واقعی فرم"

    def get_panel_breadcrumbs(self):
        return [
            {"label": "پاسخ‌های فرم‌ها", "url": reverse("admin_panel:form_answer_list")},
            {"label": f"پاسخ #{self.kwargs['pk']}", "url": ""},
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        answer = get_object_or_404(
            FormAnswer.objects.select_related("field", "field__form"),
            pk=self.kwargs["pk"],
        )
        payload = answer.json if isinstance(answer.json, dict) else {}
        form_id = safe_int(payload.get("form_id")) or (answer.field.form_id if answer.field_id else None)

        form_obj = Form.objects.filter(pk=form_id).first() if form_id else None
        all_fields = (
            list(FormField.objects.filter(form_id=form_id).order_by("sort_number", "id"))
            if form_id
            else []
        )

        answers_map = payload.get("answers") if isinstance(payload.get("answers"), dict) else None
        mapped_rows = []
        orphan_rows = []

        if answers_map is not None:
            # Bulk-load legacy answer_id references in one query to avoid N+1
            legacy_ids = []
            for raw_val in answers_map.values():
                if isinstance(raw_val, dict) and raw_val.get("answer_id"):
                    lid = safe_int(raw_val.get("answer_id"))
                    if lid:
                        legacy_ids.append(lid)
            legacy_files_by_id = (
                {row.pk: row for row in FormAnswer.objects.filter(pk__in=legacy_ids)}
                if legacy_ids
                else {}
            )

            seen_keys = set()
            for field_obj in all_fields:
                key = str(field_obj.pk)
                if key in answers_map:
                    seen_keys.add(key)
                    mapped_rows.append(
                        {
                            "field_id": field_obj.pk,
                            "label": field_obj.name,
                            "field_type_label": field_obj.get_field_type_display(),
                            "is_archived": field_obj.is_deleted or not field_obj.is_active,
                            "value": _resolve_answer_value(field_obj.field_type, answers_map[key], legacy_files_by_id),
                        }
                    )

            for key, raw_val in answers_map.items():
                if str(key) in seen_keys:
                    continue
                orphan_rows.append(
                    {
                        "field_id": key,
                        "label": f"فیلد حذف‌شده یا ناشناس (#{key})",
                        "field_type_label": "نامشخص",
                        "is_archived": True,
                        "value": _resolve_answer_value("text", raw_val, legacy_files_by_id),
                    }
                )

        answer_file_url = ""
        if answer.file and getattr(answer.file, "name", ""):
            try:
                answer_file_url = _safe_media_url(answer.file.url)
            except ValueError:
                answer_file_url = ""

        context.update(
            {
                "answer": answer,
                "form_obj": form_obj,
                "submission_ref": payload.get("submission_ref") or f"#{answer.pk}",
                "submitted_at_display": parse_and_format_start_date(str(payload.get("submitted_at") or ""))
                if payload.get("submitted_at")
                else "",
                "has_envelope": answers_map is not None,
                "mapped_rows": mapped_rows,
                "orphan_rows": orphan_rows,
                "legacy_raw_payload": payload if answers_map is None else None,
                "answer_file_url": answer_file_url,
                "can_change": self.request.user.is_superuser or self.request.user.has_perm("form.change_formanswer"),
                "can_delete": self.request.user.is_superuser or self.request.user.has_perm("form.delete_formanswer"),
            }
        )
        return context


class AdminFormAnswerDeleteView(AdminPanelPermissionMixin, View):
    required_perms = ("form.delete_formanswer",)

    def post(self, request, pk):
        obj = get_object_or_404(FormAnswer.objects, pk=pk)
        soft_delete_instance(obj)
        messages.success(request, "پاسخ فرم با موفقیت به سطل بازیافت منتقل شد.")
        return redirect("admin_panel:form_answer_list")


class AdminFormAnswerRestoreView(AdminPanelPermissionMixin, View):
    required_perms = ("form.change_formanswer",)

    def post(self, request, pk):
        obj = get_object_or_404(FormAnswer.objects, pk=pk)
        restore_instance(obj)
        messages.success(request, "پاسخ فرم با موفقیت بازیابی شد.")
        return redirect("admin_panel:form_answer_list")
