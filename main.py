import random

# --- ВАЖНО: задаём размер окна ДО создания окна Kivy ---
from kivy.utils import platform
if platform != 'android':
    from kivy.config import Config
    Config.set('graphics', 'width', '345')
    Config.set('graphics', 'height', '614')

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (
    Rectangle, Color, PushMatrix, PopMatrix, Translate, Rotate, Scale
)
from kivy.clock import Clock
from kivy.core.audio import SoundLoader

GAME_W = 576
GAME_H = 1024

GRAVITY = 0.49
FLAP_STRENGTH = -12
PIPE_SPEED = 5
PIPE_SPAWN_INTERVAL = 1.2
BIRD_ANIM_INTERVAL = 0.2
BIRD_X = 100
BIRD_START_Y = 512
PIPE_HEIGHT = 640
PIPE_WIDTH = 104
PIPE_HEIGHT_OPTIONS = [400, 600, 800]
FLOOR_HEIGHT = 124


class GameWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)

        self.bg_tex = CoreImage('assets/background-day.png').texture
        self.base_tex = CoreImage('assets/base.png').texture
        self.bird_tex = [
            CoreImage('assets/bluebird-downflap.png').texture,
            CoreImage('assets/bluebird-midflap.png').texture,
            CoreImage('assets/bluebird-upflap.png').texture,
        ]
        self.pipe_tex = CoreImage('assets/pipe-green.png').texture
        self.message_tex = CoreImage('assets/message.png').texture
        self.gameover_tex = CoreImage('assets/gameover.png').texture

        self.flap_sound = SoundLoader.load('sound/sfx_wing.wav')
        self.death_sound = SoundLoader.load('sound/sfx_hit.wav')
        self.score_sound = SoundLoader.load('sound/sfx_point.wav')

        self.state = 'menu'
        self.high_score = 0
        self.bird_index = 0
        self.bird_anim_t = 0
        self.floor_x = 0
        self._reset_round()

        Clock.schedule_interval(self.update, 1 / 60)
        Window.bind(on_touch_down=self._on_touch)
        Window.bind(on_resize=self._on_window_resize)

    def _on_window_resize(self, *args):
        self._redraw()

    def _reset_round(self):
        self.bird_y = BIRD_START_Y
        self.bird_vel = 0
        self.score = 0
        self.pipes = []
        self.pipe_spawn_t = 0
        self.can_score = True

    def _on_touch(self, window, touch):
        if self.state == 'menu':
            self.state = 'playing'
            self._reset_round()
            self._flap()
        elif self.state == 'playing':
            self._flap()
        elif self.state == 'game_over':
            self.state = 'playing'
            self._reset_round()
            self._flap()
        return True

    def _flap(self):
        self.bird_vel = FLAP_STRENGTH
        if self.flap_sound:
            self.flap_sound.play()

    def update(self, dt):
        self.bird_anim_t += dt
        if self.bird_anim_t >= BIRD_ANIM_INTERVAL:
            self.bird_anim_t = 0
            self.bird_index = (self.bird_index + 1) % 3

        self.floor_x -= 1
        if self.floor_x <= -GAME_W:
            self.floor_x = 0

        if self.state == 'playing':
            self.bird_vel += GRAVITY
            self.bird_y += self.bird_vel

            self.pipe_spawn_t += dt
            if self.pipe_spawn_t >= PIPE_SPAWN_INTERVAL:
                self.pipe_spawn_t = 0
                gap_y = random.choice(PIPE_HEIGHT_OPTIONS)
                self.pipes.append([GAME_W + 50, gap_y, False])

            for p in self.pipes:
                p[0] -= PIPE_SPEED
            self.pipes = [p for p in self.pipes if p[0] + PIPE_WIDTH > 0]

            for p in self.pipes:
                if 95 < p[0] < 105 and not p[2] and self.can_score:
                    self.score += 1
                    self.can_score = False
                    if self.score_sound:
                        self.score_sound.play()
                if p[0] < 0:
                    self.can_score = True

            if self._check_collision():
                self.state = 'game_over'
                if self.death_sound:
                    self.death_sound.play()
                if self.score > self.high_score:
                    self.high_score = self.score

        self._redraw()

    def _check_collision(self):
        bird_w, bird_h = 68, 48
        bird_left = BIRD_X - bird_w / 2
        bird_right = BIRD_X + bird_w / 2
        bird_top = self.bird_y - bird_h / 2
        bird_bottom = self.bird_y + bird_h / 2

        if bird_top < -100 or bird_bottom > 900:
            return True

        for p in self.pipes:
            px, gap_y = p[0], p[1]
            pipe_left = px - PIPE_WIDTH / 2
            pipe_right = px + PIPE_WIDTH / 2
            if bird_right > pipe_left and bird_left < pipe_right:
                if bird_bottom > gap_y:
                    return True
                if bird_top < gap_y - 300:
                    return True
        return False

    def _draw_text(self, text, cy_from_top, size=40):
        lbl = CoreLabel(text=text, font_size=size, halign='center')
        lbl.refresh()
        tex = lbl.texture
        kivy_cy = GAME_H - cy_from_top
        Rectangle(
            texture=tex,
            pos=((GAME_W - tex.width) / 2, kivy_cy - tex.height / 2),
            size=tex.size,
        )

    def _redraw(self):
        w, h = Window.size
        if w <= 0 or h <= 0:
            return

        self.canvas.clear()
        with self.canvas:
            Color(1, 1, 1, 1)

            scale = min(w / GAME_W, h / GAME_H)
            offset_x = (w - GAME_W * scale) / 2
            offset_y = (h - GAME_H * scale) / 2

            PushMatrix()
            Translate(offset_x, offset_y)
            Scale(scale, scale, 1)

            Rectangle(texture=self.bg_tex, pos=(0, 0), size=(GAME_W, GAME_H))

            for p in self.pipes:
                px, gap_y = p[0], p[1]

                Rectangle(
                    texture=self.pipe_tex,
                    pos=(px - PIPE_WIDTH / 2, GAME_H - gap_y - PIPE_HEIGHT),
                    size=(PIPE_WIDTH, PIPE_HEIGHT),
                )

                top_kivy_bottom = GAME_H - (gap_y - 300)
                top_cy = top_kivy_bottom + PIPE_HEIGHT / 2
                PushMatrix()
                Translate(px, top_cy)
                Scale(1, -1, 1)
                Rectangle(
                    texture=self.pipe_tex,
                    pos=(-PIPE_WIDTH / 2, -PIPE_HEIGHT / 2),
                    size=(PIPE_WIDTH, PIPE_HEIGHT),
                )
                PopMatrix()

            Rectangle(
                texture=self.base_tex,
                pos=(self.floor_x, 0),
                size=(GAME_W, FLOOR_HEIGHT),
            )
            Rectangle(
                texture=self.base_tex,
                pos=(self.floor_x + GAME_W, 0),
                size=(GAME_W, FLOOR_HEIGHT),
            )

            bird_tex = self.bird_tex[self.bird_index]
            bird_cy = GAME_H - self.bird_y
            angle = -self.bird_vel * 3
            PushMatrix()
            Translate(BIRD_X, bird_cy)
            Rotate(angle=angle, axis=(0, 0, 1))
            Rectangle(
                texture=bird_tex,
                pos=(-34, -24),
                size=(68, 48),
            )
            PopMatrix()

            if self.state == 'menu':
                mw, mh = 184 * 2, 267 * 2
                Rectangle(
                    texture=self.message_tex,
                    pos=((GAME_W - mw) / 2, (GAME_H - mh) / 2),
                    size=(mw, mh),
                )
            elif self.state == 'playing':
                self._draw_text(str(int(self.score)), 100, size=60)
            elif self.state == 'game_over':
                gw, gh = 192 * 2, 42 * 2
                Rectangle(
                    texture=self.gameover_tex,
                    pos=((GAME_W - gw) / 2, GAME_H / 2 + 100),
                    size=(gw, gh),
                )
                self._draw_text(f'Score: {int(self.score)}', 200, size=40)
                self._draw_text(
                    f'High score: {int(self.high_score)}',
                    GAME_H - 100, size=40,
                )

            PopMatrix()


class FlappyApp(App):
    def build(self):
        Window.clearcolor = (0, 0, 0, 1)
        return GameWidget()

    def on_start(self):
        print("Window.size after start:", Window.size)


if __name__ == '__main__':
    FlappyApp().run()
