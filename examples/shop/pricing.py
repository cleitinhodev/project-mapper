TAX = 0.05


def total(cents: int) -> int:
    return round(cents * (1 + TAX))
