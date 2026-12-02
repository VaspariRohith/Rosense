import unittest
from tools.check_publication import inspect_identity, inspect_path, inspect_text


class TestPublicationChecks(unittest.TestCase):
    def test_private_values_are_detected_without_returning_their_contents(self):
        self.assertEqual(inspect_text(b'contact person@example.invalid'), set())
        self.assertIn('email outside public no-reply/example domains', inspect_text(b'person' + b'@private.invalid'))
        self.assertIn('absolute personal user path', inspect_text(b'C:' + bytes([92]) + b'Users' + bytes([92]) + b'PrivateUser' + bytes([92]) + b'Documents'))
        self.assertEqual(inspect_text(rb'C:\Users\USER\Documents'), set())
        token = b'ghp_' + b'A'*32
        reasons = inspect_text(token)
        self.assertIn('credential or private key pattern', reasons)
        self.assertNotIn(token.decode(), ' '.join(reasons))

    def test_local_settings_and_recovery_archives_cannot_be_published(self):
        for name in ('.env', '.runtime/debug.log', 'command_settings.macos.json', 'private.pem', 'recovery.bundle', '.appearance.json'):
            self.assertTrue(inspect_path(name), name)
        self.assertFalse(inspect_path('rosense/controller/catalog.json'))
        self.assertFalse(inspect_path('docs/USER_GUIDE.md'))

    def test_commit_names_use_handles_and_emails_use_no_reply(self):
        email = '1+RoSense@users.noreply.github.com'
        self.assertEqual(inspect_identity('RoSense', email), set())
        self.assertIn('commit name must use its public GitHub handle', inspect_identity('Private display name', email))
        self.assertIn('commit identity must use GitHub no-reply email', inspect_identity('RoSense', 'person'+'@private.invalid'))
        self.assertIn('automation must not author commits', inspect_identity('automation[bot]', email))
