import unittest
from unittest.mock import Mock

from rosense.dictation.settings import defaults,compile_profile
from rosense.core.engine import Engine,Frame


class TestDictationModes(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(lambda *event:self.events.append(event))

    def configure(self,provider='custom',**changes):
        profile = defaults('win32')['profiles'][provider]
        if provider == 'custom':
            profile['shortcut'] = 'F8'
        profile.update(changes)
        self.engine.configure_dictation(compile_profile(profile,'win32'))
        self.engine.step(Frame(),0)

    def step(self,now,r2=0,**kw):
        self.engine.step(Frame(r2=r2,**kw),now)

    def test_wispr_still_forwards_two_real_shortcut_cycles_without_delay(self):
        self.configure('wispr')
        for now,r2 in ((.1,.8),(.17,0),(.25,.8),(.32,0)):
            self.step(now,r2)
        cycle = [('key','CTRL',True),('key','WIN',True),('key','WIN',False),('key','CTRL',False)]
        self.assertEqual(self.events,cycle*2)

    def test_unchecked_hold_guards_a_rapid_second_tap(self):
        self.configure()
        self.step(.1,.8);self.step(.2);self.step(.3,.8);self.step(.35)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)])
        self.assertIsNone(self.engine.pending_dictation_at)

    def test_guarded_second_press_starts_only_if_it_remains_held(self):
        self.configure()
        self.step(.1,.8);self.step(.2);self.step(.3,.8)
        self.assertFalse(self.engine.trigger)
        self.step(.66,.8)
        self.assertTrue(self.engine.trigger)
        self.step(.7)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)]*2)

    def test_a_long_first_hold_does_not_delay_the_next_hold(self):
        self.configure()
        self.step(.1,.8);self.step(1);self.step(1.1,.8)
        self.assertTrue(self.engine.trigger)

    def test_disabling_wispr_hands_free_prevents_rapid_native_double_cycles(self):
        self.configure('wispr',hands_free=False)
        self.step(.1,.8);self.step(.15);self.step(.2,.8);self.step(.25)
        self.assertEqual(self.events.count(('key','WIN',True)),1)

    def test_opted_in_custom_primary_method_forwards_native_double_press(self):
        self.configure(hands_free=True)
        self.step(.1,.8);self.step(.15);self.step(.2,.8);self.step(.25)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)]*2)

    def test_separate_hands_free_double_press_has_no_stray_primary_shortcut(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='Alt+F9')
        self.step(.1,.8);self.step(.15);self.step(.25,.8);self.step(.6,.8);self.step(.7)
        self.assertEqual(self.events,[('key','ALT',True),('key','F9',True),('key','F9',False),('key','ALT',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_separate_method_hold_uses_primary_and_is_not_a_double_candidate(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='Alt+F9')
        self.step(.1,.8);self.step(.2,.8)
        self.assertEqual(self.events,[])
        self.step(.36,.8);self.step(.4)
        self.step(.45,.8);self.step(.71,.8);self.step(.8)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)]*2)

    def test_toggle_sends_one_pulse_per_deliberate_press_and_nothing_on_release(self):
        self.configure(activation='toggle')
        self.step(.1,.8);self.step(.2,.8);self.step(.3,.5)
        self.assertTrue(self.engine.dictation_toggle_active)
        self.step(.4);self.step(.5,.8)
        self.assertFalse(self.engine.dictation_toggle_active)
        self.step(.6)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)]*2)
        self.assertEqual(self.engine.held_keys,set())

    def test_toggle_cancellation_does_not_click_the_chat_stop_button(self):
        self.configure(activation='toggle')
        self.engine.stop_chat = Mock()
        self.step(.1,.8);self.step(.2);self.step(.3,l3=True)
        self.engine.stop_chat.assert_not_called()
        self.assertFalse(self.engine.dictation_toggle_active)
        self.assertEqual(self.events[-2:],[('key','ESC',True),('key','ESC',False)])

    def test_cancellation_discards_a_pending_hold_and_requires_release(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='F9')
        self.step(.1,.8);self.step(.2,.8,l3=True);self.step(.6,.8)
        self.assertEqual(self.events,[('key','ESC',True),('key','ESC',False)])
        self.assertIsNone(self.engine.pending_dictation_at)

    def test_disconnect_cancels_pending_hold_without_injecting_anything_later(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='F9')
        self.step(.1,.8);self.engine.cleanup();self.step(.9,.8)
        self.assertEqual(self.events,[])
        self.assertIsNone(self.engine.pending_dictation_at)

    def test_cancel_clears_a_pending_hands_free_double_press(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='F9')
        self.engine.stop_chat = Mock()
        self.step(.1,.8);self.step(.15);self.step(.2,l3=True)
        self.engine.stop_chat.assert_not_called()
        self.assertIsNone(self.engine.dictation_double_at)
        self.assertEqual(self.events,[('key','ESC',True),('key','ESC',False)])

    def test_expired_hands_free_candidate_does_not_interfere_with_chat_cancel(self):
        self.configure(hands_free=True,hands_free_action='separate',hands_free_shortcut='F9')
        self.engine.stop_chat = Mock()
        self.step(.1,.8);self.step(.15);self.step(.8,l3=True)
        self.engine.stop_chat.assert_called_once()

    def test_disconnect_releases_an_active_custom_chord_in_reverse_order(self):
        self.configure(shortcut='Ctrl+Shift+Space')
        self.step(.1,.8);self.engine.cleanup()
        self.assertEqual(self.events[-3:],[('key','SPACE',False),('key','SHIFT',False),('key','CTRL',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_cancel_releases_active_custom_keys_before_escape(self):
        self.configure(shortcut='Ctrl+Shift+Space')
        self.step(.1,.8);self.step(.2,.8,l3=True)
        self.assertEqual(self.events[-5:],[('key','SPACE',False),('key','SHIFT',False),
                         ('key','CTRL',False),('key','ESC',True),('key','ESC',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_toggle_disconnect_does_not_send_an_unrequested_toggle_pulse(self):
        self.configure(activation='toggle')
        self.step(.1,.8)
        self.events.clear()
        self.engine.cleanup()
        self.assertEqual(self.events,[])
        self.assertFalse(self.engine.dictation_toggle_active)
        self.assertEqual(self.engine.held_keys,set())

    def test_cancelled_hold_does_not_replay_a_primary_double_press(self):
        self.configure()
        self.step(.1,.8);self.step(.2,.8,l3=True)
        self.step(.25)
        self.events.clear()
        self.step(.3,.8)
        self.assertEqual(self.events,[])

    def test_partial_shortcut_failure_can_release_every_owned_key(self):
        self.configure(shortcut='Ctrl+Shift+Space')
        def fail(kind,key,down):
            if key == 'SPACE' and down:
                raise OSError('rejected')
            self.events.append((kind,key,down))
        self.engine.emit = fail
        with self.assertRaises(OSError):
            self.step(.1,.8)
        self.engine.cleanup()
        self.assertEqual(self.engine.held_keys,set())
        self.assertEqual(self.events[-2:],[('key','SHIFT',False),('key','CTRL',False)])

    def test_failed_separate_key_up_is_retried_in_owned_press_order(self):
        self.configure(shortcut='Ctrl+Space',hands_free=True,hands_free_action='separate',hands_free_shortcut='Alt+F9')
        self.step(.1,.8);self.step(.15)
        failed = []
        def fail_once(kind,key,down):
            if key == 'F9' and not down and not failed:
                failed.append(True)
                raise OSError('rejected')
            self.events.append((kind,key,down))
        self.engine.emit = fail_once
        with self.assertRaises(OSError):
            self.step(.2,.8)
        self.engine.cleanup()
        self.assertEqual(self.events[-2:],[('key','F9',False),('key','ALT',False)])
        self.assertEqual(self.engine.held_keys,set())

    def test_pending_hold_does_not_take_a_physical_modifier_on_activation(self):
        self.configure()
        self.step(.1,.8);self.step(.2);self.step(.3,.8)
        self.engine.modifiers_clear = lambda:False
        self.step(.7,.8)
        self.engine.modifiers_clear = lambda:True
        self.step(.8,.8)
        self.assertEqual(self.events,[('key','F8',True),('key','F8',False)])


if __name__ == '__main__':
    unittest.main()
