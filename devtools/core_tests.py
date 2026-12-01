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
POSIX_CASES = {
    'test_dmsv.HostReader.test_both_versions',
    'test_dmsv.HostReader.test_damage',
    'test_dmsv.HostReader.test_refused',
    'test_vk_memory_diagnostics.MemoryDiagnostics.test_failure_stages_and_cleanup',
    'test_vk_copy_back.CopyBack.test_protected_pools',
    'test_vk_cached_pools.CachedPools.test_allocation_and_fallback',
    'test_vk_layout_cache.LayoutCache.test_layout_identity',
}


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started_cases = []

    def startTest(self, test):
        self.started_cases.append(test.id())
        super().startTest(test)

    def _exc_info_to_string(self, err, test):
        trace = super()._exc_info_to_string(err, test)
        if isinstance(err[1], subprocess.CalledProcessError):
            for label in ('stdout', 'stderr'):
                output = getattr(err[1], label, None)
                if output:
                    if isinstance(output, bytes):
                        output = output.decode('utf-8', errors='replace')
                    trace += '\nSubprocess ' + label + ':\n' + output
        return trace


def escape_command(text):
    return text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT / 'build/core-tests/report.json')
    parser.add_argument('--require-posix', action='store_true', help='Require real execution of all POSIX memory/reader cases on Linux')
    args = parser.parse_args()
    if args.require_posix and not sys.platform.startswith('linux'):
        parser.error('--require-posix requires the native Linux CI host')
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
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(suite)
    issues = [{'test': test.id(), 'traceback': trace} for test, trace in result.failures + result.errors]
    skipped_ids = {test.id() for test, _ in result.skipped}
    missing = sorted(POSIX_CASES - (set(result.started_cases) - skipped_ids)) if args.require_posix else []
    validation_errors = ['Required POSIX case was not executed: ' + name for name in missing]
    successful = result.wasSuccessful() and not validation_errors
    report.update({
        'tests_run': result.testsRun, 'duration_seconds': round(time.monotonic() - started, 3),
        'successful': successful, 'failures_and_errors': issues,
        'executed_case_ids': [name for name in result.started_cases if name not in skipped_ids],
        'posix_execution_required': args.require_posix, 'validation_errors': validation_errors,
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
        for message in validation_errors:
            print('::error::' + escape_command(message), flush=True)
    print(f'Core test report: {report_path}', flush=True)
    return 0 if successful else 1


if __name__ == '__main__':
    raise SystemExit(main())
