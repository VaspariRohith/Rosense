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
        ttk.Label(self, text='Productivity mode shortcuts · scroll for all controls',
                  style='CardMuted.TLabel', font=(font, 9)).pack(anchor='w', pady=(4, 10))

        viewport = ttk.Frame(self, style='Card.TFrame')
        viewport.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(viewport, bg=PANEL, highlightthickness=0,
                                width=round(320*scale), height=round(510*scale), takefocus=True)
        scrollbar = ttk.Scrollbar(viewport, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y', padx=(7, 0))
        self.canvas.pack(side='left', fill='both', expand=True)
        self.content = ttk.Frame(self.canvas, style='Card.TFrame')
        window = self.canvas.create_window(0, 0, anchor='nw', window=self.content)
        self.content.bind('<Configure>', lambda event:
                          self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda event:
                         self.canvas.itemconfigure(window, width=event.width))

        switch_title = 'Switch apps' if sys.platform == 'darwin' else 'Switch apps / windows'
        self.row('CREATE', switch_title,
                 'Small button left of the touchpad. Tap: previous app. Hold: cycle; release: select.')

        self.section('FACE BUTTONS')
        faces = ttk.Frame(self.content, style='Card.TFrame')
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

        self.section('VOICE & APPS')
        for key, title, detail in (
                ('R2', app.dictation_title, app.dictation_hint),
                ('L2 ×2', 'Desktop command', 'Double-tap L2, wait for Listening, speak. Press L2 once to finish.'),
                ('L1', 'Open / focus ChatGPT', None),
                ('R1', 'Open / focus Claude', None),
                ('L3', 'Cancel / stop', 'Cancel command or capture. Request ChatGPT Stop when available.'),
                ('R3', 'Screenshot region', 'Press; wait for crosshair. R3: first corner. R3 again: finish.')):
            self.row(key, title, detail)

        self.section('D-PAD')
        mac = sys.platform == 'darwin'
        explorer = 'Finder' if mac else 'File Explorer'
        for direction, action in (('up', 'Browser'), ('down', 'Outlook'),
                                  ('left', explorer), ('right', 'Minimize / Quit' if mac else 'Minimize / Close')):
            detail = (('1 press: minimize · 3 quick presses: quit app' if mac else
                       '1 press: minimize · 3 quick presses: close window')
                      if direction == 'right' else None)
            self.row('D-pad '+direction, action, detail, icon='dpad_'+direction)

        self.section('STICKS & TOUCHPAD')
        for key, title, detail in (
                ('LEFT STICK', 'Scroll in any direction', 'Up / down or left / right. Diagonal: both axes. Tilt farther for faster scrolling.'),
                ('RIGHT STICK', 'Move pointer', 'Also positions screenshot corners.'),
                ('TOUCHPAD', 'Point / click / drag', 'One finger: move. Tap or click: left-click. Hold click and move: drag.'),
                ('2 FINGERS', 'Right-click / scroll / zoom', 'Tap or click: right-click. Move together: scroll. Spread / pinch: zoom.')):
            self.row(key, title, detail)
        ttk.Label(self.content, text='PS, Options, mute and Edge Fn/paddles have no RoSense mapping.',
                  style='CardMuted.TLabel', font=(font, 9),
                  wraplength=round(320*scale)).pack(anchor='w', pady=(8, 0))

        # Bind only this guide, leaving the Preferences pane and desktop wheel alone.
        def bind_wheel(widget):
            widget.bind('<MouseWheel>', self.scroll, add='+')
            for child in widget.winfo_children():
                bind_wheel(child)
        bind_wheel(self.canvas)
        self.canvas.bind('<Prior>', lambda event: self.canvas.yview_scroll(-1, 'pages'))
        self.canvas.bind('<Next>', lambda event: self.canvas.yview_scroll(1, 'pages'))

    def scroll(self, event):
        if event.delta:
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
        return 'break'

    def section(self, text):
        ttk.Label(self.content, text=text, style='CardMuted.TLabel',
                  font=(self.font, 8, 'bold')).pack(anchor='w', pady=(10, 6))

    def icon(self, parent, button, size=34):
        photo = ImageTk.PhotoImage(button_artwork(button, round(size*self.scale)), master=self)
        self.icons.append(photo)
        return tk.Label(parent, image=photo, bg=PANEL, borderwidth=0, highlightthickness=0)

    def row(self, key, title, detail, icon=None):
        row = ttk.Frame(self.content, style='Card.TFrame')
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
        title_label = ttk.Label(title_parent, **args, style='Card.TLabel',
                                font=(self.font, 10, 'bold'), wraplength=self.wrap)
        title_label.pack(**({'side': 'left'} if icon else {'anchor': 'w'}))
        detail_label = None
        if detail is not None:
            args = {'textvariable': detail} if isinstance(detail, tk.Variable) else {'text': detail}
            detail_label = ttk.Label(info, **args, style='CardMuted.TLabel',
                                     font=(self.font, 9), wraplength=self.wrap)
            detail_label.pack(anchor='w')
        def fit_labels(event):
            width = max(100, event.width - 4)
            title_label.configure(wraplength=max(80, width - (100 if icon else 0)))
            if detail_label is not None:
                detail_label.configure(wraplength=width)
        info.bind('<Configure>', fit_labels)
