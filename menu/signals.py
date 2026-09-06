"""Menyu o'zgarganda keshni darhol yangilash.

Busiz admin panelda narx o'zgartirilsa, mijoz 6 soatgacha eski narxni
ko'rib turardi — bu buyurtmalarda chalkashlikka olib keladi.
"""

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache import bump_menu_version
from .context_processors import CACHE_KEY as UPSELL_CACHE_KEY
from .models import Category, MenuItem


@receiver(post_save, sender=MenuItem)
@receiver(post_save, sender=Category)
@receiver(post_delete, sender=MenuItem)
@receiver(post_delete, sender=Category)
def invalidate_menu_cache(sender, **kwargs):
    bump_menu_version()
    cache.delete(UPSELL_CACHE_KEY)
