from django.core.files.uploadedfile import SimpleUploadedFile

from cgen.forms import CertificateForm
from cgen.tests.helpers import CgenTestCase


class CertificateFormTests(CgenTestCase):

    def test_svg_template_discards_background_upload(self):
        background = SimpleUploadedFile(
            'background.png',
            b'fake-image-content',
            content_type='image/png'
        )

        form = CertificateForm(
            data={
                'description': 'Participation certificate',
                'template_type': 'svg',
                'variables': '',
            },
            files={'background': background}
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.cleaned_data['background'])

    def test_latex_template_allows_background_upload(self):
        background = SimpleUploadedFile(
            'background.png',
            b'fake-image-content',
            content_type='image/png'
        )

        form = CertificateForm(
            data={
                'description': 'Participation certificate',
                'template_type': 'tex',
                'variables': '',
            },
            files={'background': background}
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertTrue(form.cleaned_data['background'])