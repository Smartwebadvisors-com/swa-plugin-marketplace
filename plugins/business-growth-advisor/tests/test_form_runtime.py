import shutil
import subprocess
import unittest
from pathlib import Path


class FormRuntimeTests(unittest.TestCase):
    def test_form_serialization_runtime(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Optional Node runtime not available for form test')
        result = subprocess.run([node, str(Path(__file__).with_name('test_intake_form.js'))], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
