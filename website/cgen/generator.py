import glob
import logging
import os
import subprocess
import uuid
from string import Template
import segno
import ast
import re
from xml.sax.saxutils import escape as xml_escape

from pathlib import Path
from django.core.files import File
from django.conf import settings
from django.contrib.sites.models import Site
from django.utils.text import slugify
from django.urls import reverse
from cgen.models import CertificateManager, Participant, Certificate

logger = logging.getLogger(__name__)


LATEX_SPECIAL = {
    '\\': r'\textbackslash{}',
    '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
    '{': r'\{', '}': r'\}',
    '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
    '<': r'\textless{}', '>': r'\textgreater{}',
}
LATEX_SPECIAL_RE = re.compile('|'.join(re.escape(c) for c in LATEX_SPECIAL))


def escape_value(value, template_type):
    """Make a participant's value safe to paste into the template.

    Without this, "Science & Technology" makes an SVG invalid and fails
    generation, and in LaTeX & % # _ break the build (or run commands).
    """
    value = str(value)
    if template_type == 'svg':
        return xml_escape(value, {'"': '&quot;', "'": '&apos;'})
    if template_type == 'tex':
        return LATEX_SPECIAL_RE.sub(lambda m: LATEX_SPECIAL[m.group()], value)
    return value


def _get_domain():
    return Site.objects.get_current().domain


def find_participants(certificate_id, email):
    """All participants of a certificate with this email, oldest first.

    Emails are matched ignoring case: "Xyz@Example.com" in the CSV must
    match "xyz@example.com" typed on the download page. One email can have
    several rows (for example several courses).
    """
    return list(Participant.objects.filter(
        certificate=certificate_id, email__iexact=(email or '').strip()
    ).order_by('id'))


def get_certificate(certificate_id, email):
    """Generate the certificate of the first participant with this email.
    Kept for callers that only need one; see find_participants()."""
    participants = find_participants(certificate_id, email)
    if not participants:
        return (None, False)
    return generate(participants[0])


def _certificate_manager(participant):
    # filter().first() rather than get_or_create(): two simultaneous first
    # downloads could otherwise create two records and break later ones.
    cm = CertificateManager.objects.filter(
        participant=participant).order_by('id').first()
    if cm is None:
        cm = CertificateManager.objects.create(participant=participant)
    cm.assign_serial_key()
    return cm


def get_details(participant):
    certificate = participant.certificate
    email = participant.email
    certificate_details = {}
    cm = _certificate_manager(participant)
    certificate_details['template'] = certificate.template.path
    certificate_details['template_type'] = certificate.template_type
    info = {key: escape_value(value, certificate.template_type)
            for key, value in participant.details.items()}
    key = cm.serial_key_short
    info['serial_key'] = key
    domain = _get_domain()
    scheme = getattr(settings, 'SITE_SCHEME', 'https')
    info['qr_code'] = f"{scheme}://{domain}{reverse('verify_key', args=[key])}"
    certificate_details['info'] = info
    path = os.path.join(settings.CERTIFICATES_PATH, str(certificate.id))
    os.makedirs(path, exist_ok=True)
    certificate_details['path'] = path
    certificate_details['file_name'] = (
        f"{slugify(email)}-{certificate.id}-{participant.id}")
    return cm, certificate_details


def generate(participant):
    """Generate a certificate while preserving the existing return format."""
    cm, success, _ = generate_with_error(participant)
    return cm, success


def generate_with_error(participant):
    """Generate a certificate and return a user-friendly error on failure."""
    cm = None
    cpath = None
    job = None
    certificate = participant.certificate_id
    email = participant.email

    try:
        if not participant.certificate.template:
            return cm, False, 'No certificate template has been uploaded.'

        cm, certificate_details = get_details(participant)

        template = certificate_details['template']
        info = certificate_details['info']
        cpath = certificate_details['path']
        template_type = certificate_details['template_type']

        if not os.path.isfile(template):
            return cm, False, (
                'The certificate template file is missing. '
                'Please upload the template again.'
            )

        job = (
            f"{certificate_details['file_name']}-"
            f"{uuid.uuid4().hex[:8]}"
        )

        with open(template, 'r', encoding='utf-8',
                  errors='surrogateescape') as template_file:
            content = Template(template_file.read()).safe_substitute(info)

        if template_type == 'svg':
            qr_name = f'{job}-qrcode.png'
            segno.make(info['qr_code']).save(
                os.path.join(cpath, qr_name), scale=10, light=None)
            content = content.replace('qrcode.png', qr_name)
            command = 'participant_cert_svg'
        elif template_type == 'tex':
            command = 'participant_cert'
        else:
            return cm, False, 'The certificate template format is unsupported.'

        with open(os.path.join(cpath, f'{job}.{template_type}'), 'w',
                  encoding='utf-8', errors='surrogateescape') as source:
            source.write(content)

        return_value, msg = _make_certificate_certificate(
            cpath, job, command
        )

        if return_value != 0:
            logger.error(
                'Certificate %s for %s failed (exit %s): %s',
                certificate, email, return_value,
                msg.decode(errors='replace')[-2000:]
            )
            return cm, False, (
                'The certificate could not be generated. '
                'Please check the template and try again.'
            )

        _store_pdf(
            cm,
            Path(cpath, f'{job}.pdf'),
            f"{certificate_details['file_name']}.pdf"
        )

        return cm, True, None

    except FileNotFoundError:
        logger.exception(
            'Required file missing while generating certificate %s for %s',
            certificate, email
        )
        return cm, False, (
            'A required template or generation file is missing. '
            'Please check the uploaded template.'
        )

    except Exception:
        logger.exception(
            'Unexpected error generating certificate %s for %s',
            certificate, email
        )
        return cm, False, (
            'An unexpected error occurred while generating the certificate. '
            'Please try again or contact the administrator.'
        )

    finally:
        if cpath and job:
            for leftover in glob.glob(
                os.path.join(glob.escape(cpath), f'{job}*')
            ):
                try:
                    os.remove(leftover)
                except OSError:
                    pass


def _store_pdf(cm, pdf_path, name):
    """Save the new PDF and remove the one from the previous download, so a
    new copy is not left behind on disk every time someone downloads."""
    old_name = cm.certificate_file.name if cm.certificate_file else None
    with pdf_path.open(mode='rb') as f:
        cm.certificate_file = File(f, name=name)
        cm.save()
    if old_name and old_name != cm.certificate_file.name:
        cm.certificate_file.storage.delete(old_name)


def _make_certificate_certificate(path, file_name, command='participant_cert'):
    # Use the project's Makefile directly instead of a copy per certificate
    # folder, so changes to it apply everywhere.
    makefile = os.path.join(settings.BASE_DIR, 'Makefile')
    result = subprocess.run(
        ['timeout', str(settings.TIME_OUT), 'make', '-f', makefile, '-C', path,
         command, f'file_name={file_name}'],
        capture_output=True, stdin=subprocess.DEVNULL,
    )
    return result.returncode, result.stderr + result.stdout[-2000:]