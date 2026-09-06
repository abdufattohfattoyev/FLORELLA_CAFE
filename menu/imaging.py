"""Rasmlarni veb uchun kichraytirish.

Nima uchun kerak: rasmlar admin panelga telefondan to'g'ridan-to'g'ri
yuklanadi — bitta IMG_5749.jpeg 8.6 MB, 4032x3024 piksel. Sahifada esa u
480 px kenglikdagi kartochkada ko'rsatiladi. Ya'ni foydalanuvchi ko'rmaydigan
99% ma'lumot behuda uzatiladi. Bosh sahifada 100 ta shunday rasm bo'lgani
uchun jami 322 MB chiqardi va mobil internetda sahifa umuman ochilmasdi.

Yechim: yuklashda WEBP nusxalar tayyorlanadi. Original fayl saqlanib qoladi
(hech narsa yo'qolmaydi), lekin brauzerga hech qachon uzatilmaydi.
"""

from io import BytesIO

from PIL import Image, ImageOps
from django.core.files.base import ContentFile

# Kartochka uchun: mobil ekranda 2 ustun, Retina'da 2x zichlik → 480 px yetarli
THUMB_WIDTH = 480
# Hero slayder va tafsilot oynasi uchun — butun ekran kengligi 2x
LARGE_WIDTH = 1080
# Kategoriya ikonkasi 56x56 px ko'rsatiladi
CATEGORY_WIDTH = 160

QUALITY = 80


def build_webp(source_field, max_width, quality=QUALITY):
    """Rasmni `max_width` gacha kichraytirib, WEBP ContentFile qaytaradi.

    Rasm o'qib bo'lmasa None qaytaradi — buzuq fayl butun saqlashni
    to'xtatib qo'ymasligi kerak.
    """
    try:
        source_field.open('rb')
        img = Image.open(source_field)

        # iPhone rasmlari aylanish burchagini EXIF'da saqlaydi. Buni
        # qo'llamasak, kichraytirilgan nusxa yonboshlab qoladi.
        img = ImageOps.exif_transpose(img)

        # PNG'dagi shaffoflik saqlanishi kerak (kategoriya ikonkalari shaffof)
        has_alpha = img.mode in ('RGBA', 'LA') or (
            img.mode == 'P' and 'transparency' in img.info
        )
        img = img.convert('RGBA' if has_alpha else 'RGB')

        if img.width > max_width:
            height = max(1, round(img.height * max_width / img.width))
            img = img.resize((max_width, height), Image.LANCZOS)

        buffer = BytesIO()
        img.save(buffer, 'WEBP', quality=quality, method=6)
        return ContentFile(buffer.getvalue())
    except Exception:
        return None
    finally:
        try:
            source_field.close()
        except Exception:
            pass


def derivative_name(source_name, suffix):
    """`menu/IMG_5749.jpeg` + `thumb` → `IMG_5749_thumb.webp`

    Faqat fayl nomi qaytariladi — papkani ImageField'ning `upload_to` beradi.
    """
    base = source_name.rsplit('/', 1)[-1]
    stem = base.rsplit('.', 1)[0]
    return f'{stem}_{suffix}.webp'
