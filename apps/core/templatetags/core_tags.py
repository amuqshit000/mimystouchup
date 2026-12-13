from urllib.parse import urlencode

from django import template
from django.urls import reverse, translate_url

from apps.core.money import format_bdt, localize_digits
from apps.core.translation import current_language, translated

register = template.Library()


@register.filter
def tr(obj, field):
    """{{ service|tr:"name" }} -> name_bn in Bangla, name_en otherwise."""
    if obj is None:
        return ""
    return translated(obj, field)


@register.filter
def bdt(amount_paisa):
    """{{ 200000|bdt }} -> ৳2,000 (৳২,০০০ in Bangla)."""
    return format_bdt(amount_paisa, current_language())


@register.filter
def digits(value):
    return localize_digits(value, current_language())


@register.simple_tag(takes_context=True)
def switch_language_url(context, language):
    """Direct /en/<->/bn/ link where the page has a language prefix (good for search engines);
    otherwise (staff dashboard) a link to the switch view, which sets the language cookie."""
    request = context.get("request")
    if request is None:
        return "/"
    path = request.get_full_path()
    translated = translate_url(path, language)
    if translated != path or path.startswith(f"/{language}/"):
        return translated
    return f"{reverse('switch_language', args=[language])}?{urlencode({'next': path})}"


@register.simple_tag(takes_context=True)
def nav_current(context, *prefixes):
    """aria-current="page" when the current URL name starts with one of the prefixes."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if not match:
        return ""
    name = f"{match.namespace}:{match.url_name}" if match.namespace else match.url_name
    if any(name == p or (p.endswith("*") and name.startswith(p[:-1])) for p in prefixes):
        return 'aria-current="page"'
    return ""


@register.filter
def iso(value):
    """Parse an ISO date/datetime string (as stored in email contexts) for the date filter."""
    from django.utils.dateparse import parse_date, parse_datetime

    if not value or not isinstance(value, str):
        return value
    return parse_datetime(value) or parse_date(value) or value


@register.simple_tag
def responsive_img(fieldfile, alt="", sizes="100vw", css="", width=None, height=None,
                   loading="lazy", priority=False, unveil=False):
    """<img> with a srcset of the resized copies (see apps.core.images).

    unveil=True adds data-unveil, so site.js reveals the photo as it scrolls into view."""
    from django.utils.html import format_html, format_html_join

    from apps.core.images import srcset_for

    if not fieldfile:
        return ""
    attrs = [("src", fieldfile.url), ("alt", alt)]
    srcset = srcset_for(fieldfile)
    if srcset:
        attrs += [("srcset", srcset), ("sizes", sizes)]
    if css:
        attrs.append(("class", css))
    if width and height:
        attrs += [("width", width), ("height", height)]
    if priority:
        attrs.append(("fetchpriority", "high"))
    else:
        attrs += [("loading", loading), ("decoding", "async")]
    if unveil:
        attrs.append(("data-unveil", ""))
    return format_html("<img {}>", format_html_join(" ", '{}="{}"', attrs))


@register.simple_tag(takes_context=True)
def seo_links(context):
    """Canonical URL, plus hreflang alternates for pages that exist in both languages."""
    from django.conf import settings
    from django.utils.html import format_html, format_html_join

    request = context.get("request")
    if request is None:
        return ""
    site = settings.SITE_URL.rstrip("/")
    path = request.path
    links = [("canonical", None, f"{site}{path}")]
    if len(settings.LANGUAGES) > 1 and path.startswith(("/en/", "/bn/")):
        rest = path[3:]
        links += [("alternate", "en", f"{site}/en{rest}"), ("alternate", "bn", f"{site}/bn{rest}"),
                  ("alternate", "x-default", f"{site}/en{rest}")]
    html = format_html_join(
        "\n    ", '<link rel="{}"{} href="{}">',
        ((rel, format_html(' hreflang="{}"', lang) if lang else "", href)
         for rel, lang, href in links))
    og_url = format_html('\n    <meta property="og:url" content="{}{}">', site, path)
    return html + og_url


@register.filter
def json_ld(data):
    """<script type="application/ld+json"> body. JSON is not executed, so the CSP is unaffected;
    '<' is escaped so the data can never close the script element."""
    import json

    from django.utils.safestring import mark_safe

    if not data:
        return ""
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    return mark_safe(f'<script type="application/ld+json">{text}</script>')  # noqa: S308


@register.filter
def get_item(mapping, key):
    """{{ errors|get_item:group.pk }}: dictionary lookup with a variable key."""
    if not mapping:
        return None
    return mapping.get(key, mapping.get(str(key)))


@register.filter
def options_label_for(priced_line, language):
    """{{ p|options_label_for:lang }}: a cart line's chosen options in the given language."""
    return priced_line.options_label(language) if priced_line else ""
