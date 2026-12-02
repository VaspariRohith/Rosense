"""Platform-independent controller to desktop input state machine."""
from dataclasses import dataclass
from math import hypot

STICK_DEADZONE = .20
WHEEL_DETENT = 120

@dataclass(frozen=True)
class Frame:
    r2: float = 0
    cross: bool = False
    circle: bool = False
    l3: bool = False
    r3: bool = False
    click: bool = False
    fingers: tuple = ()  # tuple of (slot, normalized x, normalized y)
    left_y: float = 0
    right_x: float = 0
    right_y: float = 0
    l2: float = 0
    l1: bool = False
    r1: bool = False
    square: bool = False
    triangle: bool = False
    up: bool = False
    down: bool = False
    left: bool = False
    right: bool = False
    create: bool = False  # SDL BACK: small Create button left of the touchpad.
    left_x: float = 0

    def neutral(self):
        return (self.r2 < .15 and self.l2 < .15
                and abs(self.left_x) <= STICK_DEADZONE and abs(self.left_y) <= STICK_DEADZONE
                and hypot(self.right_x, self.right_y) <= .15
                and not any((self.cross,self.circle,self.l3,self.r3,self.click,self.fingers,
                             self.l1,self.r1,self.square,self.triangle,self.up,self.down,self.left,self.right,self.create)))

class Engine:
    def __init__(self, emit, modifiers_clear=lambda: True, activate=lambda name: None,
                 start_screenshot=None, capture_window=lambda: None, control_window=lambda action, target: None,
                 stop_chat=lambda: None, watch_screenshot=lambda: None,
                 command_action=lambda action: None):
        self.emit = emit
        self.modifiers_clear = modifiers_clear
        self.activate = activate
        self.stop_chat = stop_chat
        self.command_action = command_action
        self.capture_window = capture_window
        self.control_window = control_window
        self.window_press_window = .6
        self.start_screenshot = start_screenshot or (lambda: self.shortcut_pulse(self.snip_shortcut))
        self.watch_screenshot = watch_screenshot
        self.notice = ''
        self.application_targets = {'chatgpt', 'claude', 'browser', 'outlook', 'explorer'}
        self.snip_open_delay = .8
        self.snip_timeout = 30.
        self.right_deadzone = .15
        self.right_speed = 1400
        self.right_acceleration = 1.6
        self.threshold = .65
        self.release_threshold = .40
        self.pointer_gain = 1600
        self.scroll_gain = 16
        self.natural_scroll = True
        self.shortcut = ('CTRL','WIN')
        self.dictation_activation = 'hold'
        self.hands_free_enabled = True
        self.hands_free_action = 'primary'
        self.hands_free_shortcut = ()
        self.last_dictation_down = None
        self.edit_modifier = 'CTRL'
        self.switch_shortcut = ('ALT', 'TAB')
        self.switch_initial_delay = .65
        self.switch_repeat_interval = .35
        self.snip_shortcut = ('WIN', 'SHIFT', 'S')
        self.tap_enabled = True
        self.pinch_enabled = True
        self.pinch_step = .04
        self.zoom_shortcuts = None  # Windows uses Ctrl + wheel. Mac supplies native keys.
        self.reset()

    def reset(self):
        self.notice = ''
        self.armed = False
        self.command_rearm = False
        self.prev = Frame()
        self.trigger = False
        self.trigger_blocked = False
        self.held_keys = set()
        self.key_order = []
        self.r2_latched = False
        self.r2_started_at = None
        self.pending_dictation_at = None
        self.dictation_double_at = None
        self.dictation_toggle_active = False
        self.held_mouse = None
        self.mouse_owner = None
        self.repeat_at = None
        self.gesture = None
        self.pointer_remainder = [0.,0.]
        self.scroll_remainder = [0.,0.]
        self.stick_scroll_at = None
        self.stick_scroll_direction = [0, 0]
        self.stick_scroll_remainder = [0., 0.]
        self.mode = 'IDLE'
        self.snip_ready_at = None
        self.snip_deadline = None
        self.snip_watch = None
        self.l2_pressed = False
        self.command_first_tap = None
        self.command_press_at = None
        self.command_press_valid = False
        self.command_double_window = .4
        self.switch_repeat_at = None
        self.pointer_at = None
        self.right_remainder = [0., 0.]
        self.window_gesture = None

    def window_controls(self, frame, now, allowed):
        if not allowed:
            self.window_gesture = None
            return
        gesture = self.window_gesture
        if gesture and now - gesture['start'] > self.window_press_window:
            self.window_gesture = None
            self.control_window('minimize', gesture['target'])
            gesture = None
        if frame.right and not self.prev.right:
            if gesture is None:
                target = self.capture_window()
                if target is not None:
                    self.window_gesture = {'start': now, 'count': 1, 'target': target}
            else:
                gesture['count'] += 1
                if gesture['count'] == 3:
                    self.window_gesture = None
                    self.control_window('close', gesture['target'])

    def shortcut_pulse(self, keys):
        for key in keys:
            self.key(key, True)
        for key in reversed(keys):
            self.key(key, False)

    def configure_dictation(self, config):
        self.cleanup()
        if self.shortcut != config.shortcut:
            self.last_dictation_down = None
        self.shortcut = config.shortcut
        self.dictation_activation = config.activation
        self.hands_free_enabled = config.hands_free
        self.hands_free_action = config.hands_free_action
        self.hands_free_shortcut = config.hands_free_shortcut

    def start_dictation_hold(self, now):
        self.pending_dictation_at = None
        self.last_dictation_down = now
        for key in self.shortcut:
            self.key(key, True)
        self.trigger = True

    def dictation(self, frame, now):
        """R2 activation with provider opt-in for hands-free behavior."""
        separate = self.hands_free_enabled and self.hands_free_action == 'separate'
        if frame.r2 <= self.release_threshold:
            if self.r2_latched:
                if self.trigger:
                    for key in reversed(self.shortcut):
                        self.key(key, False)
                    self.trigger = False
                self.dictation_double_at = (self.r2_started_at if separate
                    and self.pending_dictation_at is not None
                    and now-self.r2_started_at < .25 else None)
                self.pending_dictation_at = None
                self.r2_latched = False
            self.trigger_blocked = False
            return
        if frame.r2 >= self.threshold and not self.r2_latched:
            self.r2_latched = True
            self.r2_started_at = now
            if self.mode != 'IDLE' or not self.modifiers_clear():
                self.trigger_blocked = True
                self.pending_dictation_at = self.dictation_double_at = None
                return
            if self.dictation_activation == 'toggle':
                self.shortcut_pulse(self.shortcut)
                self.dictation_toggle_active = not self.dictation_toggle_active
                return
            if separate:
                double = self.dictation_double_at is not None and now-self.dictation_double_at <= .5
                self.dictation_double_at = None
                if double:
                    self.shortcut_pulse(self.hands_free_shortcut)
                    return
                # A short first tap must not send an unrelated push-to-talk cycle.
                self.pending_dictation_at = now+.25
            elif (not self.hands_free_enabled and self.last_dictation_down is not None
                  and now < self.last_dictation_down+.55):
                # Prevent rapid repeat PTT presses becoming a provider-native double press.
                self.pending_dictation_at = self.last_dictation_down+.55
            else:
                self.start_dictation_hold(now)
        if self.pending_dictation_at is not None and now >= self.pending_dictation_at:
            if self.mode == 'IDLE' and not self.trigger_blocked and self.modifiers_clear():
                self.start_dictation_hold(now)
            else:
                self.pending_dictation_at = None
                self.trigger_blocked = True

    def switch_apps(self, frame, now):
        if not frame.create:
            if self.mode == 'APP_SWITCHER':
                for key in reversed(self.switch_shortcut[:-1]):
                    self.key(key, False)
                self.switch_repeat_at = None
                self.mode = 'IDLE'
                return True
        if self.mode == 'APP_SWITCHER':
            if now >= self.switch_repeat_at:
                self.pulse(self.switch_shortcut[-1])
                self.switch_repeat_at = now + self.switch_repeat_interval
            return True
        if frame.create and not self.prev.create:
            if (self.mode == 'IDLE' and not self.trigger and not self.trigger_blocked
                    and frame.r2 < self.threshold and self.modifiers_clear()):
                self.finish_drag()
                self.mode = 'APP_SWITCHER'
                for key in self.switch_shortcut[:-1]:
                    self.key(key, True)
                self.pulse(self.switch_shortcut[-1])
                self.switch_repeat_at = now + self.switch_initial_delay
                self.repeat_at = None
                return True
        return False

    def command_input(self, frame, now):
        if frame.l2 <= self.release_threshold and self.l2_pressed:
            self.l2_pressed = False
            if (self.mode == 'IDLE' and self.command_press_at is not None
                    and self.command_press_valid
                    and now-self.command_press_at <= .25):
                self.command_first_tap = now
            else:
                self.command_first_tap = None
            self.command_press_at = None
            self.command_press_valid = False
        if self.command_first_tap is not None and now-self.command_first_tap > self.command_double_window:
            self.command_first_tap = None
        if frame.l2 >= self.threshold and not self.l2_pressed:
            self.l2_pressed = True
            self.command_press_at = now
            self.command_press_valid = False
            if self.mode == 'COMMAND':
                self.command_action('finish')
            elif (self.mode == 'IDLE' and not self.trigger and not self.trigger_blocked
                  and not self.r2_latched and not self.dictation_toggle_active
                  and frame.r2 < self.release_threshold and self.modifiers_clear()):
                self.command_press_valid = True
                if self.command_first_tap is not None:
                    self.command_first_tap = None
                    self.command_press_at = None
                    self.command_press_valid = False
                    self.finish_drag()
                    self.pending_dictation_at = self.dictation_double_at = None
                    self.window_gesture = self.gesture = None
                    self.repeat_at = None
                    self.mode = 'COMMAND'
                    self.command_action('start')
            else:
                self.command_first_tap = None
        if self.mode == 'COMMAND':
            self.prev = frame
            return True
        if (frame.r2 >= self.threshold or frame.create or any((frame.l1,frame.r1,frame.up,
                frame.down,frame.left,frame.right,frame.cross,frame.circle,frame.square,frame.triangle,frame.r3))):
            self.command_first_tap = None
            self.command_press_valid = False
        return False

    def cancel(self):
        if self.mode == 'COMMAND':
            self.cleanup()
            return
        # Escape reaches the drag/overlay before mouse-up can commit selection.
        cancel_chat = (self.mode == 'IDLE' and not self.trigger and not self.trigger_blocked
                       and not self.dictation_toggle_active and self.pending_dictation_at is None
                       and self.dictation_double_at is None)
        try:
            if self.mode != 'APP_SWITCHER':
                for key in reversed(self.key_order.copy()):
                    if key in self.held_keys:
                        self.key(key, False)
            self.pulse('ESC')
        finally:
            self.mode = 'IDLE'
            self.cleanup()
        if cancel_chat:
            self.stop_chat()

    def finish_drag(self):
        if self.held_mouse:
            self.mouse(self.held_mouse, False)
        self.mode = 'IDLE'
        self.snip_ready_at = self.snip_deadline = self.snip_watch = None

    def abandon_screenshot(self, reason, escape=True):
        # Escape must reach the overlay before mouse-up, which could commit a region.
        if escape:
            self.pulse('ESC')
        self.finish_drag()
        if self.gesture:
            self.gesture['physical'] = True
        self.repeat_at = None
        self.notice = reason

    def maintain_screenshot(self, frame, now):
        """Lifecycle recovery must run even while keyboard modifiers are held."""
        if not self.mode.startswith('SNIP'):
            return False
        signal = self.snip_watch() if self.snip_watch is not None else None
        if signal:
            # A clipboard change/Escape is a recovery signal, not proof of success.
            self.abandon_screenshot('Screenshot selection ended. Desktop controls restored.',
                                    escape=signal != 'escape')
            return signal == 'escape'
        if self.snip_deadline is not None and now >= self.snip_deadline:
            self.abandon_screenshot('Screenshot timed out after 30 seconds. Press R3 to try again.')
            return False
        # A normal command exits an abandoned overlay before performing its action.
        # A simultaneous R3 edge still belongs to selection, not editing.
        if not (frame.r3 and not self.prev.r3):
            command = any(getattr(frame, name) and not getattr(self.prev, name)
                          for name in ('l1', 'r1', 'up', 'down', 'left', 'right',
                                       'cross', 'circle', 'square', 'triangle', 'create'))
            trigger = ((frame.l2 >= self.threshold and self.prev.l2 < self.threshold)
                       or (frame.r2 >= self.threshold and self.prev.r2 < self.threshold))
            if command or trigger:
                self.abandon_screenshot('Screenshot cancelled to run the selected command.')
        return False

    def selection(self, frame, now):
        if self.mode == 'SNIP_OPENING' and now >= self.snip_ready_at:
            self.mode = 'SNIP_READY'
        if frame.r3 and not self.prev.r3:
            if self.mode == 'SNIP_DRAGGING':
                self.finish_drag()
            elif self.mode == 'SNIP_READY':
                self.mouse('LEFT', True, owner='screenshot')
                self.mode = 'SNIP_DRAGGING'
                self.snip_deadline = now + self.snip_timeout
            elif self.mode == 'IDLE' and not self.held_mouse:
                self.notice = ''
                watch = self.watch_screenshot()
                self.start_screenshot()
                self.snip_watch = watch
                self.mode = 'SNIP_OPENING'
                self.snip_ready_at = now + self.snip_open_delay
                self.snip_deadline = now + self.snip_timeout

    def pointer_stick(self, frame, now):
        elapsed = 0 if self.pointer_at is None else min(max(now - self.pointer_at, 0), .05)
        self.pointer_at = now
        magnitude = hypot(frame.right_x, frame.right_y)
        if magnitude <= self.right_deadzone:
            self.right_remainder = [0., 0.]
            return
        travel = (min(magnitude, 1) - self.right_deadzone) / (1 - self.right_deadzone)
        distance = self.right_speed * travel ** self.right_acceleration * elapsed
        self.relative('move', frame.right_x / magnitude * distance,
                      frame.right_y / magnitude * distance, self.right_remainder)

    def key(self, k, down):
        self.emit('key',k,down)
        if down:
            if k not in self.held_keys:
                self.key_order.append(k)
            self.held_keys.add(k)
        else:
            self.held_keys.discard(k)
            if k in self.key_order:
                self.key_order.remove(k)

    def pulse(self,k):
        self.key(k,True); self.key(k,False)

    def mouse(self,b,down,owner='touchpad'):
        self.emit('mouse',b,down)
        self.held_mouse = b if down else None
        self.mouse_owner = owner if down else None

    def cleanup(self):
        # Release only keys owned by this engine, modifiers in reverse order.
        self.armed = False
        errors = []
        if self.mode == 'COMMAND':
            try:
                self.command_action('cancel')
            except Exception as error:
                errors.append(error)
        if self.mode.startswith('SNIP') or self.mode == 'APP_SWITCHER':
            try:
                self.pulse('ESC')
            except Exception as error:
                errors.append(error)
        if self.held_mouse:
            try: self.mouse(self.held_mouse,False)
            except Exception as e: errors.append(e)
        for k in list(dict.fromkeys((*reversed(self.key_order),*reversed(self.shortcut),*self.held_keys))):
            if k in self.held_keys:
                try: self.key(k,False)
                except Exception as e: errors.append(e)
        if errors: raise errors[0]
        self.reset()

    def command_completed(self):
        """Allow a fresh L2 command without replaying controls held during the last one."""
        self.mode = 'IDLE'
        self.armed = self.prev.neutral() and not self.held_keys and not self.held_mouse
        self.command_rearm = not self.armed and not self.held_keys and not self.held_mouse
        self.l2_pressed = self.prev.l2 > self.release_threshold
        self.command_first_tap = self.command_press_at = None
        self.command_press_valid = False

    def step(self, f, now):
        if not self.armed:
            if f.neutral():
                self.armed = True
                self.command_rearm = False
            elif self.command_rearm:
                # Only L2/L3 work in this state. Navigation and held buttons
                # still require neutral input, so a new target gets no stray clicks.
                if f.l3 and not self.prev.l3:
                    self.cancel()
                    return
                self.command_input(Frame(l2=f.l2, r2=f.r2), now)
            self.prev = f
            return
        p = self.prev
        if self.dictation_double_at is not None and now-self.dictation_double_at > .5:
            self.dictation_double_at = None
        if f.l3 and not p.l3:
            self.cancel()
            return
        if self.maintain_screenshot(f, now):
            self.prev = f
            return
        if self.command_input(f, now):
            return
        if self.switch_apps(f, now):
            self.window_gesture = None
            self.gesture = None
            self.pending_dictation_at = self.dictation_double_at = None
            if f.r2 >= self.threshold:
                self.r2_latched = True
            elif f.r2 <= self.release_threshold:
                self.r2_latched = False
            self.pointer_stick(f, now)
            self.prev = f
            return
        self.dictation(f, now)
        # Do not send editing shortcuts with Ctrl+Win held.
        safe_shortcuts = (not self.trigger and not self.trigger_blocked and not self.r2_latched
                          and self.modifiers_clear())
        if safe_shortcuts or self.mode == 'SNIP_DRAGGING':
            self.selection(f, now)
        if safe_shortcuts and self.mode == 'IDLE':
            for button, target in (('l1','chatgpt'), ('r1','claude'), ('up','browser'),
                                   ('down','outlook'), ('left','explorer')):
                if target in self.application_targets and getattr(f, button) and not getattr(p, button):
                    self.finish_drag()
                    self.activate(target)
            for button, key in (('square','C'), ('triangle','V')):
                if getattr(f, button) and not getattr(p, button):
                    self.finish_drag()
                    self.shortcut_pulse((self.edit_modifier, key))
            if f.cross and not p.cross: self.pulse('ENTER')
            if f.circle and not p.circle:
                self.pulse('BACKSPACE'); self.repeat_at = now + .42
            elif f.circle and self.repeat_at is not None and now >= self.repeat_at:
                self.pulse('BACKSPACE'); self.repeat_at = now + .065
        if not f.circle or self.trigger or self.trigger_blocked: self.repeat_at = None
        self.window_controls(f, now, safe_shortcuts and self.mode == 'IDLE' and not self.held_mouse)
        self.touch(f,p,now)
        self.scroll_stick(f, now)
        self.pointer_stick(f, now)
        self.prev = f

    def scroll_stick(self, frame, now):
        if (max(abs(frame.left_x), abs(frame.left_y)) <= STICK_DEADZONE or frame.l3 or self.trigger
                or self.trigger_blocked or not self.modifiers_clear()):
            self.stick_scroll_at = None
            self.stick_scroll_direction = [0, 0]
            self.stick_scroll_remainder = [0., 0.]
            return

        previous_time = self.stick_scroll_at
        self.stick_scroll_at = now
        elapsed = 0 if previous_time is None else max(0, min(now - previous_time, .05))
        scroll = [0, 0]
        # Positive horizontal wheel units move right; positive vertical units move up.
        # Separate deadzones/rates let diagonal movement scroll both axes without
        # resetting one axis when the other changes direction or returns to center.
        for axis, value in enumerate((frame.left_x, -frame.left_y)):
            magnitude = abs(value)
            if magnitude <= STICK_DEADZONE:
                self.stick_scroll_direction[axis] = 0
                self.stick_scroll_remainder[axis] = 0.
                continue
            direction = 1 if value > 0 else -1
            if direction != self.stick_scroll_direction[axis]:
                self.stick_scroll_direction[axis] = direction
                self.stick_scroll_remainder[axis] = 0.
                scroll[axis] = direction * WHEEL_DETENT
                continue
            travel = (magnitude - STICK_DEADZONE) / (1 - STICK_DEADZONE)
            detents_per_second = 2 + 14 * travel**2
            self.stick_scroll_remainder[axis] += elapsed * detents_per_second
            detents = int(self.stick_scroll_remainder[axis])
            if detents:
                self.stick_scroll_remainder[axis] -= detents
                scroll[axis] = direction * detents * WHEEL_DETENT
        if any(scroll):
            self.emit('scroll', *scroll)

    def relative(self,kind,dx,dy,remainder):
        remainder[0] += dx; remainder[1] += dy
        x,y = map(int,remainder)
        remainder[0] -= x; remainder[1] -= y
        if x or y: self.emit(kind,x,y)

    def zoom(self, steps):
        """Short owned modifier pulses, released even if zoom injection fails."""
        if not steps or self.held_keys or not self.modifiers_clear():
            return
        keys = self.zoom_shortcuts[0 if steps > 0 else 1] if self.zoom_shortcuts else ('CTRL',)
        try:
            if self.zoom_shortcuts:
                for _ in range(abs(steps)):
                    self.shortcut_pulse(keys)
            else:
                self.key('CTRL', True)
                self.emit('scroll', 0, steps * WHEEL_DETENT)
        finally:
            errors = []
            for key in reversed(keys):
                if key in self.held_keys:
                    try:
                        self.key(key, False)
                    except Exception as error:
                        errors.append(error)
            if errors:
                raise errors[0]

    def two_finger(self, a, b, gesture):
        """Arbitrate pan versus pinch once per contact pair, with no blocking timer."""
        ids = sorted(a)
        def geometry(points):
            first, second = (points[i] for i in ids)
            return ((first[0]+second[0])/2, (first[1]+second[1])/2,
                    hypot(first[0]-second[0], (first[1]-second[1])*.5))
        cx, cy, span = geometry(a)
        previous_x, previous_y, previous_span = geometry(b)
        two = gesture.get('two')
        if two is None:
            two = {'kind': 'pending', 'origin': (previous_x,previous_y,previous_span),
                   'span': previous_span, 'remainder': 0.}
            gesture['two'] = two
        origin_x, origin_y, origin_span = two['origin']
        separation = abs(span-origin_span)
        translation = hypot(cx-origin_x, (cy-origin_y)*.5)
        if two['kind'] == 'pending':
            if separation >= min(.025,self.pinch_step*.65) and separation > translation*1.6:
                two['kind'] = 'pinch'
                gesture['physical'] = True  # A pinch must never end as a right-click.
                self.scroll_remainder = [0.,0.]
            elif translation >= .006 and separation < translation*1.4:
                two['kind'] = 'scroll'
                previous_x, previous_y = origin_x, origin_y
        if two['kind'] == 'pinch':
            change = span-two['span']
            two['span'] = span
            if not self.pinch_enabled:
                two['remainder'] = 0.
                return
            two['remainder'] += change
            count = int((abs(two['remainder'])+1e-9)/self.pinch_step)
            if count:
                direction = 1 if two['remainder'] > 0 else -1
                self.zoom(min(3,count)*direction)
                # Do not replay a large report jump as a queue of delayed zooms.
                two['remainder'] -= count*self.pinch_step*direction
                if abs(two['remainder']) < 1e-9:
                    two['remainder'] = 0.
            return
        if two['kind'] == 'scroll':
            i,j = ids
            u = (a[i][0]-b[i][0],a[i][1]-b[i][1])
            v = (a[j][0]-b[j][0],a[j][1]-b[j][1])
            if u[0]*v[0]+u[1]*v[1] >= 0:
                gain = self.scroll_gain * WHEEL_DETENT * (-1 if self.natural_scroll else 1)
                self.relative('scroll',(cx-previous_x)*gain,-(cy-previous_y)*gain,self.scroll_remainder)

    def touch(self,f,p,now):
        a = {i:(x,y) for i,x,y in f.fingers}
        b = {i:(x,y) for i,x,y in p.fingers}
        n,m = len(a),len(b)
        if n and not m:
            self.gesture = {'start':now,'max':n,'motion':0.,'physical':bool(p.click or f.click)}
        g = self.gesture
        if g and n:
            g['max'] = max(g['max'],n)
            if a.keys() != b.keys():
                g['two'] = None
                self.pointer_remainder = [0.,0.]
                self.scroll_remainder = [0.,0.]
                if n == m:
                    g['physical'] = True  # A replaced contact is not a tap.
            if a.keys()==b.keys():
                dx=sum(a[i][0]-b[i][0] for i in a)/n
                dy=sum(a[i][1]-b[i][1] for i in a)/n
                g['motion'] += max(hypot(a[i][0]-b[i][0],a[i][1]-b[i][1]) for i in a)
                if n==1 and self.held_mouse != 'RIGHT':
                    # Touchpad is roughly 2:1, compensate normalized y.
                    self.relative('move', dx*self.pointer_gain,dy*self.pointer_gain*.5,self.pointer_remainder)
                elif n==2:
                    if (not self.held_mouse and not f.click and self.mode == 'IDLE'
                            and not self.trigger and not self.trigger_blocked and self.modifiers_clear()):
                        self.two_finger(a,b,g)
                    else:
                        g['two'] = None
                        g['physical'] = True
                        self.scroll_remainder = [0.,0.]
        selection_owns_mouse = self.mode != 'IDLE'
        if g and selection_owns_mouse:
            g['physical'] = True
        if f.click and not p.click and not self.held_mouse:
            if g: g['physical']=True
            # A real touchpad press can draw a native screenshot rectangle too.
            self.mouse('RIGHT' if n>=2 and not selection_owns_mouse else 'LEFT',True)
            if self.mode.startswith('SNIP'):
                self.mode = 'SNIP_DRAGGING'
                self.snip_deadline = now + self.snip_timeout
        elif p.click and not f.click and self.held_mouse and self.mouse_owner == 'touchpad':
            if self.mode.startswith('SNIP'):
                self.finish_drag()
            else:
                self.mouse(self.held_mouse,False)
        if g and not n:
            if self.tap_enabled and not selection_owns_mouse and not g['physical'] and not f.click and not p.click and now-g['start']<=.25 and g['motion']<=.018:
                button='RIGHT' if g['max']==2 else 'LEFT'
                self.mouse(button,True); self.mouse(button,False)
            self.gesture=None
            self.pointer_remainder=[0.,0.]
            self.scroll_remainder=[0.,0.]
