from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from ad.models import Ad



PAGE_SIZE = 12


def normalize_fa(text):
    """ی/ک عربی را فارسی و ارقام فارسی/عربی را لاتین می‌کند."""
    if not text:
        return ''
    table = str.maketrans({
        'ي': 'ی', 'ك': 'ک', 'ۀ': 'ه', 'ة': 'ه',
        '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4',
        '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9',
        '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4',
        '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9',
    })
    return ' '.join(text.translate(table).split())


def search_ads(request):
    q = normalize_fa(request.GET.get('q', ''))
    cities = [c for c in request.GET.get('cities', '').split(',') if c]

    ads = Ad.objects.all().order_by('-id')  # ترتیب را با مدل خودتان تطبیق دهید

    # هر کلمه باید در عنوان یا توضیحات باشد
    for word in q.split()[:6]:
        ads = ads.filter(Q(title__icontains=word) | Q(description__icontains=word))

    if cities:
        ads = ads.filter(city__slug__in=cities)  # اگر نام فیلد شهر فرق دارد، تغییر دهید

    paginator = Paginator(ads, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get('page'))

    ctx = {
        'ads': page_obj.object_list,
        'page_obj': page_obj,
        'total_count': paginator.count,
        'q': q,
    }

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string('ad/components/ad_list_items.html', ctx, request=request)
        resp = HttpResponse(html)
        resp['X-Has-Next'] = '1' if page_obj.has_next() else '0'
        resp['X-Total-Count'] = str(paginator.count)
        return resp

    # بدون JS: صفحه کامل نتایج
    return render(request, 'ad/search.html', ctx)