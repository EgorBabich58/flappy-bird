# -*- coding: utf-8 -*-
"""
Flappy — отполированная казуальная аркада на Kivy.
Адаптивный полноэкранный рендер, частицы, тряска экрана, медали,
сохранение рекорда и выбор птицы.
"""

import os
import json
import math
import random

# --- Настройки окна на десктопе (на Android — fullscreen) ---
from kivy.utils import platform
if platform != 'android':
    from kivy.config import Config
    Config.set('graphics', 'width', '420')
    Config.set('graphics', 'height', '750')
    Config.set('input', 'mouse', 'mouse,multitouch_on_demand')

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

# ---------- ПУТИ И АССЕТЫ ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
SOUND_DIR = os.path.join(BASE_DIR, 'sound')
FONT_PATH = os.path.join(BASE_DIR, '04B_19.ttf')
HAS_FONT = os.path.exists(FONT_PATH)
SAVE_PATH = os.path.join(BASE_DIR, 'flappy_save.json')

# ---------- ЛОГИЧЕСКИЕ КОНСТАНТЫ ----------
GAME_W = 576          # логическая ширина
FLOOR_H = 124         # видимая высота пола (в логических px)
FLOOR_TILE_W = 672    # ширина текстуры пола после scale2x
FLOOR_TILE_H = 224

GRAVITY = 0.52
FLAP_VEL = 11.5
PIPE_SPEED = 4.8
PIPE_SPAWN_TIME = 1.35
PIPE_GAP = 310
PIPE_W = 104
PIPE_CAP_H = 56
# В pipe-green.png (52x320) шапка занимает верхние ~28px:
V_SHAFT = 1.0 - (28.0 / 320.0)

BIRD_X = 150
BIRD_W = 68
BIRD_H = 48
BIRD_HIT_W = 50
BIRD_HIT_H = 34

SKY_COLOR = (78 / 255.0, 192 / 255.0, 202 / 255.0, 1.0)
SKY_LIGHT = (112 / 255.0, 214 / 255.0, 222 / 255.0, 1.0)


def load_tex(filename):
    """Загружает текстуру с nearest-фильтром (чёткий пиксель-арт)."""
    path = os.path.join(ASSETS_DIR, filename)
    tex = CoreImage(path).texture
    tex.mag_filter = 'nearest'
    tex.min_filter = 'nearest'
    return tex


def load_sound(filename, volume=0.45):
    """Безопасно загружает звук (не падает, если аудио недоступно)."""
    path = os.path.join(SOUND_DIR, filename)
    if not os.path.exists(path):
        return None
    try:
        snd = SoundLoader.load(path)
        if snd:
            snd.volume = volume
        return snd
    except Exception:
        return None


class Particle:
    __slots__ = ('x', 'y', 'vx', 'vy', 'life', 'max_life', 'size', 'color', 'grav', 'kind')

    def __init__(self, x, y, vx, vy, life, size, color, grav=0.15, kind='rect'):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.size = size
        self.color = color
        self.grav = grav
        self.kind = kind


class GameWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)

        # Текстуры
        self.bg_tex = load_tex('background-day.png')
        self.base_tex = load_tex('base.png')
        self.pipe_tex = load_tex('pipe-green.png')
        self.message_tex = load_tex('message.png')
        self.gameover_tex = load_tex('gameover.png')

        # Доступные птицы (blue / red / yellow)
        self.bird_sets = []
        for color in ('bluebird', 'redbird', 'yellowbird'):
            p_down = os.path.join(ASSETS_DIR, f'{color}-downflap.png')
            p_mid = os.path.join(ASSETS_DIR, f'{color}-midflap.png')
            p_up = os.path.join(ASSETS_DIR, f'{color}-upflap.png')
            if os.path.exists(p_down) and os.path.exists(p_mid) and os.path.exists(p_up):
                self.bird_sets.append({
                    'name': color,
                    'frames': [
                        load_tex(f'{color}-downflap.png'),
                        load_tex(f'{color}-midflap.png'),
                        load_tex(f'{color}-upflap.png'),
                    ],
                })
        if not self.bird_sets:
            # fallback, если вообще нет картинок птиц
            raise RuntimeError('Не найдены текстуры птиц в assets/')

        # Звуки
        self.flap_snd = load_sound('sfx_wing.wav', 0.4)
        self.death_snd = load_sound('sfx_hit.wav', 0.5)
        self.score_snd = load_sound('sfx_point.wav', 0.45)

        # Сохранение
        self.high_score = 0
        self.bird_idx = 0
        self._load_save()

        # Состояние
        self.state = 'menu'   # menu | playing | game_over
        self.time = 0.0
        self.over_t = 0.0
        self.bird_vy = 0.0
        self.bird_y = 600.0
        self.bird_index = 0
        self.bird_anim_t = 0.0
        self.score = 0
        self.old_high = self.high_score
        self.pipes = []
        self.pipe_spawn_t = 0.0
        self.floor_x = 0.0
        self.cloud_x = 0.0
        self.particles = []
        self.shake_t = 0.0
        self.shake_mag = 0.0
        self.flash_a = 0.0
        self.score_pop = 0.0

        # Геометрия экрана (обновляется в _redraw)
        self.W = GAME_W
        self.H = 1024.0
        self.scale = 1.0

        self._reset_round()

        Clock.schedule_interval(self.update, 1.0 / 60.0)
        Window.bind(on_touch_down=self._on_touch)
        Window.bind(on_resize=self._on_resize)

    # ---------- СОХРАНЕНИЕ ----------
    def _load_save(self):
        try:
            if os.path.exists(SAVE_PATH):
                with open(SAVE_PATH, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.high_score = int(data.get('high_score', 0))
                self.bird_idx = int(data.get('bird_idx', 0)) % len(self.bird_sets)
        except Exception:
            self.high_score = 0
            self.bird_idx = 0

    def _save(self):
        try:
            with open(SAVE_PATH, 'w', encoding='utf-8') as f:
                json.dump({'high_score': self.high_score, 'bird_idx': self.bird_idx}, f)
        except Exception:
            pass

    # ---------- ЖИЗНЕННЫЙ ЦИКЛ ----------
    def _on_resize(self, *args):
        self._redraw()

    def _reset_round(self):
        self.bird_y = self.H * 0.52
        self.bird_vy = 0.0
        self.score = 0
        self.pipes.clear()
        self.pipe_spawn_t = 0.0
        self.particles.clear()
        self.shake_t = 0.0
        self.shake_mag = 0.0
        self.flash_a = 0.0
        self.score_pop = 0.0
        self.old_high = self.high_score

    def _start_game(self):
        self.state = 'playing'
        self._reset_round()
        self.bird_y = self.H * 0.52
        self.bird_vy = 0.0
        self._flap()

    def _flap(self):
        self.bird_vy = FLAP_VEL
        if self.flap_snd:
            self.flap_snd.play()
        # облачко/пыль при взмахе
        for _ in range(3):
            self.particles.append(Particle(
                self.BIRD_X() - 20, self.bird_y - 6,
                vx=random.uniform(-2.5, -0.5),
                vy=random.uniform(-1.2, 0.4),
                life=random.uniform(0.25, 0.45),
                size=random.uniform(6, 12),
                color=(1, 1, 1, 0.65),
                grav=0.05,
            ))

    def BIRD_X(self):
        return min(self.W * 0.28, 170.0)

    # ---------- ТАЧИ ----------
    def _on_touch(self, window, touch):
        if getattr(touch, 'is_mouse_scrolling', False):
            return False

        scale = self.scale if self.scale > 0 else 1.0
        lx = touch.x / scale
        ly = touch.y / scale

        if self.state == 'menu':
            # Проверка тапа по иконкам выбора птицы
            if len(self.bird_sets) > 1:
                n = len(self.bird_sets)
                spacing = 92
                total_w = (n - 1) * spacing
                start_x = self.W / 2 - total_w / 2
                icon_y = FLOOR_H + 68
                for i in range(n):
                    ix = start_x + i * spacing
                    if abs(lx - ix) < 38 and abs(ly - icon_y) < 38:
                        self.bird_idx = i
                        self._save()
                        self.bird_index = 0
                        self._redraw()
                        return True

            self._start_game()
            return True

        if self.state == 'playing':
            self._flap()
            return True

        if self.state == 'game_over':
            if self.over_t > 0.55:
                self._start_game()
            return True

        return False

    # ---------- ЛОГИКА ----------
    def update(self, dt):
        # Защита от больших скачков dt (например, после сворачивания)
        dt = min(dt, 0.05)
        step = dt * 60.0
        self.time += dt

        # Анимация крыльев
        self.bird_anim_t += dt
        speed_anim = 0.13 if self.state == 'playing' else 0.18
        if self.bird_anim_t >= speed_anim:
            self.bird_anim_t = 0.0
            self.bird_index = (self.bird_index + 1) % 3

        # Скролл пола и облаков
        self.floor_x = (self.floor_x - 2.2 * step) % FLOOR_TILE_W
        self.cloud_x = (self.cloud_x - 0.35 * step) % (self.W + 240.0)

        # Частицы
        alive = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.x += p.vx * step
                p.y += p.vy * step
                p.vy -= p.grav * step
                alive.append(p)
        self.particles = alive

        # Таймеры эффектов
        if self.shake_t > 0:
            self.shake_t = max(0.0, self.shake_t - dt)
        if self.flash_a > 0:
            self.flash_a = max(0.0, self.flash_a - dt * 2.8)
        if self.score_pop > 0:
            self.score_pop = max(0.0, self.score_pop - dt * 3.5)

        if self.state == 'menu':
            # Птица плавно покачивается
            self.bird_y = self.H * 0.52 + math.sin(self.time * 4.5) * 14.0
            self.bird_vy = -2.0 * math.cos(self.time * 4.5)

        elif self.state == 'playing':
            self.over_t = 0.0
            self.bird_vy -= GRAVITY * step
            self.bird_y += self.bird_vy * step

            # Спавн труб
            self.pipe_spawn_t += dt
            if self.pipe_spawn_t >= PIPE_SPAWN_TIME:
                self.pipe_spawn_t = 0.0
                min_c = FLOOR_H + PIPE_GAP / 2 + 85
                max_c = max(min_c + 40, self.H - PIPE_GAP / 2 - 85)
                gap_center = random.uniform(min_c, max_c)
                self.pipes.append([self.W + 70.0, gap_center, False])

            # Движение труб
            for p in self.pipes:
                p[0] -= PIPE_SPEED * step
            self.pipes = [p for p in self.pipes if p[0] + PIPE_W > -20]

            # Очки за пройденную трубу
            bx = self.BIRD_X()
            for p in self.pipes:
                if not p[2] and p[0] + PIPE_W / 2 < bx:
                    p[2] = True
                    self.score += 1
                    self.score_pop = 1.0
                    if self.score_snd:
                        self.score_snd.play()
                    # золотые искры
                    for _ in range(7):
                        self.particles.append(Particle(
                            bx + random.uniform(-15, 25),
                            self.bird_y + random.uniform(-20, 25),
                            vx=random.uniform(-3, 4),
                            vy=random.uniform(-2, 5),
                            life=random.uniform(0.3, 0.55),
                            size=random.uniform(5, 10),
                            color=(1.0, 0.88, 0.25, 1.0),
                            grav=0.12,
                        ))

            # Коллизии
            if self._check_collision():
                self._die()

        elif self.state == 'game_over':
            self.over_t += dt
            # Падение птицы на пол после смерти
            if self.bird_y > FLOOR_H + 22:
                self.bird_vy -= GRAVITY * step
                self.bird_y += self.bird_vy * step
                if self.bird_y <= FLOOR_H + 22:
                    self.bird_y = FLOOR_H + 22
                    self.bird_vy = 0.0

        self._redraw()

    def _check_collision(self):
        bx = self.BIRD_X()
        bx1 = bx - BIRD_HIT_W / 2
        bx2 = bx + BIRD_HIT_W / 2
        by1 = self.bird_y - BIRD_HIT_H / 2
        by2 = self.bird_y + BIRD_HIT_H / 2

        # Пол и верх неба
        if by1 <= FLOOR_H:
            return True
        if by2 >= self.H + 130:
            return True

        for p in self.pipes:
            px, gap_c, _ = p
            px1 = px - PIPE_W / 2 + 4
            px2 = px + PIPE_W / 2 - 4
            if bx2 > px1 and bx1 < px2:
                gap_bottom = gap_c - PIPE_GAP / 2
                gap_top = gap_c + PIPE_GAP / 2
                if by1 < gap_bottom or by2 > gap_top:
                    return True
        return False

    def _die(self):
        self.state = 'game_over'
        self.over_t = 0.0
        self.shake_t = 0.32
        self.shake_mag = 16.0
        self.flash_a = 0.65

        if self.death_snd:
            self.death_snd.play()

        # Перья при смерти
        bx = self.BIRD_X()
        for _ in range(16):
            self.particles.append(Particle(
                bx + random.uniform(-12, 12),
                self.bird_y + random.uniform(-10, 10),
                vx=random.uniform(-6, 6),
                vy=random.uniform(1, 8),
                life=random.uniform(0.45, 0.9),
                size=random.uniform(5, 11),
                color=random.choice([
                    (1, 1, 1, 1),
                    (0.55, 0.82, 0.98, 1),
                    (1.0, 0.85, 0.25, 1),
                ]),
                grav=0.22,
            ))

        if self.score > self.high_score:
            self.high_score = self.score
            self._save()

    # ---------- ТЕКСТ ----------
    def _draw_text(self, text, x, y, size=40, color=(1, 1, 1, 1),
                   align='center', scale_mult=1.0, shadow=True):
        fs = max(10, int(round(size * scale_mult)))
        kwargs = dict(
            text=str(text),
            font_size=fs,
            halign=align,
            outline_width=max(2, int(round(fs * 0.09))),
            outline_color=(0, 0, 0, 1),
        )
        if HAS_FONT:
            kwargs['font_name'] = FONT_PATH
        else:
            kwargs['bold'] = True

        try:
            lbl = CoreLabel(**kwargs)
            lbl.refresh()
        except Exception:
            lbl = CoreLabel(text=str(text), font_size=fs)
            lbl.refresh()

        tex = lbl.texture
        w, h = tex.width, tex.height
        if align == 'center':
            px = x - w / 2.0
        elif align == 'right':
            px = x - w
        else:
            px = x
        py = y - h / 2.0

        if shadow:
            Color(0, 0, 0, 0.45)
            Rectangle(texture=tex, pos=(px + 2, py - 3), size=(w, h))

        Color(*color)
        Rectangle(texture=tex, pos=(px, py), size=(w, h))

    # ---------- ОТРИСОВКА ТРУБ ----------
    def _draw_pipe(self, px, gap_center):
        gap_bottom = gap_center - PIPE_GAP / 2
        gap_top = gap_center + PIPE_GAP / 2
        left = px - PIPE_W / 2

        # ----- Нижняя труба -----
        cap_bottom = gap_bottom - PIPE_CAP_H
        # Ствол (от пола до шапки), растягивается по вертикали через UV
        if cap_bottom > FLOOR_H:
            Rectangle(
                texture=self.pipe_tex,
                pos=(left, FLOOR_H),
                size=(PIPE_W, cap_bottom - FLOOR_H),
                tex_coords=(0.0, 0.0, 1.0, 0.0, 1.0, V_SHAFT, 0.0, V_SHAFT),
            )
        # Шапка (верхняя часть текстуры)
        Rectangle(
            texture=self.pipe_tex,
            pos=(left, cap_bottom),
            size=(PIPE_W, PIPE_CAP_H),
            tex_coords=(0.0, V_SHAFT, 1.0, V_SHAFT, 1.0, 1.0, 0.0, 1.0),
        )

        # ----- Верхняя труба (перевёрнута) -----
        cap_top = gap_top + PIPE_CAP_H
        # Шапка (перевёрнутая по V)
        Rectangle(
            texture=self.pipe_tex,
            pos=(left, gap_top),
            size=(PIPE_W, PIPE_CAP_H),
            tex_coords=(0.0, 1.0, 1.0, 1.0, 1.0, V_SHAFT, 0.0, V_SHAFT),
        )
        # Ствол до верха экрана
        top_y = self.H + 60.0
        if top_y > cap_top:
            Rectangle(
                texture=self.pipe_tex,
                pos=(left, cap_top),
                size=(PIPE_W, top_y - cap_top),
                tex_coords=(0.0, 0.0, 1.0, 0.0, 1.0, V_SHAFT, 0.0, V_SHAFT),
            )

    # ---------- ОТРИСОВКА МЕДАЛИ ----------
    def _draw_medal(self, cx, cy, score):
        if score >= 40:
            col = (0.90, 0.90, 0.92, 1.0)
            rim = (0.65, 0.68, 0.72, 1.0)
            label = 'PLAT'
        elif score >= 30:
            col = (1.0, 0.84, 0.0, 1.0)
            rim = (0.80, 0.60, 0.0, 1.0)
            label = 'GOLD'
        elif score >= 20:
            col = (0.78, 0.80, 0.82, 1.0)
            rim = (0.55, 0.58, 0.62, 1.0)
            label = 'SILVER'
        elif score >= 10:
            col = (0.85, 0.55, 0.25, 1.0)
            rim = (0.58, 0.34, 0.12, 1.0)
            label = 'BRONZE'
        else:
            col = (0.25, 0.28, 0.30, 0.8)
            rim = (0.18, 0.20, 0.22, 0.8)
            label = ''

        # Лента сверху/снизу
        Color(0.85, 0.25, 0.25, 0.9)
        Rectangle(pos=(cx - 10, cy + 36), size=(8, 34))
        Rectangle(pos=(cx + 2, cy + 36), size=(8, 34))

        # Круг медали
        Color(*rim)
        Rectangle(pos=(cx - 34, cy - 34), size=(68, 68))
        Color(*col)
        Rectangle(pos=(cx - 28, cy - 28), size=(56, 56))
        # Блик
        Color(1, 1, 1, 0.45 if score >= 10 else 0.15)
        Rectangle(pos=(cx - 22, cy + 6), size=(18, 14))
        Rectangle(pos=(cx - 16, cy - 2), size=(8, 8))

        if label:
            self._draw_text(label, cx, cy - 12, size=14,
                            color=(0.15, 0.1, 0.05, 1), shadow=False)

    # ---------- ГЛАВНАЯ ОТРИСОВКА ----------
    def _redraw(self):
        w, h = Window.size
        if w <= 0 or h <= 0:
            return

        # Адаптивный cover-масштаб под любой экран
        if w / h <= GAME_W / 1024.0:
            scale = w / float(GAME_W)
            W = float(GAME_W)
            H = h / scale
        else:
            scale = h / 1024.0
            H = 1024.0
            W = w / scale

        self.W = W
        self.H = H
        self.scale = scale

        # Ограничиваем птицу, если H изменилась
        if self.state == 'menu':
            self.bird_y = H * 0.52 + math.sin(self.time * 4.5) * 14.0

        self.canvas.clear()
        with self.canvas:
            # Тряска экрана
            sx = sy = 0.0
            if self.shake_t > 0 and self.shake_mag > 0:
                k = (self.shake_t / 0.32) * self.shake_mag
                sx = random.uniform(-k, k)
                sy = random.uniform(-k, k)

            PushMatrix()
            Translate(sx, sy)
            Scale(scale, scale, 1.0)

            # 1. Небо (фон на весь экран)
            Color(*SKY_COLOR)
            Rectangle(pos=(0, 0), size=(W, H))

            # Лёгкий градиент/полоса вверху для глубины
            Color(*SKY_LIGHT)
            Rectangle(pos=(0, max(1024.0, H - 260.0)), size=(W, 260.0))

            # 2. Облака (параллакс)
            for i in range(4):
                cx = ((self.cloud_x + i * 210.0) % (W + 240.0)) - 120.0
                cy = H - 170.0 - (i % 2) * 95.0 - (i * 37.0 % 50.0)
                Color(1, 1, 1, 0.55)
                # пиксельное облако из прямоугольников
                Rectangle(pos=(cx, cy), size=(64, 16))
                Rectangle(pos=(cx + 12, cy + 12), size=(36, 16))
                Rectangle(pos=(cx - 10, cy - 8), size=(82, 10))

            # 3. Основной фон (город/кусты прижат к полу)
            bg_x = (W - GAME_W) / 2.0
            Rectangle(texture=self.bg_tex, pos=(bg_x, 0), size=(GAME_W, 1024.0))

            # 4. Трубы
            for p in self.pipes:
                self._draw_pipe(p[0], p[1])

            # 5. Пол (две плитки для бесшовного скролла)
            # base.png scale2x = 672x224, видимая часть сверху 124px
            floor_y = FLOOR_H - FLOOR_TILE_H  # -100
            tiles = int(W // FLOOR_TILE_W) + 2
            for i in range(-1, tiles):
                fx = self.floor_x + i * FLOOR_TILE_W
                Rectangle(
                    texture=self.base_tex,
                    pos=(fx, floor_y),
                    size=(FLOOR_TILE_W, FLOOR_TILE_H),
                )

            # 6. Птица
            bird_frames = self.bird_sets[self.bird_idx]['frames']
            bird_tex = bird_frames[self.bird_index]
            angle = max(-85.0, min(28.0, self.bird_vy * 4.2))
            bx = self.BIRD_X()
            PushMatrix()
            Translate(bx, self.bird_y)
            Rotate(angle=angle, axis=(0, 0, 1))
            Rectangle(
                texture=bird_tex,
                pos=(-BIRD_W / 2, -BIRD_H / 2),
                size=(BIRD_W, BIRD_H),
            )
            PopMatrix()

            # 7. Частицы
            for p in self.particles:
                alpha = max(0.0, min(1.0, p.life / p.max_life))
                r, g, b, a = p.color
                Color(r, g, b, a * alpha)
                s = p.size
                Rectangle(pos=(p.x - s / 2, p.y - s / 2), size=(s, s))

            # 8. UI в зависимости от состояния
            if self.state == 'menu':
                mw, mh = 184 * 2, 267 * 2
                Rectangle(
                    texture=self.message_tex,
                    pos=((W - mw) / 2.0, H * 0.52 + 40),
                    size=(mw, mh),
                )
                # Подсказка
                pulse = 0.5 + 0.5 * math.sin(self.time * 4.0)
                self._draw_text('TAP TO START', W / 2.0, FLOOR_H + 145,
                                size=26, color=(1, 1, 1, 0.6 + 0.4 * pulse))

                # Выбор птицы
                if len(self.bird_sets) > 1:
                    n = len(self.bird_sets)
                    spacing = 92
                    total_w = (n - 1) * spacing
                    start_x = W / 2.0 - total_w / 2.0
                    icon_y = FLOOR_H + 68
                    Color(0, 0, 0, 0.25)
                    Rectangle(pos=(start_x - 42, icon_y - 36),
                              size=(total_w + 84, 72))
                    for i, bset in enumerate(self.bird_sets):
                        ix = start_x + i * spacing
                        if i == self.bird_idx:
                            Color(1.0, 0.86, 0.22, 1.0)
                            Rectangle(pos=(ix - 34, icon_y - 34), size=(68, 68))
                            Color(0.18, 0.25, 0.28, 1.0)
                            Rectangle(pos=(ix - 29, icon_y - 29), size=(58, 58))
                        Color(1, 1, 1, 1)
                        Rectangle(
                            texture=bset['frames'][1],
                            pos=(ix - 28, icon_y - 20),
                            size=(56, 40),
                        )

            elif self.state == 'playing':
                # Счёт с анимацией "поп"
                pop = 1.0 + 0.35 * math.sin(self.score_pop * math.pi)
                self._draw_text(str(self.score), W / 2.0, H - 130,
                                size=68, scale_mult=pop)

            elif self.state == 'game_over':
                # Затемнение
                Color(0, 0, 0, 0.42)
                Rectangle(pos=(0, 0), size=(W, H))

                # Заголовок Game Over
                gw, gh = 192 * 2, 42 * 2
                gy = H * 0.67
                Rectangle(
                    texture=self.gameover_tex,
                    pos=((W - gw) / 2.0, gy),
                    size=(gw, gh),
                )

                # Панель результатов
                pw, ph = 390.0, 300.0
                px = W / 2.0 - pw / 2.0
                py = gy - ph - 18.0

                Color(0.16, 0.28, 0.30, 0.92)
                Rectangle(pos=(px - 6, py - 6), size=(pw + 12, ph + 12))
                Color(0.92, 0.80, 0.36, 1.0)
                Rectangle(pos=(px, py), size=(pw, ph))
                Color(0.25, 0.40, 0.42, 0.96)
                Rectangle(pos=(px + 8, py + 8), size=(pw - 16, ph - 16))

                # Медаль слева
                self._draw_medal(px + 88, py + ph / 2.0 - 4, self.score)

                # Очки справа
                self._draw_text('SCORE', px + 290, py + ph - 70,
                                size=20, color=(1.0, 0.90, 0.45, 1))
                self._draw_text(str(self.score), px + 290, py + ph - 120,
                                size=46)

                self._draw_text('BEST', px + 290, py + ph - 175,
                                size=20, color=(1.0, 0.90, 0.45, 1))
                self._draw_text(str(self.high_score), px + 290, py + ph - 222,
                                size=42)

                # NEW BEST!
                if self.score > self.old_high and self.score > 0:
                    pulse = 0.5 + 0.5 * math.sin(self.time * 8.0)
                    Color(1.0, 0.25, 0.25, 0.85 * pulse)
                    Rectangle(pos=(px + pw - 120, py + ph - 24), size=(96, 32))
                    self._draw_text('NEW BEST!', px + pw - 72, py + ph - 8,
                                    size=18, color=(1, 1, 1, 1), shadow=False)

                # Подсказка рестарта
                if self.over_t > 0.55:
                    pulse = 0.55 + 0.45 * math.sin(self.time * 5.0)
                    self._draw_text('TAP TO RESTART', W / 2.0, py - 55,
                                    size=26, color=(1, 1, 1, pulse))

            PopMatrix()

            # Вспышка при смерти (поверх всего, в экранных координатах)
            if self.flash_a > 0:
                Color(1, 0.25, 0.2, self.flash_a * 0.55)
                Rectangle(pos=(0, 0), size=(w, h))


class FlappyApp(App):
    def build(self):
        if platform == 'android':
            Window.fullscreen = 'auto'
        Window.clearcolor = SKY_COLOR
        self.title = 'Flappy'
        self.game = GameWidget()
        return self.game

    def on_pause(self):
        # На Android ставим паузу, чтобы птица не умирала в фоне
        return True

    def on_resume(self):
        pass


if __name__ == '__main__':
    FlappyApp().run()
