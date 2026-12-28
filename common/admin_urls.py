"""URL configuration for the ModularCMS custom admin panel (app_name = admin_panel)."""

from django.urls import path

from common.admin_views import AdminDashboardView, AdminLogoutView
from department.admin_views import (
    AdminDepartmentCreateView,
    AdminDepartmentDeleteView,
    AdminDepartmentListView,
    AdminDepartmentRestoreView,
    AdminDepartmentUpdateView,
)
from event.admin_views import (
    AdminEventCreateView,
    AdminEventDeleteView,
    AdminEventListView,
    AdminEventRestoreView,
    AdminEventUpdateView,
)
from form.admin_views import (
    AdminFormAnswerDeleteView,
    AdminFormAnswerDetailView,
    AdminFormAnswerListView,
    AdminFormAnswerRestoreView,
    AdminFormAnswerTableView,
    AdminFormCategoryCreateView,
    AdminFormCategoryDeleteView,
    AdminFormCategoryListView,
    AdminFormCategoryRestoreView,
    AdminFormCategoryUpdateView,
    AdminFormCreateView,
    AdminFormDeleteView,
    AdminFormListView,
    AdminFormRestoreView,
    AdminFormUpdateView,
)
from post.admin_views import (
    AdminPostCategoryCreateView,
    AdminPostCategoryDeleteView,
    AdminPostCategoryListView,
    AdminPostCategoryRestoreView,
    AdminPostCategoryUpdateView,
    AdminPostCreateView,
    AdminPostDeleteView,
    AdminPostListView,
    AdminPostRestoreView,
    AdminPostUpdateView,
)
from settings.admin_views import AdminSettingsEditView
from user.admin_views import (
    AdminGroupCreateView,
    AdminGroupDeleteView,
    AdminGroupListView,
    AdminGroupUpdateView,
    AdminUserCreateView,
    AdminUserListView,
    AdminUserToggleActiveView,
    AdminUserToggleLockView,
    AdminUserUpdateView,
)

app_name = "admin_panel"

urlpatterns = [
    path("", AdminDashboardView.as_view(), name="dashboard"),
    path("logout/", AdminLogoutView.as_view(), name="logout"),

    # Posts
    path("posts/", AdminPostListView.as_view(), name="post_list"),
    path("posts/create/", AdminPostCreateView.as_view(), name="post_create"),
    path("posts/<int:pk>/edit/", AdminPostUpdateView.as_view(), name="post_edit"),
    path("posts/<int:pk>/delete/", AdminPostDeleteView.as_view(), name="post_delete"),
    path("posts/<int:pk>/restore/", AdminPostRestoreView.as_view(), name="post_restore"),

    # Post Categories
    path("post-categories/", AdminPostCategoryListView.as_view(), name="post_category_list"),
    path("post-categories/create/", AdminPostCategoryCreateView.as_view(), name="post_category_create"),
    path("post-categories/<int:pk>/edit/", AdminPostCategoryUpdateView.as_view(), name="post_category_edit"),
    path("post-categories/<int:pk>/delete/", AdminPostCategoryDeleteView.as_view(), name="post_category_delete"),
    path("post-categories/<int:pk>/restore/", AdminPostCategoryRestoreView.as_view(), name="post_category_restore"),

    # Events
    path("events/", AdminEventListView.as_view(), name="event_list"),
    path("events/create/", AdminEventCreateView.as_view(), name="event_create"),
    path("events/<int:pk>/edit/", AdminEventUpdateView.as_view(), name="event_edit"),
    path("events/<int:pk>/delete/", AdminEventDeleteView.as_view(), name="event_delete"),
    path("events/<int:pk>/restore/", AdminEventRestoreView.as_view(), name="event_restore"),

    # Departments
    path("departments/", AdminDepartmentListView.as_view(), name="department_list"),
    path("departments/create/", AdminDepartmentCreateView.as_view(), name="department_create"),
    path("departments/<int:pk>/edit/", AdminDepartmentUpdateView.as_view(), name="department_edit"),
    path("departments/<int:pk>/delete/", AdminDepartmentDeleteView.as_view(), name="department_delete"),
    path("departments/<int:pk>/restore/", AdminDepartmentRestoreView.as_view(), name="department_restore"),

    # Users
    path("users/", AdminUserListView.as_view(), name="user_list"),
    path("users/create/", AdminUserCreateView.as_view(), name="user_create"),
    path("users/<int:pk>/edit/", AdminUserUpdateView.as_view(), name="user_edit"),
    path("users/<int:pk>/toggle-active/", AdminUserToggleActiveView.as_view(), name="user_toggle_active"),
    path("users/<int:pk>/toggle-lock/", AdminUserToggleLockView.as_view(), name="user_toggle_lock"),

    # Groups & Permissions
    path("permissions/", AdminGroupListView.as_view(), name="permission_list"),
    path("permissions/create/", AdminGroupCreateView.as_view(), name="permission_create"),
    path("permissions/<int:pk>/edit/", AdminGroupUpdateView.as_view(), name="permission_edit"),
    path("permissions/<int:pk>/delete/", AdminGroupDeleteView.as_view(), name="permission_delete"),

    # Forms & Form Builder
    path("forms/", AdminFormListView.as_view(), name="form_list"),
    path("forms/create/", AdminFormCreateView.as_view(), name="form_create"),
    path("forms/<int:pk>/edit/", AdminFormUpdateView.as_view(), name="form_edit"),
    path("forms/<int:pk>/delete/", AdminFormDeleteView.as_view(), name="form_delete"),
    path("forms/<int:pk>/restore/", AdminFormRestoreView.as_view(), name="form_restore"),

    # Form Categories
    path("form-categories/", AdminFormCategoryListView.as_view(), name="form_category_list"),
    path("form-categories/create/", AdminFormCategoryCreateView.as_view(), name="form_category_create"),
    path("form-categories/<int:pk>/edit/", AdminFormCategoryUpdateView.as_view(), name="form_category_edit"),
    path("form-categories/<int:pk>/delete/", AdminFormCategoryDeleteView.as_view(), name="form_category_delete"),
    path("form-categories/<int:pk>/restore/", AdminFormCategoryRestoreView.as_view(), name="form_category_restore"),

    # Form Answers
    path("form-answers/", AdminFormAnswerListView.as_view(), name="form_answer_list"),
    path("form-answers/form/<int:form_pk>/", AdminFormAnswerTableView.as_view(), name="form_answer_form_table"),
    path("form-answers/<int:pk>/", AdminFormAnswerDetailView.as_view(), name="form_answer_detail"),
    path("form-answers/<int:pk>/delete/", AdminFormAnswerDeleteView.as_view(), name="form_answer_delete"),
    path("form-answers/<int:pk>/restore/", AdminFormAnswerRestoreView.as_view(), name="form_answer_restore"),

    # Unified Site Settings
    path("settings/", AdminSettingsEditView.as_view(), name="settings_edit"),
]
