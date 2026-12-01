import unittest
from engine import Engine, Frame


class TestMappings(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.apps = []
        self.engine = Engine(lambda *event: self.events.append(event), activate=self.apps.append)
        self.step(0)

    def step(self, now, **values):
        self.engine.step(Frame(**values), now)

    def snip(self):
        self.step(.1, r3=True)
        self.assertEqual(self.engine.mode, 'SNIP_OPENING')
        self.assertFalse(any(event[0] == 'mouse' for event in self.events))
        self.step(.15)
        self.step(.91)
        self.assertEqual(self.engine.mode, 'SNIP_READY')

    def test_single_r3_opens_screenshot_without_a_mouse_down(self):
        self.step(.1, r3=True)
        self.assertEqual(self.engine.mode, 'SNIP_OPENING')
        self.assertIn(('key', 'S', True), self.events)
        self.step(.5, r3=True)
        self.assertFalse(any(event[0] == 'mouse' for event in self.events))
        self.assertEqual(self.events.count(('key', 'S', True)), 1)

    def test_fast_second_press_during_opening_does_not_reopen_or_drag(self):
        self.step(.1, r3=True)
        self.step(.15)
        self.step(.2, r3=True)
        self.step(.91, r3=True)
        self.assertEqual(self.engine.mode, 'SNIP_READY')
        self.assertFalse(any(event[0] == 'mouse' for event in self.events))
        self.assertEqual(self.events.count(('key', 'S', True)), 1)

    def test_snip_selection_is_immediate_and_copy_is_suppressed(self):
        self.snip()
        self.step(1.2, r3=True, square=True)
        self.assertEqual(self.engine.mode, 'SNIP_DRAGGING')
        self.step(1.22)
        self.step(1.3, r3=True)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertEqual([e for e in self.events if e[0] == 'mouse'],
                         [('mouse','LEFT',True), ('mouse','LEFT',False)])
        self.assertNotIn(('key','C',True), self.events)

    def test_cancel_sends_escape_before_mouse_up(self):
        self.snip()
        self.step(1.2, r3=True)
        self.step(1.3, l3=True)
        self.step(1.35)
        self.step(1.4, l3=True)
        self.assertEqual(self.events[-3:], [('key','ESC',True), ('key','ESC',False), ('mouse','LEFT',False)])
        self.assertFalse(self.engine.armed)
        self.assertIsNone(self.engine.held_mouse)

    def test_snip_disconnect_escapes_before_release(self):
        self.snip()
        self.step(1.2, r3=True)
        self.engine.cleanup()
        self.assertEqual(self.events[-3:], [('key','ESC',True), ('key','ESC',False), ('mouse','LEFT',False)])
        self.assertEqual(self.engine.mode, 'IDLE')

    def test_touchpad_cannot_release_screenshot_selection(self):
        self.snip()
        self.step(1.2, r3=True, click=True, fingers=((0,.2,.2),))
        self.step(1.3, fingers=((0,.3,.2),))
        self.assertEqual([e for e in self.events if e[0] == 'mouse'], [('mouse','LEFT',True)])
        self.assertTrue(any(e[0] == 'move' for e in self.events))

    def test_trigger_switches_once_per_press_with_hysteresis(self):
        for now, value in ((.1,.8),(.2,.8),(.3,.5),(.4,.3),(.5,.8)):
            self.step(now, l2=value)
        self.step(.6)
        self.assertEqual(self.events.count(('key','TAB',True)), 2)
        self.assertEqual(self.engine.held_keys, set())

    def test_application_edges(self):
        self.step(.1, l1=True, r1=True, up=True, down=True, left=True, right=True)
        self.step(.2, l1=True, r1=True, up=True, down=True, left=True, right=True)
        self.assertEqual(self.apps, ['chatgpt','claude','browser','outlook','explorer'])

    def test_right_pointer_moves_during_screenshot_and_ignores_deadzone(self):
        self.step(.05, right_x=.1)
        self.assertEqual(self.events, [])
        self.snip()
        self.step(1.2, r3=True)
        self.step(1.25, right_x=.8)
        self.assertTrue(any(event[0] == 'move' and event[1] > 0 for event in self.events))
        self.assertEqual(self.engine.held_mouse, 'LEFT')

    def test_l3_double_press_requires_release(self):
        self.step(.1, l3=True)
        self.step(.2, l3=True)
        self.assertEqual(self.events, [])
        self.step(.22)
        self.step(.3, l3=True)
        self.assertEqual(self.events, [('key','ESC',True),('key','ESC',False)])

    def test_cleanup_after_shortcut_injection_error(self):
        def fail(kind, key, down):
            if key == 'C':
                raise OSError('injection rejected')
            self.events.append((kind, key, down))
        self.engine.emit = fail
        with self.assertRaises(OSError):
            self.step(.1, square=True)
        self.engine.cleanup()
        self.assertEqual(self.engine.held_keys, set())
        self.assertEqual(self.events[-1], ('key','CTRL',False))
