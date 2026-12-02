"""Conditional dictation preferences. Edits apply only before enabling input."""
import sys
import tkinter as tk
from tkinter import ttk
from rosense.dictation.settings import (PROVIDERS, compile_profile, save_preferences)

HANDS_FREE_ACTIONS = {'primary':'Double-press the primary keyboard shortcut',
                     'separate':'Use a separate hands-free keyboard shortcut'}


class DictationPreferences(ttk.Frame):
    def __init__(self, parent, app, wraplength):
        super().__init__(parent, style='Card.TFrame')
        self.app = app
        self.preferences = app.dictation_preferences
        self.current_provider = self.preferences['provider']
        self.loading = True
        self.locked = False
        self.columnconfigure(0,weight=1)
        self.provider = tk.StringVar(value=PROVIDERS[self.current_provider])
        self.activation = tk.StringVar()
        self.hands_free = tk.BooleanVar()
        self.action = tk.StringVar()
        self.separate_shortcut = tk.StringVar()
        self.behavior = tk.StringVar()
        self.shortcut_help = tk.StringVar()
        self.error = tk.StringVar()
        self.widgets = []

        def label(text, row):
            ttk.Label(self,text=text,style='Card.TLabel').grid(row=row,column=0,sticky='w',pady=(12,6))

        label('Dictation provider',0)
        provider = ttk.Combobox(self,textvariable=self.provider,values=list(PROVIDERS.values()),state='readonly')
        provider.grid(row=1,column=0,sticky='ew')
        self.widgets.append((provider,'readonly'))
        provider.bind('<<ComboboxSelected>>',self.change_provider)
        self.provider_combo = provider
        label('Activation method',2)
        for row, (value,text) in enumerate((('hold','Press and hold to talk'),
                                           ('toggle','Press to start / stop dictation')),3):
            radio = ttk.Radiobutton(self,text=text,variable=self.activation,value=value,
                                    style='Card.TRadiobutton')
            radio.grid(row=row,column=0,sticky='w',pady=4)
            self.widgets.append((radio,'normal'))
        label('Keyboard shortcut',5)
        shortcuts = (['CTRL+ALT','CTRL+SHIFT+SPACE','CMD+SHIFT+SPACE','FN','F8']
                     if sys.platform == 'darwin' else
                     ['CTRL+WIN','CTRL+ALT+SPACE','CTRL+SHIFT+SPACE','F8','F9'])
        self.primary = ttk.Combobox(self,textvariable=app.shortcut,values=shortcuts)
        self.primary.grid(row=6,column=0,sticky='ew')
        self.widgets.append((self.primary,'normal'))
        ttk.Label(self,textvariable=self.shortcut_help,
                  style='CardMuted.TLabel',wraplength=wraplength).grid(row=7,column=0,sticky='w',pady=(6,8))

        self.hold_options = ttk.Frame(self,style='Card.TFrame')
        self.hold_options.grid(row=8,column=0,sticky='ew',pady=(6,0))
        self.hold_options.columnconfigure(0,weight=1)
        self.hands_free_checkbox = ttk.Checkbutton(self.hold_options,
            text='Enable double-press for hands-free dictation',variable=self.hands_free)
        self.hands_free_checkbox.grid(row=0,column=0,sticky='w',pady=(0,8))
        self.widgets.append((self.hands_free_checkbox,'normal'))
        self.hands_free_options = ttk.Frame(self.hold_options,style='Card.TFrame')
        self.hands_free_options.grid(row=1,column=0,sticky='ew')
        self.hands_free_options.columnconfigure(0,weight=1)
        for row,(value,text) in enumerate(HANDS_FREE_ACTIONS.items()):
            radio = ttk.Radiobutton(self.hands_free_options,text=text,variable=self.action,
                                    value=value,style='Card.TRadiobutton')
            radio.grid(row=row,column=0,sticky='w',pady=4)
            self.widgets.append((radio,'normal'))
        self.separate_options = ttk.Frame(self.hands_free_options,style='Card.TFrame')
        self.separate_options.grid(row=2,column=0,sticky='ew',pady=(8,0))
        self.separate_options.columnconfigure(0,weight=1)
        ttk.Label(self.separate_options,text='Hands-free keyboard shortcut',
                  style='Card.TLabel').grid(row=0,column=0,sticky='w',pady=(0,6))
        self.separate_entry = ttk.Combobox(self.separate_options,textvariable=self.separate_shortcut)
        self.separate_entry.grid(row=1,column=0,sticky='ew')
        self.widgets.append((self.separate_entry,'normal'))
        ttk.Label(self.hands_free_options,
                  text='Enable only if your provider supports this activation behavior.',
                  style='CardMuted.TLabel',wraplength=wraplength).grid(row=3,column=0,sticky='w',pady=(8,0))
        ttk.Separator(self).grid(row=9,column=0,sticky='ew',pady=(16,12))
        ttk.Label(self,text='Controller behavior',style='Section.TLabel').grid(row=10,column=0,sticky='w')
        ttk.Label(self,textvariable=self.behavior,style='CardMuted.TLabel',wraplength=wraplength).grid(
            row=11,column=0,sticky='w',pady=(8,0))
        ttk.Label(self,textvariable=self.error,style='CardMuted.TLabel',wraplength=wraplength).grid(
            row=12,column=0,sticky='w',pady=(8,0))
        self.lock_notice = ttk.Label(self,text='Disable productivity mode to edit dictation settings.',
                                     style='CardMuted.TLabel',wraplength=wraplength)
        self.lock_notice.grid(row=13,column=0,sticky='w',pady=(8,0))
        self.load_profile()
        for variable in (self.activation,self.hands_free,self.action,self.separate_shortcut,app.shortcut):
            variable.trace_add('write',self.changed)
        app.threshold.trace_add('write',self.threshold_changed)
        self.loading = False
        self.refresh()

    def load_profile(self):
        self.loading = True
        profile = self.preferences['profiles'][self.current_provider]
        self.activation.set(profile['activation'])
        self.app.shortcut.set(profile['shortcut'])
        self.hands_free.set(profile['hands_free'])
        self.action.set(profile['hands_free_action'])
        self.separate_shortcut.set(profile['hands_free_shortcut'])
        self.loading = False

    def profile(self):
        return {'activation':self.activation.get(),'shortcut':self.app.shortcut.get(),
                'hands_free':self.hands_free.get(),'hands_free_action':self.action.get(),
                'hands_free_shortcut':self.separate_shortcut.get()}

    def changed(self, *_):
        if self.loading or self.locked:
            return
        self.preferences['profiles'][self.current_provider] = self.profile()
        self.preferences['provider'] = self.current_provider
        try:
            save_preferences(self.preferences)
            self.error.set('')
        except OSError:
            self.error.set('Could not save dictation preferences. Check that the project folder is writable.')
        self.refresh()

    def change_provider(self, event=None):
        if self.locked:
            return
        self.current_provider = next(key for key,text in PROVIDERS.items() if text == self.provider.get())
        self.preferences['provider'] = self.current_provider
        self.load_profile()
        self.changed()

    def threshold_changed(self, *_):
        self.preferences['r2_activation'] = self.app.threshold.get()
        try:
            save_preferences(self.preferences)
            self.error.set('')
        except OSError:
            self.error.set('Could not save dictation preferences. Check that the project folder is writable.')

    def refresh(self):
        hold = self.activation.get() == 'hold'
        self.shortcut_help.set('Use your provider\'s press-and-hold shortcut, e.g. Ctrl+Alt+Space.' if hold else
                               'Use your provider\'s start/stop shortcut. Each R2 press sends it once.')
        if hold:
            self.hold_options.grid()
        else:
            self.hold_options.grid_remove()
        if hold and self.hands_free.get():
            self.hands_free_options.grid()
        else:
            self.hands_free_options.grid_remove()
        if hold and self.hands_free.get() and self.action.get() == 'separate':
            self.separate_options.grid()
        else:
            self.separate_options.grid_remove()
        if not hold:
            text = 'R2 press: start / stop dictation\nR2 release: no action'
        elif not self.hands_free.get():
            text = ('R2 hold: push to talk\nR2 double press: disabled\n'
                    'Rapid repeat presses are briefly guarded to prevent a hands-free double press.')
        elif self.action.get() == 'primary':
            text = 'R2 hold: push to talk\nR2 double press: double-press the primary shortcut'
        else:
            text = ('R2 hold: push to talk after a brief gesture-detection delay\n'
                    'R2 double press: run the separate hands-free shortcut')
        self.behavior.set(text)
        self.app.provider_name.set(PROVIDERS[self.current_provider])
        self.app.dictation_title.set('Dictate with '+PROVIDERS[self.current_provider])
        if hold:
            hint = 'Hold to speak. Release to finish.'
            hint += ' Double-press: hands-free.' if self.hands_free.get() else ' Double-press: off.'
        else:
            hint = 'Press R2 to start. Press again to stop.'
        self.app.dictation_hint.set(hint)
        self.set_locked(self.locked)

    def set_locked(self, locked):
        self.locked = locked
        for widget, state in self.widgets:
            widget.configure(state='disabled' if locked else state)
        if locked:
            self.lock_notice.grid()
        else:
            self.lock_notice.grid_remove()

    def apply(self):
        profile = self.profile()
        config = compile_profile(profile)
        self.preferences['profiles'][self.current_provider] = profile
        self.preferences['provider'] = self.current_provider
        save_preferences(self.preferences)
        self.app.engine.configure_dictation(config)
