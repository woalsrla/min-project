"""
거북이 길 건너기 (Turtle Crossing)
Python turtle 모듈로 만든 Frogger 스타일 게임입니다.

차들이 달리는 8차선 도로를 거북이가 무사히 건너 맨 위 노란 도착선까지 가면
다음 레벨로 넘어갑니다. 레벨이 오를수록 차가 빨라지고 많아집니다.
차에 부딪히면 목숨(♥)이 하나 줄고, 목숨이 모두 없어지면 게임이 끝납니다.

조작
  ↑ / W : 앞으로        ↓ / S : 뒤로
  ← / A : 왼쪽          → / D : 오른쪽
  Space : 시작 / 다시 시작
  P     : 일시정지 / 계속
  Esc   : 종료
"""

import random
import turtle

WIDTH = 600
HEIGHT = 600
FRAME_MS = 30

START_Y = -250
FINISH_Y = 250
LANES = [-200, -150, -100, -50, 50, 100, 150, 200]
STEP_X = 30
STEP_Y = 50
LIMIT_X = 270
EDGE_X = 340
CARS_PER_LANE = 4

MAX_LIVES = 3
HIT_DISTANCE = 40
START_SPEED = 3
SPEED_UP = 0.8
MAX_SPEED = 12
CAR_COLORS = ["red", "orange", "gold", "deep sky blue",
              "medium purple", "hot pink", "white", "spring green"]

SCORE_FILE = "highscore.txt"
FONT_NAME = "맑은 고딕"


def load_best():
    try:
        with open(SCORE_FILE, "r", encoding="utf-8") as f:
            return int(f.read())
    except (FileNotFoundError, ValueError):
        return 0


def save_best(level):
    with open(SCORE_FILE, "w", encoding="utf-8") as f:
        f.write(str(level))


def draw_rect(pen, x1, y1, x2, y2, color):
    pen.penup()
    pen.goto(x1, y1)
    pen.color(color)
    pen.begin_fill()
    pen.goto(x2, y1)
    pen.goto(x2, y2)
    pen.goto(x1, y2)
    pen.goto(x1, y1)
    pen.end_fill()


def draw_road():
    pen = turtle.Turtle()
    pen.hideturtle()
    pen.speed(0)

    draw_rect(pen, -300, -300, 300, 300, "#3a3a3a")
    draw_rect(pen, -300, -300, 300, -225, "#6ab04c")
    draw_rect(pen, -300, 225, 300, 300, "#6ab04c")
    draw_rect(pen, -300, -25, 300, 25, "#95a5a6")

    pen.color("white")
    pen.pensize(2)
    for y in [-175, -125, -75, 75, 125, 175]:
        for x in range(-300, 300, 40):
            pen.penup()
            pen.goto(x, y)
            pen.pendown()
            pen.goto(x + 20, y)
    pen.penup()

    pen.color("yellow")
    pen.pensize(4)
    pen.goto(-300, 225)
    pen.pendown()
    pen.goto(300, 225)
    pen.penup()


class Player:
    def __init__(self):
        self.t = turtle.Turtle()
        self.t.shape("turtle")
        self.t.shapesize(1.4)
        self.t.penup()
        self.normal_color()
        self.go_start()

    def go_start(self):
        self.t.goto(0, START_Y)
        self.t.setheading(90)

    def move(self, dx, dy, heading):
        x = self.t.xcor() + dx
        y = self.t.ycor() + dy
        self.t.setheading(heading)
        if -LIMIT_X <= x <= LIMIT_X and START_Y <= y <= FINISH_Y:
            self.t.goto(x, y)

    def arrived(self):
        return self.t.ycor() >= FINISH_Y

    def flash(self, color):
        self.t.color(color)
        turtle.ontimer(self.normal_color, 400)

    def normal_color(self):
        self.t.color("dark green", "lime green")


class Car:
    def __init__(self):
        self.t = turtle.Turtle()
        self.t.hideturtle()
        self.t.shape("square")
        self.t.shapesize(1.6, 3)
        self.t.penup()
        self.direction = 1
        self.speed = 0
        self.active = False

    def place(self, x, y, direction, speed):
        self.t.color(random.choice(CAR_COLORS))
        self.t.goto(x, y)
        self.t.showturtle()
        self.direction = direction
        self.speed = speed
        self.active = True

    def hide(self):
        self.t.hideturtle()
        self.active = False

    def move(self):
        if not self.active:
            return
        x = self.t.xcor() + self.direction * self.speed
        if x > EDGE_X:
            x = x - EDGE_X * 2
        elif x < -EDGE_X:
            x = x + EDGE_X * 2
        self.t.setx(x)

    def hits(self, player):
        return self.active and self.t.distance(player.t) < HIT_DISTANCE


class Scoreboard:
    def __init__(self):
        self.best = load_best()
        self.pen = turtle.Turtle()
        self.pen.hideturtle()
        self.pen.penup()
        self.box = turtle.Turtle()
        self.box.hideturtle()
        self.box.penup()

    def show(self, level, lives):
        self.pen.clear()
        self.pen.color("white")
        self.pen.goto(-285, 262)
        self.pen.write(f"레벨 {level}", align="left", font=(FONT_NAME, 16, "bold"))
        self.pen.color("red")
        self.pen.goto(0, 262)
        hearts = "♥" * lives + "♡" * (MAX_LIVES - lives)
        self.pen.write(hearts, align="center", font=(FONT_NAME, 18, "bold"))
        self.pen.color("white")
        self.pen.goto(285, 262)
        self.pen.write(f"최고 레벨 {self.best}", align="right", font=(FONT_NAME, 16, "bold"))

    def update_best(self, level):
        if level > self.best:
            self.best = level
            save_best(level)

    def message(self, title, text):
        self.box.clear()
        draw_rect(self.box, -230, -55, 230, 55, "#1e272e")
        self.box.color("yellow")
        self.box.goto(0, 5)
        self.box.write(title, align="center", font=(FONT_NAME, 24, "bold"))
        self.box.color("white")
        self.box.goto(0, -35)
        self.box.write(text, align="center", font=(FONT_NAME, 14, "normal"))

    def clear_message(self):
        self.box.clear()


class Game:
    def __init__(self):
        self.screen = turtle.Screen()
        self.screen.setup(WIDTH, HEIGHT)
        self.screen.title("거북이 길 건너기")
        self.screen.bgcolor("#3a3a3a")
        self.screen.tracer(0)

        draw_road()
        self.player = Player()
        self.cars = []
        for i in range(len(LANES) * CARS_PER_LANE):
            self.cars.append(Car())
        self.board = Scoreboard()
        self.level = 1
        self.lives = MAX_LIVES
        self.state = "ready"

        self.make_cars()
        self.board.show(self.level, self.lives)
        self.board.message("거북이 길 건너기", "방향키로 움직이고 Space로 시작")

        self.screen.onkeypress(self.go_up, "Up")
        self.screen.onkeypress(self.go_up, "w")
        self.screen.onkeypress(self.go_down, "Down")
        self.screen.onkeypress(self.go_down, "s")
        self.screen.onkeypress(self.go_left, "Left")
        self.screen.onkeypress(self.go_left, "a")
        self.screen.onkeypress(self.go_right, "Right")
        self.screen.onkeypress(self.go_right, "d")
        self.screen.onkeypress(self.start, "space")
        self.screen.onkeypress(self.pause, "p")
        self.screen.onkeypress(self.quit, "Escape")
        self.screen.listen()

        self.play()

    def make_cars(self):
        speed = min(START_SPEED + (self.level - 1) * SPEED_UP, MAX_SPEED)
        count = min(2 + (self.level - 1) // 3, CARS_PER_LANE)
        gap = EDGE_X * 2 / count
        for lane in range(len(LANES)):
            y = LANES[lane]
            if y < 0:
                direction = 1
            else:
                direction = -1
            lane_speed = speed * random.uniform(0.7, 1.3)
            x = random.randint(-EDGE_X, -EDGE_X + int(gap))
            for i in range(CARS_PER_LANE):
                car = self.cars[lane * CARS_PER_LANE + i]
                if i < count:
                    car.place(x + i * gap, y, direction, lane_speed)
                else:
                    car.hide()

    def go_up(self):
        if self.state == "playing":
            self.player.move(0, STEP_Y, 90)

    def go_down(self):
        if self.state == "playing":
            self.player.move(0, -STEP_Y, 270)

    def go_left(self):
        if self.state == "playing":
            self.player.move(-STEP_X, 0, 180)

    def go_right(self):
        if self.state == "playing":
            self.player.move(STEP_X, 0, 0)

    def start(self):
        if self.state == "ready" or self.state == "over":
            self.level = 1
            self.lives = MAX_LIVES
            self.player.go_start()
            self.make_cars()
            self.board.clear_message()
            self.board.show(self.level, self.lives)
            self.state = "playing"

    def pause(self):
        if self.state == "playing":
            self.state = "paused"
            self.board.message("일시정지", "P를 누르면 계속")
        elif self.state == "paused":
            self.state = "playing"
            self.board.clear_message()

    def quit(self):
        self.state = "quit"
        self.screen.bye()

    def hide_message(self):
        if self.state == "playing":
            self.board.clear_message()

    def level_up(self):
        self.level += 1
        self.board.update_best(self.level)
        self.player.go_start()
        self.player.flash("gold")
        self.make_cars()
        self.board.show(self.level, self.lives)
        self.board.message(f"레벨 {self.level}!", "차가 더 빨라졌어요")
        self.screen.ontimer(self.hide_message, 900)

    def crash(self):
        self.lives -= 1
        self.player.flash("red")
        if self.lives == 0:
            self.state = "over"
            self.board.update_best(self.level)
            self.board.message("GAME OVER", f"레벨 {self.level} 도달! Space로 다시 시작")
        else:
            self.player.go_start()
            self.board.message("쾅!", f"남은 목숨 {self.lives}개")
            self.screen.ontimer(self.hide_message, 700)
        self.board.show(self.level, self.lives)

    def play(self):
        if self.state == "quit":
            return
        if self.state != "paused":
            for car in self.cars:
                car.move()
        if self.state == "playing":
            for car in self.cars:
                if car.hits(self.player):
                    self.crash()
                    break
            if self.player.arrived():
                self.level_up()
        self.screen.update()
        self.screen.ontimer(self.play, FRAME_MS)


game = Game()
turtle.done()
