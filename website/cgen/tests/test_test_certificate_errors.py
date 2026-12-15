from unittest import mock

from django.urls import reverse

from cgen import generator
from cgen.models import Participant
from cgen.tests.helpers import CgenTestCase


class TestCertificateErrorTests(CgenTestCase):

    def setUp(self):
        super().setUp()
        self.certificate = self.make_certificate(
            '<svg><text>$name</text></svg>'
        )
        self.participant = Participant.objects.create(
            certificate=self.certificate,
            email='test@example.com',
            details={'name': 'Test User'}
        )
        self.url = reverse(
            'test_certificate_generation',
            args=[self.certificate.id]
        )

    def test_invalid_participant_shows_error(self):
        response = self.client.post(
            self.url,
            {'participant': '99999'}
        )

        self.assertContains(
            response,
            'Please select a valid participant'
        )

    def test_missing_template_shows_error(self):
        self.certificate.template = None
        self.certificate.save()

        response = self.client.post(
            self.url,
            {'participant': self.participant.id}
        )

        self.assertContains(
            response,
            'No certificate template has been uploaded.'
        )

    def test_generation_failure_shows_helpful_error(self):
        with mock.patch.object(
            generator,
            '_make_certificate_certificate',
            return_value=(1, b'PDF generation failed')
        ):
            response = self.client.post(
                self.url,
                {'participant': self.participant.id}
            )

        self.assertContains(
            response,
            'The certificate could not be generated.'
        )

    def test_unexpected_error_shows_helpful_message(self):
        with mock.patch.object(
            generator,
            'get_details',
            side_effect=RuntimeError('Internal error')
        ):
            response = self.client.post(
                self.url,
                {'participant': self.participant.id}
            )

        self.assertContains(
            response,
            'An unexpected error occurred while generating the certificate.'
        )