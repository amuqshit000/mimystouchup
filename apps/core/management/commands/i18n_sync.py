"""Extract and compile translations without GNU gettext binaries (pure Python, via Babel).

    uv run manage.py i18n_sync            # extract new strings into locale/bn/.../django.po,
                                          # keep existing translations, compile django.mo
    uv run manage.py i18n_sync --check    # fail if any string has no Bangla translation
    uv run manage.py i18n_sync --compile-only   # only build django.mo from django.po (deploys)

Templates are converted with Django's own `templatize`, so message IDs match exactly what
`{% translate %}` / `{% blocktranslate %}` look up at runtime. If GNU gettext is installed,
`makemessages` / `compilemessages` produce the same files and can be used instead.
"""

import io
from pathlib import Path

import allauth
import django
from babel.messages.catalog import Catalog
from babel.messages.extract import extract_python
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po, write_po
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation.template import templatize

KEYWORDS = {
    "_": None, "gettext": None, "gettext_lazy": None, "gettext_noop": None,
    "ngettext": (1, 2), "ngettext_lazy": (1, 2),
    "pgettext": ((1, "c"), 2), "pgettext_lazy": ((1, "c"), 2),
    "npgettext": ((1, "c"), 2, 3), "npgettext_lazy": ((1, "c"), 2, 3),
}
LANGUAGES = ["bn"]
ALLAUTH_TEMPLATES = [
    "login.html", "signup.html", "logout.html", "verification_sent.html", "email_confirm.html",
    "password_reset.html", "password_reset_done.html", "password_reset_from_key.html",
    "password_reset_from_key_done.html", "password_change.html", "account_inactive.html",
    "verified_email_required.html",
]
SKIP_DIRS = {".venv", "migrations", "node_modules", "staticfiles", ".local", "var", "tests"}


class Command(BaseCommand):
    help = "Extract and compile translations with Babel (no gettext binaries needed)."

    def add_arguments(self, parser):
        parser.add_argument("--check", action="store_true",
                            help="Exit with an error if any message is untranslated or fuzzy.")
        parser.add_argument("--compile-only", action="store_true",
                            help="Only compile the existing .po files to .mo (no extraction).")

    def handle(self, *args, check=False, compile_only=False, **options):
        base = Path(settings.BASE_DIR)
        if compile_only:
            for lang in LANGUAGES:
                po_path = base / "locale" / lang / "LC_MESSAGES" / "django.po"
                with po_path.open("rb") as fh:
                    catalog = read_po(fh, locale=lang)
                with po_path.with_suffix(".mo").open("wb") as fh:
                    write_mo(fh, catalog, use_fuzzy=False)
                self.stdout.write(f"{lang}: compiled {len(catalog) - 1} messages")
            return
        template = self.extract(base)
        problems = 0
        for lang in LANGUAGES:
            po_path = base / "locale" / lang / "LC_MESSAGES" / "django.po"
            po_path.parent.mkdir(parents=True, exist_ok=True)
            if po_path.exists():
                with po_path.open("rb") as fh:
                    catalog = read_po(fh, locale=lang)
            else:
                catalog = Catalog(locale=lang, project="mimystouchup")
            catalog.update(template, no_fuzzy_matching=True)
            catalog.obsolete.clear()
            with po_path.open("wb") as fh:
                write_po(fh, catalog, width=100, sort_output=False, ignore_obsolete=True,
                         include_previous=False)
            with (po_path.with_suffix(".mo")).open("wb") as fh:
                write_mo(fh, catalog, use_fuzzy=False)
            missing = [m.id for m in catalog if m.id and (not m.string or m.fuzzy or (
                isinstance(m.string, tuple) and not all(m.string)))]
            problems += len(missing)
            self.stdout.write(f"{lang}: {len(catalog) - 1} messages, {len(missing)} untranslated")
            for msgid in missing[:50]:
                self.stdout.write(f"  - {msgid if isinstance(msgid, str) else msgid[0]}")
        if check and problems:
            raise CommandError(f"{problems} untranslated message(s)")

    def extract(self, base: Path) -> Catalog:
        catalog = Catalog(project="mimystouchup")
        roots = [base / "templates", base / "apps", base / "config"]
        paths = []
        for root in roots:
            paths += [p for p in sorted(root.rglob("*"))
                      if not any(part in SKIP_DIRS for part in p.relative_to(base).parts)]
        # allauth ships no Bangla catalog, so its customer-facing strings are translated here.
        allauth_dir = Path(allauth.__file__).parent
        paths += [allauth_dir / "templates" / "account" / name for name in ALLAUTH_TEMPLATES]
        for sub in ("messages", "email"):  # flash messages and emails (incl. password reset)
            paths += sorted((allauth_dir / "templates" / "account" / sub).glob("*.txt"))
        paths += [allauth_dir / "account" / "forms.py"]
        # Django's own Bangla catalog lacks the password rules shown on sign-up.
        django_dir = Path(django.__file__).parent
        paths += [django_dir / "contrib" / "auth" / "password_validation.py"]
        for path in paths:
            if path.suffix in (".html", ".txt"):
                source = templatize(path.read_text(encoding="utf-8"), origin=str(path))
                # Templatized output is not real Python; strip indentation so the tokenizer
                # never trips over it. Line numbers are preserved.
                source = "\n".join(line.strip() for line in source.splitlines())
            elif path.suffix == ".py":
                source = path.read_text(encoding="utf-8")
            else:
                continue
            rel = (path.relative_to(base).as_posix() if path.is_relative_to(base)
                   else "allauth/" + path.relative_to(allauth_dir).as_posix())
            stream = io.BytesIO(source.encode("utf-8"))
            for lineno, func, message, comments in extract_python(
                    stream, KEYWORDS, [], {"encoding": "utf-8"}):
                msgid, context = self._normalise(message, func)
                if msgid:
                    catalog.add(msgid, locations=[(rel, lineno)], context=context,
                                auto_comments=comments)
        return catalog

    @staticmethod
    def _normalise(message, func):
        context = None
        if func.startswith(("pgettext", "npgettext")) and isinstance(message, tuple):
            context, message = message[0], message[1:]
            message = message[0] if len(message) == 1 else tuple(message)
        if isinstance(message, tuple):
            # Babel reports non-literal arguments (e.g. the plural count) as None.
            parts = tuple(p for p in message if p is not None)
            if not parts or not all(isinstance(p, str) and p for p in parts):
                return None, None
            return (parts[0] if len(parts) == 1 else parts), context
        return message, context
