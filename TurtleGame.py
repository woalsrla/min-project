# 거북이 길 건너기 게임
# 방향키로 거북이를 움직여서 차를 피하고 맨 위 노란 선까지 가면 레벨업
# 차에 3번 부딪히면 게임 오버, 스페이스바를 누르면 다시 시작

import turtle
import random

screen = turtle.Screen()
screen.setup(600, 600)
screen.title("거북이 길 건너기")
screen.bgcolor("#3a3a3a")
screen.tracer(0)

FONT = "맑은 고딕"
lanes = [-200, -150, -100, -50, 50, 100, 150, 200]
colors = ["red", "orange", "gold", "deep sky blue", "medium purple", "hot pink", "white", "spring green"]

level = 1
lives = 3
state = "ready"


def load_best():
    try:
        f = open("highscore.txt", "r")
        n = int(f.read())
        f.close()
    except:
        n = 0
    return n


def save_best(n):
    f = open("highscore.txt", "w")
    f.write(str(n))
    f.close()


best = load_best()


def draw_box(t, x, y, w, h, color):
    t.goto(x, y)
    t.setheading(0)
    t.color(color)
    t.begin_fill()
    for i in range(2):
        t.forward(w)
        t.left(90)
        t.forward(h)
        t.left(90)
    t.end_fill()


pen = turtle.Turtle()
pen.hideturtle()
pen.penup()
draw_box(pen, -300, -300, 600, 75, "#6ab04c")
draw_box(pen, -300, 225, 600, 75, "#6ab04c")
draw_box(pen, -300, -25, 600, 50, "#95a5a6")

pen.color("white")
pen.pensize(2)
for y in [-175, -125, -75, 75, 125, 175]:
    for x in range(-300, 300, 40):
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

player = turtle.Turtle()
player.shape("turtle")
player.shapesize(1.4)
player.color("dark green", "lime green")
player.penup()


def reset_player():
    player.goto(0, -250)
    player.setheading(90)


reset_player()


class Car:
    def __init__(self, x, y, direction, speed):
        self.t = turtle.Turtle()
        self.t.shape("square")
        self.t.shapesize(1.6, 3)
        self.t.color(random.choice(colors))
        self.t.penup()
        self.t.goto(x, y)
        self.direction = direction
        self.base_speed = speed
        self.speed = speed

    def move(self):
        x = self.t.xcor() + self.speed * self.direction
        if x > 340:
            x = -340
        if x < -340:
            x = 340
        self.t.setx(x)


cars = []
for y in lanes:
    if y < 0:
        direction = 1
    else:
        direction = -1
    speed = random.uniform(2, 4)
    x = random.randint(-340, 0)
    cars.append(Car(x, y, direction, speed))
    cars.append(Car(x + 340, y, direction, speed))

score_pen = turtle.Turtle()
score_pen.hideturtle()
score_pen.penup()

msg_pen = turtle.Turtle()
msg_pen.hideturtle()
msg_pen.penup()


def show_score():
    score_pen.clear()
    score_pen.color("white")
    score_pen.goto(-285, 262)
    score_pen.write("레벨 " + str(level), align="left", font=(FONT, 16, "bold"))
    score_pen.goto(285, 262)
    score_pen.write("최고 레벨 " + str(best), align="right", font=(FONT, 16, "bold"))
    score_pen.color("red")
    score_pen.goto(0, 262)
    score_pen.write("♥" * lives + "♡" * (3 - lives), align="center", font=(FONT, 18, "bold"))


def show_message(title, text):
    msg_pen.clear()
    draw_box(msg_pen, -230, -55, 460, 110, "#1e272e")
    msg_pen.color("yellow")
    msg_pen.goto(0, 5)
    msg_pen.write(title, align="center", font=(FONT, 24, "bold"))
    msg_pen.color("white")
    msg_pen.goto(0, -35)
    msg_pen.write(text, align="center", font=(FONT, 14, "normal"))


def move(dx, dy, heading):
    if state != "play":
        return
    x = player.xcor() + dx
    y = player.ycor() + dy
    player.setheading(heading)
    if -270 <= x <= 270 and -250 <= y <= 250:
        player.goto(x, y)


def go_up():
    move(0, 50, 90)


def go_down():
    move(0, -50, 270)


def go_left():
    move(-30, 0, 180)


def go_right():
    move(30, 0, 0)


def start():
    global level, lives, state
    if state == "play":
        return
    level = 1
    lives = 3
    state = "play"
    for car in cars:
        car.speed = car.base_speed
    reset_player()
    msg_pen.clear()
    show_score()


def game_loop():
    global level, lives, state, best
    for car in cars:
        car.move()
        if state == "play" and player.distance(car.t) < 40:
            lives = lives - 1
            show_score()
            if lives == 0:
                state = "over"
                show_message("GAME OVER", "레벨 " + str(level) + " 도달! Space로 다시 시작")
            else:
                reset_player()

    if state == "play" and player.ycor() >= 250:
        level = level + 1
        if level > best:
            best = level
            save_best(best)
        for car in cars:
            car.speed = car.base_speed + (level - 1) * 0.8
        reset_player()
        show_score()

    screen.update()
    screen.ontimer(game_loop, 30)


show_score()
show_message("거북이 길 건너기", "방향키로 움직이고 Space로 시작")

screen.onkeypress(go_up, "Up")
screen.onkeypress(go_down, "Down")
screen.onkeypress(go_left, "Left")
screen.onkeypress(go_right, "Right")
screen.onkeypress(start, "space")
screen.listen()

game_loop()
turtle.done()
