import io
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import tests.test_config as config_tests
from tests.utils.gzip_controller import GZipController


class TestConfigLifecycle(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.archive = Path(directory.name) / 'fixture.tar.gz'
        with tarfile.open(self.archive, 'w:gz') as archive:
            data = b'fixture'
            member = tarfile.TarInfo('test_data/marker.txt')
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
        self.created_directories = []

    def controller(self, directory):
        self.created_directories.append(Path(directory))
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        return GZipController(directory, str(self.archive), 'test_data')

    def run_config_test(self, method):
        result = unittest.TestResult()
        config_tests.TestConfig(method).run(result)
        return result

    def test_plain_configuration_does_not_require_prediction_fixtures(self):
        with patch.object(config_tests, 'make_tst_data_controller',
                          side_effect=FileNotFoundError('prediction archive unavailable')):
            result = self.run_config_test('test_load_code_style_config')
        self.assertTrue(result.wasSuccessful(),
                        result.errors + result.failures)

    def test_configuration_restores_the_previous_working_directory(self):
        previous = os.getcwd()
        with patch.object(config_tests, 'make_tst_data_controller', self.controller):
            result = self.run_config_test('test_load_config')
        self.assertTrue(result.wasSuccessful(),
                        result.errors + result.failures)
        self.assertEqual(previous, os.getcwd())

    def test_prediction_failure_releases_its_temporary_directory(self):
        with patch.object(config_tests, 'make_tst_data_controller', self.controller):
            with patch.object(config_tests.FormatPredictionTestRunner, 'run',
                              side_effect=RuntimeError('prediction failed')):
                result = self.run_config_test('test_custom_codegen_toml')
        self.assertEqual(1, len(result.errors))
        self.assertIn('prediction failed', result.errors[0][1])
        self.assertEqual(1, len(self.created_directories))
        self.assertFalse(self.created_directories[0].exists())


if __name__ == '__main__':
    unittest.main()
