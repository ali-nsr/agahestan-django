from django.core.files.base import ContentFile
from celery import shared_task
from PIL import Image, ImageOps

import io
import logging

logger = logging.getLogger(__name__)

THUMB_MAX_SIZE = (600, 600)   # حداکثر عرض و ارتفاع؛ نسبت عکس حفظ می‌شود


@shared_task(queue='celery:1', autoretry_for=(Exception,), max_retries=3, retry_backoff=True)
def generate_thumbnail(ad, image_field):
    try:
        print(f'Generating thumbnail for {ad.uuid}')
        image_field.open('rb')
        with Image.open(image_field) as src:
            # اعمال چرخش EXIF (عکس‌های موبایل اغلب کج ذخیره می‌شوند)
            img = ImageOps.exif_transpose(src)

            # تبدیل حالت‌های دارای شفافیت به RGB با پس‌زمینه سفید
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                img = img.convert('RGBA')
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1])
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            # کوچک‌کردن بدون برش و با حفظ نسبت (هرگز بزرگ‌تر از اصل نمی‌شود)
            img.thumbnail(THUMB_MAX_SIZE, Image.LANCZOS)

            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=85, optimize=True, progressive=True)
            buffer.seek(0)

        ad.thumbnail.save(f"thumb_{ad.uuid}.jpg", ContentFile(buffer.read()), save=True)
        buffer.close()
        print(f'Generated thumbnail for {ad.uuid}')
    except Exception as e:
        print(f'Thumbnail failed for {ad.uuid}')
        logger.exception(f'Thumbnail failed for {ad.uuid}: {e}')
        raise
    finally:
        try:
            image_field.close()
        except Exception:
            pass
