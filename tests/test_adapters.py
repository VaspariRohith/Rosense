import ctypes
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from rosense.app import App
from rosense.controller.sdl import SDL, SDL_VERSION
from rosense.platform.windows.input import INPUT, WindowsInput


class TestAdapters(unittest.TestCase):
    def test_scroll_uses_signed_wheel_units_on_correct_axes(self):
        output = WindowsInput.__new__(WindowsInput)
        output.send = Mock()
        output('scroll', 37, -61)
        horizontal, vertical = [call.args[0].mi for call in output.send.call_args_list]
        self.assertEqual((horizontal.dwFlags, horizontal.mouseData), (0x1000, 37))
        self.assertEqual((vertical.dwFlags, vertical.mouseData), (0x0800, 2**32 - 61))

    @unittest.skipUnless(sys.platform == 'win32', 'Native Windows structure')
    def test_input_layout_on_x64(self):
        self.assertEqual(ctypes.sizeof(INPUT), 40)
        self.assertEqual(INPUT.u.offset, 8)

    def test_custom_function_and_navigation_key_events_use_native_codes(self):
        output = WindowsInput.__new__(WindowsInput)
        output.send = Mock()
        output('key','F8',True)
        output('key','F8',False)
        output('key','HOME',True)
        keys = [call.args[0].ki for call in output.send.call_args_list]
        self.assertEqual([(key.wVk,key.dwFlags) for key in keys],[(0x77,0),(0x77,2),(0x24,1)])

    def test_failed_sdl_init_calls_quit(self):
        dll = Mock()
        dll.SDL_GetVersion.return_value = SDL_VERSION
        dll.SDL_SetHint.return_value = True
        dll.SDL_Init.return_value = False
        dll.SDL_GetError.return_value = b'init failed'
        with patch('rosense.controller.sdl.C.CDLL', return_value=dll):
            with self.assertRaisesRegex(RuntimeError, 'init failed'):
                SDL()
        dll.SDL_Quit.assert_called_once()

    def test_sdl_quits_even_when_controller_close_fails(self):
        backend = SDL.__new__(SDL)
        backend.initialized = True
        backend.pad = 123
        backend.SDL_CloseGamepad = Mock(side_effect=OSError('close failed'))
        backend.SDL_Quit = Mock()
        with self.assertRaises(OSError):
            backend.close()
        backend.close()
        backend.SDL_CloseGamepad.assert_called_once_with(123)
        backend.SDL_Quit.assert_called_once()

    def test_stop_cancels_polls_and_closes_backend_even_on_release_failure(self):
        backend = Mock()
        root = Mock()
        engine = SimpleNamespace(cleanup=Mock(side_effect=OSError('rejected')))
        app = App.__new__(App)
        app.engine, app.root, app.sdl = engine, root, backend
        app.enabled, app.tick_id = True, 'timer'
        errors = app.stop()
        self.assertIn('rejected', errors[0])
        self.assertEqual(engine.cleanup.call_count, 3)
        self.assertFalse(app.enabled)
        self.assertIsNone(app.sdl)
        self.assertIsNone(app.tick_id)
        root.after_cancel.assert_called_once_with('timer')
        backend.close.assert_called_once()
