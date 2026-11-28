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