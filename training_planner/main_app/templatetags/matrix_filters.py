from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """
    Get an item from a dictionary by key.
    Handles both string and integer keys.
    Usage: {{ dict|get_item:key }}
    """
    if isinstance(dictionary, dict):
        # Try the key as-is first
        if key in dictionary:
            return dictionary.get(key)
        # Try converting string to int
        try:
            int_key = int(key)
            if int_key in dictionary:
                return dictionary.get(int_key)
        except (ValueError, TypeError):
            pass
        return []
    return []


@register.filter
def skill_class(level):
    """
    Convert skill level to CSS class name.
    Usage: {{ level|skill_class }}
    """
    if level == 0:
        return 'not-skilled'
    elif level == 1:
        return 'in-upgrade'
    elif level == 2:
        return 'skilled'
    else:
        return 'no-record'
