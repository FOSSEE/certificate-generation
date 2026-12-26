# Contributing to Cgen

Thank you for your interest in contributing to Cgen!

This guide explains how to set up the project locally, install dependencies, run the application, and execute tests.

## 1. Prerequisites

The following tools are required:

- Python 3.8
- Git
- pip
- GNU Make
- Inkscape or `rsvg-convert` for SVG processing
- Poppler utilities (`pdftoppm`, `pdftotext`)
- LaTeX (`pdflatex`)
- LaTeX QR code package (`qrcode.sty`)

On Ubuntu or WSL Ubuntu, install the system dependencies:

```bash
sudo apt update
sudo apt install -y git make librsvg2-bin poppler-utils texlive-latex-base texlive-pictures
```

## 2. Clone the Repository

Fork the repository on GitHub, then clone your fork:

```bash
git clone https://github.com/<your-username>/certificate-generation.git
cd certificate-generation
```

## 3. Create a Python Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

## 4. Install Python Dependencies

Run:

```bash
pip install -r requirements.txt
```

## 5. Configure Local Django Settings

Navigate to the Django project directory:

```bash
cd website
```

Create a file named `website/local.py`:

```python
SECRET_KEY = 'local-development-secret-key'
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
```

Do not commit `local.py`, because it contains local development settings.

## 6. Apply Database Migrations

Run:

```bash
python manage.py migrate
```

## 7. Run the Development Server

```bash
python manage.py runserver
```

Open the following address in your browser:

http://127.0.0.1:8000/

## 8. Run Tests

From the `website` directory, execute:

```bash
python manage.py test cgen.tests
```

The test suite covers CSV uploads, duplicate email handling, escaping, and parallel certificate generation.

## 9. Before Submitting Changes

- Test your changes locally.
- Check that existing tests pass.
- Keep changes focused and documented.
- Do not commit virtual environments, local settings, or generated files.
- Include clear reproduction steps when reporting bugs.

Thank you for contributing to Cgen!