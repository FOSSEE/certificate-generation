import ast
import re

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User

from .models import Event, Certificate
from .template_variables import (
    extract_template_variables,
    merge_template_variables,
    SYSTEM_VARIABLES,
)


class OrganizerLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Username'
    }))

    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Password'
    }))

    error_messages = {
        'invalid_login': (
            'Invalid username/password, or your account is not approved yet.'
        ),
        'inactive': (
            'Your account is pending admin approval.'
        ),
    }


class OrganizerRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['name', 'description', 'start_date', 'end_date']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 4}
            ),
            'start_date': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'}
            ),
            'end_date': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'}
            ),
        }


class CertificateForm(forms.ModelForm):
    custom_variables = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. grade, institute, course_name',
        }),
        help_text='Enter additional variables separated by commas.',
    )

    class Meta:
        model = Certificate
        fields = [
            'description',
            'template_type',
            'template',
            'background',
        ]
        widgets = {
            'description': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'template_type': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'template': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),
            'background': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            self.fields['custom_variables'].initial = ', '.join(
                self._get_saved_variables()
            )

    def _get_saved_variables(self):
        """Read previously saved variables, including legacy list values."""
        value = self.instance.variables or ''

        if not value:
            return []

        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, (list, tuple)):
                return [
                    str(item).strip()
                    for item in parsed
                    if str(item).strip()
                ]
        except (ValueError, SyntaxError):
            pass

        return [
            item.strip()
            for item in value.split(',')
            if item.strip()
        ]

    def _read_template(self):
        """Read the newly uploaded or existing template."""
        template = self.cleaned_data.get('template')

        if template is None and self.instance and self.instance.pk:
            template = self.instance.template

        if not template:
            return ''

        try:
            content = template.read()
            template.seek(0)

            if isinstance(content, bytes):
                return content.decode('utf-8', errors='surrogateescape')

            return content
        except (OSError, ValueError):
            raise forms.ValidationError(
                'Unable to read the uploaded certificate template.'
            )

    def clean_template(self):
        template = self.cleaned_data.get('template')

        if not template:
            return template

        extension = template.name.rsplit('.', 1)[-1].lower()
        template_type = self.cleaned_data.get('template_type')

        if extension != template_type:
            raise forms.ValidationError(
                f'Invalid file type. Please upload a .{template_type} file.'
            )

        return template

    def clean(self):
        cleaned_data = super().clean()

        if self.errors:
            return cleaned_data

        content = self._read_template()
        detected = extract_template_variables(content)

        custom_input = cleaned_data.get('custom_variables', '')
        custom = [
            item.strip()
            for item in custom_input.split(',')
            if item.strip()
        ]

        for variable in custom:
            if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', variable):
                raise forms.ValidationError(
                    f'Invalid custom variable name: "{variable}". '
                    'Use letters, numbers, and underscores; '
                    'the name must start with a letter or underscore.'
                )

            if variable in SYSTEM_VARIABLES:
                raise forms.ValidationError(
                    f'"{variable}" is generated automatically '
                    'and cannot be added as a custom variable.'
                )

        variables = merge_template_variables(detected, custom)

        cleaned_data['detected_variables'] = detected
        cleaned_data['variables'] = variables

        return cleaned_data

    def save(self, commit=True):
        certificate = super().save(commit=False)

        variables = self.cleaned_data.get('variables', [])
        certificate.variables = repr(variables)

        if commit:
            certificate.save()
            self.save_m2m()

        return certificate
