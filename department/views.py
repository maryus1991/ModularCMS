from django.views.generic import DetailView
from msilib.schema import ListView
from .models import Department


class DepartmentListView(ListView):
    """
    Return all active departments
    """

    queryset = Department.active.all()
    context_object_name = "items"
    template_name = "department/list.html"


class DepartmentDetailView(DetailView):
    """
    Return the active departments object
    """

    queryset = Department.active.prefetch_related("specialized_working_group", "core_objective").all()
    context_object_name = "items"
    template_name = "department/deputy.html"

