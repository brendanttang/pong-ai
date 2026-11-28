# one side's memory between calls 
class Memory:
    def __init__(self, centre):
        self.prev_pos = None
        self.target = centre

    # return ball's velocity 
    # will return None if there is no last frame
    def velocity(self, pos):
        if self.prev_pos is None:
            self.prev_pos = pos
            return None
        velocity = (pos[0] - self.prev_pos[0], pos[1] - self.prev_pos[1])
        self.prev_pos = pos
        return velocity

    # return ball's location (top edge), given ANY location 
    # also returns -1 if the walls have flipped the vertical speed
    def fold(y, size, table_size):
        L = table_size[1] - size[1]
        r = y % (2 * L)
        if r <= L:
            return r, 1
        return 2 * L - r, -1