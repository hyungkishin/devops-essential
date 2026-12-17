import tempfile
import unittest
from pathlib import Path

from check_repo import check_tree


class PublicTreeChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def test_relative_link_and_example_email_are_allowed(self):
        self.write('README.md', '[Lesson](docs/lesson.md)\nlearner@example.com\nssh demo@192.0.2.10\n')
        self.write('docs/lesson.md', '# Lesson\n')
        self.assertEqual([], check_tree(self.root))

    def test_missing_relative_link_is_reported(self):
        self.write('README.md', '[Missing](docs/missing.md)\n')
        self.assertTrue(any('missing link' in item for item in check_tree(self.root)))

    def test_private_email_home_and_key_are_reported_without_values(self):
        private_mail = 'learner' + '@' + 'private.test'
        private_path = '/' + 'home' + '/' + 'private-person'
        key = '-----BEGIN ' + 'PRIVATE KEY-----'
        self.write('notes.md', private_mail + '\n' + private_path + '\n' + key)
        findings = check_tree(self.root)
        self.assertEqual(3, len(findings))
        self.assertTrue(all(private_mail not in item for item in findings))
        self.assertTrue(all(private_path not in item for item in findings))

    def test_local_lab_credentials_are_excluded(self):
        self.write('labs/demo/.lab/kubeconfig', 'local credentials')
        self.assertEqual([], check_tree(self.root))

    def test_tracked_files_override_exclusion(self):
        self.write('.lab/kubeconfig', 'local credentials')
        findings = check_tree(self.root, [Path('.lab/kubeconfig')])
        self.assertTrue(any('forbidden file' in item for item in findings))

    def test_symlink_is_rejected(self):
        target = self.write('source.md', '# Example\n')
        (self.root / 'alias.md').symlink_to(target)
        self.assertTrue(any('symlink' in item for item in check_tree(self.root)))


if __name__ == '__main__':
    unittest.main()
