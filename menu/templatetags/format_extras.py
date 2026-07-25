from django import template

register = template.Library()


@register.filter(name="spaceformat")
def spaceformat(value):
    """Format a number with a space as the thousands separator.

    Example: 40000 -> "40 000". Falls back to the original value if it
    can't be parsed as a number.
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value

    number = round(number)
    return f"{number:,}".replace(",", " ")
