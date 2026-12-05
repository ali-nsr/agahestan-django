from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator

from ..models import Ad, Category
from location.models import City
from core.models import Slider

ADS_PER_PAGE = 12


def _base_qs():
    return Ad.objects.filter(
        status=Ad.Status.PUBLISHED
    ).select_related('category', 'province', 'city', 'neighborhood', 'user')


def _get_cities(request):
    raw = request.GET.getlist('cities')
    result = []
    for v in raw:
        result.extend([x.strip() for x in v.split(',') if x.strip()])
    return result


def _get_descendant_ids(category):
    """ID دسته + همه‌ی فرزندانش در هر سطح."""
    ids = [category.id]
    to_process = [category.id]
    while to_process:
        children = list(
            Category.objects.filter(parent_id__in=to_process)
            .values_list('id', flat=True)
        )
        if not children:
            break
        ids.extend(children)
        to_process = children
    return ids


def _apply_fields(qs, request, category):
    if not category:
        return qs

    for cf in category.get_category_fields():
        value = request.GET.get(cf.key, '').strip()
        if not value:
            continue

        if cf.type == cf.FieldType.BOOLEAN:
            if value in ('1', 'true'):
                qs = qs.filter(
                    ad_attributes__category_field=cf,
                    ad_attributes__value__in=['True', 'true', '1'],
                )
        elif cf.type == cf.FieldType.MULTI_CHOICE:
            qs = qs.filter(
                ad_attributes__category_field=cf,
                ad_attributes__value__icontains=value,
            )
        else:
            qs = qs.filter(
                ad_attributes__category_field=cf,
                ad_attributes__value=value,
            )

    return qs.distinct()


def _context(qs, request, category=None, city=None, selected_cities=None):
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    cat_fields = category.get_category_fields() if category else []

    return {
        'ads': page_obj,
        'page_obj': page_obj,
        'category': category,
        'city': city,
        'selected_cities': selected_cities or [],
        'cat_fields': cat_fields,
        'total_count': paginator.count,
        'has_filters': any(k not in ('cities', 'page') for k in request.GET),
    }


def iran_landing(request, category_slug=None):
    qs = _base_qs()

    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        descendant_ids = _get_descendant_ids(category)
        qs = qs.filter(category_id__in=descendant_ids)

    selected_cities = _get_cities(request)
    if selected_cities:
        qs = qs.filter(city__slug__in=selected_cities)

    if len(selected_cities) == 1:
        return redirect(build_url(selected_cities, category_slug, request.GET))

    # '-id' برای ثابت ماندن ترتیب بین صفحه‌ها
    qs = _apply_fields(qs, request, category).order_by('-published_at', '-id')

    paginator = Paginator(qs, ADS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    # درخواست اسکرول: فقط کارت‌ها
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        response = render(request, 'ad/components/ad_list_items.html', {'ads': page_obj})
        response['X-Has-Next'] = '1' if page_obj.has_next() else '0'
        return response

    ctx = _context(qs, request, category, None, selected_cities)
    ctx['ads'] = page_obj
    ctx['page_obj'] = page_obj
    ctx['page_title'] = (
        f'{category.title} در سراسر ایران' if category
        else 'آگهی‌ها در سراسر ایران'
    )
    ctx['banners'] = Slider.objects.get_banners()

    if category_slug is None and not selected_cities:
        return render(request, 'ad/index/index.html', ctx)
    return render(request, 'ad/landing_page.html', ctx)


def city_landing(request, city_slug, category_slug=None):
    city = get_object_or_404(City, slug=city_slug)
    qs = _base_qs().filter(city=city)

    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        descendant_ids = _get_descendant_ids(category)
        qs = qs.filter(category_id__in=descendant_ids)

    # '-id' برای ثابت ماندن ترتیب بین صفحه‌ها
    qs = _apply_fields(qs, request, category).order_by('-published_at', '-id')

    page_obj = Paginator(qs, ADS_PER_PAGE).get_page(request.GET.get('page'))

    # درخواست اسکرول: فقط کارت‌ها
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        response = render(request, 'ad/components/ad_list_items.html', {'ads': page_obj})
        response['X-Has-Next'] = '1' if page_obj.has_next() else '0'
        return response

    ctx = _context(qs, request, category, city, [city.slug])
    ctx['ads'] = page_obj
    ctx['page_obj'] = page_obj
    ctx['page_title'] = (
        f'{category.title} در {city.name}' if category
        else f'آگهی‌های {city.name}'
    )
    return render(request, 'ad/landing_page.html', ctx)


from django.utils.http import url_has_allowed_host_and_scheme
from ad.templatetags.ad_tags import build_url


def city_select(request):
    cities = _get_cities(request)
    valid = set(City.objects.filter(slug__in=cities).values_list('slug', flat=True))
    cities = [c for c in cities if c in valid]

    next_url = request.GET.get('next', '/iran/')
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = '/iran/'

    category_slug = None
    parts = [p for p in next_url.split('?')[0].strip('/').split('/')]
    if parts and Category.objects.filter(slug=parts[-1]).exists():
        category_slug = parts[-1]

    return redirect(build_url(cities, category_slug))
