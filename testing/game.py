"""This is a copy of the original engine with some small tweaks to increase QOL when testing."""

#   PongAIvAI
#   Authors: Michael Guerzhoy and Denis Begun, 2014-2022.
#   http://www.cs.toronto.edu/~guerzhoy/
#   Email: guerzhoy at cs.toronto.edu
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version. You must credit the authors
#   for the original parts of this code.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   Parts of the code are based on T. S. Hayden Dennison's PongClone (2011)
#   http://www.pygame.org/project-PongClone-1740-3032.html



import pygame, sys, time, random, os
from pygame.locals import *

import math
import csv

white = [255, 255, 255]
black = [0, 0, 0]
clock = pygame.time.Clock()

class fRect:
    '''
    pygame's Rect class can only be used to represent whole integer vertices, so we create a rectangle class that can have floating point coordinates
    '''
    def __init__(self, pos, size):
        self.pos = (pos[0], pos[1])
        self.size = (size[0], size[1])
    def move(self, x, y):
        return fRect((self.pos[0]+x, self.pos[1]+y), self.size)

    def move_ip(self, x, y, move_factor = 1):
        self.pos = (self.pos[0] + x*move_factor, self.pos[1] + y*move_factor)

    def get_rect(self):
        return Rect(self.pos, self.size)

    def copy(self):
        return fRect(self.pos, self.size)

    def intersect(self, other_frect):
        # two rectangles intersect iff both x and y projections intersect
        for i in range(2):
            if self.pos[i] < other_frect.pos[i]: # projection of self begins to the left
                if other_frect.pos[i] >= self.pos[i] + self.size[i]:
                    return 0
            elif self.pos[i] > other_frect.pos[i]:
                if self.pos[i] >= other_frect.pos[i] + other_frect.size[i]:
                    return 0
        return 1#self.size > 0 and other_frect.size > 0


class Paddle:
    def __init__(self, pos, size, speed, max_angle,  facing, timeout):
        self.frect = fRect((pos[0]-size[0]/2, pos[1]-size[1]/2), size)
        self.speed = speed
        self.size = size
        self.facing = facing
        self.max_angle = max_angle
        self.timeout = timeout

    def factor_accelerate(self, factor):
        self.speed = factor*self.speed


    def move(self, enemy_frect, ball_frect, table_size):
        # direction = self.move_getter(self.frect.copy(), enemy_frect.copy(), ball_frect.copy(), tuple(table_size))
        direction = timeout(self.move_getter, (self.frect.copy(), enemy_frect.copy(), ball_frect.copy(), tuple(table_size)), {}, self.timeout)
        if direction == "up":
            self.frect.move_ip(0, -self.speed)
        elif direction == "down":
            self.frect.move_ip(0, self.speed)

        to_bottom = (self.frect.pos[1]+self.frect.size[1])-table_size[1]

        if to_bottom > 0:
            self.frect.move_ip(0, -to_bottom)
        to_top = self.frect.pos[1]
        if to_top < 0:
            self.frect.move_ip(0, -to_top)


    def get_face_pts(self):
        return ((self.frect.pos[0] + self.frect.size[0]*self.facing, self.frect.pos[1]),
                (self.frect.pos[0] + self.frect.size[0]*self.facing, self.frect.pos[1] + self.frect.size[1]-1)
                )

    def get_angle(self, y):
        center = self.frect.pos[1]+self.size[1]/2
        rel_dist_from_c = ((y-center)/self.size[1])
        rel_dist_from_c = min(0.5, rel_dist_from_c)
        rel_dist_from_c = max(-0.5, rel_dist_from_c)
        sign = 1-2*self.facing

        return sign*rel_dist_from_c*self.max_angle*math.pi/180





class Ball:
    def __init__(self, table_size, size, paddle_bounce, wall_bounce, dust_error, init_speed_mag):
        rand_ang = (.4+.4*random.random())*math.pi*(1-2*(random.random()>.5))+.5*math.pi
        #rand_ang = -110*math.pi/180
        speed = (init_speed_mag*math.cos(rand_ang), init_speed_mag*math.sin(rand_ang))
        pos = (table_size[0]/2, table_size[1]/2)
        #pos = (table_size[0]/2 - 181, table_size[1]/2 - 105)
        self.frect = fRect((pos[0]-size[0]/2, pos[1]-size[1]/2), size)
        self.speed = speed
        self.size = size
        self.paddle_bounce = paddle_bounce
        self.wall_bounce = wall_bounce
        self.dust_error = dust_error
        self.init_speed_mag = init_speed_mag
        self.prev_bounce = None
        self.hits = [] # for logging

    def get_center(self):
        return (self.frect.pos[0] + .5*self.frect.size[0], self.frect.pos[1] + .5*self.frect.size[1])


    def get_speed_mag(self):
        return math.sqrt(self.speed[0]**2+self.speed[1]**2)

    def factor_accelerate(self, factor):
        self.speed = (factor*self.speed[0], factor*self.speed[1])



    def move(self, paddles, table_size, move_factor):
        moved = 0
        walls_Rects = [Rect((-100, -100), (table_size[0]+200, 100)),
                       Rect((-100, table_size[1]), (table_size[0]+200, 100))]

        for wall_rect in walls_Rects:
            if self.frect.get_rect().colliderect(wall_rect):
                c = 0
                #print "in wall. speed: ", self.speed
                while self.frect.get_rect().colliderect(wall_rect):
                    self.frect.move_ip(-.1*self.speed[0], -.1*self.speed[1], move_factor)
                    c += 1 # this basically tells us how far the ball has traveled into the wall
                r1 = 1+2*(random.random()-.5)*self.dust_error
                r2 = 1+2*(random.random()-.5)*self.dust_error

                self.speed = (self.wall_bounce*self.speed[0]*r1, -self.wall_bounce*self.speed[1]*r2)
                while c > 0 or self.frect.get_rect().colliderect(wall_rect):
                    self.frect.move_ip(.1*self.speed[0], .1*self.speed[1], move_factor)
                    c -= 1 # move by roughly the same amount as the ball had traveled into the wall
                moved = 1
                #print "out of wall, position, speed: ", self.frect.pos, self.speed

        for paddle in paddles:
            if self.frect.intersect(paddle.frect):
                if (paddle.facing == 1 and self.get_center()[0] < paddle.frect.pos[0] + paddle.frect.size[0]/2) or \
                (paddle.facing == 0 and self.get_center()[0] > paddle.frect.pos[0] + paddle.frect.size[0]/2):
                    continue

                c = 0

                while self.frect.intersect(paddle.frect) and not self.frect.get_rect().colliderect(walls_Rects[0]) and not self.frect.get_rect().colliderect(walls_Rects[1]):
                    self.frect.move_ip(-.1*self.speed[0], -.1*self.speed[1], move_factor)

                    c += 1
                theta = paddle.get_angle(self.frect.pos[1]+.5*self.frect.size[1])
                d = self.frect.pos[1] + .5 * self.frect.size[1] - (paddle.frect.pos[1] + paddle.size[1] / 2) 
                v_in, same = self.speed, paddle is self.prev_bounce

                v = self.speed

                v = [math.cos(theta)*v[0]-math.sin(theta)*v[1],
                             math.sin(theta)*v[0]+math.cos(theta)*v[1]]

                v[0] = -v[0]

                v = [math.cos(-theta)*v[0]-math.sin(-theta)*v[1],
                              math.cos(-theta)*v[1]+math.sin(-theta)*v[0]]


                # Bona fide hack: enforce a lower bound on horizontal speed and disallow back reflection
                if  v[0]*(2*paddle.facing-1) < 1: # ball is not traveling (a) away from paddle (b) at a sufficient speed
                    v[1] = (v[1]/abs(v[1]))*math.sqrt(v[0]**2 + v[1]**2 - 1) # transform y velocity so as to maintain the speed
                    v[0] = (2*paddle.facing-1) # note that minimal horiz speed will be lower than we're used to, where it was 0.95 prior to increase by *1.2

                #a bit hacky, prevent multiple bounces from accelerating
                #the ball too much
                if not paddle is self.prev_bounce:
                    self.speed = (v[0]*self.paddle_bounce, v[1]*self.paddle_bounce)
                else:
                    self.speed = (v[0], v[1])
                self.prev_bounce = paddle
                self.hits.append((paddle.facing, paddle.frect.pos[1], d, v_in, self.speed, same, self.frect.pos))
                #print "transformed speed: ", self.speed

                while c > 0 or self.frect.intersect(paddle.frect):
                    #print "move_ip()"
                    self.frect.move_ip(.1*self.speed[0], .1*self.speed[1], move_factor)
                    #print "ball position forward trace: ", self.frect.pos
                    c -= 1
                #print "pos final: (" + str(self.frect.pos[0]) + "," + str(self.frect.pos[1]) + ")"
                #print "speed x y: ", self.speed[0], self.speed[1]

                moved = 1
                #print "out of paddle, speed: ", self.speed

        # if we didn't take care of not driving the ball into a wall by backtracing above it could have happened that
        # we would end up inside the wall here due to the way we do paddle bounces
        # this happens because we backtrace (c++) using incoming velocity, but correct post-factum (c--) using new velocity
        # the velocity would then be transformed by a wall hit, and the ball would end up on the dark side of the wall

        if not moved:
            self.frect.move_ip(self.speed[0], self.speed[1], move_factor)
            #print "moving "
        #print "poition: ", self.frect.pos


def directions_from_input(paddle_rect, other_paddle_rect, ball_rect, table_size):
    keys = pygame.key.get_pressed()

    if keys[pygame.K_UP]:
        return "up"
    elif keys[pygame.K_DOWN]:
        return "down"
    else:
        return None




def timeout(func, args=(), kwargs={}, timeout_duration=1, default=None):
    '''From:
    http://code.activestate.com/recipes/473878-timeout-function-using-threading/'''
    import threading
    class InterruptableThread(threading.Thread):
        def __init__(self):
            threading.Thread.__init__(self)
            self.result = None

        def run(self):
            try:
                self.result = func(*args, **kwargs)
            except:
                self.result = default

    it = InterruptableThread()
    it.start()
    it.join(timeout_duration)
    if it.is_alive():
        print("TIMEOUT")
        return default
    else:
        return it.result

class Logger:
    def __init__(self, modules, table_size, tag = ""):
        os.makedirs("logs", exist_ok = True)
        self.stamp = time.strftime("%Y%m%d-%H%M%S") + tag 
        self.modules = modules
        self.phys = [m for m in modules if hasattr(m, "predict")][0]
        self.table_size = table_size
        self.files = {}
        self.frame = 0
        self.point = 0
        self.ball, self.heading, self.flight = None, None, None
    def row(self, name, fields):
        if name not in self.files:
            f = open(os.path.join("logs", name + "_" + self.stamp + ".csv"), "w", newline = "")
            self.files[name] = (f, csv.writer(f))
            self.files[name][1].writerow(list(fields))
        self.files[name][1].writerow(list(fields.values()))
    def frame_end(self, paddles, ball):
        self.frame += 1
        for facing, top, d, v_in, v_out, same, pos in ball.hits:
            side = "L" if facing == 1 else "R"
            pred = self.phys.bounce(v_in, d, facing, same) 
            memory = getattr(self.modules[0 if side == "L" else 1], "memories", {}).get(side)
            claim = getattr(memory, "claim", None) # (2, ...) win, (1, ...) safe, (0, ...) least bad
            other = getattr(self.modules[1 if side == "L" else 0], "memories", {}).get("R" if side == "L" else "L") # the side about to receive this hit
            show = lambda w: "" if w is None else "%d %s %g %g" % (w[0], "none" if w[1] is None else "%g %g" % (w[1][0], w[1][1]), w[2], w[3])
            self.row("hits", {"point": self.point, "frame": self.frame, "side": side, "top": top, "d": d, "same": int(same), "x": pos[0], "y": pos[1], "vx_in": v_in[0], "vy_in": v_in[1], "vx": v_out[0], "vy": v_out[1], "vx_pred": pred[0], "vy_pred": pred[1], "err": math.hypot(pred[0] - v_out[0], pred[1] - v_out[1]), "claim": "" if claim is None else claim[0], "key": "" if claim is None else " ".join("%g" % k for k in claim), "gap": getattr(memory, "claim_gap", ""), "plan": " ".join("%g" % k for k in getattr(memory, "plan", None) or ()), "o_top": paddles[1 if side == "L" else 0].frect.pos[1], "o_wait_first": show(getattr(other, "wait_first", None)), "o_wait_last": show(getattr(other, "wait_last", None))})
        hit = bool(ball.hits)
        ball.hits = []
        fl = self.flight
        if fl is not None and ball is self.ball:
            fl["k"] += 1
            if ball.speed[1] * fl["vy"] < 0: 
                fl["walls"] += 1
            fl["vy"] = ball.speed[1]
            at = self.phys.position_at(fl["pos"], fl["speed"], fl["k"], ball.size, self.table_size)[0]
            if not fl["arrived"] and (hit or (fl["face"] - ball.frect.pos[0]) * fl["speed"][0] <= 0):
                fl["arrived"] = True 
                self.row("arrivals", {"point": self.point, "frame": self.frame, "speed": math.hypot(*fl["speed"]), "walls": fl["walls"], "frames_pred": fl["pred"][0], "frames": fl["k"], "frame_err": fl["k"] - math.ceil(fl["pred"][0] - 1e-9), "y_pred": "" if hit else at[1], "y": "" if hit else ball.frect.pos[1], "y_err": "" if hit else at[1] - ball.frect.pos[1]})
            elif fl["arrived"] and not hit:
                self.row("strip", {"point": self.point, "frame": self.frame, "speed": math.hypot(*fl["speed"]), "walls": fl["walls"], "k": fl["k"], "x_pred": at[0], "x": ball.frect.pos[0], "y_pred": at[1], "y": ball.frect.pos[1], "y_err": at[1] - ball.frect.pos[1]})
         
        heading = 0 if ball.speed[0] < 0 else 1 
        if ball is not self.ball or heading != self.heading or hit:
            self.ball, self.heading, self.flight = ball, heading, None 
            return
        if self.flight is None:
            p = paddles[heading].frect
            face = p.pos[0] + p.size[0] if heading == 0 else p.pos[0] - ball.size[0]
            pred = self.phys.predict(ball.frect.pos, ball.speed, face, ball.size, self.table_size)
            if pred is not None:
                self.flight = {"pos": ball.frect.pos, "speed": ball.speed, "vy": ball.speed[1], "face": face, "pred": pred, "k": 0, "walls": 0, "arrived": False}
    def close(self):
        for f, w in self.files.values():
            f.close()
    def point_end(self, winner):
        self.row("points", {"point": self.point, "frame": self.frame, "winner": winner})
        self.point += 1
##### ^ ADDED FOR LOGGING ^

def render(screen, paddles, ball, score, table_size):
    screen.fill(black)

    pygame.draw.rect(screen, white, paddles[0].frect.get_rect())
    pygame.draw.rect(screen, white, paddles[1].frect.get_rect())

    pygame.draw.circle(screen, white, (int(ball.get_center()[0]), int(ball.get_center()[1])),  int(ball.frect.size[0]/2), 0)


    pygame.draw.line(screen, white, [screen.get_width()/2, 0], [screen.get_width()/2, screen.get_height()])

    score_font = pygame.font.Font(None, 32)
    screen.blit(score_font.render(str(score[0]), True, white), [int(0.4*table_size[0])-8, 0])
    screen.blit(score_font.render(str(score[1]), True, white), [int(0.6*table_size[0])-8, 0])

    pygame.display.flip()



def check_point(score, ball, table_size):
    if ball.frect.pos[0]+ball.size[0]/2 < 0:
        score[1] += 1
        ball = Ball(table_size, ball.size, ball.paddle_bounce, ball.wall_bounce, ball.dust_error, ball.init_speed_mag)
        return (ball, score)
    elif ball.frect.pos[0]+ball.size[0]/2 >= table_size[0]:
        ball = Ball(table_size, ball.size, ball.paddle_bounce, ball.wall_bounce, ball.dust_error, ball.init_speed_mag)
        score[0] += 1
        return (ball, score)

    return (ball, score)


def game_loop(screen, paddles, ball, table_size, clock_rate, turn_wait_rate, score_to_win, display, logger = None):
    score = [0, 0]





    while max(score) < score_to_win:
        old_score = score[:]
        ball, score = check_point(score, ball, table_size)
        if logger is not None and score != old_score:
            logger.point_end("L" if score[0] > old_score[0] else "R")
        paddles[0].move(paddles[1].frect, ball.frect, table_size)
        paddles[1].move(paddles[0].frect, ball.frect, table_size)

        inv_move_factor = int((ball.speed[0]**2+ball.speed[1]**2)**.5)
        if inv_move_factor > 0:
            for i in range(inv_move_factor):
                ball.move(paddles, table_size, 1./inv_move_factor)
        else:
            ball.move(paddles, table_size, 1)

        if logger is not None:
            logger.frame_end(paddles, ball)

        if not display:
            continue
        if score != old_score:
            font = pygame.font.Font(None, 32)
            if score[0] != old_score[0]:
                screen.blit(font.render("Left scores!", True, white, black), [0, 32])
            else:
                screen.blit(font.render("Right scores!", True, white, black), [int(table_size[0]/2+20), 32])


            pygame.display.flip()
            clock.tick(turn_wait_rate)



        render(screen, paddles, ball, score, table_size)



        pygame.event.pump()
        keys = pygame.key.get_pressed()
        if keys[K_q]:
            return



        clock.tick(clock_rate)

    font = pygame.font.Font(None, 64)
    if score[0] > score[1]:
        screen.blit(font.render("Left wins!", True, white, black), [24, 32])
    else:
        screen.blit(font.render("Right wins!", True, white, black), [24, 32])
    pygame.display.flip()

    pygame.event.pump()

    print(score)
    # return

def init_game():
    table_size = (440, 280)
    paddle_size = (10, 70)
    ball_size = (15, 15)
    paddle_speed = 1
    max_angle = 45

    paddle_bounce = 1.2
    wall_bounce = 1.00
    dust_error = 0.00
    init_speed_mag = 2
    timeout = 0.0003
    clock_rate = 300
    turn_wait_rate = 30
    score_to_win = 100


    screen = pygame.display.set_mode(table_size)
    pygame.display.set_caption('PongAIvAI')

    paddles = [Paddle((20, table_size[1]/2), paddle_size, paddle_speed, max_angle,  1, timeout),
               Paddle((table_size[0]-20, table_size[1]/2), paddle_size, paddle_speed, max_angle, 0, timeout)]

    import importlib # thanks cs50!

    log = "--log" in sys.argv
    args = [a for a in sys.argv if a != "--log"]
    if len(args) not in (3, 4):
        sys.exit("Usage: python3 game.py <left_bot> <right_bot> [dust_error] [--log]")
    if len(args) == 4:
        try: 
            dust_error = float(args[3])
        except ValueError:
            sys.exit("dust_error must be a number")
    if not 0 <= dust_error <= 0.5:
        sys.exit("dust_error must be between 0 and 0.5")

    ball = Ball(table_size, ball_size, paddle_bounce, wall_bounce, dust_error, init_speed_mag)

    bots = []
    modules = []
    for name in args[1:3]:
        if name.endswith(".py"):
            name = name[:-3]
        if name.startswith("pong_ai_"):
            module_name = name
        else:
            module_name = "pong_ai_" + name
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            sys.exit("Could not find bot: " + module_name)
        if not callable(getattr(module, "pong_ai", None)):
            sys.exit("Not a bot (no pong_ai function): " + module_name)
        # this is the part where you find the error i haven't accounted for and break it
        bots.append(module.pong_ai)
        modules.append(module)

    paddles[0].move_getter, paddles[1].move_getter = bots
    logger = Logger(modules, table_size) if log else None

    game_loop(screen, paddles, ball, table_size, clock_rate, turn_wait_rate, score_to_win, 1, logger)
    ball = Ball(table_size, ball_size, paddle_bounce, wall_bounce, dust_error, init_speed_mag)
    screen.blit(pygame.font.Font(None, 32).render(str('SWITCHING SIDES'), True, white), [int(0.6*table_size[0])-8, 0])

    pygame.display.flip()

    paddles[0].move_getter, paddles[1].move_getter = paddles[1].move_getter, paddles[0].move_getter
    if logger is not None:
        logger.modules.reverse()

    game_loop(screen, paddles, ball, table_size, clock_rate, turn_wait_rate, score_to_win, 1, logger)
    if logger is not None:
        logger.close()


    pygame.quit()


if __name__ == '__main__':
    pygame.init()
    init_game()