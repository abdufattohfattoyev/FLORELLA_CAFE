from django.conf import settings
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from .cache import get_menu_version
from .models import Category, MenuItem


def menu_list(request):
    # Faqat mavjud taomlar oldindan yuklanadi. Ilgari `prefetch_related('items')`
    # butun katalogni tortib, mavjud emaslarini template ichida filtrlardi —
    # bazadan keraksiz qatorlar kelardi.
    available_items = MenuItem.objects.filter(is_available=True)
    categories = Category.objects.prefetch_related(
        Prefetch('items', queryset=available_items, to_attr='available_items')
    )
    popular_items = (
        MenuItem.objects
        .filter(is_popular=True, is_available=True)
        .select_related('category')
    )
    # Hero slider: rasmi bor mashhur taomlar
    hero_items = (
        MenuItem.objects
        .filter(is_popular=True, is_available=True)
        .exclude(image='')
        .select_related('category')[:6]
    )
    return render(request, 'menu/menu_list.html', {
        'categories': categories,
        'popular_items': popular_items,
        'hero_items': hero_items,
        # Kesh fragmentlari shu raqamga bog'lanadi; menyu tahrirlansa
        # raqam oshadi va fragmentlar qaytadan yig'iladi.
        'menu_version': get_menu_version(),
        'menu_cache_ttl': settings.MENU_CACHE_TTL,
    })


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    items = category.items.filter(is_available=True)
    return render(request, 'menu/category_detail.html', {
        'category': category,
        'items': items,
    })
