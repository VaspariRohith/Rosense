import ctypes as C
import unittest
from unittest.mock import Mock, patch

from rosense.controller.sdl import SDL, SONY_VENDOR, DUALSENSE_EDGE_PRODUCT, controller_model


class TestControllerModels(unittest.TestCase):
    def test_edge_is_recognized_by_sony_hardware_id(self):
        self.assertEqual(controller_model(SONY_VENDOR, DUALSENSE_EDGE_PRODUCT, 'Wireless Controller'), 'edge')
        self.assertEqual(controller_model(SONY_VENDOR, 0x0CE6, 'DualSense Wireless Controller'), 'dualsense')

    def test_missing_ids_can_use_the_sdl_edge_name(self):
        self.assertEqual(controller_model(0, 0, 'DualSense Edge Wireless Controller'), 'edge')
        self.assertEqual(controller_model(SONY_VENDOR, 0, 'DUALSENSE EDGE Wireless Controller'), 'edge')
        self.assertEqual(controller_model(0, 0, 'Wireless Controller'), 'dualsense')

    def test_other_manufacturer_is_not_classified_as_sony_edge(self):
        self.assertEqual(controller_model(0x1234, DUALSENSE_EDGE_PRODUCT, 'DualSense Edge'), 'dualsense')

    def test_connect_and_disconnect_update_model_without_changing_input_layout(self):
        backend = SDL.__new__(SDL)
        backend.pad = None
        backend.model = None
        backend.pad_ready_at = 0
        backend.SDL_PumpEvents = Mock()
        backend.SDL_UpdateGamepads = Mock()
        backend.SDL_FlushEvents = Mock()
        def enumerate_pads(count):
            C.cast(count, C.POINTER(C.c_int))[0] = 1
            return (C.c_uint32 * 1)(123)
        backend.SDL_GetGamepads = Mock(side_effect=enumerate_pads)
        backend.SDL_free = Mock()
        backend.SDL_GetRealGamepadTypeForID = Mock(return_value=6)
        backend.SDL_OpenGamepad = Mock(return_value=456)
        backend.SDL_GetGamepadName = Mock(return_value=b'Wireless Controller')
        backend.SDL_GetGamepadVendor = Mock(return_value=SONY_VENDOR)
        backend.SDL_GetGamepadProduct = Mock(return_value=DUALSENSE_EDGE_PRODUCT)
        backend.SDL_GamepadConnected = Mock(return_value=True)
        backend.SDL_GetNumGamepadTouchpads = Mock(return_value=0)
        backend.SDL_GetGamepadButton = Mock(return_value=False)
        backend.SDL_GetGamepadAxis = Mock(return_value=0)
        backend.SDL_CloseGamepad = Mock()
        with patch('rosense.controller.sdl.monotonic', return_value=0):
            self.assertIsNone(backend.poll())
        self.assertEqual(backend.model, 'edge')
        backend.SDL_GetGamepadAxis.side_effect = lambda pad, axis: 16384 if axis == 0 else 0
        with patch('rosense.controller.sdl.monotonic', return_value=1):
            frame = backend.poll()
            self.assertFalse(frame.neutral())  # Horizontal tilt now scrolls and must block arming.
            self.assertEqual(frame.left_x, .5)
        backend.SDL_GamepadConnected.return_value = False
        self.assertIsNone(backend.poll())
        self.assertIsNone(backend.model)
        backend.SDL_CloseGamepad.assert_called_once_with(456)


if __name__ == '__main__':
    unittest.main()
