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
import sys
import tkinter
import turtle
from pathlib import Path

# ------------------------------------------------------------------ 설정 ---
WIDTH, HEIGHT = 600, 600
HALF_W, HALF_H = WIDTH // 2, HEIGHT // 2
TICK_MS = 30                          # 게임 루프 간격 (약 33fps)

# 도로 구성 (y 좌표)
START_Y, FINISH_Y = -250, 250         # 출발 위치, 도착선 위치
ROAD_BOTTOM, ROAD_TOP = -225, 225     # 도로 아래/위 끝
MEDIAN = 25                           # 중앙 안전지대 (-25 ~ 25)
LANE_HEIGHT = 50
LANE_YS = [-200, -150, -100, -50, 50, 100, 150, 200]   # 차선 중심 y

# 거북이
PLAYER_STEP_X = 30
PLAYER_STEP_Y = LANE_HEIGHT           # 한 번 누르면 한 차선 이동
PLAYER_LIMIT_X = HALF_W - 30
PLAYER_HALF = 12                      # 충돌 판정용 거북이 반폭
START_LIVES = 3

# 자동차
CAR_HALF_LEN = 30                     # 길이 60px
CAR_COLORS = ["red", "orange", "gold", "deep sky blue",
              "medium purple", "hot pink", "white", "spring green"]
BASE_SPEED = 3.0                      # 레벨 1 기본 속도 (px / tick)
SPEED_PER_LEVEL = 0.8
MAX_SPEED = 12.0
BASE_SPAWN_CHANCE = 0.012             # 차선마다 매 tick 새 차가 나올 확률
SPAWN_PER_LEVEL = 0.003
MAX_SPAWN_CHANCE = 0.035
MIN_GAP = 140                         # 같은 차선 차 사이 최소 간격
CAR_POOL_SIZE = 48                    # 미리 만들어 두고 재사용할 차 수

HIGHSCORE_FILE = Path(__file__).with_name("highscore.txt")

if sys.platform.startswith("win"):
    FONT_NAME = "Malgun Gothic"
elif sys.platform == "darwin":
    FONT_NAME = "AppleGothic"
else:
    FONT_NAME = "NanumGothic"


def font(size, weight="bold"):
    return (FONT_NAME, size, weight)


# ------------------------------------------------------------- 최고 기록 ---
def load_best():
    try:
        return int(HIGHSCORE_FILE.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def save_best(level):
    try:
        HIGHSCORE_FILE.write_text(str(level), encoding="utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------- 배경 ---
def draw_rect(pen, x1, y1, x2, y2, color):
    pen.penup()
    pen.goto(x1, y1)
    pen.color(color)
    pen.begin_fill()
    for x, y in ((x2, y1), (x2, y2), (x1, y2), (x1, y1)):
        pen.goto(x, y)
    pen.end_fill()


def draw_background():
    pen = turtle.Turtle(visible=False)
    pen.speed(0)

    draw_rect(pen, -HALF_W, -HALF_H, HALF_W, HALF_H, "#3a3a3a")         # 도로
    draw_rect(pen, -HALF_W, -HALF_H, HALF_W, ROAD_BOTTOM, "#6ab04c")    # 출발 잔디
    draw_rect(pen, -HALF_W, ROAD_TOP, HALF_W, HALF_H, "#6ab04c")        # 도착 잔디
    draw_rect(pen, -HALF_W, -MEDIAN, HALF_W, MEDIAN, "#95a5a6")         # 중앙 안전지대

    # 차선 점선
    pen.color("white")
    pen.pensize(2)
    for y in (-175, -125, -75, 75, 125, 175):
        x = -HALF_W
        while x < HALF_W:
            pen.penup()
            pen.goto(x, y)
            pen.pendown()
            pen.goto(x + 20, y)
            x += 40
    pen.penup()

    # 도착선
    pen.color("yellow")
    pen.pensize(4)
    pen.goto(-HALF_W, ROAD_TOP)
    pen.pendown()
    pen.goto(HALF_W, ROAD_TOP)
    pen.penup()


# -------------------------------------------------------------- 거북이 ---
class Player(turtle.Turtle):
    BODY_COLOR = ("dark green", "lime green")

    def __init__(self):
        super().__init__(shape="turtle")
        self.penup()
        self.shapesize(1.4)
        self.color(*self.BODY_COLOR)
        self.go_to_start()

    def go_to_start(self):
        self.goto(0, START_Y)
        self.setheading(90)

    def step(self, dx, dy, heading):
        x = max(-PLAYER_LIMIT_X, min(PLAYER_LIMIT_X, self.xcor() + dx))
        y = max(START_Y, min(FINISH_Y, self.ycor() + dy))
        self.setheading(heading)
        self.goto(x, y)

    def reached_finish(self):
        return self.ycor() >= FINISH_Y

    def flash(self, screen, color="red", ms=400):
        self.color(color)
        screen.ontimer(lambda: self.color(*self.BODY_COLOR), ms)


# -------------------------------------------------------------- 자동차 ---
class Traffic:
    """차선별 자동차 생성, 이동, 충돌 판정을 맡습니다."""

    def __init__(self):
        self.cars = []                # 화면에 있는 차
        self.pool = [self._make_car() for _ in range(CAR_POOL_SIZE)]
        self.lanes = {}               # 차선 y -> (방향, 속도 배율)
        self.level = 1

    @staticmethod
    def _make_car():
        car = turtle.Turtle(shape="square", visible=False)
        car.penup()
        car.shapesize(stretch_wid=1.6, stretch_len=CAR_HALF_LEN / 10)
        car.lane_y = None
        return car

    # 레벨이 오를수록 빨라지고 많아짐
    def base_speed(self):
        return min(MAX_SPEED, BASE_SPEED + (self.level - 1) * SPEED_PER_LEVEL)

    def spawn_chance(self):
        return min(MAX_SPAWN_CHANCE,
                   BASE_SPAWN_CHANCE + (self.level - 1) * SPAWN_PER_LEVEL)

    def start_level(self, level):
        """차를 모두 치우고 새 레벨에 맞게 도로를 다시 채웁니다."""
        self.level = level
        for car in self.cars:
            self._recycle(car)
        self.cars.clear()

        density = min(0.8, 0.35 + level * 0.05)
        for y in LANE_YS:
            direction = 1 if y < 0 else -1          # 아래쪽은 →, 위쪽은 ←
            self.lanes[y] = (direction, random.uniform(0.7, 1.3))
            x = -HALF_W + random.randint(0, 150)
            while x < HALF_W:
                if random.random() < density:
                    self._spawn(y, x)
                x += random.randint(MIN_GAP + 40, MIN_GAP + 200)

    def _spawn(self, y, x=None):
        direction, _ = self.lanes[y]
        if x is None:   # 화면 바깥 가장자리에서 등장
            x = -(HALF_W + CAR_HALF_LEN) if direction > 0 else HALF_W + CAR_HALF_LEN
        car = self.pool.pop() if self.pool else self._make_car()
        car.color(random.choice(CAR_COLORS))
        car.goto(x, y)
        car.lane_y = y
        car.showturtle()
        self.cars.append(car)

    def _recycle(self, car):
        car.hideturtle()
        car.lane_y = None
        self.pool.append(car)

    def _lane_has_room(self, y):
        direction, _ = self.lanes[y]
        spawn_x = -(HALF_W + CAR_HALF_LEN) if direction > 0 else HALF_W + CAR_HALF_LEN
        return all(abs(car.xcor() - spawn_x) >= MIN_GAP
                   for car in self.cars if car.lane_y == y)

    def move(self):
        speed = self.base_speed()
        edge = HALF_W + CAR_HALF_LEN + 10
        still_on_screen = []
        for car in self.cars:
            direction, factor = self.lanes[car.lane_y]
            car.setx(car.xcor() + direction * speed * factor)
            if abs(car.xcor()) > edge:
                self._recycle(car)
            else:
                still_on_screen.append(car)
        self.cars = still_on_screen

        chance = self.spawn_chance()
        for y in LANE_YS:
            if random.random() < chance and self._lane_has_room(y):
                self._spawn(y)

    def hits(self, player):
        px, py = player.xcor(), player.ycor()
        for car in self.cars:
            if (abs(car.ycor() - py) < LANE_HEIGHT / 2
                    and abs(car.xcor() - px) < CAR_HALF_LEN + PLAYER_HALF):
                return True
        return False


# --------------------------------------------------------------- 화면 글자 ---
class Hud:
    """위쪽 상태 표시줄과 가운데 안내 메시지를 그립니다."""

    def __init__(self):
        self.status = turtle.Turtle(visible=False)
        self.status.penup()
        self.box = turtle.Turtle(visible=False)
        self.box.penup()
        self._message_id = 0

    def show_status(self, level, lives, best):
        s = self.status
        s.clear()
        y = HALF_H - 38
        s.color("white")
        s.goto(-HALF_W + 15, y)
        s.write(f"레벨 {level}", align="left", font=font(16))
        s.color("red")
        s.goto(0, y)
        s.write("♥" * lives + "♡" * (START_LIVES - lives), align="center", font=font(18))
        s.color("white")
        s.goto(HALF_W - 15, y)
        s.write(f"최고 레벨 {best}", align="right", font=font(16))

    def show_message(self, title, *lines, ms=None):
        """가운데 상자에 메시지를 띄웁니다. ms 를 주면 그 시간 뒤 자동으로 지웁니다."""
        self._message_id += 1
        b = self.box
        b.clear()
        height = 70 + 34 * len(lines)
        top = height / 2
        draw_rect(b, -210, -top, 210, top, "#1e272e")
        b.color("yellow")
        b.goto(0, top - 50)
        b.write(title, align="center", font=font(24))
        b.color("white")
        for i, line in enumerate(lines):
            b.goto(0, top - 85 - i * 34)
            b.write(line, align="center", font=font(14, "normal"))
        if ms is not None:
            my_id = self._message_id
            turtle.Screen().ontimer(lambda: self._clear_if(my_id), ms)

    def _clear_if(self, message_id):
        if message_id == self._message_id:   # 그 사이 새 메시지가 떴으면 지우지 않음
            self.clear_message()

    def clear_message(self):
        self._message_id += 1
        self.box.clear()


# ---------------------------------------------------------------- 게임 ---
class Game:
    def __init__(self):
        self.screen = turtle.Screen()
        self.screen.setup(WIDTH, HEIGHT)
        self.screen.title("거북이 길 건너기")
        self.screen.bgcolor("#3a3a3a")
        self.screen.tracer(0)               # 직접 update() 해서 깜빡임 없이 그리기

        draw_background()
        self.traffic = Traffic()            # 차를 먼저 만들어야 거북이·글자보다 아래에 그려짐
        self.player = Player()
        self.hud = Hud()

        self.best = load_best()
        self.level = 1
        self.lives = START_LIVES
        self.state = "ready"                # ready / playing / paused / over
        self.running = True

        self._bind_keys()
        self.traffic.start_level(self.level)
        self.hud.show_status(self.level, self.lives, self.best)
        self.hud.show_message("거북이 길 건너기",
                              "방향키(또는 WASD)로 움직여요",
                              "Space 를 눌러 시작!")
        self.screen.update()
        self._tick()

    # ---- 키 입력
    def _bind_keys(self):
        moves = {
            ("Up", "w", "W"): (0, PLAYER_STEP_Y, 90),
            ("Down", "s", "S"): (0, -PLAYER_STEP_Y, 270),
            ("Left", "a", "A"): (-PLAYER_STEP_X, 0, 180),
            ("Right", "d", "D"): (PLAYER_STEP_X, 0, 0),
        }
        for keys, (dx, dy, heading) in moves.items():
            for key in keys:
                self.screen.onkeypress(
                    lambda dx=dx, dy=dy, h=heading: self._move(dx, dy, h), key)
        self.screen.onkeypress(self._on_space, "space")
        self.screen.onkeypress(self._toggle_pause, "p")
        self.screen.onkeypress(self._toggle_pause, "P")
        self.screen.onkeypress(self.quit, "Escape")
        self.screen.listen()

    def _move(self, dx, dy, heading):
        if self.state == "playing":
            self.player.step(dx, dy, heading)

    def _on_space(self):
        if self.state in ("ready", "over"):
            self.new_game()

    def _toggle_pause(self):
        if self.state == "playing":
            self.state = "paused"
            self.hud.show_message("일시정지", "P 를 누르면 계속합니다")
        elif self.state == "paused":
            self.state = "playing"
            self.hud.clear_message()

    # ---- 게임 진행
    def new_game(self):
        self.level = 1
        self.lives = START_LIVES
        self.player.go_to_start()
        self.traffic.start_level(self.level)
        self.state = "playing"
        self.hud.clear_message()
        self.hud.show_status(self.level, self.lives, self.best)

    def _level_up(self):
        self.level += 1
        if self.level > self.best:
            self.best = self.level
            save_best(self.best)
        self.player.go_to_start()
        self.player.flash(self.screen, color="gold")
        self.traffic.start_level(self.level)
        self.hud.show_status(self.level, self.lives, self.best)
        self.hud.show_message(f"레벨 {self.level}!", "차가 더 빨라졌어요", ms=900)

    def _crash(self):
        self.lives -= 1
        self.player.flash(self.screen)
        if self.lives <= 0:
            self._game_over()
        else:
            self.player.go_to_start()
            self.hud.show_message("쾅!", f"남은 목숨 {self.lives}", ms=700)
        self.hud.show_status(self.level, self.lives, self.best)

    def _game_over(self):
        self.state = "over"
        if self.level > self.best:
            self.best = self.level
            save_best(self.best)
        self.hud.show_message("GAME OVER",
                              f"레벨 {self.level} 까지 왔어요",
                              "Space 를 누르면 다시 시작")

    # ---- 메인 루프 (ontimer 로 TICK_MS 마다 반복)
    def _tick(self):
        if not self.running:
            return
        try:
            if self.state != "paused":
                self.traffic.move()
            if self.state == "playing":
                if self.traffic.hits(self.player):
                    self._crash()
                elif self.player.reached_finish():
                    self._level_up()
            self.screen.update()
            self.screen.ontimer(self._tick, TICK_MS)
        except (turtle.Terminator, tkinter.TclError):
            self.running = False             # 창이 닫힘

    def quit(self):
        self.running = False
        self.screen.bye()


def main():
    Game()
    try:
        turtle.mainloop()
    except (turtle.Terminator, tkinter.TclError):
        pass


if __name__ == "__main__":
    main()
