"""Mavjud rasmlar uchun kichraytirilgan nusxalarni tayyorlaydi.

Yangi rasmlar admin panelga yuklanganda nusxalar o'z-o'zidan yaratiladi
(ImageDerivativesMixin.save). Bu buyruq esa allaqachon bazada turgan
eski rasmlar uchun — bir marta ishga tushiriladi:

    python manage.py optimize_images

Originallarni qayta ishlash (masalan kenglik o'zgargandan keyin):

    python manage.py optimize_images --force
"""

from django.core.management.base import BaseCommand

from menu.models import Category, MenuItem


def _size_of(field):
    try:
        return field.size if field else 0
    except (OSError, ValueError):
        return 0


class Command(BaseCommand):
    help = "Rasmlardan kichraytirilgan WEBP nusxalar tayyorlaydi"

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Nusxa mavjud bo\'lsa ham qaytadan yaratish',
        )

    def handle(self, *args, **options):
        force = options['force']
        total_before = 0
        per_field = {}  # maydon nomi -> jami bayt
        processed = 0
        skipped = 0
        failed = []

        for model in (Category, MenuItem):
            label = model._meta.verbose_name_plural
            objects = model.objects.exclude(image='').exclude(image=None)
            self.stdout.write(f'\n=== {label} ({objects.count()} ta) ===')

            for obj in objects.iterator():
                before = _size_of(obj.image)
                if not before:
                    self.stdout.write(self.style.WARNING(
                        f'  ! {obj} — fayl topilmadi, o\'tkazib yuborildi'
                    ))
                    failed.append(str(obj))
                    continue

                changed = obj.rebuild_derivatives(force=force)
                if not changed:
                    skipped += 1
                    continue

                obj.save(update_fields=changed)

                total_before += before
                processed += 1

                parts = []
                for name in changed:
                    size = _size_of(getattr(obj, name))
                    per_field[name] = per_field.get(name, 0) + size
                    parts.append(f'{name}={size / 1024:.0f} KB')

                self.stdout.write(
                    f'  {obj.image.name}: {before / 1024:.0f} KB -> '
                    + ', '.join(parts)
                )

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'Qayta ishlandi : {processed} ta'))
        if skipped:
            self.stdout.write(f'Nusxasi bor    : {skipped} ta (--force bilan qayta yarating)')
        if failed:
            self.stdout.write(self.style.WARNING(f'Xato           : {len(failed)} ta'))

        if total_before:
            self.stdout.write('')
            self.stdout.write(f'Originallar    : {total_before / 1048576:.1f} MB')
            for name, size in sorted(per_field.items()):
                saved = 100 * (1 - size / total_before)
                self.stdout.write(f'{name:<15}: {size / 1048576:.1f} MB  ({saved:.0f}% kam)')

            # Sahifa og'irligini aynan kartochka nusxasi belgilaydi — katta
            # nusxa faqat taom ustiga bosilganda yuklanadi.
            card = per_field.get('image_thumb')
            if card:
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS(
                    f'Sahifa og\'irligi: {total_before / 1048576:.1f} MB -> '
                    f'{card / 1048576:.1f} MB '
                    f'({100 * (1 - card / total_before):.0f}% yengillashdi)'
                ))
