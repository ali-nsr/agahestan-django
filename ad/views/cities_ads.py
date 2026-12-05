# from django.shortcuts import render
#
# from ad.models import Ad, Category
# from django.shortcuts import redirect
#
#
# def cities_ads(request):
#     city_slugs = request.GET.getlist('cities')  # ['tehran', 'shiraz']
#
#     if len(city_slugs) == 1:
#         return redirect('ad:city-ads', slug=city_slugs[0])
#
#     ads = Ad.objects.filter(status=Ad.Status.PUBLISHED)
#     if city_slugs:
#         ads = ads.filter(city__slug__in=city_slugs)
#
#     ads = ads.select_related('province', 'city', 'category').order_by('-published_at')
#
#     return render(request, 'ad/cities_ad_list.html', {
#         'ads': ads,
#         'selected_cities': city_slugs,
#     })

from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from ad.models import Ad, Category

ADS_PER_PAGE = 12


def cities_ads(request):
    city_slugs = request.GET.getlist('cities')  # ['tehran', 'shiraz']

    if len(city_slugs) == 1:
        return redirect('ad:city-ads', slug=city_slugs[0])

    ads = Ad.objects.filter(status=Ad.Status.PUBLISHED)
    if city_slugs:
        ads = ads.filter(city__slug__in=city_slugs)

    ads = (
        ads.select_related('province', 'city', 'category')
        .order_by('-published_at', '-id')
    )

    paginator = Paginator(ads, ADS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    # درخواست AJAX فقط کارت‌های صفحه بعد را برمی‌گرداند
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        response = render(request, 'ad/components/ad_list_items.html', {
            'ads': page_obj.object_list,
        })
        response['X-Has-Next'] = '1' if page_obj.has_next() else '0'
        return response

    return render(request, 'ad/cities_ad_list.html', {
        'ads': page_obj.object_list,
        'page_obj': page_obj,
        'total_count': paginator.count,
        'selected_cities': city_slugs,
    })
