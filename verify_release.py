"""Release gate: all core, real-FAISS and actual Tk tests must execute."""
from pathlib import Path
import sys
import unittest

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(root/'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or result.testsRun != 23:
        print(f'Release validation incomplete: {result.testsRun} tests, {len(result.skipped)} skipped.')
        sys.exit(1)
    print('Release gate passed: all 23 tests executed.')
