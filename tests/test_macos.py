import unittest
from unittest.mock import Mock, patch

from rosense.core.engine import Engine, Frame
from rosense.platform.macos.input import MacInput, Point


class TestMacOutput(unittest.TestCase):
    def setUp(self):
        self.cg = Mock()
        self.cf = Mock()
        self.cg.CGEventCreate.return_value = 100
        self.cg.CGEventCreateKeyboardEvent.return_value = 101
        self.cg.CGEventCreateMouseEvent.return_value = 102
        self.cg.CGEventCreateScrollWheelEvent2.return_value = 103
        self.cg.CGEventGetLocation.return_value = Point(-200, 100)
        self.cg.CGPreflightPostEventAccess.return_value = True
        with patch('rosense.platform.macos.input.C.CDLL', side_effect=[self.cg, self.cf]):
            self.output = MacInput()

    def test_dragged_mouse_events_use_global_coordinates(self):
        self.output('mouse', 'LEFT', True)
        self.output('move', 12, -5)
        arguments = self.cg.CGEventCreateMouseEvent.call_args.args
        self.assertEqual(arguments[1], 6)
        self.assertEqual((arguments[2].x, arguments[2].y), (-188, 95))
        self.output('mouse', 'LEFT', False)
        self.assertIsNone(self.output.held_mouse)

    def test_keyboard_modifier_flags_are_released(self):
        self.output('key', 'CMD', True)
        self.output('key', 'C', True)
        self.output('key', 'C', False)
        self.output('key', 'CMD', False)
        self.assertEqual(self.cg.CGEventSetFlags.call_args.args, (101, 0))
        self.assertEqual(self.output.held_modifiers, set())
        self.assertEqual(self.cf.CFRelease.call_count, 4)

    def test_zoom_key_events_use_native_virtual_keys_and_release_flags(self):
        for key, down in [('CMD',True),('SHIFT',True),('=',True),('=',False),
                          ('SHIFT',False),('CMD',False),('CMD',True),('-',True),
                          ('-',False),('CMD',False)]:
            self.output('key',key,down)
        codes = [call.args[1] for call in self.cg.CGEventCreateKeyboardEvent.call_args_list]
        self.assertEqual(codes,[55,56,24,24,56,55,55,27,27,55])
        self.assertEqual(self.cg.CGEventSetFlags.call_args.args,(101,0))
        self.assertEqual(self.output.held_modifiers,set())

    def test_scroll_routes_both_axes_with_fractional_accumulation(self):
        self.output('scroll', 1, 1)
        self.cg.CGEventCreateScrollWheelEvent2.assert_not_called()
        self.output('scroll', 3, 119)
        self.cg.CGEventCreateScrollWheelEvent2.assert_called_once_with(None, 0, 2, 30, -1, 0)

    def test_permission_denial_has_actionable_message(self):
        self.cg.CGPreflightPostEventAccess.return_value = False
        with self.assertRaisesRegex(PermissionError, 'Accessibility'):
            self.output.check_access()

    def test_mac_engine_uses_native_shortcuts(self):
        events = []
        engine = Engine(lambda *event: events.append(event))
        engine.shortcut = ('CTRL', 'ALT')
        engine.edit_modifier = 'CMD'
        engine.switch_shortcut = ('CMD', 'TAB')
        engine.snip_shortcut = ('CTRL', 'CMD', 'SHIFT', '4')
        engine.step(Frame(), 0)
        engine.step(Frame(square=True, create=True), .1)
        self.assertIn(('key','CMD',True), events)
        self.assertIn(('key','TAB',True), events)
        self.assertNotIn(('key','CTRL',True), events)
        engine.step(Frame(), .2)
        engine.step(Frame(r3=True), .3)
        engine.step(Frame(), .35)
        engine.step(Frame(r3=True), .4)
        self.assertIn(('key','4',True), events)
        self.assertEqual(engine.held_keys, set())
