from django.contrib.auth.models import User
from django.urls import reverse

from cgen.models import Certificate, CertificateManager, Participant
from cgen.tests.helpers import CgenTestCase


class EventDetailWorkflowTests(CgenTestCase):

    def test_event_page_displays_four_workflow_steps(self):
        self.make_certificate('<svg></svg>')

        response = self.client.get(
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Certificate Workflow')
        self.assertContains(response, 'Certificate Setup')
        self.assertContains(response, 'Participant Management')
        self.assertContains(response, 'Test Certificate')
        self.assertContains(response, 'Generate & Publish')

    def test_certificate_status_is_ready_when_template_and_participants_exist(self):
        certificate = self.make_certificate('<svg></svg>')

        participant = Participant.objects.create(
            email='student@example.com',
            certificate=certificate,
            details={'name': 'Student'}
        )

        CertificateManager.objects.create(
            participant=participant,
            is_created=True
        )

        response = self.client.get(
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ready for testing')
        self.assertContains(response, 'Template uploaded')
        self.assertContains(response, '1 participant(s) added.')
        self.assertContains(response, '1 certificate(s) generated.')

    def test_certificate_requires_setup_when_template_is_missing(self):
        Certificate.objects.create(
            event=self.event,
            description='Participation',
            template_type='svg'
        )

        response = self.client.get(
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Setup required')
        self.assertContains(response, 'Template not uploaded yet.')

    def test_other_organiser_cannot_access_event(self):
        another_organiser = User.objects.create_user(
            username='another',
            password='pw'
        )
        self.client.force_login(another_organiser)

        response = self.client.get(
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 403)