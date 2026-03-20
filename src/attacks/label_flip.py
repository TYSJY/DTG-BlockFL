"""Simple label flipping attack."""

class LabelFlipAttack:
    def __init__(self, num_classes=10, mode='cyclic'):
        self.num_classes = num_classes
        self.mode = mode

    def poison_batch(self, x, y):
        if self.mode == 'cyclic':
            y = (y + 1) % self.num_classes
        else:
            y = (self.num_classes - 1) - y
        return x, y

    def poison_update(self, update):
        return update
