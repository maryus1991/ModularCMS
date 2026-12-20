from django.contrib import admin

class BaseModelAdmin(admin.ModelAdmin):
    readonly_fields = ('id', 'created_at', 'updated_at')

    list_filter = (
        'is_active',
        'is_deleted',
        'created_at',
    )

    list_per_page = 25
    save_on_top = True
    date_hierarchy = 'created_at'

    ordering = ('-sort_number', '-id', '-created_at')