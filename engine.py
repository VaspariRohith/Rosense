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

    def neutral(self):
        return (self.r2 < .15 and abs(self.left_y) <= STICK_DEADZONE
                and not any((self.cross,self.circle,self.l3,self.r3,self.click,self.fingers)))

class Engine:
    def __init__(self, emit, modifiers_clear=lambda: True):
        self.emit = emit
        self.modifiers_clear = modifiers_clear
        self.threshold = .65
        self.release_threshold = .40
        self.pointer_gain = 1600
        self.scroll_gain = 16
        self.natural_scroll = True
        self.shortcut = ('CTRL','WIN')
        self.tap_enabled = True
        self.reset()

    def reset(self):
        self.armed = False
        self.prev = Frame()
        self.trigger = False
        self.trigger_blocked = False
        self.held_keys = set()
        self.held_mouse = None
        self.repeat_at = None
        self.gesture = None
        self.pointer_remainder = [0.,0.]
        self.scroll_remainder = [0.,0.]
        self.stick_scroll_at = None
        self.stick_scroll_direction = 0
        self.stick_scroll_remainder = 0.

    def key(self, k, down):
        self.emit('key',k,down)
        if down: self.held_keys.add(k)
        else: self.held_keys.discard(k)

    def pulse(self,k):
        self.key(k,True); self.key(k,False)

    def mouse(self,b,down):
        self.emit('mouse',b,down)
        self.held_mouse = b if down else None

    def cleanup(self):
        # Release only keys owned by this engine, modifiers in reverse order.
        self.armed = False
        errors = []
        if self.held_mouse:
            try: self.mouse(self.held_mouse,False)
            except Exception as e: errors.append(e)
        for k in list(dict.fromkeys((*reversed(self.shortcut),*self.held_keys))):
            if k in self.held_keys:
                try: self.key(k,False)
                except Exception as e: errors.append(e)
        if errors: raise errors[0]
        self.reset()

    def step(self, f, now):
        if not self.armed:
            if f.neutral(): self.armed = True
            self.prev = f
            return
        p = self.prev
        chord = f.l3 and f.r3
        if chord and not (p.l3 and p.r3):
            # Release push-to-talk before Escape, so it is not modified.
            self.cleanup()
            self.pulse('ESC')
            return
        if f.r2 <= self.release_threshold:
            self.trigger_blocked = False
        if not self.trigger and not self.trigger_blocked and f.r2 >= self.threshold:
            if self.modifiers_clear():
                for k in self.shortcut: self.key(k,True)
                self.trigger = True
            else:
                self.trigger_blocked = True
        elif self.trigger and f.r2 <= self.release_threshold:
            for k in reversed(self.shortcut): self.key(k,False)
            self.trigger = False
        # Do not send editing shortcuts with Ctrl+Win held.
        if not self.trigger and not self.trigger_blocked:
            if f.cross and not p.cross: self.pulse('ENTER')
            if f.circle and not p.circle:
                self.pulse('BACKSPACE'); self.repeat_at = now + .42
            elif f.circle and self.repeat_at is not None and now >= self.repeat_at:
                self.pulse('BACKSPACE'); self.repeat_at = now + .065
        if not f.circle or self.trigger or self.trigger_blocked: self.repeat_at = None
        self.touch(f,p,now)
        self.scroll_stick(f, now)
        self.prev = f

    def scroll_stick(self, frame, now):
        magnitude = abs(frame.left_y)
        if (magnitude <= STICK_DEADZONE or frame.l3 or self.trigger
                or self.trigger_blocked or not self.modifiers_clear()):
            self.stick_scroll_at = None
            self.stick_scroll_direction = 0
            self.stick_scroll_remainder = 0.
            return

        direction = 1 if frame.left_y < 0 else -1
        previous_time = self.stick_scroll_at
        self.stick_scroll_at = now
        if direction != self.stick_scroll_direction:
            self.stick_scroll_direction = direction
            self.stick_scroll_remainder = 0.
            self.emit('scroll', 0, direction * WHEEL_DETENT)
            return

        travel = (magnitude - STICK_DEADZONE) / (1 - STICK_DEADZONE)
        detents_per_second = 2 + 14 * travel**2
        self.stick_scroll_remainder += min(now - previous_time, .05) * detents_per_second
        detents = int(self.stick_scroll_remainder)
        if detents:
            self.stick_scroll_remainder -= detents
            self.emit('scroll', 0, direction * detents * WHEEL_DETENT)

    def relative(self,kind,dx,dy,remainder):
        remainder[0] += dx; remainder[1] += dy
        x,y = map(int,remainder)
        remainder[0] -= x; remainder[1] -= y
        if x or y: self.emit(kind,x,y)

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
                elif n==2 and not self.held_mouse:
                    i,j=list(a); u=(a[i][0]-b[i][0],a[i][1]-b[i][1]); v=(a[j][0]-b[j][0],a[j][1]-b[j][1])
                    if u[0]*v[0]+u[1]*v[1]<0: dx=dy=0
                    # Windows accepts signed wheel units, with 120 per detent.
                    gain = self.scroll_gain * 120 * (-1 if self.natural_scroll else 1)
                    self.relative('scroll',dx*gain,-dy*gain,self.scroll_remainder)
        if f.click and not p.click:
            if g: g['physical']=True
            self.mouse('RIGHT' if n>=2 else 'LEFT',True)
        elif p.click and not f.click and self.held_mouse:
            self.mouse(self.held_mouse,False)
        if g and not n:
            if self.tap_enabled and not g['physical'] and not f.click and not p.click and now-g['start']<=.25 and g['motion']<=.018:
                button='RIGHT' if g['max']==2 else 'LEFT'
                self.mouse(button,True); self.mouse(button,False)
            self.gesture=None
            self.pointer_remainder=[0.,0.]
            self.scroll_remainder=[0.,0.]
