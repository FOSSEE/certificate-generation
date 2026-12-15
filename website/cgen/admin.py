from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from cgen.models import Event, Certificate, Participant, CertificateManager


User = get_user_model()


@admin.action(description="Approve selected organiser accounts")
def approve_organisers(modeladmin, request, queryset):
    pending_users = queryset.filter(
        is_active=False,
        is_staff=False,
        is_superuser=False
    )

    count = pending_users.update(is_active=True)

    modeladmin.message_user(
        request,
        f"{count} organiser account(s) approved.",
        messages.SUCCESS
    )


class OrganiserUserAdmin(UserAdmin):
    list_display = UserAdmin.list_display + ("date_joined",)
    actions = [approve_organisers]


admin.site.unregister(User)
admin.site.register(User, OrganiserUserAdmin)

admin.site.register(Event)
admin.site.register(Certificate)
admin.site.register(Participant)
admin.site.register(CertificateManager)
