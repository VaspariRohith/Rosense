import unittest

from PIL import Image, ImageChops, ImageDraw

from rosense.controller.visual import PhotoControllerRenderer, VisualState, stick_offset
from rosense.core.engine import Engine, Frame


class TestVisualState(unittest.TestCase):
    def test_short_press_remains_visible_without_changing_the_input_frame(self):
        state = VisualState()
        state.sample(Frame(triangle=True), 1)
        released = Frame()
        state.sample(released, 1.01)
        self.assertTrue(state.snapshot(1.05).triangle)
        self.assertFalse(released.triangle)
        self.assertFalse(state.snapshot(1.10).triangle)

    def test_long_press_releases_immediately_after_the_minimum_display_time(self):
        state = VisualState()
        state.sample(Frame(l1=True), 1)
        state.sample(Frame(l1=True), 2)
        state.sample(Frame(), 2.01)
        self.assertFalse(state.snapshot(2.01).l1)

    def test_disconnect_clears_all_visual_latches(self):
        state = VisualState()
        state.sample(Frame(square=True, l3=True), 1)
        state.sample(None, 1.01)
        self.assertIsNone(state.snapshot(1.02))
        state.sample(Frame(), 1.03)
        self.assertFalse(state.snapshot(1.03).square)

    def test_diagonal_motion_is_clamped_and_small_jitter_is_ignored(self):
        self.assertEqual(stick_offset(.02,-.02,20), (0,0))
        x,y = stick_offset(1,1,20)
        self.assertLessEqual((x*x+y*y)**.5, 21)
        self.assertGreater(x, 0)
        self.assertEqual(x,y)

    def test_horizontal_left_stick_scrolls_without_mouse_or_keyboard_input(self):
        events = []
        engine = Engine(lambda *event: events.append(event))
        engine.step(Frame(), 0)
        engine.step(Frame(left_x=1), .1)
        engine.step(Frame(left_x=-1), .2)
        self.assertEqual(events, [('scroll', 120, 0), ('scroll', -120, 0)])


class TestPhotoAnimation(unittest.TestCase):
    def setUp(self):
        self.source = Image.new('RGBA',(670,480),'#dce5e9')
        draw = ImageDraw.Draw(self.source)
        # A distinctive texture lets us verify that the entire cap moves.
        x,y = round(670*.34),round(480*.45)
        draw.ellipse((x-36,y-36,x+36,y+36), fill='#566b7c')
        draw.rectangle((x-5,y-5,x+5,y+5), fill='#f51e14')
        self.renderer = PhotoControllerRenderer(self.source,(400,290))

    def test_face_press_fills_the_button_surface_and_release_restores_it(self):
        neutral = self.renderer.render(Frame()).copy()
        pressed = self.renderer.render(Frame(triangle=True))
        w,h = neutral.size
        box = (round(w*.785),round(h*.145),round(w*.815),round(h*.175))
        changed = ImageChops.difference(neutral.convert('RGB'),pressed.convert('RGB')).crop(box)
        nonzero = sum(max(pixel)>10 for pixel in changed.get_flattened_data())
        self.assertGreater(nonzero, changed.width*changed.height*.6)
        self.assertEqual(self.renderer.render(Frame()).tobytes(),neutral.tobytes())

    def test_stick_texture_moves_with_horizontal_axis(self):
        def red_center(image):
            xs = [i%image.width for i,p in enumerate(image.get_flattened_data())
                  if p[0]>220 and p[1]<45 and p[2]<45]
            return sum(xs)/len(xs)
        neutral = self.renderer.render(Frame()).copy()
        moved = self.renderer.render(Frame(left_x=1))
        self.assertGreater(red_center(moved)-red_center(neutral), 5)
        self.assertEqual(self.renderer.render(None).tobytes(),neutral.tobytes())

    def test_shoulder_press_changes_a_filled_surface(self):
        neutral = self.renderer.render(Frame()).copy()
        pressed = self.renderer.render(Frame(l1=True))
        w,h = neutral.size
        region = (round(w*.15),0,round(w*.25),round(h*.08))
        diff = ImageChops.difference(neutral.convert('RGB'),pressed.convert('RGB')).crop(region)
        self.assertGreater(sum(max(p)>10 for p in diff.get_flattened_data()), diff.width*diff.height*.3)

    def test_scene_layout_is_rejected_instead_of_adding_a_separate_control_diagram(self):
        with self.assertRaisesRegex(ValueError,'one front-view controller'):
            PhotoControllerRenderer(self.source,(400,290),'preview')

    def test_contacts_and_press_use_the_same_calibrated_touchpad_surface(self):
        geometry={'touchpad':[(.3,.10),(.7,.10),(.65,.35),(.35,.35)]}
        renderer=PhotoControllerRenderer(self.source,(400,290),geometry=geometry)
        neutral=renderer.render(Frame()).copy()
        pressed=renderer.render(Frame(click=True))
        x,y=renderer.touch_point(.5,.5)
        self.assertNotEqual(neutral.getpixel((round(x),round(y))),pressed.getpixel((round(x),round(y))))
        self.assertEqual(renderer.touch_point(-1,-1),(.3*renderer.size[0],.1*renderer.size[1]))
        self.assertEqual(renderer.touch_point(2,2),(.65*renderer.size[0],.35*renderer.size[1]))

    def test_calibrated_button_press_changes_the_real_button_location(self):
        geometry={'buttons':{'triangle':(.8,.23)}}
        renderer=PhotoControllerRenderer(self.source,(400,290),geometry=geometry)
        neutral=renderer.render(Frame()).copy()
        pressed=renderer.render(Frame(triangle=True))
        x,y=round(.8*neutral.width),round(.23*neutral.height)
        self.assertNotEqual(neutral.getpixel((x,y)),pressed.getpixel((x,y)))

    def test_unchanged_frames_reuse_the_bitmap(self):
        first = self.renderer.render(Frame())
        self.assertIs(first,self.renderer.render(Frame()))

    def test_initial_unmapped_widget_size_can_render_without_errors(self):
        renderer = PhotoControllerRenderer(self.source,(1,1),'front')
        self.assertEqual(renderer.render(Frame(l1=True,triangle=True,left_x=1)).size,(1,1))


if __name__ == '__main__':
    unittest.main()
