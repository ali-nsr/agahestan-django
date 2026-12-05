from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from ad.models import Ad
from location.models import City

ADS_PER_PAGE = 12


def city_ads(request, slug):
    city = get_object_or_404(City, slug=slug)

    ads = (
        Ad.objects.filter(status=Ad.Status.PUBLISHED, city=city)
        .select_related('province', 'city', 'category')
        .order_by('-published_at', '-id')   # '-id' برای ثابت ماندن ترتیب بین صفحه‌ها
    )

    page_obj = Paginator(ads, ADS_PER_PAGE).get_page(request.GET.get('page'))

    # درخواست اسکرول: فقط کارت‌ها
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        response = render(request, 'ad/components/ad_list_items.html', {'ads': page_obj})
        response['X-Has-Next'] = '1' if page_obj.has_next() else '0'
        return response

    return render(request, 'ad/city_ad_list.html', {
        'ads': page_obj,
        'page_obj': page_obj,
        'current_city': city,
    })