# aggressive experiment
# -> uses DUST_Z = -1.0

# https://github.com/brendanttang/pong-ai :D
# -> (note: private until a certain application im waiting on comes out)
# -> there is SO much more time that went into this through testing rather than just coding

############################## GROUNDWORK ##############################

import math

WORK_LIMIT = 1115 # tuned from ECF computer speed!
URGENT_FRAMES = 6 # allow more work  
URGENT_MULT = 1 # by this much 

# dust is truly an interesting challenge with prediction
DUST_PRIOR = 0 # assume no dust at first, as it will only (POSSIBLY) appear in finals
DUST_Z = -1.0 # must beat this standard deviation of error to count as a win
SPREAD = 0.58 # SD = dust / sqrt(3)

# one side's memory between calls 
# why a class? https://nifty.stanford.edu/2018/guerzhoy-pong-ai-tournament/handout/index.html for fun :)
# -> and they're much nicer to use imo
class Memory:
    def __init__(self, centre):
        self.prev_pos = None
        self.prev_disp = None
        self.target = centre
        self.served = False
        self.claim = None # for logging: the chosen shot's key
        self.claim_gap = None # for logging: the chosen shot's gap
        # these are less obvious so here are some useful comments
        self.cache = {} # slow results this flight
        self.flight = None # direction of the ball the cache (see below) belongs to
        self.frame = 0 # calls so far
        self.work = 0 # replies checked this call
        # learn the dust level from wall bounces
        self.last_speed = None # last trusted speed, to spot wall bounces
        self.dust_seen = 0.0 # biggest dust factor seen so far
        self.samples = 0 # dust factors seen so far

    # return ball's velocity 
    # will return None if there is no last frame
    def velocity(self, pos, serve_pos):
        if self.prev_pos is None or pos == serve_pos:
            self.prev_pos, self.prev_disp, self.served = pos, None, pos == serve_pos
            return None
        speed = (pos[0] - self.prev_pos[0], pos[1] - self.prev_pos[1])
        past, served = self.prev_disp, self.served
        self.prev_pos, self.prev_disp, self.served = pos, speed, False
        # basically if the past displacement is not equal to the current velocity then the ball hit something and its current velocity is untrustworthy
        # HOWVER we know the velocity is trustworthy immediately after a serve 
        if served or (past is not None and abs(speed[0] - past[0]) < 1e-6 and abs(speed[1] - past[1]) < 1e-6):
            return speed
        return None

    # learn the dust level from wall bounces
    # the more i continue the more i am glad i made a Memory class
    def learn_dust(self, speed):
        last, self.last_speed = self.last_speed, speed
        if last is None or (speed[0] > 0) != (last[0] > 0) or speed[1] * last[1] >= 0 or abs(last[1]) < 0.5:
            return # no single wall bounce since the last trusted speed
        self.dust_seen = max(self.dust_seen, abs(speed[0] / last[0] - 1), abs(speed[1] / last[1] + 1))
        self.samples += 2

    # return dust estimate (biggest factor scaled)
    def dust(self):
        return DUST_PRIOR if self.samples == 0 else self.dust_seen * (self.samples + 1) / self.samples

    # start a new cache (saved ans) when the ball turns around
    def new_flight(self, direction):
        if direction != self.flight:
            self.flight, self.cache = direction, {}

# memories
memories = {}

# return ball's location (top edge), given ANY location 
# also returns -1 if the walls have flipped the vertical speed
def fold(y, size, table_size):
    L = table_size[1] - size[1] + 2
    r = (y + 1) % (2 * L)
    bounces = abs(int(math.floor((y+1) / L)))
    if r <= L:
        return r - 1, 1, bounces
    return 2 * L - r - 1, -1, bounces

# return position and speed of the ball after t frames
def position_at(pos, speed, t, size, table_size):
    y, sign, bounces = fold(pos[1] + speed[1] * t, size, table_size)
    t -= bounces / max(1, int(math.sqrt(speed[0] ** 2 + speed[1] ** 2)))
    y, sign, bounces = fold(pos[1] + speed[1] * t, size, table_size)
    return (pos[0] + speed[0] * t, y), (speed[0], speed[1] * sign)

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

# return time, pos, speed when the ball's left edge reaches x, but this time using the engine's exact method. this may seem better, BUT...
# this is SLOWER than predict => only used at high speed where my formula was wrong
def step_to(pos, speed, x, size, table_size):
    px, py, vx, vy = pos[0], pos[1], speed[0], speed[1]
    if vx == 0 or (x - px) * vx < 0:
        return None
    walls = (lambda y: int(y) < 0, lambda y: int(y) + size[1] > table_size[1])
    for frame in range(3000):
        n = max(1, int((vx ** 2 + vy ** 2) ** .5))
        mf = 1.0 / n
        for j in range(n):
            moved = False
            for inside in walls:
                if inside(py):
                    c = 0
                    while inside(py):
                        px, py, c = px - .1 * vx * mf, py - .1 * vy * mf, c + 1
                    vy = -vy
                    while c > 0 or inside(py):
                        px, py, c = px + .1 * vx * mf, py + .1 * vy * mf, c - 1
                    moved = True
            if not moved:
                px, py = px + vx * mf, py + vy * mf
            if (x - px) * vx <= 0:
                return frame + (j + 1) * mf, (px, py), (vx, vy)
    return None

# return the lowest and highest (DISCRETE) paddle top reachable in moves moves 
def paddle_range(paddle_top, moves, paddle_size, table_size):
    paddle_top = int(round(paddle_top))
    return max(0, paddle_top - moves), min(int(table_size[1] - paddle_size[1]), paddle_top + moves)

############################## ATTACK ##############################

# return how far a ball passes outside a paddle's reach in moves moves
# will return a negative number if it can reach (no way thats crazy)
def reach_gap(paddle_top, moves, ball_y, paddle_size, size, table_size):
    lo, hi = paddle_range(paddle_top, moves, paddle_size, table_size)
    c = ball_y + size[1] / 2 - paddle_size[1] / 2
    return abs(c - min(max(c, lo), hi)) - (paddle_size[1] + size[1]) / 2

# return the range of discrete paddle tops that can reach a ball
# will return None if it cannot reach (no way thats crazy 2.0)
def hit_range(paddle_top, moves, ball_y, paddle_size, size, table_size, margin = -0.5):
    lo, hi = paddle_range(paddle_top, moves, paddle_size, table_size)
    c = ball_y + size[1] / 2 - paddle_size[1] / 2
    reach = (paddle_size[1] + size[1]) / 2 + margin
    lo, hi = max(lo, int(math.floor(c - reach)) + 1), min(hi, int(math.ceil(c + reach)) - 1)
    if lo > hi:
        return None
    return lo, hi

# return a list [(top, (vx, vy)), ...] for every top in range (lo, hi)
def shots(ball_y, speed, lo, hi, facing, paddle_size, size, side = None):
    out = []
    for top in range(lo, hi + 1):
        d = ball_y + size[1] / 2 - (top + paddle_size[1] / 2) if side is None else side * 35
        out.append((top, bounce(speed, d, facing)))
    return out

# return ball's speed (vx, vy) after hit by a paddle with offset d
def bounce(speed, d, facing, same_paddle = False):
    direction = 1 if facing == 1 else -1 # sign of x direction ball will bounce to
    dtheta = math.pi / 140 * max(-35, min(35, d)) # angle change after rebound
    vx = direction * (abs(speed[0]) * math.cos(dtheta) - speed[1] * math.sin(dtheta))
    vy = abs(speed[0]) * math.sin(dtheta) + speed[1] * math.cos(dtheta)
    if direction * vx < 1:
        vy = math.copysign(math.sqrt(vx ** 2 + vy ** 2 - 1), vy)
        vx = direction
    k = 1.0 if same_paddle else 1.2 # ball speeds up when hitting paddle
    return vx * k, vy * k

# return all ways the paddle can hit the ball while it is in the "hit strip"
# extra is the number of moves the paddle gets before the ball starts from ball_pos
def strip_hits(paddle_top, ball_pos, speed, face, back, paddle_size, size, table_size, extra = 0, margin = -0.5, exact = False):
    find = step_to if exact else predict # exact stepping only when asked
    arrival = find(ball_pos, speed, face, size, table_size)
    end = find(ball_pos, speed, back, size, table_size)
    # ball is moving away
    if end is None:
        return []
    if arrival is None:
        arrival = (0.0, ball_pos, speed)
    frames, pos, s = arrival
    first = max(1, int(math.ceil(frames - 1e-9))) + extra # moves until "first chance" frame
    out = []
    seen = None
    hits = hit_range(paddle_top, first, pos[1], paddle_size, size, table_size, margin)
    if hits is not None:
        out.append((first, hits[0], hits[1], pos, s, None)) # None = face hit
        seen = hits # already seen this hit, saves search time
    # all non first-hit frames
    for moves in range(first + 1, int(math.floor(end[0])) + 2 + extra):
        p, sp = position_at(ball_pos, speed, moves - 1 - extra, size, table_size)
        hits = hit_range(paddle_top, moves, p[1], paddle_size, size, table_size, margin)
        if hits is None:
            continue
        if seen is None:
            out.append((moves, hits[0], hits[1], p, sp, None))
            seen = hits
            continue
        if hits[0] < seen[0]:
            out.append((moves, hits[0], seen[0] - 1, p, sp, 1))
        if hits[1] > seen[1]:
            out.append((moves, seen[1] + 1, hits[1], p, sp, -1))
        seen = (min(hits[0], seen[0]), max(hits[1], seen[1]))
    return out

# return the smallest reach gap over every frame of my hit line, and the paddle top centred on the ball in that frame
# will return None if the ball is moving away
def reach_margin(paddle_top, ball_pos, speed, face, back, paddle_size, size, table_size):
    arrival = predict(ball_pos, speed, face, size, table_size)
    end = predict(ball_pos, speed, back, size, table_size)
    if end is None:
        return None
    if arrival is None:
        arrival = (0.0, ball_pos, speed)
    first = max(1, int(math.ceil(arrival[0] - 1e-9)))
    best = (reach_gap(paddle_top, first, arrival[1][1], paddle_size, size, table_size), arrival[1][1])
    for moves in range(first + 1, int(math.floor(end[0])) + 2):
        p, sp = position_at(ball_pos, speed, moves - 1, size, table_size)
        best = min(best, (reach_gap(paddle_top, moves, p[1], paddle_size, size, table_size), p[1]))
    return best[0], best[1] + size[1] / 2 - paddle_size[1] / 2

# return how far dust can move the ball (one standard deviation) by the time it has travelled frames, and its wall bounces
def spread(pos, speed, frames, dust, size, table_size):
    vy = abs(speed[1])
    if vy == 0:
        return 0.0, 0
    L = table_size[1] - size[1] + 2 # distance between the effective walls
    t = ((L - 1 - pos[1]) if speed[1] > 0 else (pos[1] + 1)) / vy # frames until the first wall bounce
    var, bounces = 0.0, 0
    while t < frames:
        var += (frames - t) ** 2 # error from this bounce grows until the ball arrives
        bounces += 1
        t += L / vy
    return SPREAD * dust * vy * math.sqrt(var), bounces

############################## "DEFEND" ##############################

# return time until ball reaches my face and its lowest and highest top while it crosses my side
# will return None if it is moving away
def my_strip(pos, speed, face, back, size, table_size):
    arrival = predict(pos, speed, face, size, table_size)
    end = predict(pos, speed, back, size, table_size)
    if arrival is None or end is None:
        return None
    return arrival[0], min(arrival[1][1], end[1][1]), max(arrival[1][1], end[1][1])

# return the range (lo, hi) of discrete paddle tops where the paddle can wait and still return every reply the opponent can make
# will return None if the opponent can't hit the ball at all
# what if no safe spot exists? will still return (lo, hi) but now lo > hi
# will also return how many replies it checked (work done)
def cover(pos, speed, opp_top, opp_extra, my_top, my_extra, opp, me, size, table_size):
    opp_face, opp_back, opp_facing, opp_size = opp
    my_face, my_back, my_size = me
    options = strip_hits(opp_top, pos, speed, opp_face, opp_back, opp_size, size, table_size, opp_extra, 0.5)
    # opponent can't hit => winning shot
    if not options:
        return None, 0
    moves, olo, ohi, opos, ospeed, end = options[0]
    lo, hi = paddle_range(my_top, my_extra + moves - opp_extra, my_size, table_size) # your range for when opponent hits
    reach = (my_size[1] + size[1]) / 2 - 0.5
    n = 0
    for moves, olo, ohi, opos, ospeed, end in options:
        late = moves - options[0][0]
        for top, reply in shots(opos[1], ospeed, olo, ohi, opp_facing, opp_size, size, end):
            strip = my_strip(opos, reply, my_face, my_back, size, table_size) # where reply crosses my line
            n += 1
            if strip is None:
                continue
            c_lo, c_hi = strip[1] + size[1] / 2 - my_size[1] / 2, strip[2] + size[1] / 2 - my_size[1] / 2
            room = reach + max(0, int(math.ceil(strip[0] - 1e-9)) - 2) + late # how far you can be when the opponent hits to get there on time
            lo, hi = max(lo, c_lo - room), min(hi, c_hi + room)
    return (int(math.ceil(lo)), int(math.floor(hi))), n

############################## DECISION MAKING ##############################

# return move that moves top of paddle towards target
def move_toward(paddle_top, target):
    if target < paddle_top - 0.5:
        return "up"
    if target > paddle_top + 0.5:
        return "down"
    return None

# choose a move! 
# this function keeps getting larger and larger :skull:
def pong_ai(paddle_frect, other_paddle_frect, ball_frect, table_size):
    # very important values to know
    side = 'L' if paddle_frect.pos[0] < table_size[0] / 2 else 'R'
    facing, opp_facing = (1, 0) if side == 'L' else (0, 1)
    lag = 0 if side == 'L' else 1
    serve = (table_size[0] / 2 - ball_frect.size[0] / 2, table_size[1] / 2 - ball_frect.size[1] / 2)
    centre = table_size[1] / 2 - paddle_frect.size[1] / 2
    memory = memories.setdefault(side, Memory(centre))
    speed = memory.velocity(ball_frect.pos, serve)
    memory.frame += 1
    memory.work = 0
    # each shot gets a key and the biggest key wins
    # by default when serving go to mid
    if ball_frect.pos == serve:
        memory.target = centre
        memory.flight = None 
        memory.last_speed = None
    if speed is not None:
        memory.new_flight(speed[0] > 0)
        memory.learn_dust(speed)
        if side == 'L':
            face, opp_face = paddle_frect.pos[0] + paddle_frect.size[0], other_paddle_frect.pos[0] - ball_frect.size[0]
        else:
            face, opp_face = paddle_frect.pos[0] - ball_frect.size[0], other_paddle_frect.pos[0] + other_paddle_frect.size[0]
        back = paddle_frect.pos[0] + paddle_frect.size[0] / 2 - ball_frect.size[0] / 2
        opp_back = other_paddle_frect.pos[0] + other_paddle_frect.size[0] / 2 - ball_frect.size[0] / 2
        opp = (opp_face, opp_back, opp_facing, other_paddle_frect.size)
        me = (face, back, paddle_frect.size)
        memory.target = centre # go to mid by default (when losing)
        if (speed[0] < 0) == (side == 'L'):
            exact = speed[0] ** 2 + speed[1] ** 2 > 400 # above 20 px per frame, use the engine code instead 
            options = strip_hits(paddle_frect.pos[1], ball_frect.pos, speed, face, back, paddle_frect.size, ball_frect.size, table_size, 0, -0.5, exact)
            if options:
                moves, lo, hi, pos, s, end = options[0]
                c = pos[1] + ball_frect.size[1] / 2 - paddle_frect.size[1] / 2
                memory.target = min(max(round(c), lo), hi) # next level: aim for centre of ball
            else:
                miss = reach_margin(paddle_frect.pos[1], ball_frect.pos, speed, face, back, paddle_frect.size, ball_frect.size, table_size)
                if miss is not None and miss[0] <= 3:
                    memory.target = min(max(round(miss[1]), 0), table_size[1] - paddle_frect.size[1]) # only just out of reach: chase anyway
            best = None
            candidates = []
            # how are these keys ranked? well:
            # BALL COMING TOWARDS ##############################
            # highest key: an attack (winning shot)
            # then: a safe shot (ranked by room to spare, capped at 15 px)
            # then: least bad shot (again ranked by replies being closest to being coverable)
            # BALL GOING AWAY ##############################
            # wait at middle of the covering range
            # if no spot covers every reply (lo > hi in cover) it'll end up between the two limits
            #   -> obviously pointless against other attacking bots but this works well enough against incompetent ones
            for moves, lo, hi, pos, s, end in options:
                for top, out in shots(pos[1], s, lo, hi, facing, paddle_frect.size, ball_frect.size, end):
                    there = predict(pos, out, opp_face, ball_frect.size, table_size) # predict the result when it reaches opponent
                    if there is not None:
                        gap = reach_gap(other_paddle_frect.pos[1], int(math.ceil(moves + there[0] - 1e-9)) - lag, there[1][1], other_paddle_frect.size, ball_frect.size, table_size)
                        edge = min(top - lo, hi - top) # how far this top is from the ends of what i can reach
                        sigma, bounces = spread(pos, out, there[0], memory.dust(), ball_frect.size, table_size)
                        candidates.append((gap, top, moves, pos, out, edge, sigma, bounces))
            candidates.sort(reverse = True)
            limit = WORK_LIMIT * (URGENT_MULT if options and options[0][0] <= URGENT_FRAMES else 1)
            for gap, top, moves, pos, out, edge, sigma, bounces in candidates:
                m = 0.5 + DUST_Z * sigma # win margin, moved by the dust spread
                if gap > m and not strip_hits(other_paddle_frect.pos[1], pos, out, opp_face, opp_back, other_paddle_frect.size, ball_frect.size, table_size, moves - lag, m):
                    key = (2, -bounces, min(gap, 25) + 0.5 * min(edge, 10)) # fewest bounces first (more bounces = more spread by dust)
                else:
                    k = (top, memory.frame + moves) # the same shot keeps this key from frame to frame
                    if k not in memory.cache:
                        if memory.work >= limit:
                            continue # out of work on this call D:
                        memory.cache[k], n = cover(pos, out, other_paddle_frect.pos[1], moves - lag, top, 0, opp, me, ball_frect.size, table_size)
                        memory.work += n
                    span = memory.cache[k]
                    if span is None: 
                        key = (2, -bounces, min(gap, 25) + 0.5 * min(edge, 10)) if gap > m else (1, 15, gap + 0.1 * min(edge, 10))
                    else:
                        slack = (span[1] - span[0]) / 2
                        key = (1, min(slack, 15), gap + 0.1 * min(edge, 10)) if slack >= 0 else (0, slack)
                if best is None or key > best[0]:
                    best = (key, top, gap)
            if best is not None:
                memory.target = best[1]
            memory.claim, memory.claim_gap = (None, None) if best is None else (best[0], best[2]) # for logging
        else:
            last = memory.cache.get("wait")
            if last is None or memory.work + last[1] <= WORK_LIMIT: # redo it only if last time's work still fits
                last = cover(ball_frect.pos, speed, other_paddle_frect.pos[1], -1 * lag, paddle_frect.pos[1], 0, opp, me, ball_frect.size, table_size)
                memory.work += last[1]
                memory.cache["wait"] = last
            span = last[0]
            if span is not None:
                keep = min((span[1] - span[0]) / 2, 20) # slack to keep while drifting to the middle
                if keep >= 0:
                    memory.target = round(min(max(centre, span[0] + keep), span[1] - keep))
                else:
                    memory.target = min(max(round((span[0] + span[1]) / 2), 0), table_size[1] - paddle_frect.size[1])
    return move_toward(paddle_frect.pos[1], memory.target)