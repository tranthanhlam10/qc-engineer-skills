#!/usr/bin/env python3
"""Validate offline artifact integrity, TC coverage and JSON syntax; never connect to a service."""
import argparse
import json
import sys
from pathlib import Path


def strict_json(text):
    def reject_constant(value):
        raise ValueError('Non-JSON numeric constant: ' + value)
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(text, parse_constant=reject_constant, object_pairs_hook=unique_keys)


def validate(root):
    root = Path(root).resolve()
    problems = []
    def check(condition, message):
        if not condition:
            problems.append(message)
    def local_file(relative):
        if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
            raise ValueError('Path must be relative and non-empty')
        file = (root / relative).resolve()
        if not file.is_relative_to(root):
            raise ValueError('Path escapes dataset root')
        if not file.is_file() or file.stat().st_size == 0:
            raise ValueError('File missing or empty: ' + relative)
        return file
    try:
        manifest = strict_json((root / 'manifest.json').read_text(encoding='utf-8'))
        if not isinstance(manifest, dict):
            raise ValueError('Manifest must be an object')
        for key in ('task', 'seed', 'clock', 'timezone', 'scope_tc_ids', 'datasets', 'uncovered'):
            check(key in manifest, 'Missing manifest field: ' + key)
        scope_list = manifest['scope_tc_ids']
        if not isinstance(scope_list, list) or not all(isinstance(t, str) and t for t in scope_list):
            raise ValueError('scope_tc_ids must be a list of non-empty strings')
        scope = set(scope_list)
        check(len(scope) == len(scope_list), 'Duplicate scope TC-ID')
        check(bool(scope), 'Empty scope')
        covered, uncovered, ids = set(), set(), set()
        counts = dict(ready=0, **{'needs-confirmation': 0}, blocked=0)
        if not isinstance(manifest['datasets'], list) or not isinstance(manifest['uncovered'], list):
            raise ValueError('datasets/uncovered must be arrays')
        for dataset in manifest['datasets']:
            name = dataset.get('id')
            check(isinstance(name, str) and bool(name), 'Missing TD-ID')
            check(name not in ids, 'Duplicate TD-ID: ' + str(name))
            ids.add(name)
            for key in ('purpose', 'entrypoint'):
                check(bool(dataset.get(key)), f'{name}: missing {key}')
            tc_ids = dataset.get('tc_ids')
            if not isinstance(tc_ids, list) or not tc_ids or not all(isinstance(t, str) for t in tc_ids):
                raise ValueError(f'{name}: invalid tc_ids')
            check(set(tc_ids) <= scope, f'{name}: TC outside scope')
            covered.update(tc_ids)
            status = dataset.get('status')
            check(status in counts, f'{name}: unknown status')
            if status in counts:
                counts[status] += 1
            expected = strict_json(local_file(dataset.get('expected')).read_text(encoding='utf-8'))
            if not isinstance(expected, dict):
                raise ValueError(f'{name}: expected must be an object')
            check(expected.get('oracle_status') in ('confirmed', 'documented', 'partial', 'unknown'),
                  f'{name}: missing/invalid oracle_status')
            check(isinstance(expected.get('assertions'), list), f'{name}: assertions must be an array')
            check(isinstance(expected.get('unresolved'), list), f'{name}: unresolved must be an array')
            if status == 'ready':
                check(expected.get('oracle_status') in ('confirmed', 'documented'),
                      f'{name}: ready cannot have partial/unknown oracle')
                check(not expected.get('unresolved'), f'{name}: ready has unresolved oracle')
                check(bool(expected.get('assertions')), f'{name}: ready requires assertions')
                check(bool(expected.get('source_rules')), f'{name}: ready requires source_rules')
            items = dataset.get('files')
            if not isinstance(items, list):
                raise ValueError(f'{name}: files must be an array')
            check(bool(items), f'{name}: no input/state files')
            for item in items:
                file = local_file(item.get('path'))
                fmt = item.get('format')
                check(fmt in ('json', 'csv', 'sql', 'text', 'bin'), f'{name}: unsupported format')
                if fmt != 'json':
                    continue
                check(item.get('syntax') in ('valid', 'invalid'), f'{name}: missing JSON syntax expectation')
                error = None
                try:
                    strict_json(file.read_text(encoding='utf-8'))
                except (ValueError, UnicodeError) as exc:
                    error = str(exc)
                if item.get('syntax') == 'invalid':
                    check(error is not None, f'{name}: intentional malformed input unexpectedly parses: {file.name}')
                else:
                    check(error is None, f'{name}: invalid JSON in {file.name}: {error}')
        for gap in manifest['uncovered']:
            check(gap.get('tc_id') in scope and bool(gap.get('reason')), 'Invalid uncovered TC/reason')
            uncovered.add(gap.get('tc_id'))
        check(not (covered & uncovered), 'TC both mapped and uncovered')
        check(covered | uncovered == scope, 'Missing coverage: ' + ', '.join(sorted(scope - covered - uncovered)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        problems.append(str(exc))
    if problems:
        return {'ok': False, 'errors': problems}
    return {'ok': True, 'datasets': len(ids), 'mapped_tc': len(covered),
            'uncovered_tc': len(uncovered), 'status_counts': counts,
            'limits': 'Artifact/JSON checks only; schema, business rules and runtime NOT validated.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset_root', type=Path)
    args = parser.parse_args()
    result = validate(args.dataset_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result['ok'] else 1)
