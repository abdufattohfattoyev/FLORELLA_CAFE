import json

from django.conf import settings
from django.core.cache import cache

from .models import MenuItem

CACHE_KEY = 'menu:upsell_items_json'
CACHE_TTL = 60 * 60 * 6  # 6 soat; menyu o'zgarganda signal keshni tozalaydi


def _build_upsell_json():
    items = (
        MenuItem.objects
        .filter(is_available=True)
        .select_related('category')
        .values('id', 'name', 'price', 'category__slug', 'image', 'image_thumb')
    )
    media = settings.MEDIA_URL  # '/media/'
    data = [
        {
            'id':       i['id'],
            'name':     i['name'],
            # Kichraytirilgan nusxa afzal: bu JSON HAR BIR sahifaga
            # joylashtiriladi, original yo'llar bilan savat oynasi
            # 8 MB lik rasmlarni tortib olardi.
            'image':    (media + (i['image_thumb'] or i['image'])) if (i['image_thumb'] or i['image']) else '',
            'price':    float(i['price']),
            'category': i['category__slug'],
        }
        for i in items
    ]
    return json.dumps(data)


def upsell_items(request):
    payload = cache.get(CACHE_KEY)
    if payload is None:
        payload = _build_upsell_json()
        cache.set(CACHE_KEY, payload, CACHE_TTL)
    return {'upsell_items_json': payload}
