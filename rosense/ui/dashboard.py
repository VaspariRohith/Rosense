"""Native dashboard and live controller illustration. No input injection here."""
from rosense.paths import ASSETS

import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from rosense.controller.artwork import (FINISHES, MODELS, CACHE, finishes_for,
                            load_photo, selected_finish, save_finish)
from rosense.controller.visual import FACE_COLORS, PhotoControllerRenderer, VisualState, stick_offset
from rosense.ui.dictation import DictationPreferences
from rosense.ui.guide import ShortcutGuide

BG = '#101820'
PANEL = '#19252f'
INSET = '#111e28'
TEXT = '#edf3f5'
MUTED = '#9caebc'
ACCENT = '#79e4c1'
AMBER = '#f2c879'
LINE = '#30434f'


class ControllerView(tk.Canvas):
    """Scalable vector controller with highlights driven by existing snapshots."""
    def __init__(self, parent):
        super().__init__(parent, bg=PANEL, highlightthickness=0, width=490, height=310)
        self.frame = None
        self.visual_state = VisualState()
        self.model = 'dualsense'
        self.finish = selected_finish()
        self.photo = load_photo(self.finish)
        self.bind('<Configure>', self.draw)

    def set_finish(self, finish):
        self.finish = finish
        self.model = FINISHES[finish]['model']
        self.photo = load_photo(finish)
        self.draw()

    def draw(self, event=None):
        self.delete('all')
        width, height = self.winfo_width(), self.winfo_height()
        scale = min(width / 520, height / 330)
        ox, oy = (width - 520 * scale) / 2, (height - 330 * scale) / 2

        def points(values):
            return [v * scale + (ox if i % 2 == 0 else oy) for i, v in enumerate(values)]

        def oval(coords, **kw):
            return self.create_oval(*points(coords), **kw)

        def rect(coords, **kw):
            return self.create_rectangle(*points(coords), **kw)

        def label(x, y, text, color=MUTED, size=10):
            # Negative font sizes are pixels, keeping text aligned with vector geometry.
            return self.create_text(*points((x, y)), text=text, fill=color,
                                    font=('Helvetica', -max(9, round(size * scale)), 'bold'))

        self._points = points
        self._scale = scale
        if self.photo is not None:
            self.draw_photo(scale, points)
            return
        oval((72, 272, 448, 306), fill=INSET, outline='')
        for x, name in ((113, 'l2'), (345, 'r2')):
            rect((x, 38, x + 62, 66), fill=LINE, outline='', tags=name)
            label(x + 31, 25, 'L2 / COMMAND' if name == 'l2' else 'R2 / DICTATE', size=10)
        for x, name in ((102, 'l1'), (342, 'r1')):
            rect((x, 68, x + 76, 83), fill='#6c8190', outline='', tags=name)
            item = label(x+38, 75, name.upper(), TEXT, 9)
            self.addtag_withtag(name+'_symbol', item)
        body = (109, 81, 182, 72, 260, 83, 338, 72, 411, 81,
                436, 120, 466, 237, 462, 278, 433, 289, 404, 267,
                357, 219, 163, 219, 116, 267, 87, 289, 58, 278,
                54, 237, 84, 120)
        shell = FINISHES[self.finish]['shell']
        trim = '#adb0c1' if self.finish == 'Chroma Pearl' else '#263846'
        self.create_polygon(*points(body), smooth=True, splinesteps=24,
                            fill=shell, outline='#8b9ba5', width=2)
        self.create_polygon(*points((184, 167, 260, 180, 336, 167, 353, 216,
                                     319, 242, 201, 242, 167, 216)),
                            smooth=True, fill=trim, outline='')
        self.create_polygon(*points((196, 92, 324, 92, 316, 155, 204, 155)),
                            smooth=True, fill='#435765', outline='', tags='click')
        label(260, 120, 'TOUCHPAD', '#dce8ec', 11)
        label(260, 139, 'point / tap / scroll', '#b8cbd5', 9)
        # Directional pad arms light independently.
        for name, coords in [('up', (124, 108, 142, 136)),
                             ('down', (124, 146, 142, 174)),
                             ('left', (100, 132, 128, 150)),
                             ('right', (138, 132, 166, 150))]:
            rect(coords, fill='#2d404d', outline='', tags=name)
        oval((123, 131, 143, 151), fill='#2d404d', outline='')
        for name, x, y, symbol, color in [('triangle', 387, 114, '\u25b3', '#7cd9c2'),
                                         ('square', 359, 142, '\u25a1', '#e4a0cf'),
                                         ('circle', 415, 142, '\u25cb', '#edaa99'),
                                         ('cross', 387, 170, '\u00d7', '#9fc8ee')]:
            oval((x - 13, y - 13, x + 13, y + 13), fill='#2d404d', outline='', tags=name)
            item = label(x, y, symbol, color, 21)
            self.addtag_withtag(name+'_symbol', item)
        for x, name in ((201, 'l3'), (319, 'r3')):
            oval((x - 30, 177, x + 30, 237), fill='#111e28', outline='#6c8190', width=2)
            oval((x - 22, 185, x + 22, 229), fill='#435765', outline='', tags=name)
        oval((254, 173, 266, 185), fill=ACCENT, outline='')
        if self.model == 'edge':
            for x in (201, 319):
                rect((x-12, 238, x+12, 249), fill='#617582', outline='')
            label(260, 283, 'EDGE', size=10)
        label(189, 263, 'SCROLL', size=10)
        label(331, 263, 'POINTER', size=10)
        label(260, 309, 'LIVE INPUT', '#6f8c9d', 9)
        self.update_frame(self.frame)

    def draw_photo(self, scale, points):
        from PIL import ImageTk
        self.renderer = PhotoControllerRenderer(self.photo, (490*scale, 290*scale),
                                                FINISHES[self.finish]['layout'],
                                                FINISHES[self.finish].get('geometry'))
        photo = self.renderer.render(self.frame)
        self.tk_photo = ImageTk.PhotoImage(photo, master=self)
        self._display_image = photo
        cx, cy = points((260, 178))
        self.create_image(cx, cy, image=self.tk_photo)
        self.photo_box = (cx - photo.width / 2, cy - photo.height / 2, photo.width, photo.height)
        self.update_frame(self.frame)

    def update_photo_frame(self, frame):
        self.delete('motion')
        photo = self.renderer.render(frame)
        if photo is not self._display_image:
            self.tk_photo.paste(photo)
            self._display_image = photo
        if frame is None:
            return
        x, y, w, h = self.photo_box
        for _, px, py in frame.fingers:
            dx,dy = self.renderer.touch_point(px,py)
            cx,cy = x+dx,y+dy
            radius = max(3, 4*self._scale)
            self.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                             fill=ACCENT, outline='', tags='motion')

    def update_frame(self, frame):
        self.frame = frame
        if not hasattr(self, '_points'):
            return
        if self.photo is not None:
            self.update_photo_frame(frame)
            return
        for name in ('l1', 'r1', 'l2', 'r2', 'up', 'down', 'left', 'right',
                     'square', 'triangle', 'circle', 'cross', 'l3', 'r3', 'click'):
            default = ('#435765' if name in ('l3', 'r3', 'click') else
                       '#6c8190' if name in ('l1', 'r1') else
                       LINE if name in ('l2', 'r2') else '#2d404d')
            value = getattr(frame, name, False) if frame else False
            pressed = value > .15 if name in ('l2', 'r2') else bool(value)
            self.itemconfigure(name, fill=ACCENT if pressed else default)
        self.delete('motion')
        for name, x, y in (('triangle',387,114),('square',359,142),
                            ('circle',415,142),('cross',387,170)):
            pressed = bool(frame and getattr(frame,name))
            radius, drop = (11.5, 2) if pressed else (13, 0)
            self.coords(name, *self._points((x-radius,y-radius+drop,x+radius,y+radius+drop)))
            self.itemconfigure(name, fill=FACE_COLORS[name] if pressed else '#2d404d',
                               outline='#152632' if pressed else '', width=2)
            self.coords(name+'_symbol', *self._points((x,y+drop)))
            self.itemconfigure(name+'_symbol', fill=TEXT if pressed else FACE_COLORS[name])
        for name, x in (('l1',102),('r1',342)):
            pressed = bool(frame and getattr(frame,name))
            self.coords(name, *self._points((x,68+(3 if pressed else 0),x+76,83)))
            self.coords(name+'_symbol', *self._points((x+38,75+(2 if pressed else 0))))
            self.itemconfigure(name+'_symbol', fill=BG if pressed else TEXT)
        for name, x, dx, dy in (('l3',201,getattr(frame,'left_x',0),getattr(frame,'left_y',0)),
                                ('r3',319,getattr(frame,'right_x',0),getattr(frame,'right_y',0))):
            ox, oy = stick_offset(dx,dy,14)
            pressed = bool(frame and getattr(frame,name))
            radius = 20 if pressed else 22
            cy = 207+oy+(2 if pressed else 0)
            self.coords(name, *self._points((x+ox-radius,cy-radius,x+ox+radius,cy+radius)))
        if frame:
            for _, x, y in frame.fingers:
                cx, cy = 204 + x * 112, 97 + y * 50
                self.create_oval(*self._points((cx - 4, cy - 4, cx + 4, cy + 4)),
                                 fill=ACCENT, outline='', tags='motion')


def build_interface(app):
    root = app.root
    root.configure(bg=BG)
    font = 'Helvetica Neue' if sys.platform == 'darwin' else 'Segoe UI'
    dpi_scale = float(root.tk.call('tk', 'scaling')) / (96 / 72)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', font=(font, 10), background=BG, foreground=TEXT)
    style.configure('TFrame', background=BG)
    style.configure('Card.TFrame', background=PANEL)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('Card.TLabel', background=PANEL)
    style.configure('Muted.TLabel', foreground=MUTED)
    style.configure('CardMuted.TLabel', background=PANEL, foreground=MUTED)
    style.configure('Title.TLabel', font=(font, 26, 'bold'))
    style.configure('Section.TLabel', background=PANEL, font=(font, 13, 'bold'))
    style.configure('TButton', background=LINE, foreground=TEXT, borderwidth=0,
                    padding=(16, 10), font=(font, 10, 'bold'))
    style.map('TButton', background=[('pressed', '#4c6474'), ('active', '#3e5565')])
    style.configure('Enable.TButton', background=ACCENT, foreground=BG)
    style.map('Enable.TButton', background=[('pressed', '#44bd97'), ('active', '#a0f1d7')])
    style.configure('TNotebook', background=BG, borderwidth=0, tabmargins=(0, 6, 0, 12))
    style.configure('TNotebook.Tab', background=BG, foreground=MUTED,
                    borderwidth=0, relief='flat', padding=(16, 7))
    # Clam's inherited selected-state padding overrides configure(), which made
    # the active tab smaller. Set both states explicitly, including its edges.
    style.map('TNotebook.Tab',
              padding=[('selected', (24, 12)), ('!selected', (16, 7))],
              font=[('selected', (font, 11, 'bold')), ('!selected', (font, 10))],
              expand=[('selected', (0, 0, 0, 0)), ('!selected', (0, 0, 0, 0))],
              background=[('selected', PANEL), ('active', INSET), ('!selected', BG)],
              foreground=[('selected', ACCENT), ('active', TEXT), ('!selected', MUTED)],
              bordercolor=[('selected', PANEL), ('!selected', BG)],
              lightcolor=[('selected', PANEL), ('!selected', BG)],
              darkcolor=[('selected', PANEL), ('!selected', BG)])
    style.configure('TCombobox', fieldbackground=INSET, background=LINE,
                    foreground=TEXT, arrowcolor=ACCENT, padding=7)
    style.map('TCombobox', fieldbackground=[('readonly', INSET), ('disabled', PANEL)],
              foreground=[('disabled', MUTED), ('readonly', TEXT)],
              selectbackground=[('readonly', INSET)], selectforeground=[('readonly', TEXT)])
    root.option_add('*TCombobox*Listbox.background', INSET)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', LINE)
    style.configure('Horizontal.TScale', background=PANEL, troughcolor=INSET,
                    bordercolor=PANEL, lightcolor=ACCENT, darkcolor=ACCENT)
    style.configure('TCheckbutton', background=PANEL, foreground=TEXT, padding=(0, 7))
    style.map('TCheckbutton', background=[('active', PANEL)],
              indicatorbackground=[('selected', ACCENT), ('!selected', LINE)])
    style.configure('Card.TRadiobutton',background=PANEL,foreground=TEXT,padding=(0,3))
    style.map('Card.TRadiobutton',background=[('active',PANEL)],
              foreground=[('disabled',MUTED)],indicatorbackground=[('selected',ACCENT),('!selected',LINE)])

    set_window_icon(app)

    outer = ttk.Frame(root, padding=(24, 18, 24, 12))
    outer.pack(fill='both', expand=True)
    header = ttk.Frame(outer)
    header.pack(fill='x', pady=(0, 14))
    app.header_icon = ttk.Label(header, image=app.icon_images[1])
    app.header_icon.pack(side='left', padx=(0, 14))
    title = ttk.Frame(header)
    title.pack(side='left')
    ttk.Label(title, text='RoSense', style='Title.TLabel').pack(anchor='w')
    ttk.Label(title, text='Mac beta · early testing' if sys.platform == 'darwin'
              else 'Your controller. Your desktop.', style='Muted.TLabel').pack(anchor='w')
    app.toggle = ttk.Button(header, text='Enable productivity mode', style='Enable.TButton',
                            command=app.switch)
    app.toggle.pack(side='right', padx=(18, 0))

    ttk.Label(outer,
              text='Turn your PS5 controller into an advanced voice-controlled productivity tool for vibe coding.',
              style='Muted.TLabel', foreground=ACCENT,
              wraplength=round(880*dpi_scale)).pack(anchor='w', fill='x', pady=(0, 12))

    notebook = ttk.Notebook(outer)
    notebook.pack(fill='both', expand=True)
    dashboard = ttk.Frame(notebook)
    preferences = ttk.Frame(notebook)
    commands = ttk.Frame(notebook)
    notebook.add(dashboard, text='Controller')
    notebook.add(preferences, text='Preferences')
    notebook.add(commands, text='Commands')

    command_card = ttk.Frame(commands, style='Card.TFrame', padding=28)
    command_card.pack(fill='both', expand=True)
    ttk.Label(command_card, text='Speak an action. Keep your flow.',
              style='Section.TLabel').pack(anchor='w', pady=(0, 10))
    ttk.Label(command_card,
              text='L2 twice: start a command  →  speak  →  L2 once: finish\n'
                   'Wait for Listening before speaking. L3 cancels; R2 is ordinary text dictation.',
              style='CardMuted.TLabel', wraplength=round(790*dpi_scale)).pack(anchor='w', pady=(0, 20))
    ttk.Button(command_card, text='Open command panel', command=app.show_commands,
               style='Enable.TButton').pack(anchor='w', pady=(0, 24))
    for phrase, result in (('Open Notepad', 'Open or focus your note app.'),
                           ('Open a new tab in Notepad', 'Add a tab to your current note workflow.'),
                           ('Open a new tab in the same browser', 'Keep browsing without reaching for the keyboard.'),
                           ('Search for design inspiration', 'Find your next idea on the web.')):
        ttk.Label(command_card, text='“'+phrase+'”', style='Card.TLabel',
                  font=(font, 12, 'bold')).pack(anchor='w', pady=(8, 3))
        ttk.Label(command_card, text=result, style='CardMuted.TLabel').pack(anchor='w')
    ttk.Label(command_card, text='Live command status', style='Section.TLabel').pack(anchor='w', pady=(28, 8))
    ttk.Label(command_card, textvariable=app.diagnostics, style='CardMuted.TLabel',
              wraplength=round(790*dpi_scale)).pack(anchor='w')
    ttk.Label(command_card,
              text='Enable productivity mode and connect your controller first.\n'
                   'Configure voice shortcuts in Preferences and Command settings.',
              style='CardMuted.TLabel').pack(anchor='w', pady=(24, 0))
    dashboard.columnconfigure(0, weight=3)
    dashboard.columnconfigure(1, weight=2)
    dashboard.rowconfigure(0, weight=1)

    hero = ttk.Frame(dashboard, style='Card.TFrame', padding=18)
    hero.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
    heading = ttk.Frame(hero, style='Card.TFrame')
    heading.pack(fill='x')
    app.model_title = tk.StringVar(value='DualSense')
    ttk.Label(heading, textvariable=app.model_title, style='Section.TLabel').pack(side='left')
    app.state_badge = tk.Label(heading, text='  DISABLED  ', bg=INSET, fg=MUTED,
                              font=(font, 9, 'bold'), padx=8, pady=6)
    app.state_badge.pack(side='right', padx=(12, 0))
    ttk.Label(heading, text=app.access_mode,
              style='CardMuted.TLabel').pack(side='right', padx=(8, 0))
    app.controller_view = ControllerView(hero)
    app.controller_view.pack(fill='both', expand=True, pady=(4, 0))
    model_row = ttk.Frame(hero, style='Card.TFrame')
    model_row.pack(fill='x', pady=(0, 8))
    ttk.Label(model_row, text='Controller model', style='CardMuted.TLabel').pack(side='left')
    app.model_choice = tk.StringVar(value=MODELS['dualsense'])
    app.model_combo = ttk.Combobox(model_row, values=list(MODELS.values()),
                                   textvariable=app.model_choice, state='readonly', width=28)
    app.model_combo.pack(side='right')
    app.model_combo.bind('<<ComboboxSelected>>', lambda event: select_model(
        app, next(model for model, title in MODELS.items() if title == app.model_choice.get())))
    finish_row = ttk.Frame(hero, style='Card.TFrame')
    finish_row.pack(fill='x', pady=(0, 14))
    ttk.Label(finish_row, text='Finish (manual)', style='CardMuted.TLabel').pack(side='left')
    app.finish = tk.StringVar(value=app.controller_view.finish)
    finish_combo = ttk.Combobox(finish_row, values=finishes_for('dualsense'), textvariable=app.finish,
                                state='readonly', width=28, height=12)
    finish_combo.pack(side='right')

    def change_finish(event=None):
        app.controller_view.set_finish(app.finish.get())
        set_window_icon(app, app.controller_view.photo)
        app.header_icon.config(image=app.icon_images[1])
        update_artwork_caption(app)
        try:
            save_finish(app.finish.get())
        except OSError:
            app.diagnostics.set('Finish changed for this session. Could not save the appearance preference.')

    finish_combo.bind('<<ComboboxSelected>>', change_finish)
    app.finish_combo = finish_combo
    # Use a real DualSense product image for the local icon when available.
    set_window_icon(app, app.controller_view.photo)
    app.header_icon.config(image=app.icon_images[1])
    app.activity = tk.StringVar(value='Ready when you are')
    ttk.Label(hero, textvariable=app.activity, style='Section.TLabel').pack(anchor='w')
    ttk.Label(hero, textvariable=app.status, style='CardMuted.TLabel',
              wraplength=round(440 * dpi_scale)).pack(anchor='w', pady=(6, 10))
    meters = ttk.Frame(hero, style='Card.TFrame')
    meters.pack(fill='x')
    ttk.Label(meters, text='R2', style='CardMuted.TLabel').pack(side='left', padx=(0, 10))
    app.trigger_meter = tk.Canvas(meters, bg=INSET, height=6, width=230,
                                  highlightthickness=0)
    app.trigger_meter.pack(side='left', fill='x', expand=True)
    app.trigger_value = ttk.Label(meters, text='0%', style='CardMuted.TLabel', width=5, anchor='e')
    app.trigger_value.pack(side='right')
    app.controller_hint = tk.StringVar()
    ttk.Label(hero, textvariable=app.controller_hint,
              style='CardMuted.TLabel', wraplength=round(440 * dpi_scale)).pack(anchor='w', pady=(12, 0))
    app.artwork_caption = tk.StringVar()
    ttk.Label(hero, textvariable=app.artwork_caption,
              style='CardMuted.TLabel', wraplength=round(440 * dpi_scale)).pack(anchor='w', pady=(6, 0))
    update_artwork_caption(app)

    guide = ShortcutGuide(dashboard, app, font, dpi_scale)
    app.shortcut_guide = guide
    guide.grid(row=0, column=1, sticky='nsew')

    preferences.columnconfigure(0, weight=1, uniform='settings')
    preferences.columnconfigure(1, weight=1, uniform='settings')
    preferences.rowconfigure(0, weight=1)
    voice = ttk.Frame(preferences, style='Card.TFrame', padding=24)
    voice.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
    motion = ttk.Frame(preferences, style='Card.TFrame', padding=24)
    motion.grid(row=0, column=1, sticky='nsew')
    ttk.Label(voice, text='Dictation', style='Section.TLabel').pack(anchor='w')
    form = ttk.Frame(voice,style='Card.TFrame')
    form.pack(fill='both',expand=True,pady=(6,0))
    form.columnconfigure(0,weight=1)
    form.rowconfigure(0,weight=1)
    canvas = tk.Canvas(form,bg=PANEL,highlightthickness=0,width=round(350*dpi_scale),height=410)
    scrollbar = ttk.Scrollbar(form,orient='vertical',command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.grid(row=0,column=0,sticky='nsew')
    scrollbar.grid(row=0,column=1,sticky='ns',padx=(8,0))
    app.dictation_view = DictationPreferences(canvas,app,round(330*dpi_scale))
    app.combo = app.dictation_view.primary
    window = canvas.create_window(0,0,anchor='nw',window=app.dictation_view)
    app.dictation_view.bind('<Configure>',lambda event:canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.bind('<Configure>',lambda event:canvas.itemconfigure(window,width=event.width))
    def scroll_form(event):
        canvas.yview_scroll(-1 if event.delta>0 else 1,'units')
        return 'break'
    def bind_scroll(widget):
        if widget.winfo_class() != 'TCombobox':
            widget.bind('<MouseWheel>',scroll_form,add='+')
        for child in widget.winfo_children():
            bind_scroll(child)
    bind_scroll(app.dictation_view)
    canvas.bind('<MouseWheel>',scroll_form)

    def slider(parent, title_text, var, lo, hi, suffix=''):
        row = ttk.Frame(parent, style='Card.TFrame')
        row.pack(fill='x', pady=(22, 8))
        ttk.Label(row, text=title_text, style='Card.TLabel').pack(side='left')
        value = ttk.Label(row, text=f'{var.get():.0f}{suffix}', style='CardMuted.TLabel')
        value.pack(side='right')
        ttk.Scale(parent, from_=lo, to=hi, variable=var,
                  command=lambda n: value.config(text=f'{float(n):.0f}{suffix}')).pack(fill='x')

    slider(voice, 'R2 activation', app.threshold, 35, 95, '%')
    ttk.Label(voice, text='Release threshold is 25 percentage points lower.',
              style='CardMuted.TLabel', wraplength=round(330 * dpi_scale)).pack(anchor='w', pady=(10, 0))
    ttk.Label(motion, text='Pointer & scrolling', style='Section.TLabel').pack(anchor='w')
    ttk.Label(motion, text='Touchpad for gestures. Left stick to scroll. Right stick to point.',
              style='CardMuted.TLabel', wraplength=round(330 * dpi_scale)).pack(anchor='w', pady=(8, 0))
    slider(motion, 'Touchpad sensitivity', app.gain, 400, 3200)
    slider(motion, 'Scroll sensitivity', app.scroll, 4, 40)
    slider(motion, 'Pinch sensitivity', app.pinch_sensitivity, 50, 200, '%')
    ttk.Checkbutton(motion, text='Pinch to zoom', variable=app.pinch).pack(anchor='w', pady=(12, 0))
    ttk.Checkbutton(motion, text='Tap to click', variable=app.tap).pack(anchor='w', pady=(20, 0))
    ttk.Checkbutton(motion, text='Natural scrolling', variable=app.natural_scroll).pack(anchor='w')
    ttk.Label(motion, text='Preferences apply to this session.', style='CardMuted.TLabel').pack(anchor='w', pady=18)

    footer = ttk.Frame(outer)
    footer.pack(fill='x', pady=(14, 0))
    ttk.Label(footer, textvariable=app.diagnostics, style='Muted.TLabel',
              wraplength=round(730 * dpi_scale)).pack(side='left', fill='x', expand=True)
    ttk.Button(footer, text='Exit RoSense', command=app.close).pack(side='right', padx=(16, 0))
    root.protocol('WM_DELETE_WINDOW', app.close)
    root.update_idletasks()
    width, height = root.winfo_reqwidth(), root.winfo_reqheight()
    # Keep the illustration and scrollable guide viewport within the window.
    chrome = height - dashboard.winfo_reqheight()
    minimum_height = max(600, chrome + guide.winfo_reqheight())
    root.minsize(width, minimum_height)
    root.geometry(f'{width}x{max(640, height - 80, minimum_height)}')


def select_model(app, model):
    """Switch only the appearance. Controller input ownership stays unchanged."""
    finish = selected_finish(model)
    app.model_choice.set(MODELS[model])
    app.model_title.set(MODELS[model])
    app.finish_combo.config(values=finishes_for(model))
    app.finish.set(finish)
    app.controller_view.set_finish(finish)
    set_window_icon(app, app.controller_view.photo)
    app.header_icon.config(image=app.icon_images[1])
    update_artwork_caption(app)


def update_artwork_caption(app):
    view = app.controller_view
    if view.photo is None:
        text = 'Illustrated fallback. Run Setup to refresh product images.'
    else:
        text = 'Interactive controller skin · selected finish, not detected shell or LED color'
    app.artwork_caption.set(text)


def set_window_icon(app, photo=None):
    assets = ASSETS
    icon_file = assets / 'controller.ico'
    if photo is not None:
        from PIL import Image, ImageDraw, ImageTk
        icon = Image.new('RGBA', (256, 256))
        ImageDraw.Draw(icon).rounded_rectangle((4, 4, 252, 252), radius=54, fill=BG)
        controller = photo.copy()
        controller.thumbnail((238, 210), Image.Resampling.LANCZOS)
        icon.alpha_composite(controller, ((256-controller.width)//2, (256-controller.height)//2))
        app.icon_images = [ImageTk.PhotoImage(icon.resize((n, n), Image.Resampling.LANCZOS),
                                             master=app.root) for n in (32, 64, 256)]
        if sys.platform == 'win32':
            try:
                CACHE.mkdir(exist_ok=True)
                icon_file = CACHE / 'window.ico'
                icon.save(icon_file, format='ICO', sizes=[(16,16), (32,32), (48,48), (64,64), (256,256)])
            except OSError:
                icon_file = assets / 'controller.ico'
    else:
        app.icon_images = [tk.PhotoImage(master=app.root, file=str(assets / f'controller-{n}.png'))
                           for n in (32, 64, 256)]
    app.root.iconphoto(True, *app.icon_images)
    if sys.platform == 'win32':
        app.root.iconbitmap(str(icon_file))


def refresh_interface(app, frame=None, force=False):
    # Painting is capped independently of the input poll rate.
    now = time.monotonic()
    app.controller_view.visual_state.sample(frame if app.enabled else None, now)
    if not force and now - getattr(app, '_paint_at', 0) < 1 / 30:
        return
    app._paint_at = now
    connected_model = app.sdl.model if app.enabled and app.sdl is not None else None
    if connected_model and connected_model != app.controller_view.model:
        select_model(app, connected_model)
    app.model_combo.config(state='disabled' if connected_model else 'readonly')
    active = app.enabled and frame is not None
    ready = active and app.engine.armed
    command_ready = active and getattr(app.engine, 'command_rearm', False)
    text, color = ('READY', ACCENT) if ready else ('CONNECTING', AMBER) if app.enabled else ('DISABLED', MUTED)
    if command_ready and not ready:
        text, color = 'COMMAND READY', ACCENT
    if active and getattr(app, 'access_blocked', False):
        text, color = 'PAUSED', AMBER
    app.state_badge.config(text=f'  {text}  ', fg=color)
    app.toggle.config(style='TButton' if app.enabled else 'Enable.TButton')
    activity = {
        'IDLE': 'Desktop navigation', 'APP_SWITCHER': 'Switching apps',
        'COMMAND': 'Desktop command · L2 finishes · L3 cancels',
        'SNIP_OPENING': 'Opening capture · L3 cancels',
        'SNIP_READY': 'R3 for first corner, or click and drag · L3 cancels',
        'SNIP_DRAGGING': 'R3 or release touchpad to finish · L3 cancels',
    }.get(app.engine.mode, app.engine.mode.replace('_', ' ').capitalize())
    if getattr(app, 'access_blocked', False) and app.enabled:
        activity = 'Protected window: controller input paused'
    elif app.engine.trigger:
        activity = 'Dictating with '+app.provider_name.get()
    elif app.engine.trigger_blocked:
        activity = 'Release R2 and keyboard modifiers'
    elif app.engine.dictation_toggle_active:
        activity = 'Press R2 to stop dictation'
    elif app.engine.pending_dictation_at is not None:
        activity = 'Hold R2 to begin dictation'
    elif (app.engine.pinch_enabled and app.engine.gesture
          and (app.engine.gesture.get('two') or {}).get('kind') == 'pinch'):
        activity = 'Pinch to zoom'
    elif not app.enabled:
        activity = 'Ready when you are'
    elif not active:
        activity = 'Waiting for your controller'
    elif command_ready and not ready and app.engine.mode == 'IDLE':
        activity = 'Next command ready · double-tap L2'
    elif not ready and not command_ready:
        activity = 'Lift fingers and release controls to begin'
    app.activity.set(activity)
    app.controller_hint.set('Touchpad: point, tap/click, scroll, pinch to zoom.' if active else
                            'Pair over Bluetooth and release all controls to connect.' if app.enabled else
                            'Enable productivity mode to connect and see live input.')
    if command_ready and not ready:
        app.controller_hint.set('L2 is ready for your next command. Release held controls to resume navigation.')
    app.controller_view.update_frame(app.controller_view.visual_state.snapshot(now))
    value = frame.r2 if active else 0
    app.trigger_value.config(text=f'{value:.0%}')
    meter = app.trigger_meter
    meter.delete('all')
    width = meter.winfo_width()
    meter.create_rectangle(0, 0, width * value, 6, fill=ACCENT, outline='')
    threshold = width * app.threshold.get() / 100
    meter.create_line(threshold, 0, threshold, 6, fill=AMBER)
