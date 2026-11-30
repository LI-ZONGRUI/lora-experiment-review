"""Local evidence files and their mapping to the existing Claim Checker contract."""

from collections import Counter
import json
import os
from time import perf_counter


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def jsonl(rows):
    return b''.join(encoded(row) + b'\n' for row in rows)


def write_capture(path, events, scope, vocab):
    started = perf_counter()
    header = {'kind': 'capture', 'schema_version': '0.2', 'scope': scope,
              'loss_basis': 'train-nll/unweighted-token', 'vocab': vocab}
    content = jsonl([header, *events])
    encoding_seconds = perf_counter() - started
    started = perf_counter()
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as output:
        output.write(content)
    return {'encoding_seconds': encoding_seconds, 'write_seconds': perf_counter() - started,
            'evidence_bytes': len(content)}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON key')
    return obj


def reject_constant(value):
    raise ValueError(f'non-finite JSON number: {value}')


def normalize(raw, arm, filename):
    source = f'{arm}:{filename}'
    rows = []
    for line, content in enumerate(raw.splitlines(), 1):
        try:
            row = json.loads(content, object_pairs_hook=unique_object, parse_constant=reject_constant)
        except ValueError as error:
            raise ValueError(f'{source}#L{line}: {error}') from error
        if not isinstance(row, dict):
            raise ValueError(f'{source}#L{line}: expected a JSON object')
        rows.append(row)
    if not rows or rows[0].get('kind') != 'capture' or rows[0].get('schema_version') != '0.2':
        raise ValueError(f'{source}: unsupported capture; training evidence UNKNOWN')
    header = rows[0]
    scope = header['scope']
    if (not isinstance(scope, list) or len(scope) != 2
            or any(type(step) is not int for step in scope) or not 1 <= scope[0] <= scope[1]):
        raise ValueError(f'{source}: unsupported update range; training evidence UNKNOWN')
    envelope = {'schema_version': '0.2', 'run': arm}
    output = [dict(envelope, kind='run', step_range=scope, loss_basis=header['loss_basis'], src=f'{source}#L1')]
    micros = []
    for line, row in enumerate(rows[1:], 2):
        if row['kind'] == 'micro':
            micros.append(row)
            continue
        status = row.get('status')
        if (row['kind'] != 'update' or [m['micro'] for m in micros] != row['micros']
                or not micros or status not in ('COMMITTED', 'SKIPPED', 'UNKNOWN')):
            raise ValueError(f'{source}#L{line}: unaligned capture; update evidence UNKNOWN')
        if status == 'COMMITTED':
            if row['post_hooks'] != 1 or row['optimizer_before'] + 1 != row['optimizer_after']:
                raise ValueError(f'{source}#L{line}: inconsistent commit evidence')
            if row['step'] != row['optimizer_after'] or any(m['optimizer_before'] != row['optimizer_before'] for m in micros):
                raise ValueError(f'{source}#L{line}: inconsistent optimizer counter')
            occurrence = Counter()
            positions, ids = [], []
            complete = True
            for micro in micros:
                targets = micro.get('targets')
                if targets is None:
                    complete = False
                else:
                    positions.extend([sample, index + occurrence[sample], position, label]
                                     for sample, index, position, label in targets)
                ids.extend(micro['sample_ids'])
                occurrence.update(micro['sample_ids'])
            divisors = {micro.get('divisor') for micro in micros}
            sums = [micro.get('sum_loss') for micro in micros]
            output.append(dict(
                envelope, kind='step', optimizer_step=row['step'], src=f'{source}#L{line}',
                sample_ids=ids, supervised_tokens=len(positions) if complete else None,
                loss_denominator=next(iter(divisors)) if len(divisors) == 1 else None,
                loss_sum=sum(sums) if all(value is not None for value in sums) else None,
                targets={'complete': complete, 'coord_basis': 'causal-unshifted-token-index-zero-based',
                         'vocab': header.get('vocab'), 'positions': positions},
            ))
        micros.clear()
    return scope, output
