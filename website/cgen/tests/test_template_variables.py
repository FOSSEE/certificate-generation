from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from cgen.forms import CertificateForm
from cgen.template_variables import (
    extract_template_variables,
    merge_template_variables,
)
from cgen.tests.helpers import CgenTestCase


class TemplateVariableExtractionTests(SimpleTestCase):

    def test_extract_svg_variables(self):
        content = """
        <text>$name</text>
        <text>$institute</text>
        <text>$grade</text>
        """

        self.assertEqual(
            extract_template_variables(content),
            ['grade', 'institute', 'name'],
        )

    def test_extract_latex_variables(self):
        content = r"""
        Certificate for $name
        Grade: ${grade}
        Institute: $institute
        """

        self.assertEqual(
            extract_template_variables(content),
            ['grade', 'institute', 'name'],
        )

    def test_exclude_system_variables(self):
        content = "$name $serial_key $qr_code"

        self.assertEqual(
            extract_template_variables(content),
            ['name'],
        )

    def test_remove_duplicate_variables(self):
        content = "$name $name $grade $grade"

        self.assertEqual(
            extract_template_variables(content),
            ['grade', 'name'],
        )

    def test_merge_custom_variables(self):
        result = merge_template_variables(
            ['name', 'grade'],
            ['institute', 'course'],
        )

        self.assertEqual(
            result,
            ['course', 'grade', 'institute', 'name'],
        )

    def test_invalid_custom_variables_ignored(self):
        result = merge_template_variables(
            ['name'],
            ['valid_name', 'invalid-name', 'serial_key'],
        )

        self.assertEqual(result, ['name', 'valid_name'])


class CertificateVariableFormTests(CgenTestCase):

    def upload(self, content, filename='template.svg'):
        return SimpleUploadedFile(
            filename,
            content.encode('utf-8'),
            content_type='image/svg+xml',
        )

    def form_data(self, template):
        return {
            'description': 'Participation Certificate',
            'template_type': 'svg',
            'template': template,
            'custom_variables': 'institute, course',
        }

    def test_create_certificate_extracts_variables(self):
        form = CertificateForm(
            data=self.form_data(None),
            files={
                'template': self.upload(
                    '<svg>$name $grade $serial_key $qr_code</svg>'
                )
            },
        )

        self.assertTrue(form.is_valid(), form.errors)

        certificate = form.save(commit=False)
        certificate.event = self.event
        certificate.save()

        self.assertEqual(
            certificate.variables,
            "['course', 'grade', 'institute', 'name']",
        )

    def test_edit_certificate_preserves_existing_variables(self):
        certificate = self.make_certificate('<svg>$name</svg>')

        certificate.variables = "['institute', 'course']"
        certificate.save()

        form = CertificateForm(
            instance=certificate,
            data={
                'description': 'Updated Certificate',
                'template_type': 'svg',
                'custom_variables': 'institute, course',
            },
        )

        self.assertTrue(form.is_valid(), form.errors)

        updated = form.save()

        self.assertEqual(
            updated.variables,
            "['course', 'institute', 'name']",
        )

    def test_custom_variables_are_saved_without_template_change(self):
        certificate = self.make_certificate('<svg>$name</svg>')

        form = CertificateForm(
            instance=certificate,
            data={
                'description': 'Participation',
                'template_type': 'svg',
                'custom_variables': 'grade, institute',
            },
        )

        self.assertTrue(form.is_valid(), form.errors)

        updated = form.save()

        self.assertEqual(
            updated.variables,
            "['grade', 'institute', 'name']",
        )

    def test_rejects_pdf_file_for_svg_template(self):
        form = CertificateForm(
            data={
                'description': 'Test Certificate',
                'template_type': 'svg',
                'custom_variables': '',
            },
            files={
                'template': SimpleUploadedFile(
                    'certificate.pdf',
                    b'%PDF-1.4 test content',
                    content_type='application/pdf',
                )
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn('template', form.errors)

    def test_rejects_svg_file_for_latex_template(self):
        form = CertificateForm(
            data={
                'description': 'Test Certificate',
                'template_type': 'tex',
                'custom_variables': '',
            },
            files={
                'template': SimpleUploadedFile(
                    'certificate.svg',
                    b'<svg></svg>',
                    content_type='image/svg+xml',
                )
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn('template', form.errors)
