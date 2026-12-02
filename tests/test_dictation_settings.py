from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rosense.dictation.settings import (defaults,load_preferences,save_preferences,
                                 compile_profile,parse_shortcut)


class TestDictationSettings(unittest.TestCase):
    def test_wispr_defaults_preserve_native_hold_and_hands_free(self):
        for platform,keys in (('win32',('CTRL','WIN')),('darwin',('CTRL','ALT'))):
            config = compile_profile(defaults(platform)['profiles']['wispr'],platform)
            self.assertEqual(config.shortcut,keys)
            self.assertEqual(config.activation,'hold')
            self.assertTrue(config.hands_free)
            self.assertEqual(config.hands_free_action,'primary')

    def test_custom_defaults_do_not_assume_a_shortcut_or_hands_free_support(self):
        profile = defaults()['profiles']['custom']
        self.assertFalse(profile['hands_free'])
        self.assertEqual(profile['shortcut'],'')
        with self.assertRaises(ValueError):
            compile_profile(profile)

    def test_shortcut_names_aliases_and_function_keys_are_supported(self):
        self.assertEqual(parse_shortcut(' Control + Alt + Space ','win32'),('CTRL','ALT','SPACE'))
        self.assertEqual(parse_shortcut('Command+Shift+F8','darwin'),('SHIFT','CMD','F8'))
        self.assertEqual(parse_shortcut('Fn','darwin'),('FN',))
        self.assertEqual(parse_shortcut('Ctrl++','win32'),('CTRL','SHIFT','='))

    def test_invalid_shortcuts_are_rejected_before_input_is_enabled(self):
        for text,platform in (('Ctrl+','win32'),('Ctrl+Ctrl','win32'),('Ctrl+A+B','win32'),
                              ('Launch(myapp)','win32'),('Cmd+Space','win32'),
                              ('Win+Space','darwin'),('F24','darwin')):
            with self.subTest(text=text),self.assertRaises(ValueError):
                parse_shortcut(text,platform)

    def test_irrelevant_hands_free_fields_do_not_block_toggle_or_unchecked_hold(self):
        for activation in ('hold','toggle'):
            profile = defaults()['profiles']['custom']
            profile.update(shortcut='F8',activation=activation,hands_free=activation=='toggle',
                           hands_free_action='separate',hands_free_shortcut='not a shortcut')
            config = compile_profile(profile)
            self.assertFalse(config.hands_free)
            self.assertEqual(config.hands_free_shortcut,())

    def test_enabled_separate_hands_free_requires_a_valid_different_shortcut(self):
        profile = defaults()['profiles']['custom']
        profile.update(shortcut='F8',hands_free=True,hands_free_action='separate')
        for shortcut in ('','F8','UnknownKey'):
            profile['hands_free_shortcut'] = shortcut
            with self.assertRaises(ValueError):
                compile_profile(profile)
        profile['hands_free_shortcut'] = 'Alt+F9'
        self.assertEqual(compile_profile(profile).hands_free_shortcut,('ALT','F9'))

    def test_profiles_and_selected_method_survive_restart_independently(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/'settings.json'
            prefs = defaults('win32')
            prefs['provider'] = 'custom'
            prefs['r2_activation'] = 75
            prefs['profiles']['custom'].update(shortcut='F8',activation='toggle',hands_free=False)
            save_preferences(prefs,path)
            restored = load_preferences(path,'win32')
            self.assertEqual(restored,prefs)
            self.assertTrue(restored['profiles']['wispr']['hands_free'])
            self.assertEqual(restored['profiles']['wispr']['shortcut'],'CTRL+WIN')
            self.assertFalse(path.with_suffix('.tmp').exists())

    def test_malformed_preferences_and_non_boolean_opt_in_are_safe(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/'settings.json'
            for saved in ('{','[]','{"provider":[],"r2_activation":true}',
                          '{"provider":"unknown","profiles":null}',
                          '{"provider":"custom","profiles":{"custom":{"hands_free":"true"}}}'):
                path.write_text(saved)
                result = load_preferences(path,'win32')
                self.assertFalse(result['profiles']['custom']['hands_free'])


if __name__ == '__main__':
    unittest.main()
