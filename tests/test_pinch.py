import unittest

from rosense.core.engine import Engine, Frame
from rosense.platform.macos.input import MacInput


class TestPinch(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(lambda *event: self.events.append(event))
        self.engine.step(Frame(), 0)

    def span(self, now, distance, center=.5, **kw):
        self.engine.step(Frame(fingers=((0,center-distance/2,.5),
                                       (1,center+distance/2,.5)), **kw), now)

    def wheel(self):
        return [event[2] for event in self.events if event[0] == 'scroll']

    def test_spreading_fingers_zooms_in_without_clicking_on_lift(self):
        self.span(.1,.2)
        self.span(.2,.3)
        self.engine.step(Frame(),.3)
        self.assertEqual(self.events,[('key','CTRL',True),('scroll',0,240),('key','CTRL',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_closing_fingers_zooms_out(self):
        self.span(.1,.4)
        self.span(.2,.3)
        self.assertEqual(self.wheel(),[-240])

    def test_one_stationary_finger_can_anchor_a_pinch(self):
        self.engine.step(Frame(fingers=((0,.2,.5),(1,.4,.5))),.1)
        self.engine.step(Frame(fingers=((0,.2,.5),(1,.5,.5))),.2)
        self.assertEqual(self.wheel(),[240])

    def test_vertical_pinch_compensates_for_pad_aspect_ratio(self):
        self.engine.step(Frame(fingers=((0,.5,.2),(1,.5,.6))),.1)
        self.engine.step(Frame(fingers=((0,.5,.1),(1,.5,.7))),.2)
        self.assertEqual(self.wheel(),[240])

    def test_small_report_changes_accumulate_into_zoom(self):
        self.span(.1,.2)
        for i in range(1,7):
            self.span(.1+i*.01,.2+i*.01)
        self.assertEqual(self.wheel(),[120])

    def test_stationary_contact_jitter_does_not_zoom(self):
        self.span(.1,.2)
        for i,span in enumerate((.201,.199,.202,.198,.2)):
            self.span(.2+i*.1,span)
        self.engine.step(Frame(),1)
        self.assertEqual(self.events,[])

    def test_exact_step_boundary_is_not_lost_to_float_rounding(self):
        self.span(.1,.2)
        self.span(.2,.24)
        self.assertEqual(self.wheel(),[120])

    def test_midpoint_drift_during_pinch_does_not_pan(self):
        self.span(.1,.2)
        self.span(.2,.3)
        self.events.clear()
        self.span(.3,.3,center=.6)
        self.assertEqual(self.events,[])

    def test_scroll_is_not_reinterpreted_as_zoom_until_contacts_lift(self):
        self.span(.1,.2)
        self.span(.2,.2,center=.6)
        self.assertTrue(self.events)
        self.assertFalse(any(event[0]=='key' for event in self.events))
        self.events.clear()
        self.span(.3,.4,center=.6)
        self.assertEqual(self.events,[])

    def test_finger_id_replacement_and_order_do_not_cause_zoom(self):
        self.span(.1,.2)
        self.engine.step(Frame(fingers=((1,.6,.5),(0,.4,.5))),.2)
        self.assertEqual(self.events,[])
        self.engine.step(Frame(fingers=((0,.1,.5),(9,.9,.5))),.3)
        self.engine.step(Frame(),.4)
        self.assertEqual(self.events,[])

    def test_disable_pinch_does_not_turn_it_into_scrolling_or_a_click(self):
        self.engine.pinch_enabled = False
        self.span(.1,.2)
        self.span(.2,.4)
        self.engine.step(Frame(),.3)
        self.assertEqual(self.events,[])

    def test_dictation_suppresses_zoom_and_does_not_replay_it_after_release(self):
        self.span(.1,.2,r2=.8)
        self.span(.2,.5,r2=.8)
        self.span(.3,.5)
        self.assertFalse(self.wheel())
        self.assertEqual(self.engine.held_keys,set())

    def test_physical_modifier_suppresses_zoom_without_being_released(self):
        self.engine.modifiers_clear = lambda: False
        self.span(.1,.2)
        self.span(.2,.5)
        self.engine.modifiers_clear = lambda: True
        self.span(.3,.5)
        self.assertEqual(self.events,[])

    def test_screenshot_and_drag_suppress_zoom(self):
        self.engine.mode = 'SNIP_READY'
        self.span(.1,.2)
        self.span(.2,.4)
        self.assertEqual(self.events,[])
        self.engine.cleanup()
        self.engine.step(Frame(),.3)
        self.engine.mouse('LEFT',True)
        self.events.clear()
        self.span(.4,.2)
        self.span(.5,.4)
        self.assertEqual(self.events,[])
        self.engine.cleanup()
        self.assertIsNone(self.engine.held_mouse)

    def test_disconnect_discards_pinch_progress_and_requires_neutral_input(self):
        self.span(.1,.2)
        self.span(.2,.23)
        self.engine.cleanup()
        self.events.clear()
        self.span(.3,.5)
        self.assertEqual(self.events,[])
        self.assertIsNone(self.engine.gesture)

    def test_failed_wheel_injection_still_releases_control(self):
        def emit(kind,a,b):
            if kind == 'scroll':
                raise OSError('rejected')
            self.events.append((kind,a,b))
        self.engine.emit = emit
        with self.assertRaises(OSError):
            self.engine.zoom(1)
        self.assertEqual(self.events,[('key','CTRL',True),('key','CTRL',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_large_report_jump_is_bounded_without_delayed_zoom_queue(self):
        self.span(.1,.2)
        self.span(.2,.8)
        self.assertEqual(self.wheel(),[360])
        self.events.clear()
        self.span(.3,.8)
        self.assertEqual(self.events,[])

    def test_mac_uses_native_zoom_shortcuts_with_all_modifiers_released(self):
        self.engine.zoom_shortcuts = (('CMD','SHIFT','='),('CMD','-'))
        self.engine.zoom(1)
        self.engine.zoom(-1)
        self.assertEqual(self.events,[('key','CMD',True),('key','SHIFT',True),
                         ('key','=',True),('key','=',False),('key','SHIFT',False),('key','CMD',False),
                         ('key','CMD',True),('key','-',True),('key','-',False),('key','CMD',False)])
        self.assertEqual(self.engine.held_keys,set())
        self.assertEqual((MacInput.keys['='],MacInput.keys['-']),(24,27))

    def test_failed_mac_zoom_releases_other_owned_modifiers(self):
        self.engine.zoom_shortcuts = (('CMD','SHIFT','='),('CMD','-'))
        def emit(kind,a,b):
            if a == '=' and b:
                raise OSError('rejected')
            self.events.append((kind,a,b))
        self.engine.emit = emit
        with self.assertRaises(OSError):
            self.engine.zoom(1)
        self.assertEqual(self.engine.held_keys,set())
        self.assertEqual(self.events[-2:],[('key','SHIFT',False),('key','CMD',False)])


if __name__ == '__main__':
    unittest.main()
