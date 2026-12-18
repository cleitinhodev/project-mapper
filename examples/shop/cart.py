from pricing import total


class Cart:
    def checkout(self, items):
        return total(sum(items))
