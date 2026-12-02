import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from rosense.core.engine import Engine, Frame
from rosense.services.chat_cancel import ChatCancel
from rosense.app import App


class TestChatCancel(unittest.TestCase):
    def test_one_press_requests_chat_stop_once(self):
        stop = Mock()
        events = []
        engine = Engine(lambda *event: events.append(event), stop_chat=stop)
        engine.step(Frame(), 0)
        engine.step(Frame(l3=True), .1)
        engine.step(Frame(l3=True), .2)
        self.assertEqual(events, [('key','ESC',True),('key','ESC',False)])
        stop.assert_called_once()

    def test_popup_and_dictation_cancel_do_not_invoke_chat_stop(self):
        for mode, trigger in (('APP_SWITCHER',False), ('SNIP_READY',False), ('IDLE',True)):
            stop = Mock()
            engine = Engine(lambda *event: None, stop_chat=stop)
            engine.step(Frame(), 0)
            engine.mode, engine.trigger = mode, trigger
            engine.step(Frame(l3=True), .1)
            stop.assert_not_called()

    def test_helper_is_bounded_and_killed_on_close(self):
        applications = SimpleNamespace(capture_window=lambda: (123,456), notice='')
        helper = ChatCancel(applications)
        process = Mock()
        process.poll.return_value = None
        with patch('rosense.services.chat_cancel.subprocess.Popen', return_value=process):
            helper.request()
            helper.request()
        helper.close()
        process.kill.assert_called_once()
        process.communicate.assert_called_once_with(timeout=1)
        self.assertIsNone(helper.process)

    def test_completed_helper_feedback_is_displayed(self):
        applications = SimpleNamespace(capture_window=lambda: None, notice='')
        helper = ChatCancel(applications)
        helper.process = Mock()
        helper.process.poll.return_value = 0
        helper.process.communicate.return_value = ('ChatGPT Stop button activated\n','')
        helper.poll()
        self.assertEqual(applications.notice, 'ChatGPT Stop button activated')
        self.assertIsNone(helper.process)

    def test_timeout_terminates_helper(self):
        applications = SimpleNamespace(capture_window=lambda: None, notice='')
        helper = ChatCancel(applications)
        process = Mock()
        process.poll.return_value = None
        helper.process = process
        helper.started_at = 0
        with patch('rosense.services.chat_cancel.monotonic', return_value=4):
            helper.poll()
        process.kill.assert_called_once()
        self.assertIn('timed out', applications.notice)

    def test_app_stop_closes_the_chat_helper(self):
        app = App.__new__(App)
        app.chat_cancel = Mock()
        app.engine = Mock()
        app.root = Mock()
        app.tick_id = None
        app.sdl = None
        app.enabled = True
        self.assertEqual(app.stop(), [])
        app.chat_cancel.close.assert_called_once()
        self.assertFalse(app.enabled)
