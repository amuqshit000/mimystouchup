"""Templates must not contain invisible control characters.

A bulk edit once replaced the start of several class attributes with a stray \\x01 byte. The HTML
stayed valid, so nothing else caught it, but the styling on those elements silently disappeared.
"""

import re
from pathlib import Path

from django.conf import settings

CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def test_templates_have_no_control_characters():
    bad = []
    for path in sorted((Path(settings.BASE_DIR) / "templates").rglob("*.html")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if CONTROL.search(line):
                bad.append(f"{path.relative_to(settings.BASE_DIR)}:{number}")
    assert not bad, "Control characters in templates: " + ", ".join(bad)


def test_class_attributes_are_well_formed():
    # An opening tag whose attribute list starts with bare class names (no class="...") means a
    # class attribute lost its opening.
    broken = re.compile(r"<[a-z][a-z0-9]*\s+(?:[a-z-]+:)?[a-z]+-\[?[\w.%/-]+\]?[^>=]*\">")
    bad = []
    for path in sorted((Path(settings.BASE_DIR) / "templates").rglob("*.html")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if broken.search(line):
                bad.append(f"{path.relative_to(settings.BASE_DIR)}:{number}")
    assert not bad, "Malformed class attributes: " + ", ".join(bad)
