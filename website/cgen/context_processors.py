from django.contrib.auth import get_user_model


def pending_organiser_approvals(request):
    User = get_user_model()

    count = User.objects.filter(
        is_active=False,
        is_staff=False,
        is_superuser=False
    ).count()

    return {
        'pending_organiser_count': count
    }