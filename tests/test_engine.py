import unittest
from rosense.core.engine import Engine,Frame

class TestEngine(unittest.TestCase):
    def setUp(self):
        self.events=[];self.e=Engine(lambda *x:self.events.append(x));self.e.step(Frame(),0)
    def step(self,t,**kw):self.e.step(Frame(**kw),t)
    def test_trigger_hysteresis(self):
        self.step(.1,r2=.7);self.step(.2,r2=.5);self.step(.3,r2=.39)
        self.assertEqual(self.events,[('key','CTRL',True),('key','WIN',True),('key','WIN',False),('key','CTRL',False)])
    def test_double_tap(self):
        for t,r in [(.1,.8),(.17,0),(.25,.8),(.32,0)]:self.step(t,r2=r)
        cycle = [('key','CTRL',True),('key','WIN',True),
                 ('key','WIN',False),('key','CTRL',False)]
        self.assertEqual(self.events, cycle * 2)
    def test_enter_once(self):
        self.step(.1,cross=True);self.step(.2,cross=True);self.step(.3)
        self.assertEqual(self.events,[('key','ENTER',True),('key','ENTER',False)])
    def test_backspace_repeat(self):
        self.step(.1,circle=True);self.step(.3,circle=True);self.step(.6,circle=True);self.step(.7);self.step(.8)
        self.assertEqual(self.events.count(('key','BACKSPACE',True)),2)
    def test_l3_with_r3_cancels_without_starting_a_screenshot(self):
        self.step(.1,l3=True);self.step(.2,l3=True,r3=True);self.step(.3,l3=True,r3=True)
        self.assertEqual(self.events,[('key','ESC',True),('key','ESC',False)])
    def test_cancel_releases_modifiers(self):
        self.step(.1,r2=.8);self.step(.15,r2=.8,l3=True)
        self.step(.2,r2=.8);self.step(.25,r2=.8,l3=True)
        self.assertEqual(self.events[-4:],[('key','WIN',False),('key','CTRL',False),('key','ESC',True),('key','ESC',False)])
    def test_disconnect_rearm(self):
        self.step(.1,r2=.9);self.e.cleanup();n=len(self.events);self.step(.2,r2=.9);self.assertEqual(len(self.events),n);self.step(.3);self.step(.4,r2=.9);self.assertEqual(len(self.events),n+2)
    def test_pointer_no_initial_jump(self):
        self.step(.1,fingers=((0,.2,.3),));self.assertFalse(self.events);self.step(.2,fingers=((0,.3,.3),));self.assertTrue(self.events[0][0]=='move');self.step(.4);n=len(self.events);self.step(.5,fingers=((0,.9,.9),));self.assertEqual(len(self.events),n)
    def test_single_tap(self):
        self.step(.1,fingers=((0,.2,.3),));self.step(.2);self.assertEqual(self.events,[('mouse','LEFT',True),('mouse','LEFT',False)])
    def test_two_finger_tap(self):
        self.step(.1,fingers=((0,.2,.3),(1,.4,.3)));self.step(.2);self.assertEqual(self.events,[('mouse','RIGHT',True),('mouse','RIGHT',False)])
    def test_physical_click_drag(self):
        self.step(.1,click=True,fingers=((0,.2,.3),));self.step(.2,click=True,fingers=((0,.3,.4),));self.step(.3,fingers=((0,.3,.4),));self.step(.4)
        self.assertEqual(self.events[0],('mouse','LEFT',True));self.assertEqual(self.events[-1],('mouse','LEFT',False));self.assertEqual(len(self.events),3)
    def test_two_finger_scroll(self):
        self.step(.1,fingers=((0,.2,.3),(1,.4,.3)));self.step(.2,fingers=((0,.2,.5),(1,.4,.5)));self.step(.3)
        self.assertEqual(self.events, [('scroll', 0, 384)])
    def test_horizontal_scroll_direction(self):
        self.e.natural_scroll = False
        self.step(.1, fingers=((0,.125,.25),(1,.375,.25)))
        self.step(.2, fingers=((0,.25,.25),(1,.5,.25)))
        self.step(.3)
        self.assertEqual(self.events, [('scroll', 240, 0)])
    def test_two_finger_click(self):
        self.step(.1,click=True,fingers=((0,.2,.3),(1,.4,.3)));self.step(.2);self.assertEqual(self.events,[('mouse','RIGHT',True),('mouse','RIGHT',False)])
    def test_cleanup_mouse(self):
        self.step(.1,click=True);self.e.cleanup();self.assertEqual(self.events,[('mouse','LEFT',True),('mouse','LEFT',False)])
    def test_disabled_pinch_does_not_scroll(self):
        self.e.pinch_enabled = False
        self.step(.1,fingers=((0,.2,.3),(1,.4,.3)));self.step(.2,fingers=((0,.1,.3),(1,.5,.3)));self.step(.3);self.assertFalse(self.events)
    def test_two_finger_transition_no_jump(self):
        self.step(.1,fingers=((0,.2,.3),(1,.4,.3)))
        self.step(.2,fingers=((1,.5,.5),))
        self.assertFalse(self.events)
        self.step(.3,fingers=((1,.625,.5),))
        self.step(.4)
        self.assertEqual(self.events,[('move',200,0)])
    def test_slot_replacement_is_not_click_or_move(self):
        self.step(.1, fingers=((0,.25,.25),))
        self.step(.2, fingers=((1,.75,.75),))
        self.step(.3)
        self.assertEqual(self.events, [])
    def test_two_taps_generate_two_clicks(self):
        for t in (.1, .25):
            self.step(t, fingers=((0,.25,.25),))
            self.step(t+.05)
        self.assertEqual(self.events, [('mouse','LEFT',True),('mouse','LEFT',False)] * 2)
    def test_preheld_modifier_blocks_until_r2_released(self):
        self.e.modifiers_clear = lambda: False
        self.step(.1, r2=.8)
        self.e.modifiers_clear = lambda: True
        self.step(.2, r2=.8)
        self.assertEqual(self.events, [])
        self.step(.3)
        self.step(.4, r2=.8)
        self.assertEqual(self.events, [('key','CTRL',True),('key','WIN',True)])
    def test_stick_scrolls_in_both_directions_and_stops_at_center(self):
        self.step(.01, left_y=-.1)
        self.step(.02, left_y=-.8)
        self.step(.03, left_y=.8)
        self.step(.04)
        self.step(.5)
        self.assertEqual(self.events, [('scroll', 0, 120), ('scroll', 0, -120)])

    def test_stick_scrolls_faster_at_full_tilt(self):
        def scroll_count(tilt):
            self.e.cleanup()
            self.events.clear()
            self.step(0)
            for tick in range(1, 101):
                self.step(tick / 100, left_y=tilt)
            return sum(-event[2] for event in self.events)
        slow = scroll_count(.4)
        fast = scroll_count(1)
        self.assertGreater(slow, 120)
        self.assertGreater(fast, slow)

    def test_stick_requires_center_after_cleanup(self):
        self.step(.01, left_y=1)
        self.e.cleanup()
        self.events.clear()
        self.step(.02, left_y=1)
        self.assertEqual(self.events, [])
        self.step(.03)
        self.step(.04, left_y=1)
        self.assertEqual(self.events, [('scroll', 0, -120)])

    def test_stick_does_not_scroll_with_r2_or_cancel(self):
        self.step(.01, left_y=1, r2=.9)
        self.step(.02, left_y=1, r2=.9, l3=True)
        self.step(.025, left_y=1, r2=.9)
        self.step(.03, left_y=1, r2=.9, l3=True)
        self.step(.04, left_y=1)
        self.assertFalse(any(event[0] == 'scroll' for event in self.events))
        self.assertIn(('key', 'ESC', True), self.events)

    def test_cleanup_retries_only_unsent_key_up(self):
        self.step(.1, r2=.8, click=True)
        def fail_key_up(kind, value, down):
            if (kind, value, down) == ('key', 'WIN', False):
                raise OSError('rejected')
            self.events.append((kind, value, down))
        self.e.emit = fail_key_up
        with self.assertRaises(OSError):
            self.e.cleanup()
        self.assertFalse(self.e.armed)
        self.assertEqual(self.e.held_keys, {'WIN'})
        self.assertIsNone(self.e.held_mouse)
        self.e.emit = lambda *event: self.events.append(event)
        self.e.cleanup()
        self.e.cleanup()
        self.assertEqual(self.events[-3:], [
            ('mouse','LEFT',False),('key','CTRL',False),('key','WIN',False)])
if __name__=='__main__':unittest.main()
