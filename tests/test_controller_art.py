import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
from unittest.mock import Mock, patch

import rosense.controller.artwork as art


class TestControllerArtwork(unittest.TestCase):
    def setUp(self):
        art.load_photo.cache_clear()
        self.addCleanup(art.load_photo.cache_clear)
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cache = patch.object(art, 'CACHE', self.root / 'cache')
        self.preference = patch.object(art, 'PREFERENCE', self.root / 'appearance.json')
        self.cache.start()
        self.preference.start()
        self.addCleanup(self.cache.stop)
        self.addCleanup(self.preference.stop)

    def test_invalid_or_missing_preferences_fall_back(self):
        self.assertEqual(art.selected_finish(), 'Chroma Pearl')
        for value in ('{', '[]', '{"finish":"unknown"}'):
            art.PREFERENCE.write_text(value)
            self.assertEqual(art.selected_finish(), 'Chroma Pearl')

    def test_finish_is_remembered_without_other_configuration(self):
        art.save_finish('Midnight Black')
        self.assertEqual(art.selected_finish(), 'Midnight Black')
        with self.assertRaises(ValueError):
            art.save_finish('unknown')
        self.assertEqual(art.selected_finish(), 'Midnight Black')

    def test_missing_photo_falls_back_without_network(self):
        with patch.object(art, 'urlopen') as network:
            self.assertIsNone(art.load_photo('Chroma Pearl'))
        network.assert_not_called()

    def test_hash_mismatch_preserves_existing_photo(self):
        art.CACHE.mkdir()
        destination = art.artwork_path('Chroma Pearl')
        destination.write_bytes(b'existing')
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'changed image'
        entry = art.FINISHES['Chroma Pearl']
        with patch.dict(art.FINISHES, {'Chroma Pearl': entry}, clear=True), patch.object(art, 'urlopen', return_value=response):
            errors = art.download_artwork()
        self.assertEqual(len(errors), 1)
        self.assertEqual(destination.read_bytes(), b'existing')
        response.read.assert_called_once_with(3_000_001)

    def test_verified_download_is_cached_and_next_run_is_offline(self):
        data = (Path(__file__).resolve().parents[1] / 'rosense/assets/controller-32.png').read_bytes()
        finishes = {'Test': {'asset': 'Test', 'sha256': hashlib.sha256(data).hexdigest(),
                             'url': 'https://example.com/test.png'}}
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = data
        with patch.dict(art.FINISHES, finishes, clear=True), patch.object(art, 'urlopen', return_value=response) as network:
            art.download_artwork()
            self.assertEqual(art.artwork_path('Test').read_bytes(), data)
            art.download_artwork()
            network.assert_called_once()
            request=network.call_args.args[0]
            self.assertEqual(request.full_url,'https://example.com/test.png')
            self.assertIn('RoSense',request.get_header('User-agent'))

    def test_each_model_remembers_its_own_finish(self):
        art.save_finish('Chroma Teal')
        art.save_finish('Edge · Midnight Black')
        self.assertEqual(art.selected_finish('dualsense'), 'Chroma Teal')
        self.assertEqual(art.selected_finish('edge'), 'Edge · Midnight Black')

    def test_legacy_finish_survives_selecting_an_edge(self):
        art.PREFERENCE.write_text('{"finish":"Midnight Black"}')
        art.save_finish('Edge · Classic White')
        self.assertEqual(art.selected_finish('dualsense'), 'Midnight Black')
        self.assertEqual(art.selected_finish('edge'), 'Edge · Classic White')

    def test_model_mismatch_does_not_reuse_wrong_finish(self):
        art.PREFERENCE.write_text('{"finishes":{"edge":"Chroma Pearl","dualsense":[]}}')
        self.assertEqual(art.selected_finish('edge'), 'Edge · Classic White')
        self.assertEqual(art.selected_finish('dualsense'), 'Chroma Pearl')

    def test_one_missing_asset_does_not_stop_other_downloads(self):
        data = (Path(__file__).resolve().parents[1] / 'rosense/assets/controller-32.png').read_bytes()
        finishes = {
            'Missing': {'asset':'missing', 'url':'https://example.com/missing', 'sha256':'0'*64},
            'Available': {'asset':'available', 'url':'https://example.com/available',
                          'sha256':hashlib.sha256(data).hexdigest()},
        }
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = data
        with patch.dict(art.FINISHES, finishes, clear=True), patch.object(art, 'urlopen', side_effect=[OSError('gone'), response]):
            errors = art.download_artwork(workers=1)
            self.assertEqual(len(errors), 1)
            self.assertEqual(art.artwork_path('Available').read_bytes(), data)

    def test_catalog_contains_both_models_and_verified_sources(self):
        for name, entry in art.FINISHES.items():
            self.assertEqual(name, entry['name'])
            self.assertIn(entry['model'], art.MODELS)
            self.assertEqual(len(entry['sha256']), 64)
            self.assertTrue(entry['source'].startswith(('https://www.playstation.com/', 'https://direct.playstation.com/', 'https://blog.playstation.com/', 'https://blog.ja.playstation.com/', 'https://www.gamestop.com/', 'https://vexcards.nl/')))
            self.assertTrue(entry['url'].startswith(('https://gmedia.playstation.com/', 'https://blog.playstation.com/tachyon/', 'https://blog.ja.playstation.com/tachyon/', 'https://media.gamestop.com/', 'https://cdn.shopify.com/')))
            self.assertEqual(entry['layout'],'front')
        self.assertTrue(art.finishes_for('dualsense'))
        self.assertTrue(art.finishes_for('edge'))

    def test_silhouette_removes_background_without_erasing_white_shell_or_print(self):
        source=Image.new('RGBA',(100,80),'white')
        ImageDraw.Draw(source).ellipse((42,32,58,48),fill='#123456')
        original=source.tobytes()
        entry={'clip':[(.5,.1),(.9,.5),(.5,.9),(.1,.5)]}
        controller=art.prepare_controller(source,entry)
        self.assertEqual(controller.getpixel((0,0))[3],0)
        self.assertEqual(controller.getpixel((controller.width//2,10)),(255,255,255,255))
        self.assertEqual(controller.getpixel((controller.width//2,controller.height//2)),(18,52,86,255))
        self.assertEqual(source.tobytes(),original)

    def test_opaque_scene_cannot_silently_become_a_controller_skin(self):
        with self.assertRaisesRegex(ValueError,'isolated cutout'):
            art.prepare_controller(Image.new('RGBA',(100,80),'white'),{})

    def test_crop_and_clip_changes_invalidate_prepared_artwork_cache(self):
        old=art.prepared_path('Chroma Pearl')
        entry=dict(art.FINISHES['Chroma Pearl'],clip=[(0,0),(1,0),(.5,1)])
        with patch.dict(art.FINISHES,{'Chroma Pearl':entry}):
            self.assertNotEqual(art.prepared_path('Chroma Pearl'),old)


if __name__ == '__main__':
    unittest.main()
