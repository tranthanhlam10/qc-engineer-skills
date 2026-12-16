#!/usr/bin/env python3
"""Offline CH snapshot checks for 9432 fixtures. Never connects or writes to DB."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

VAR = 'variant_item_histories_distributed'
HIST = 'product_item_histories_distributed'


def read(path):
    return json.loads(Path(path).read_text())


def equal(actual, expected):
    if actual is None or expected is None:
        return actual is expected
    if actual == expected:
        return True
    try:
        return Decimal(str(actual)) == Decimal(str(expected))
    except InvalidOperation:
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=['seed', 'dry', 'real'], required=True)
    p.add_argument('--fixture', required=True)
    p.add_argument('--snapshot', required=True)
    p.add_argument('--before')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    errors = []
    checked = 0

    def check(ok, where, actual=None, expected=None):
        nonlocal checked
        checked += 1
        if not ok:
            errors.append(dict(path=where, actual=actual, expected=expected))

    def fields(row, wanted, where):
        for key, value in wanted.items():
            check(key in row and equal(row.get(key), value), where+'.'+key,
                  row.get(key, '<missing>'), value)

    def index(rows, variant=False, latest=False):
        result = {}
        for row in rows:
            key = (row['product_item_id'], row['crawled_date'])
            if variant:
                key += (row['variant_item_id'],)
            previous = result.get(key)
            if previous is not None:
                if not latest or previous['updated_date'] == row['updated_date']:
                    check(False, 'duplicate_or_ambiguous_key', list(key), 'unique version')
                if latest and previous['updated_date'] > row['updated_date']:
                    continue
            result[key] = row
        return result

    try:
        fixture = Path(a.fixture)
        snap = read(a.snapshot)
        for table in (VAR, HIST):
            check(table in snap and isinstance(snap[table], list), table, 'present' if table in snap else 'missing', 'list')
        if a.phase == 'seed':
            inputs = read(fixture/'input-rows.json')['tables']
            for table in (VAR, HIST):
                expected = index(inputs.get('eci.'+table, []), table == VAR)
                actual = index(snap[table], table == VAR)
                check(actual.keys() == expected.keys(), table+'.keys', sorted(actual), sorted(expected))
                for key in expected.keys() & actual.keys():
                    fields(actual[key], expected[key], table+str(key))
        else:
            if not a.before:
                raise ValueError('--before is required for dry/real')
            before = read(a.before)
            canonical = lambda rows: sorted(json.dumps(r, sort_keys=True) for r in rows)
            check(canonical(snap[VAR]) == canonical(before[VAR]), 'variant_unchanged', 'compared', True)
            if a.phase == 'dry':
                check(canonical(snap[HIST]) == canonical(before[HIST]), 'history_unchanged', 'compared', True)
            else:
                original = index(before[HIST], latest=True)
                actual = index(snap[HIST], latest=True)
                expected = {}
                for day in read(fixture/'expected.json')['daily_values']:
                    dev = day['Dev_documented']
                    for row in dev['rows_after_override']:
                        key = (day['product_item_id'], row['crawled_date_utc'])
                        if key in expected:
                            raise ValueError('Repeated expected key')
                        expected[key] = (row, dev)
                check(actual.keys() == expected.keys() == original.keys(), 'history.keys', sorted(actual), sorted(expected))
                if not expected:
                    check(canonical(snap[HIST]) == canonical(before[HIST]), 'history_unchanged', 'compared', True)
                else:
                    for key in actual.keys() & expected.keys() & original.keys():
                        wanted, dev = expected[key]
                        values = {k:v for k,v in wanted.items() if k not in ('crawled_date_utc','new_version_expected','gmv_materialized')}
                        values.update(delta_sold=dev['sold'], gmv=wanted['gmv_materialized'])
                        fields(actual[key], values, str(key))
                        preserved = ['created_date','total_sold','last_total_sold','last_crawled_date','is_abnormal']
                        fields(actual[key], {k:original[key][k] for k in preserved}, str(key)+'.preserved')
                        if wanted.get('new_version_expected'):
                            check(actual[key]['updated_date'] > original[key]['updated_date'], str(key)+'.new_version', actual[key]['updated_date'], 'later than seed')
    except (KeyError, TypeError, ValueError, OSError) as exc:
        errors.append({'path':'unsupported_or_missing_input', 'error':str(exc)})
    result = dict(phase=a.phase, scope='ClickHouse snapshots only; does not verify MySQL, Job, logs, isolation, BA or WS/MS', status='FAIL' if errors else 'PASS', checks=checked, errors=errors)
    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(dict(phase=a.phase, status=result['status'], checks=checked, mismatches=len(errors), detail=a.out), ensure_ascii=False))
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
