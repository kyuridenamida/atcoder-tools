import os
import tempfile
import unittest
from unittest.mock import patch

from atcodertools.common.language import CPP, JAVA, RUST, PYTHON, NIM, DLANG, CSHARP, SWIFT, GO, JULIA
import tests.test_codegen as codegen_tests


class TestCodeGeneratorCleanup(unittest.TestCase):
    def test_failed_compilation_preserves_the_original_error(self):
        languages = [CPP, RUST, NIM, DLANG, CSHARP, SWIFT, GO]
        for language in languages:
            with self.subTest(language=language.name), tempfile.TemporaryDirectory() as directory:
                generator = codegen_tests.TestCodeGenerator()
                generator.temp_dir = directory
                original_error = RuntimeError(
                    'compiler failed before producing an executable')
                with patch.object(language, 'default_code_generator', return_value='generated'), \
                        patch.object(codegen_tests, 'load_text_file', return_value='generated'), \
                        patch.object(codegen_tests, 'create_code'), \
                        patch.object(codegen_tests, 'run_command', side_effect=original_error):
                    with self.assertRaises(RuntimeError) as raised:
                        generator._compile_and_run(language, None, '', '', '')
                    self.assertIs(original_error, raised.exception)

    def test_existing_executable_is_removed_after_an_execution_error(self):
        with tempfile.TemporaryDirectory() as directory:
            generator = codegen_tests.TestCodeGenerator()
            generator.temp_dir = directory
            executable = os.path.join(directory, 'a.out')
            with open(executable, 'w') as stream:
                stream.write('test executable')
            original_error = RuntimeError('execution failed')
            with patch.object(CPP, 'default_code_generator', return_value='generated'), \
                    patch.object(codegen_tests, 'load_text_file', return_value='generated'), \
                    patch.object(codegen_tests, 'create_code'), \
                    patch.object(codegen_tests, 'run_command'), \
                    patch.object(codegen_tests, 'run_program', side_effect=original_error):
                with self.assertRaises(RuntimeError) as raised:
                    generator._compile_and_run(CPP, None, '', '', '')
                self.assertIs(original_error, raised.exception)
            self.assertFalse(os.path.exists(executable))

    def test_cleanup_keeps_language_specific_artifacts_and_errors(self):
        expected = {CPP: 'a.out', JAVA: None, RUST: 'main', PYTHON: None,
                    NIM: 'main', DLANG: 'main', CSHARP: 'main.exe',
                    SWIFT: 'main', GO: 'main', JULIA: None}
        with tempfile.TemporaryDirectory() as directory:
            generator = codegen_tests.TestCodeGenerator()
            generator.temp_dir = directory
            for language, name in expected.items():
                with self.subTest(language=language.name):
                    artifact = os.path.join(directory, name or 'keep')
                    with open(artifact, 'w') as stream:
                        stream.write('test artifact')
                    generator._clean_up(language)
                    self.assertEqual(name is None, os.path.exists(artifact))
            with self.assertRaises(NotImplementedError):
                generator._clean_up(object())
            with patch.object(codegen_tests.os, 'remove', side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    generator._clean_up(CPP)


if __name__ == '__main__':
    unittest.main()
