"""Two-axis stick scrolling, drift protection and safe input lifecycle."""
import unittest

from rosense.core.engine import Engine, Frame


class TestStickScrolling(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(lambda *event: self.events.append(event))
        self.engine.step(Frame(), 0)

    def step(self, now, **values):
        self.engine.step(Frame(**values), now)

    def test_horizontal_deadzone_and_center_stop(self):
        self.step(.01, left_x=.19, left_y=-.19)
        self.assertEqual(self.events, [])
        self.step(.02, left_x=.8)
        self.step(.03, left_x=-.8)
        self.step(.04)
        self.step(10)
        self.assertEqual(self.events, [('scroll', 120, 0), ('scroll', -120, 0)])

    def test_all_diagonals_emit_the_correct_two_axes(self):
        for x, y in ((1, -1), (-1, -1), (1, 1), (-1, 1)):
            with self.subTest(x=x, y=y):
                self.engine.cleanup()
                self.events.clear()
                self.step(0)
                self.step(.01, left_x=x, left_y=y)
                self.assertEqual(self.events, [('scroll', x*120, -y*120)])

    def test_changing_horizontal_axis_preserves_vertical_rate(self):
        self.step(.01, left_x=.6, left_y=.6)
        self.step(.06, left_x=.6, left_y=.6)
        self.step(.11, left_y=.6)
        self.step(.16, left_x=-.6, left_y=.6)
        self.step(.21, left_x=-.6, left_y=.6)
        self.assertEqual(self.events, [('scroll', 120, -120),
                                       ('scroll', -120, 0), ('scroll', 0, -120)])

    def test_horizontal_speed_increases_with_tilt(self):
        def distance(tilt):
            self.engine.cleanup()
            self.events.clear()
            self.step(0)
            for tick in range(1, 101):
                self.step(tick/100, left_x=tilt)
            self.assertTrue(all(event[2] == 0 for event in self.events))
            return sum(event[1] for event in self.events)
        slow = distance(.4)
        fast = distance(1)
        self.assertGreater(slow, 120)
        self.assertGreater(fast, slow)

    def test_held_horizontal_stick_cannot_rearm_after_disconnect(self):
        self.step(.01, left_x=1)
        self.engine.cleanup()
        self.events.clear()
        self.step(.02, left_x=1)
        self.step(1, left_x=1)
        self.assertFalse(self.engine.armed)
        self.assertEqual(self.events, [])
        self.step(1.1)
        self.step(1.2, left_x=-1)
        self.assertEqual(self.events, [('scroll', -120, 0)])

    def test_dictation_modifiers_and_cancel_suppress_both_axes(self):
        self.step(.01, left_x=1, left_y=1, r2=.9)
        self.step(.02, left_x=1, left_y=1, r2=.9, l3=True)
        self.step(.03, left_x=1, left_y=1)
        self.assertFalse(any(event[0] == 'scroll' for event in self.events))
        self.step(.04)
        self.events.clear()
        self.engine.modifiers_clear = lambda: False
        self.step(.05, left_x=1, left_y=1)
        self.assertEqual(self.events, [])

    def test_commands_and_app_switching_do_not_scroll(self):
        for mode in ('COMMAND', 'APP_SWITCHER'):
            with self.subTest(mode=mode):
                self.engine.cleanup()
                self.step(0)
                if mode == 'COMMAND':
                    self.step(.01, l2=.8)
                    self.step(.08)
                    self.step(.15, l2=.8)
                else:
                    self.step(.01, create=True)
                self.assertEqual(self.engine.mode, mode)
                self.events.clear()
                self.step(.2, left_x=1, left_y=1, create=mode == 'APP_SWITCHER')
                self.assertFalse(any(event[0] == 'scroll' for event in self.events))
