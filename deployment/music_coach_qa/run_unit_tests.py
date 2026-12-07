"""Run the v0.2.1 bundle tests against the integrated checkout."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import sys
import tempfile
import unittest
from zipfile import ZipFile


CHECKOUT = Path(__file__).resolve().parents[2]
BUNDLE_ROOT = 'KMG_Music_Coach_Integration'


class CoordinateTests(unittest.TestCase):
    def test_rejects_invalid_coordinates_before_float_conversion(self):
        from aiassist.music_coach.geometry import point

        values = (10**400, -(10**400), float('nan'), float('inf'), float('-inf'), True, False, -0.01, 1.01)
        for value in values:
            for pair in ((value, .5), (.5, value)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    point(pair)

    def test_accepts_closed_normalized_interval(self):
        from aiassist.music_coach.geometry import point

        self.assertEqual(point((0, 1)), (0.0, 1.0))
        self.assertEqual(point([.25, .75]), (.25, .75))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path, help='trusted KMG_Music_Coach_Integration_v0.2.1.zip')
    args = parser.parse_args()
    with args.bundle.open('rb') as file:
        print('Bundle SHA-256:', hashlib.file_digest(file, 'sha256').hexdigest(), flush=True)

    with tempfile.TemporaryDirectory(prefix='kmg-coach-unit-') as directory:
        with ZipFile(args.bundle) as bundle:
            for entry in bundle.namelist():
                path = PurePosixPath(entry)
                if path.parts[0] != BUNDLE_ROOT or '..' in path.parts or '\\' in entry:
                    parser.error(f'Unexpected bundle member: {entry}')
                bundle.extract(entry, directory)

        bundle_root = Path(directory) / BUNDLE_ROOT
        # The installer reads its own overlay. Core/catalog imports resolve to the checkout.
        sys.path[:0] = [str(CHECKOUT), str(bundle_root)]
        loader = unittest.TestLoader()
        bundled = loader.discover(str(bundle_root / 'tests'))
        if bundled.countTestCases() != 31 or loader.errors:
            parser.error(f'Expected 31 bundle tests, found {bundled.countTestCases()}. {loader.errors}')
        suite = unittest.TestSuite([bundled, loader.loadTestsFromTestCase(CoordinateTests)])
        print('Running 31 bundle tests and 2 checkout geometry tests.', flush=True)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
