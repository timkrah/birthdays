# python -m unittest discover -s test
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build import as_bool  # noqa: E402


class AsBoolTest(unittest.TestCase):
    def test_text_and_real_booleans(self):
        self.assertEqual([as_bool(v) for v in ("True", " false ", True, False, None, "", "ja")],
                         [True, False, True, False, None, None, None])


if __name__ == "__main__":
    unittest.main()
