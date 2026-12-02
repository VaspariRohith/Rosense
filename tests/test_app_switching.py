import unittest
from rosense.core.engine import Engine, Frame


class TestAppSwitching(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(lambda *event: self.events.append(event))
        self.step(0)

    def step(self, now, **values):
        self.engine.step(Frame(**values), now)

    def test_hold_keeps_alt_down_and_cycles_more_than_two_apps(self):
        self.step(.1, create=True)
        self.engine.modifiers_clear = lambda: False
        for now in (.3, .76, 1.12, 1.48):
            self.step(now, create=True)
        self.assertEqual(self.events.count(('key','TAB',True)), 4)
        self.assertEqual(self.events.count(('key','ALT',True)), 1)
        self.assertNotIn(('key','ALT',False), self.events)
        self.step(1.5)
        self.assertEqual(self.events[-1], ('key','ALT',False))
        self.assertEqual(self.engine.held_keys, set())

    def test_short_create_press_selects_once(self):
        self.step(.1, create=True)
        self.step(.2, create=True)
        self.assertIn('ALT', self.engine.held_keys)
        self.step(.3, create=False)
        self.assertEqual(self.events, [('key','ALT',True), ('key','TAB',True),
                                      ('key','TAB',False), ('key','ALT',False)])

    def test_editing_and_window_actions_are_suppressed_during_switching(self):
        self.step(.1, create=True)
        self.step(.2, create=True, right=True, square=True, cross=True, r3=True)
        self.assertEqual(self.engine.mode, 'APP_SWITCHER')
        self.assertNotIn(('key','C',True), self.events)
        self.assertNotIn(('key','ENTER',True), self.events)
        self.assertIsNone(self.engine.window_gesture)

    def test_cancel_closes_switcher_before_releasing_alt(self):
        self.engine.shortcut = ('CTRL', 'ALT')
        self.step(.1, create=True)
        self.step(.2, create=True, l3=True)
        self.assertEqual(self.events[-3:], [('key','ESC',True), ('key','ESC',False),
                                          ('key','ALT',False)])
        self.step(.5, create=True)
        self.assertFalse(self.engine.armed)

    def test_disconnect_cancels_and_clears_repeat_state(self):
        self.step(.1, create=True)
        self.engine.cleanup()
        self.assertEqual(self.events[-3:], [('key','ESC',True), ('key','ESC',False),
                                          ('key','ALT',False)])
        self.step(2, create=True)
        self.assertFalse(self.engine.armed)
        self.assertIsNone(self.engine.switch_repeat_at)

    def test_mac_holds_command_until_release(self):
        self.engine.switch_shortcut = ('CMD', 'TAB')
        self.step(.1, create=True)
        self.step(.8, create=True)
        self.step(.9)
        self.assertEqual(self.events.count(('key','TAB',True)), 2)
        self.assertEqual(self.events[0], ('key','CMD',True))
        self.assertEqual(self.events[-1], ('key','CMD',False))

    def test_failed_initial_tab_is_released_by_cleanup(self):
        def fail(kind, key, down):
            if key == 'TAB' and down:
                raise OSError('Input rejected')
            self.events.append((kind, key, down))
        self.engine.emit = fail
        with self.assertRaises(OSError):
            self.step(.1, create=True)
        self.engine.cleanup()
        self.assertEqual(self.engine.held_keys, set())
        self.assertEqual(self.events[-1], ('key','ALT',False))
