"""Accept only the same bounded diagnostic report that the player previewed."""
from __future__ import annotations
import io
import gzip
import zipfile
from .contracts import strict_json, validate


def verify_diagnostic(raw, content_type='application/zip'):
    try:
        if content_type == 'application/gzip':
            with gzip.GzipFile(fileobj=io.BytesIO(raw), mode='rb') as stream:
                report = strict_json(stream.read(1024 * 1024 + 1), 1024 * 1024)
            validate(report, 'operations-extension.schema.json#/$defs/DiagnosticReport')
            return report
        if content_type != 'application/zip': raise ValueError('Unsupported diagnostic media type')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if len(entries) != 1 or entries[0].filename != 'diagnostic.json' or entries[0].file_size > 1024 * 1024 or entries[0].flag_bits & 1:
                raise ValueError('Diagnostic archive must contain one bounded report')
            report = strict_json(archive.read(entries[0]), 1024 * 1024)
            validate(report, 'operations-extension.schema.json#/$defs/DiagnosticReport')
            return report
    except (zipfile.BadZipFile, RuntimeError, KeyError, NotImplementedError, OSError, EOFError) as error:
        raise ValueError('Diagnostic archive is invalid') from error
