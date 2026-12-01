import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import controller_art as art


class TestControllerArtwork(unittest.TestCase):
    def setUp(self):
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
        with patch.object(art, 'urlopen', return_value=response):
            with self.assertRaises(ValueError):
                art.download_artwork()
        self.assertEqual(destination.read_bytes(), b'existing')
        response.read.assert_called_once_with(3_000_001)

    def test_verified_download_is_cached_and_next_run_is_offline(self):
        data = (Path(__file__).resolve().parents[1] / 'assets/controller-32.png').read_bytes()
        finishes = {'Test': ('Test', hashlib.sha256(data).hexdigest())}
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = data
        with patch.dict(art.FINISHES, finishes, clear=True), patch.object(art, 'urlopen', return_value=response) as network:
            art.download_artwork()
            self.assertEqual(art.artwork_path('Test').read_bytes(), data)
            art.download_artwork()
            network.assert_called_once()


if __name__ == '__main__':
    unittest.main()
