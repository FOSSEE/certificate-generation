from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class PendingOrganiserApprovalTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        self.client.force_login(self.admin)

        self.pending_user = User.objects.create_user(
            username='pending',
            email='pending@example.com',
            password='test123',
            is_active=False
        )

    def test_admin_dashboard_displays_pending_count(self):
        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pending Organiser Approvals')
        self.assertContains(response, '1 account(s)')

    def test_admin_can_approve_pending_organiser(self):
        response = self.client.post(
            reverse('admin:auth_user_changelist'),
            {
                'action': 'approve_organisers',
                '_selected_action': [self.pending_user.pk],
            }
        )

        self.pending_user.refresh_from_db()

        self.assertRedirects(
            response,
            reverse('admin:auth_user_changelist')
        )
        self.assertTrue(self.pending_user.is_active)