from django.db import models

from .imaging import (
    CATEGORY_WIDTH,
    LARGE_WIDTH,
    THUMB_WIDTH,
    build_webp,
    derivative_name,
)


class ImageDerivativesMixin:
    """Original rasmdan kichraytirilgan WEBP nusxalarni tayyorlaydi.

    `derivative_specs` — (manba maydoni, nishon maydoni, kenglik, qo'shimcha)
    ko'rinishidagi ro'yxat. Nusxalar faqat original o'zgarganda qayta
    yaratiladi, aks holda har bir saqlashda 300+ rasm qayta ishlanardi.
    """

    derivative_specs = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_names = self._current_image_names()

    def _current_image_names(self):
        return {
            source: getattr(self, source).name or ''
            for source, _, _, _ in self.derivative_specs
        }

    @staticmethod
    def _source_size(field):
        """Original hajmi. O'lchab bo'lmasa cheksiz — nusxa baribir saqlanadi."""
        try:
            return field.size
        except (OSError, ValueError):
            return float('inf')

    def rebuild_derivatives(self, force=False):
        """Nusxalarni tayyorlaydi. O'zgarish bo'lsa True qaytaradi."""
        changed = []
        for source, target, width, suffix in self.derivative_specs:
            source_field = getattr(self, source)
            target_field = getattr(self, target)

            if not source_field:
                if target_field:
                    target_field.delete(save=False)
                    changed.append(target)
                continue

            is_new = source_field.name != self._original_image_names.get(source)
            if not force and not is_new and target_field:
                continue

            content = build_webp(source_field, width)
            if content is None:
                continue

            # Original allaqachon kichik bo'lsa (masalan Telegram'dan kelgan
            # 100 KB lik rasm), WEBP nusxa undan katta chiqishi mumkin.
            # Bunday holatda nusxa saqlanmaydi va shablon `card_image`
            # orqali originalning o'ziga qaytadi — diskda ham, trafikda ham
            # ortiqcha yuk qolmaydi.
            if content.size >= self._source_size(source_field) * 0.9:
                if target_field:
                    target_field.delete(save=False)
                    changed.append(target)
                continue

            # Eski nusxa avval o'chiriladi: aks holda Django nom band
            # ekanini ko'rib `..._thumb_y4cC1Rd.webp` kabi tasodifiy
            # qo'shimchali YANGI fayl yaratadi va har `--force` da diskda
            # ishlatilmaydigan nusxalar to'planib boraveradi.
            if target_field:
                target_field.delete(save=False)

            target_field.save(
                derivative_name(source_field.name, suffix),
                content,
                save=False,
            )
            changed.append(target)

        return changed

    def save(self, *args, **kwargs):
        # Avval original saqlanadi — fayl diskda paydo bo'lmaguncha uni
        # o'qib kichraytirib bo'lmaydi.
        super().save(*args, **kwargs)

        changed = self.rebuild_derivatives()
        if changed:
            # update_fields bilan — qolgan maydonlarga tegmaydi, shu bilan
            # birga save() ning o'zini qayta chaqirish tsikliga tushmaydi.
            super().save(update_fields=changed)

        self._original_image_names = self._current_image_names()


class Category(ImageDerivativesMixin, models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    image_thumb = models.ImageField(
        upload_to='categories/thumb/', blank=True, null=True, editable=False,
        help_text='Avtomatik yaratiladi',
    )
    description = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)

    derivative_specs = (
        ('image', 'image_thumb', CATEGORY_WIDTH, 'thumb'),
    )

    class Meta:
        verbose_name = 'Kategoriya'
        verbose_name_plural = 'Kategoriyalar'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def card_image(self):
        """Ikonka uchun — kichraytirilgani, bo'lmasa original."""
        return self.image_thumb or self.image


class MenuItem(ImageDerivativesMixin, models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Narx (S)')
    price_m = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name='Narx (M)')
    price_l = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name='Narx (L)')
    size_s = models.CharField(max_length=30, blank=True, default='', verbose_name="O'lcham S nomi (masalan: 20 sm)")
    size_m = models.CharField(max_length=30, blank=True, default='', verbose_name="O'lcham M nomi (masalan: 30 sm)")
    size_l = models.CharField(max_length=30, blank=True, default='', verbose_name="O'lcham L nomi (masalan: 40 sm)")
    image = models.ImageField(upload_to='menu/', blank=True, null=True)
    image_thumb = models.ImageField(
        upload_to='menu/thumb/', blank=True, null=True, editable=False,
        help_text='Avtomatik yaratiladi',
    )
    image_large = models.ImageField(
        upload_to='menu/large/', blank=True, null=True, editable=False,
        help_text='Avtomatik yaratiladi',
    )
    is_available = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    derivative_specs = (
        ('image', 'image_thumb', THUMB_WIDTH, 'thumb'),
        ('image', 'image_large', LARGE_WIDTH, 'large'),
    )

    class Meta:
        verbose_name = 'Taom'
        verbose_name_plural = 'Taomlar'
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} - {self.price} so'm"

    @property
    def card_image(self):
        """Kartochka uchun kichik nusxa (~480 px)."""
        return self.image_thumb or self.image

    @property
    def detail_image(self):
        """Hero va tafsilot oynasi uchun kattaroq nusxa (~1080 px)."""
        return self.image_large or self.image
