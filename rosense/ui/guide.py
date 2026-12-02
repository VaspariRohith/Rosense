"""Readable controller legend with consistent, font-independent button artwork."""
import sys
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from rosense.controller.visual import FACE_COLORS

PANEL = '#19252f'
INSET = '#111e28'
LINE = '#30434f'
MUTED = '#9caebc'
ACCENT = '#79e4c1'


def button_artwork(button, size=36):
    """Draw at 4x resolution; every face symbol uses the same circular cap."""
    image = Image.new('RGBA', (144, 144))
    draw = ImageDraw.Draw(image)

    def points(values):
        return [(x*4, y*4) for x, y in values]

    if button in FACE_COLORS:
        draw.ellipse((8, 8, 136, 136), fill=INSET, outline=LINE, width=4)
        color = FACE_COLORS[button]
        if button == 'cross':
            for ends in (((11, 11), (25, 25)), ((25, 11), (11, 25))):
                draw.line(points(ends), fill=color, width=10)
        elif button == 'circle':
            draw.ellipse((40, 40, 104, 104), outline=color, width=9)
        elif button == 'square':
            draw.rectangle((41, 41, 103, 103), outline=color, width=9)
        else:
            draw.line(points(((18, 9), (27, 25), (9, 25), (18, 9))),
                      fill=color, width=9, joint='curve')
    else:
        selected = button.removeprefix('dpad_')
        # Four real D-pad arms; highlight just the direction named in the row.
        arm = ((14, 3), (22, 3), (22, 12), (18, 16), (14, 12))
        arrow = ((16, 8), (18, 6), (20, 8))
        def rotated(vertices, turns):
            result = []
            for x, y in vertices:
                x, y = x-18, y-18
                for _ in range(turns):
                    x, y = -y, x
                result.append((x+18, y+18))
            return points(result)
        for turns, direction in enumerate(('up', 'right', 'down', 'left')):
            active = direction == selected
            draw.polygon(rotated(arm, turns), fill=ACCENT if active else LINE)
            draw.line(rotated(arrow, turns), fill=INSET if active else MUTED, width=4)
        draw.ellipse((64, 64, 80, 80), fill=INSET)
    return image.resize((size, size), Image.Resampling.LANCZOS)


class ShortcutGuide(ttk.Frame):
    def __init__(self, parent, app, font, scale):
        super().__init__(parent, style='Card.TFrame', padding=(20, 18))
        self.icons = []  # Keep native Tk image references alive.
        self.scale = scale
        self.font = font
        self.wrap = round(252*scale)
        ttk.Label(self, text='At your fingertips', style='Section.TLabel').pack(anchor='w')

        self.section('FACE BUTTONS')
        faces = ttk.Frame(self, style='Card.TFrame')
        faces.pack(fill='x')
        faces.columnconfigure((0, 1), weight=1, uniform='face_actions')
        for index, (button, action, name) in enumerate((
                ('cross', 'Enter', 'Cross'), ('circle', 'Backspace', 'Circle'),
                ('square', 'Copy', 'Square'), ('triangle', 'Paste', 'Triangle'))):
            tile = ttk.Frame(faces, style='Card.TFrame')
            tile.grid(row=index//2, column=index % 2, sticky='w', pady=(0, 7), padx=(0, 12))
            self.icon(tile, button).pack(side='left', padx=(0, 9))
            info = ttk.Frame(tile, style='Card.TFrame')
            info.pack(side='left')
            ttk.Label(info, text=action, style='Card.TLabel',
                      font=(font, 10, 'bold')).pack(anchor='w')
            ttk.Label(info, text=name, style='CardMuted.TLabel',
                      font=(font, 9)).pack(anchor='w')

        ttk.Frame(self, style='Card.TFrame', height=8).pack()
        for key, title, detail in (
                ('R2', app.dictation_title, app.dictation_hint),
                ('L2 ×2', 'Desktop command', 'Double-tap to speak. Press once to finish.'),
                ('CREATE', 'Switch apps', 'Small left button. Hold to cycle; release to select.'),
                ('L1 / R1', 'ChatGPT / Claude', 'Open or focus your AI apps.'),
                ('L3 / R3', 'Cancel / Screenshot', 'R3 opens capture; press again for each corner.')):
            self.row(key, title, detail)

        self.section('D-PAD')
        explorer = 'Finder' if sys.platform == 'darwin' else 'File Explorer'
        for direction, action in (('up', 'Browser'), ('down', 'Outlook'),
                                  ('left', explorer), ('right', 'Minimize / Close')):
            detail = ('1 press: minimize  ·  3 quick presses: close'
                      if direction == 'right' else None)
            self.row('D-pad '+direction, action, detail, icon='dpad_'+direction)

    def section(self, text):
        ttk.Label(self, text=text, style='CardMuted.TLabel',
                  font=(self.font, 8, 'bold')).pack(anchor='w', pady=(10, 6))

    def icon(self, parent, button, size=34):
        photo = ImageTk.PhotoImage(button_artwork(button, round(size*self.scale)), master=self)
        self.icons.append(photo)
        return tk.Label(parent, image=photo, bg=PANEL, borderwidth=0, highlightthickness=0)

    def row(self, key, title, detail, icon=None):
        row = ttk.Frame(self, style='Card.TFrame')
        row.pack(fill='x', pady=(0, 6))
        badge = ttk.Frame(row, style='Card.TFrame', width=round((36 if icon else 76)*self.scale))
        badge.pack(side='left', anchor='n', padx=(0, 10))
        # Fix the key column independently of font glyph metrics.
        badge.pack_propagate(False)
        badge.configure(height=round((30 if icon else 28)*self.scale))
        if icon:
            self.icon(badge, icon, size=30).pack(anchor='center')
        else:
            tk.Label(badge, text=key, bg=INSET, fg=ACCENT, pady=5,
                     font=(self.font, 9, 'bold')).pack(fill='x')
        info = ttk.Frame(row, style='Card.TFrame')
        info.pack(side='left', fill='x', expand=True)
        title_parent = info
        if icon:
            title_parent = ttk.Frame(info, style='Card.TFrame')
            title_parent.pack(anchor='w')
            ttk.Label(title_parent, text=key, style='CardMuted.TLabel',
                      font=(self.font, 9)).pack(side='left', padx=(0, 10))
        args = {'textvariable': title} if isinstance(title, tk.Variable) else {'text': title}
        ttk.Label(title_parent, **args, style='Card.TLabel', font=(self.font, 10, 'bold'),
                  wraplength=self.wrap).pack(**({'side': 'left'} if icon else {'anchor': 'w'}))
        if detail is not None:
            args = {'textvariable': detail} if isinstance(detail, tk.Variable) else {'text': detail}
            ttk.Label(info, **args, style='CardMuted.TLabel', font=(self.font, 9),
                      wraplength=self.wrap).pack(anchor='w')
