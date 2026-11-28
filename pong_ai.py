############################## EVERYTHING ELSE ##############################

# one side's memory between calls 
class Memory:
    def __init__(self, centre):
        self.prev_pos = None
        self.target = centre

    # return ball's velocity 
    # will return None if there is no last frame
    def velocity(self, pos, serve_pos):
        if self.prev_pos is None or pos == serve_pos:
            self.prev_pos = pos
            return None
        speed = (pos[0] - self.prev_pos[0], pos[1] - self.prev_pos[1])
        self.prev_pos = pos
        return speed

# return ball's location (top edge), given ANY location 
# also returns -1 if the walls have flipped the vertical speed
def fold(y, size, table_size):
    L = table_size[1] - size[1]
    r = y % (2 * L)
    if r <= L:
        return r, 1
    return 2 * L - r, -1

# return (frames, pos, speed) when the ball's left edge reaches x
# frames is just time, but we specify the unit (a frame)
# will return None if it is moving away from 
def predict(pos, speed, x, size, table_size):
    if speed[0] == 0 or (x - pos[0]) * speed[0] < 0:
        return None
    frames = (x - pos[0]) / speed[0]
    y, sign = fold(pos[1] + speed[1] * frames, size, table_size)
    return frames, (x, y), (speed[0], speed[1] * sign)

############################## DECISION MAKING ##############################

# return move that moves top of paddle towards target
def move_toward(paddle_top, target):
    if target < paddle_top - 0.5:
        return "up"
    if target > paddle_top + 0.5:
        return "down"
    return None