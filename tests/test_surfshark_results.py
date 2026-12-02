"""Country/city row regressions using accessibility fixtures, never the desktop."""
import ctypes as C
from ctypes import wintypes as W
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rosense.commands.surfshark import (activate_location, choose_location, location_shown,
                               read_state, wait_for_location)
from rosense.commands.parser import CommandError
from rosense.platform.windows.input import WindowsInput


class Control:
    def __init__(self, name, role='Text', box=None, invoke=False):
        self.element_info = SimpleNamespace(name=name, control_type=role)
        self.window_text = Mock(return_value=name)
        self.is_visible = Mock(return_value=True)
        self.is_enabled = Mock(return_value=True)
        self.rectangle = Mock(return_value=SimpleNamespace(
            **dict(zip(('left','top','right','bottom'),box))) if box else None)
        self.invoke = Mock()
        self.can_invoke = invoke

    @property
    def iface_invoke(self):
        if not self.can_invoke:
            raise LookupError('This control has no Invoke pattern')
        return object()


class TestSurfsharkResultRows(unittest.TestCase):
    def setUp(self):
        self.search = Control('Denver','Edit',(3,17,246,59))
        self.city = Control('Denver',box=(43,145,90,160))
        self.row = Control('United States\nDenver','Button',(3,120,340,170),invoke=True)
        self.app = Control('Surfshark','Window',(0,0,800,600))
        self.app.descendants = Mock()
        self.desktop = Mock()
        self.window = (123,456)

    def test_composite_country_city_row_resolves_to_its_city_child(self):
        self.assertIs(choose_location([self.row,self.city], 'Denver', self.search), self.city)

    def test_search_value_status_panel_and_favorite_are_not_result_targets(self):
        status = Control('Denver',box=(500,145,560,160))
        favorite = Control('Denver','Button',(310,126,334,154),invoke=True)
        self.assertIs(choose_location([self.search,status,favorite,self.city], 'Denver',self.search), self.city)

    def test_separate_rows_with_the_same_city_remain_ambiguous(self):
        other = Control('Denver',box=(43,200,90,215))
        with self.assertRaises(CommandError):
            choose_location([self.city,other], 'Denver', self.search)

    def test_duplicate_wrappers_at_one_label_are_not_duplicate_destinations(self):
        duplicate = Control('Denver',box=(43,145,90,160))
        self.assertIs(choose_location([self.city,duplicate], 'Denver',self.search),self.city)

    def test_partial_city_name_is_not_selected(self):
        with self.assertRaises(CommandError):
            choose_location([self.city], 'Den',self.search)

    def test_named_row_with_invoke_uses_native_action_once(self):
        activate_location(self.row,self.app,self.search,self.window,self.desktop)
        self.row.invoke.assert_called_once()
        self.desktop.input.click_at.assert_not_called()

    def test_non_invokable_city_label_uses_live_label_bounds(self):
        activate_location(self.city,self.app,self.search,self.window,self.desktop)
        args = self.desktop.input.click_at.call_args.args
        self.assertEqual(args[:3],(66,152,123))
        self.assertTrue(callable(args[3]))
        self.city.invoke.assert_not_called()

    def test_a_failed_invoke_never_retries_with_a_second_click(self):
        self.row.invoke.side_effect = OSError('Action may already have been accepted')
        with self.assertRaises(OSError):
            activate_location(self.row,self.app,self.search,self.window,self.desktop)
        self.desktop.input.click_at.assert_not_called()

    def test_hidden_or_off_panel_label_is_not_clicked(self):
        for box, visible in (((43,145,90,160),False),((850,145,900,160),True)):
            self.city.is_visible.return_value = visible
            self.city.rectangle.return_value = SimpleNamespace(**dict(zip(('left','top','right','bottom'),box)))
            with self.assertRaises(CommandError):
                activate_location(self.city,self.app,self.search,self.window,self.desktop)
        self.desktop.input.click_at.assert_not_called()

    def test_result_rendering_is_retried_and_hidden_controls_ignored(self):
        clock = [0.]
        hidden = Control('Denver',box=(43,200,90,215))
        hidden.is_visible.return_value = False
        self.desktop.wait.side_effect = lambda seconds:clock.__setitem__(0,clock[0]+seconds)
        self.app.descendants.side_effect = lambda:[hidden]+([self.city] if clock[0]>=.3 else [])
        with patch('rosense.commands.surfshark.monotonic',side_effect=lambda:clock[0]):
            self.assertIs(wait_for_location(self.app,'Denver',self.search,self.window,self.desktop),self.city)
        self.assertGreaterEqual(self.app.descendants.call_count,3)

    def test_cancellation_stops_result_polling_before_any_action(self):
        self.desktop.guard.side_effect = CommandError('cancelled')
        with self.assertRaises(CommandError):
            wait_for_location(self.app,'Denver',self.search,self.window,self.desktop)
        self.app.descendants.assert_not_called()

    def test_a_city_in_search_results_is_not_connection_proof(self):
        connected = Control('Connected',box=(500,80,580,100))
        actual = Control('New York',box=(500,145,580,160))
        self.app.descendants.return_value = [connected,actual,self.city]
        state,labels = read_state(self.app,self.search)
        self.assertEqual(state,'connected')
        self.assertFalse(location_shown(labels,'Denver'))
        self.assertTrue(location_shown(labels,'New York'))

    def test_actual_connection_location_or_explicit_status_is_verified(self):
        for labels in ((Control('Connected',box=(500,80,580,100)),Control('Denver',box=(500,145,580,160))),
                       (Control('Connected to Denver',box=(10,220,230,245)),)):
            self.app.descendants.return_value = labels
            state,names = read_state(self.app,self.search)
            self.assertEqual(state,'connected')
            self.assertTrue(location_shown(names,'Denver'))

    def test_stale_search_geometry_cannot_turn_search_text_into_connection_proof(self):
        self.search.rectangle.side_effect = RuntimeError('old search element was replaced')
        self.app.descendants.return_value = [Control('Connected'),self.city]
        state,names = read_state(self.app,self.search)
        self.assertEqual(state,'connected')
        self.assertFalse(location_shown(names,'Denver'))


class TestGuardedPhysicalClick(unittest.TestCase):
    def setUp(self):
        self.output = WindowsInput.__new__(WindowsInput)
        self.output.click_pending = False
        self.position = (600,400)
        def pointer(address):
            point = C.cast(address,C.POINTER(W.POINT))
            point.contents.x,point.contents.y = self.position
            return True
        def move(x,y):
            self.position = (x,y)
            return True
        self.output.pointer = Mock(side_effect=pointer)
        self.output.set_pointer = Mock(side_effect=move)
        self.output.key_state = Mock(return_value=0)
        self.output.point_window = Mock(return_value=77)
        self.output.ancestor = Mock(return_value=123)
        self.output.fn = Mock(side_effect=lambda count,events,size:count)
        self.output.send = Mock()  # Never call SendInput, even on non-Windows CI.

    def test_mouse_down_and_up_are_one_batch_and_pointer_stays_at_label(self):
        self.output.click_at(66,152,123)
        count,events,unused = self.output.fn.call_args.args
        self.assertEqual(count,2)
        self.assertEqual([(event.type,event.mi.dwFlags) for event in events],[(0,2),(0,4)])
        self.assertFalse(self.output.click_pending)
        self.assertEqual(self.position,(66,152))

    def test_covered_label_is_rejected_before_moving_or_clicking(self):
        self.output.ancestor.return_value = 999
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123)
        self.output.set_pointer.assert_not_called()
        self.output.fn.assert_not_called()

    def test_focus_or_occlusion_change_after_movement_is_rechecked(self):
        self.output.ancestor.side_effect = [123,999]
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123)
        self.output.fn.assert_not_called()
        self.assertEqual(self.position,(600,400))

    def test_partial_input_attempt_releases_the_owned_mouse_button(self):
        self.output.fn.return_value = 1
        self.output.fn.side_effect = None
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123)
        self.output.send.assert_called_once()
        self.assertEqual(self.output.send.call_args.args[0].mi.dwFlags,4)
        self.assertFalse(self.output.click_pending)

    def test_failed_mouse_release_remains_owned_for_cleanup_retry(self):
        self.output.fn.side_effect = lambda *unused:1
        self.output.send.side_effect = OSError('temporarily rejected')
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123)
        self.assertTrue(self.output.click_pending)
        self.output.send.side_effect = None
        self.output.release_click()
        self.assertFalse(self.output.click_pending)

    def test_physical_mouse_button_held_is_not_released_or_clicked(self):
        self.output.key_state.return_value = 0x8000
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123)
        self.output.fn.assert_not_called()
        self.output.send.assert_not_called()

    def test_user_pointer_movement_is_not_overridden_after_click(self):
        def click(*unused):
            self.position = (900,900)
            return 2
        self.output.fn.side_effect = click
        self.output.click_at(66,152,123)
        self.assertEqual(self.position,(900,900))
        self.output.set_pointer.assert_called_once_with(66,152)

    def test_cancellation_after_pointer_movement_prevents_mouse_down(self):
        guard = Mock(side_effect=[None,None,CommandError('cancelled')])
        with self.assertRaises(CommandError):
            self.output.click_at(66,152,123,guard)
        self.output.fn.assert_not_called()
        self.assertEqual(self.position,(600,400))

    def test_physical_pointer_move_before_click_is_not_clicked_at(self):
        def guard():
            if self.position == (66,152):
                self.position = (900,900)
        with self.assertRaises(OSError):
            self.output.click_at(66,152,123,guard)
        self.output.fn.assert_not_called()
        self.assertEqual(self.position,(900,900))

    def test_a_monitor_left_of_the_primary_accepts_negative_physical_coordinates(self):
        self.output.click_at(-1266,152,123)
        self.output.set_pointer.assert_called_once_with(-1266,152)
        self.assertEqual(self.output.fn.call_args.args[0],2)


if __name__ == '__main__':
    unittest.main()
