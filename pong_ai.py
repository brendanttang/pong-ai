############################## EVERYTHING ELSE ##############################

import math

# one side's memory between calls 
class Memory:
    def __init__(self, centre):
        self.prev_pos = None
        self.prev_disp = None
        self.target = centre
        self.served = False

    # return ball's velocity 
    # will return None if there is no last frame
    def velocity(self, pos, serve_pos):
        if self.prev_pos is None or pos == serve_pos:
            self.prev_pos = pos
            return None
        speed = (pos[0] - self.prev_pos[0], pos[1] - self.prev_pos[1])
        past, served = self.prev_disp, self.served
        self.prev_posm, self.prev_disp, self.served = pos, speed, False
        # basically if the past displacement is not equal to the current velocity then the ball hit something and its current velocity is untrustworthy
        # HOWVER we know the velocity is trustworthy immediately after a serve 
        if served or (past is not None and abs(speed[0] - past[0]) < 1e-6 and abs(speed[1] - past[1]) < 1e-6):
            return speed
        return None

# memories
memories = {}

# return ball's location (top edge), given ANY location 
# also returns -1 if the walls have flipped the vertical speed
def fold(y, size, table_size):
    L = table_size[1] - size[1] + 2
    r = (y + 1) % (2 * L)
    bounces = abs(int(math.floor((y+1) / L)))
    if r <= L:
        return r, 1, bounces
    return 2 * L - r, -1, bounces

# return (frames, pos, speed) when the ball's left edge reaches x
# frames is just time, but we specify the unit (a frame)
# will return None if it is moving away from 
def predict(pos, speed, x, size, table_size):
    if speed[0] == 0 or (x - pos[0]) * speed[0] < 0:
        return None
    frames = (x - pos[0]) / speed[0]
    y, sign, bounces = fold(pos[1] + speed[1] * frames, size, table_size)
    # fixes time estimate when colliding with walls
    n = max(1, int(math.sqrt(speed[0] ** 2 + speed[1] ** 2)))
    return frames + bounces / n, (x, y), (speed[0], speed[1] * sign)

############################## DECISION MAKING ##############################

# return move that moves top of paddle towards target
def move_toward(paddle_top, target):
    if target < paddle_top - 0.5:
        return "up"
    if target > paddle_top + 0.5:
        return "down"
    return None

# choose a move! 
def pong_ai(paddle_frect, other_paddle_frect, ball_frect, table_size):
    # very important values to know
    side = 'L' if paddle_frect.pos[0] < table_size[0] / 2 else 'R'
    serve = (table_size[0] / 2 - ball_frect.size[0] / 2, table_size[1] / 2 - ball_frect.size[1] / 2)
    centre = table_size[1] / 2 - paddle_frect.size[1] / 2
    memory = memories.setdefault(side, Memory(centre))
    speed = memory.velocity(ball_frect.pos, serve)
    # here we sort of have a priority system
    # lowest level is go to centre
    if ball_frect.pos == serve:
        memory.target = centre
    if speed is not None:
        face = paddle_frect.pos[0] + paddle_frect.size[0] if side == 'L' else paddle_frect.pos[0] - ball_frect.size[0]
        arrival = predict(ball_frect.pos, speed, face, ball_frect.size, table_size)
        memory.target = centre
        # next level: go to arrival (predicted arrival position)
        if arrival is not None:
            frames, pos, s = arrival
            top = pos[1] + ball_frect.size[1] / 2 - paddle_frect.size[1] / 2 # top of paddle that puts its centre level with the ball's centre
            top = min(max(top, 0), table_size[1] - paddle_frect.size[1]) # top of paddle must be within walls
            # only go if you can reach in time
            if abs(top - paddle_frect.pos[1]) - frames < (paddle_frect.size[1] + ball_frect.size[1]) / 2: 
                memory.target = top
    return move_toward(paddle_frect.pos[1], memory.target)