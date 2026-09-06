"""Menyu keshi uchun versiya kaliti.

Kesh fragmentlarini nom bo'yicha o'chirish qiyin — Django `{% cache %}`
kalitini ichki xesh bilan yasaydi. Shu sabab versiya usuli ishlatiladi:
kesh kaliti ichiga versiya raqami kiritiladi, menyu o'zgarganda esa raqam
oshiriladi va eski fragmentlar shunchaki hech kim so'ramaydigan bo'lib
qoladi (Redis ularni TTL tugagach o'zi tozalaydi).
"""

from django.core.cache import cache

VERSION_KEY = 'menu:version'


def get_menu_version():
    version = cache.get(VERSION_KEY)
    if version is None:
        version = 1
        cache.set(VERSION_KEY, version, None)  # muddatsiz
    return version


def bump_menu_version():
    """Menyu o'zgardi — barcha keshlangan fragmentlarni eskirtiradi."""
    try:
        return cache.incr(VERSION_KEY)
    except ValueError:
        # Kalit yo'q (Redis qayta ishga tushgan) — keshning o'zi ham bo'sh,
        # shunchaki boshidan boshlaymiz.
        cache.set(VERSION_KEY, 1, None)
        return 1
