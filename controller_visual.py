"""Presentation-only controller animation. Never emits desktop input."""
from dataclasses import replace
from math import hypot

FACE_COLORS = {'triangle': '#57d9a1', 'square': '#e585d1',
               'circle': '#f58d81', 'cross': '#71b9f6'}
BUTTONS = tuple(FACE_COLORS) + ('up', 'down', 'left', 'right', 'l1', 'r1', 'l3', 'r3', 'click')


class VisualState:
    """Keep very short presses visible without delaying any real input action."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.frame = None
        self.until = {}

    def sample(self, frame, now):
        if frame is None:
            self.reset()
            return
        for name in BUTTONS:
            if getattr(frame, name) and not (self.frame and getattr(self.frame, name)):
                self.until[name] = now + .09
        self.frame = frame

    def snapshot(self, now):
        if self.frame is None:
            return None
        return replace(self.frame, **{name: bool(getattr(self.frame, name) or
                                                now < self.until.get(name, 0))
                                      for name in BUTTONS})


def stick_offset(x, y, travel):
    """Radial travel clamp with a small visual dead zone to avoid idle jitter."""
    length = hypot(x, y)
    if length <= .06:
        return 0, 0
    factor = min(1, length) / length * travel
    return round(x * factor), round(y * factor)


class PhotoControllerRenderer:
    """Move actual stick-cap textures and shade filled button surfaces.

    Pillow is loaded only when photographic artwork is available. Compositing
    uses twice the display resolution so small controls keep smooth edges.
    """
    def __init__(self, photo, size, layout='front'):
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.Draw = Image, ImageDraw.Draw
        self.layout = layout
        width, height = (max(1, round(n)) for n in size)
        self.preview = layout == 'preview'
        if self.preview:
            self.size = (width, height)
            base = Image.new('RGBA', (width*2, height*2))
            reference = photo.copy()
            reference.thumbnail((width*2, round(height*1.2)), Image.Resampling.LANCZOS)
            base.alpha_composite(reference, ((base.width-reference.width)//2, 0))
        else:
            base = photo.copy()
            base.thumbnail((width*2, height*2), Image.Resampling.LANCZOS)
            self.size = (max(1, base.width//2), max(1, base.height//2))
            base = base.resize((self.size[0]*2, self.size[1]*2), Image.Resampling.LANCZOS)
        self.base = base
        self.w, self.h = base.size
        self.depth = max(2, round(self.w*.004))
        self.font = ImageFont.load_default(size=max(12, round(self.w*.023)))
        self.positions = ({'triangle': (.86,.79), 'square': (.825,.85),
                           'circle': (.895,.85), 'cross': (.86,.91),
                           'up': (.14,.79), 'down': (.14,.91),
                           'left': (.105,.85), 'right': (.175,.85),
                           'l3': (.36,.85), 'r3': (.62,.85),
                           'l1': (.14,.68), 'r1': (.86,.68)} if self.preview else
                          {'triangle': (.80,.16), 'square': (.73,.255),
                           'circle': (.875,.255), 'cross': (.80,.355),
                           'up': (.20,.18), 'down': (.20,.32),
                           'left': (.145,.255), 'right': (.255,.255),
                           'l3': (.34,.45), 'r3': (.655,.45),
                           'l1': (.20,.025), 'r1': (.80,.025)})
        self.stick_radius = max(2, round(self.w*(.034 if self.preview else .055)))
        self.face_radius = max(4, round(self.w*(.020 if self.preview else .031)))
        if self.preview:
            self._build_diagram()
        self.sticks = {name: self._stick_cap(name) for name in ('l3', 'r3')}
        self.signature = None
        self.last_image = None

    def center(self, name):
        x, y = self.positions[name]
        return round(x*self.w), round(y*self.h)

    def _build_diagram(self):
        draw = self.Draw(self.base)
        draw.rounded_rectangle((0, round(self.h*.64), self.w, self.h),
                               radius=14, fill='#14222e')
        draw.rounded_rectangle((self.w*.35,self.h*.655,self.w*.65,self.h*.705),
                               radius=5, fill='#435765')
        r = self.stick_radius
        for name in ('l3', 'r3'):
            x, y = self.center(name)
            draw.ellipse((x-r-7,y-r-7,x+r+7,y+r+7), fill='#0a141d')
            draw.ellipse((x-r,y-r,x+r,y+r), fill='#596c7c', outline='#92a3af', width=2)
            inset = min(5,r-1)
            draw.ellipse((x-r+inset,y-r+inset,x+r-inset,y+r-inset), outline='#354a5a', width=2)
        for name in tuple(FACE_COLORS) + ('up', 'down', 'left', 'right'):
            self._button(self.base, name, False)

    def _mask(self, name, size):
        mask = self.Image.new('L', size)
        draw = self.Draw(mask)
        width, height = size
        if name in FACE_COLORS:
            draw.ellipse((1,1,width-2,height-2), fill=255)
        else:
            # A directional-pad arm, with the point facing the center.
            if name in ('up', 'down'):
                points = [(width*.1,0),(width*.9,0),(width,height*.65),
                          (width*.5,height),(0,height*.65)]
                if name == 'down':
                    points = [(x,height-y) for x,y in points]
            else:
                points = [(0,height*.1),(0,height*.9),(width*.65,height),
                          (width,height*.5),(width*.65,0)]
                if name == 'right':
                    points = [(width-x,y) for x,y in points]
            draw.polygon(points, fill=255)
        return mask

    def _symbol(self, draw, name, box, color):
        left, top, right, bottom = box
        x, y = (left+right)/2, (top+bottom)/2
        r = min(right-left,bottom-top)*.23
        pen = max(2, round(self.w*.0027))
        if name == 'triangle':
            draw.line((x,y-r,x+r,y+r,x-r,y+r,x,y-r), fill=color, width=pen, joint='curve')
        elif name == 'square':
            draw.rectangle((x-r,y-r,x+r,y+r), outline=color, width=pen)
        elif name == 'circle':
            draw.ellipse((x-r,y-r,x+r,y+r), outline=color, width=pen)
        elif name == 'cross':
            draw.line((x-r,y-r,x+r,y+r), fill=color, width=pen)
            draw.line((x-r,y+r,x+r,y-r), fill=color, width=pen)

    def _button(self, image, name, pressed):
        x, y = self.center(name)
        radius = self.face_radius
        width, height = radius*2, radius*2
        if name not in FACE_COLORS:
            width, height = round(radius*1.7), round(radius*2)
            if name in ('left','right'):
                width, height = height, width
        left, top = x-width//2, y-height//2
        mask = self._mask(name, (width,height))
        if self.preview:
            cap = self.Image.new('RGBA', (width,height), '#425665')
        else:
            cap = self.base.crop((left,top,left+width,top+height))
        if pressed:
            color = FACE_COLORS.get(name, '#79e4c1')
            cap = self.Image.blend(cap, self.Image.new('RGBA', cap.size, color), .72)
            image.paste('#09141d', (left,top,left+width,top+height), mask)
        shift = self.depth if pressed else 0
        image.paste(cap, (left,top+shift), mask)
        draw = self.Draw(image)
        if pressed:
            # A dark upper edge and displaced surface suggest a depressed cap.
            draw.line((left+width*.25,top+shift,left+width*.75,top+shift),
                      fill='#273b47', width=max(2,self.depth))
        self._symbol(draw, name, (left,top+shift,left+width,top+height+shift),
                     '#ffffff' if pressed else FACE_COLORS.get(name, '#a5b9c6'))

    def _stick_cap(self, name):
        x, y = self.center(name)
        r = self.stick_radius
        cap = self.base.crop((x-r,y-r,x+r,y+r))
        mask = self.Image.new('L', cap.size)
        self.Draw(mask).ellipse((0,0,r*2-1,r*2-1), fill=255)
        return cap, mask

    def _stick(self, image, name, dx, dy, pressed):
        travel = self.w*(.017 if self.preview else .021)
        ox, oy = stick_offset(dx,dy,travel)
        if not (ox or oy or pressed):
            return
        x, y = self.center(name)
        r = self.stick_radius
        draw = self.Draw(image)
        draw.ellipse((x-r-1,y-r-1,x+r+1,y+r+1), fill='#192631', outline='#101c25', width=3)
        cap, mask = self.sticks[name]
        if pressed:
            cap = self.Image.blend(cap, self.Image.new('RGBA',cap.size,'#79e4c1'), .42)
            target = max(2, round(r*1.85))
            cap = cap.resize((target,target), self.Image.Resampling.LANCZOS)
            mask = mask.resize((target,target), self.Image.Resampling.LANCZOS)
            oy += self.depth
        image.paste(cap, (x+ox-cap.width//2,y+oy-cap.height//2), mask)

    def _shoulder(self, image, name, pressed):
        x, y = self.center(name)
        half_w, half_h = max(8,round(self.w*.073)), max(7,round(self.h*.026))
        y = max(half_h+3,y)
        draw = self.Draw(image)
        draw.rounded_rectangle((x-half_w,y-half_h,x+half_w,y+half_h+4),
                               radius=half_h*.55, fill='#08141e')
        shift = self.depth if pressed else 0
        box = (x-half_w+2,y-half_h+shift,x+half_w-2,y+half_h-2)
        draw.rounded_rectangle(box, radius=half_h*.45,
                               fill='#79e4c1' if pressed else '#607787')
        draw.line((box[0]+6,box[1]+2,box[2]-6,box[1]+2),
                  fill='#3b9d82' if pressed else '#9cb1bf', width=2)
        draw.text((x,y+shift//2), name.upper(), anchor='mm', font=self.font,
                  fill='#11212c' if pressed else '#eff5f8')

    def render(self, frame=None):
        buttons = tuple(bool(frame and getattr(frame,name)) for name in BUTTONS)
        axes = tuple(getattr(frame,name,0) if frame else 0 for name in
                     ('left_x','left_y','right_x','right_y'))
        offsets = (stick_offset(*axes[:2],self.w*.021), stick_offset(*axes[2:],self.w*.021))
        signature = buttons, offsets
        if signature == self.signature:
            return self.last_image
        self.signature = signature
        image = self.base.copy()
        if frame and frame.click:
            mask = self.Image.new('L',image.size)
            draw = self.Draw(mask)
            if self.preview:
                draw.rounded_rectangle((self.w*.35,self.h*.655,self.w*.65,self.h*.705),
                                       radius=5, fill=100)
            else:
                draw.polygon([(self.w*.30,self.h*.02),(self.w*.70,self.h*.02),
                              (self.w*.67,self.h*.30),(self.w*.33,self.h*.30)], fill=100)
            image.paste('#79e4c1',(0,0,self.w,self.h),mask)
        for name in tuple(FACE_COLORS) + ('up','down','left','right'):
            if frame and getattr(frame,name):
                self._button(image,name,True)
        self._stick(image,'l3',*axes[:2], bool(frame and frame.l3))
        self._stick(image,'r3',*axes[2:], bool(frame and frame.r3))
        for name in ('l1','r1'):
            self._shoulder(image,name, bool(frame and getattr(frame,name)))
        self.last_image = image.resize(self.size,self.Image.Resampling.LANCZOS)
        return self.last_image
