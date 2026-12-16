#!/usr/bin/env python3
"""Generate a Job name whose Pod name keeps the case, mode and local run time."""
import argparse
import hashlib
import re
from datetime import datetime
from zoneinfo import ZoneInfo


def make_name(cronjob: str, case: str, mode: str, when: datetime) -> str:
    if not re.fullmatch(r'[a-z0-9]([-a-z0-9]*[a-z0-9])?', cronjob):
        raise ValueError('Invalid CronJob name')
    if not re.fullmatch(r'tc\d{3,}', case):
        raise ValueError('Use testcase id like tc009')
    if mode not in ('dry', 'real'):
        raise ValueError('Mode must be dry or real')
    if when.tzinfo is None:
        raise ValueError('Timestamp must include timezone')
    local = when.astimezone(ZoneInfo('Asia/Ho_Chi_Minh'))
    stamp = local.strftime('%y%m%d%H%M%S')
    base = cronjob.removeprefix('cronjob-').removesuffix('-testing')
    suffix = f'-{case}-{mode}-{stamp}'
    max_job_len = 57  # Leave six characters for Kubernetes' Pod suffix.
    if len(base + suffix) > max_job_len:
        digest = hashlib.sha256(cronjob.encode()).hexdigest()[:6]
        room = max_job_len - len(suffix) - len(digest) - 1
        if room < 1:
            raise ValueError('Case/mode/time too long for Kubernetes Pod name')
        base = base[:room].rstrip('-') + '-' + digest
    name = base + suffix
    if len(name) > max_job_len:
        raise ValueError('Job name leaves insufficient space for Pod suffix')
    return name


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cronjob', required=True)
    parser.add_argument('--case', required=True)
    parser.add_argument('--mode', choices=['dry', 'real'], required=True)
    parser.add_argument('--at', help='ISO timestamp with timezone; default current time')
    args = parser.parse_args()
    moment = datetime.fromisoformat(args.at) if args.at else datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'))
    print(make_name(args.cronjob, args.case, args.mode, moment))
