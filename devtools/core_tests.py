"""Run the real core suite and retain structured failures on hosted runners."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def escape_command(text):
    return text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT / 'build/core-tests/report.json')
    args = parser.parse_args()
    report_path = args.report.resolve()
    if not any(report_path.is_relative_to(ROOT / base) for base in ('build', 'output')):
        parser.error('The report must be inside this checkout\'s build/ or output/ directory')
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    # Some tests deliberately replace Git's environment. Capture provenance first.
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], text=True)
    diff = subprocess.check_output(['git', 'diff', '--binary', 'HEAD'])
    report = {
        'schema': 1, 'source_revision': revision, 'python': sys.version,
        'tracked_tree_dirty': bool(dirty.strip()),
        'tracked_diff_sha256': hashlib.sha256(diff).hexdigest(),
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'platform': platform.platform(),
        'tools': {name: shutil.which(name) for name in ('cc', 'gcc', 'clang', 'java', 'javac')},
        'github_run_id': os.environ.get('GITHUB_RUN_ID'),
    }
    started = time.monotonic()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    issues = [{'test': test.id(), 'traceback': trace} for test, trace in result.failures + result.errors]
    report.update({
        'tests_run': result.testsRun, 'duration_seconds': round(time.monotonic() - started, 3),
        'successful': result.wasSuccessful(), 'failures_and_errors': issues,
        'skipped': [{'test': test.id(), 'reason': reason} for test, reason in result.skipped],
        'unexpected_successes': [test.id() for test in result.unexpectedSuccesses],
    })
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        for issue in issues:
            # The complete traceback remains in the artifact; annotations expose the
            # final useful lines even when downloading Actions logs requires login.
            message = issue['test'] + '\n' + issue['traceback'][-12000:]
            print('::error::' + escape_command(message), flush=True)
        for test in result.unexpectedSuccesses:
            print('::error::' + escape_command('Unexpected test success: ' + test.id()), flush=True)
    print(f'Core test report: {report_path}', flush=True)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
