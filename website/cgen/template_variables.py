import re
from string import Template


SYSTEM_VARIABLES = {'serial_key', 'qr_code'}


def extract_template_variables(content):
    """
    Extract variable names from a certificate template using
    Python string.Template syntax ($name, ${name}).

    System-generated variables are excluded.
    """
    variables = set()

    for match in Template.pattern.finditer(content):
        name = match.group('named') or match.group('braced')

        if name and name not in SYSTEM_VARIABLES:
            variables.add(name)

    return sorted(variables)


def merge_template_variables(detected, custom):
    """
    Combine detected and custom variables without duplicates.
    """
    variables = set(detected)

    for variable in custom:
        variable = variable.strip()

        if re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', variable):
            if variable not in SYSTEM_VARIABLES:
                variables.add(variable)

    return sorted(variables)
