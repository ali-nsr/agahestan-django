from django import template
from django.shortcuts import reverse

register = template.Library()


@register.filter
def split_comma(value):
    """مقادیر multi_choice رو به لیست تبدیل می‌کنه."""
    if not value:
        return []
    return [x.strip() for x in str(value).split(',') if x.strip()]


@register.filter
def attr_icon(field_type):
    icons = {
        'int': 'fa-ruler-combined',
        'decimal': 'fa-calculator',
        'bool': 'fa-check-circle',
        'str': 'fa-font',
        'text': 'fa-paragraph',
        'choice': 'fa-list-ul',
        'multi_choice': 'fa-layer-group',
    }
    return icons.get(field_type, 'fa-circle-info')


@register.filter
def attr_is_multiline(field_type):
    return field_type in ('multi_choice', 'text')

@register.simple_tag(takes_context=True)
def is_selected(context, key, value):
    request = context.get('request')
    if not request:
        return False
    return value in request.GET.getlist(key)

@register.filter
def get_item(dictionary, key):
    """دسترسی به مقدار dict از کلید در template."""
    if not dictionary:
        return ''
    return dictionary.get(key, '')

@register.filter
def mask_phone(value):
    """
    09121231234  →  0912***1234
    +989121231234 →  +989***1234 (یا هر فرمتی)
    """
    if not value:
        return ""
    phone = str(value).strip()
    # اگه طول کافی نداره، همونو برگردون
    if len(phone) < 8:
        return phone
    # ۴ رقم اول + *** + ۴ رقم آخر
    return f"{phone[:4]}***{phone[-4:]}"




from urllib.parse import urlencode
from django.urls import reverse


def build_url(cities=None, category_slug=None, params=None):
    """cities: لیست slug، params: dict فیلترها (بدون cities و page)."""
    cities = list(cities or [])
    params = {k: v for k, v in (params or {}).items()
              if v not in ('', None) and k not in ('cities', 'page')}

    if len(cities) == 1:
        if category_slug:
            url = reverse('ad:city-category-landing',
                          kwargs={'city_slug': cities[0], 'category_slug': category_slug})
        else:
            url = reverse('ad:city-landing', kwargs={'city_slug': cities[0]})
    else:
        if category_slug:
            url = reverse('ad:iran-category-landing', kwargs={'category_slug': category_slug})
        else:
            url = reverse('ad:iran-landing')
        if len(cities) > 1:
            params = {'cities': ','.join(cities), **params}

    return f'{url}?{urlencode(params)}' if params else url


@register.simple_tag(takes_context=True)
def cat_url(context, category_slug=None, keep_filters=False):
    cities = context.get('selected_cities') or []
    params = {}
    if keep_filters:
        request = context['request']
        params = {k: v for k, v in request.GET.items()}
    return build_url(cities, category_slug, params)