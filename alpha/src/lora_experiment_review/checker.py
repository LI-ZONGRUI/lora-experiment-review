"""Offline checks on normalized records of completed optimizer updates."""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

ARMS = ('A', 'B')
STATES = ('REFUTED', 'CONFLICT', 'UNKNOWN', 'VERIFIED')
CHECKS = (
    'sample_order', 'update_boundaries', 'supervision_count',
    'supervision_positions', 'supervision_labels', 'loss_denominator',
)
TOKEN_LOSS = 'train-nll/unweighted-token'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), 'duplicate JSON key')
        return result

    def reject_constant(value):
        raise ValueError(f'non-finite number: {value}')

    return json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique)


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def natural(value, minimum=0):
    return type(value) is int and value >= minimum


def bounds(value):
    return (isinstance(value, list) and len(value) == 2 and
            all(natural(i, 1) for i in value) and value[0] <= value[1])


def scalar(value):
    return type(value) in (str, bool, int, Decimal)


def same(a, b):
    return a == b and (type(a) is bool) == (type(b) is bool)


def parse_contract(raw):
    c = decode(raw)
    require(isinstance(c, dict) and set(c) == {'step_range', 'change', 'preserve'},
            'contract requires step_range, change and preserve')
    require(bounds(c['step_range']), 'invalid contract step_range')
    change = c['change']
    require(change is None or (
        isinstance(change, dict) and set(change) == {'field', 'A', 'B'} and
        identifier(change['field']) and all(scalar(change[arm]) for arm in ARMS) and
        not same(change['A'], change['B'])
    ), 'change must name a field with two distinct expected scalars, or be null')
    preserve = c['preserve']
    require(isinstance(preserve, list) and all(name in CHECKS for name in preserve) and
            len(set(preserve)) == len(preserve) and (preserve or change), 'invalid preserve checks')
    return c


def parse_targets(t):
    require(isinstance(t, dict) and type(t.get('complete')) is bool and
            isinstance(t.get('positions'), list), 'invalid targets')
    for name in ('coord_basis', 'vocab'):
        require(name in t and (t[name] is None or identifier(t[name])), f'invalid targets.{name}')
    out = {}
    for pos in t['positions']:
        require(isinstance(pos, list) and len(pos) == 4 and identifier(pos[0]) and
                natural(pos[1], 1) and natural(pos[2]) and (pos[3] is None or natural(pos[3])),
                'invalid target position')
        key = tuple(pos[:3])
        require(key not in out, 'duplicate target position')
        out[key] = pos[3]
    return out


def parse_evidence(raw):
    runs, steps, settings = {}, {}, {}
    for number, line in enumerate(raw.decode('utf-8').split('\n'), 1):
        if not line.strip():
            continue
        try:
            r = decode(line)
            require(isinstance(r, dict) and r.get('schema_version') == '0.2' and
                    r.get('run') in ARMS and identifier(r.get('src')), 'invalid evidence envelope')
            r['_line'] = number
            arm, kind = r['run'], r.get('kind')
            if kind == 'run':
                require(arm not in runs, 'duplicate run')
                require('step_range' in r and (r['step_range'] is None or bounds(r['step_range'])),
                        'invalid step_range')
                require(r.get('loss_basis') is None or identifier(r['loss_basis']), 'invalid loss_basis')
                runs[arm] = r
            elif kind == 'step':
                step = r.get('optimizer_step')
                require(natural(step, 1) and (arm, step) not in steps, 'invalid or duplicate optimizer_step')
                ids = r.get('sample_ids')
                count = r.get('supervised_tokens')
                denom = r.get('loss_denominator')
                loss_sum = r.get('loss_sum')
                require('sample_ids' in r and (ids is None or (
                    isinstance(ids, list) and all(map(identifier, ids))
                )), 'invalid sample_ids')
                require('supervised_tokens' in r and (count is None or natural(count)),
                        'invalid supervised_tokens')
                require(denom is None or (type(denom) in (int, Decimal) and denom >= 0),
                        'invalid loss_denominator')
                require(loss_sum is None or type(loss_sum) in (int, Decimal), 'invalid loss_sum')
                r['_positions'] = parse_targets(r['targets']) if 'targets' in r else None
                steps[arm, step] = r
            elif kind == 'setting':
                require(identifier(r.get('field')) and r.get('source') in ('runtime', 'config') and
                        scalar(r.get('value')) and bounds(r.get('step_range')), 'invalid setting observation')
                settings.setdefault((arm, r['field']), []).append(r)
            else:
                require(kind == 'item', 'unsupported evidence kind')
        except (ValueError, TypeError) as error:
            raise ValueError(f'evidence line {number}: {error}') from error
    require(set(runs) == set(ARMS), 'one run record per arm is required')
    for arm, step in steps:
        span = runs[arm]['step_range']
        require(span is None or span[0] <= step <= span[1], f'out-of-scope evidence: {arm} step {step}')
    for (arm, _), rows in settings.items():
        span = runs[arm]['step_range']
        for row in rows:
            lo, hi = row['step_range']
            require(row['source'] != 'runtime' or span is None or span[0] <= lo <= hi <= span[1],
                    f'evidence line {row["_line"]}: runtime setting outside observed window')
    return runs, steps, settings


def atom(state, **evidence):
    return {'state': state, **evidence}


def compared(a, b, **evidence):
    return atom('VERIFIED') if a == b else atom('REFUTED', A=a, B=b, **evidence)


def sample_scope_conflict(row):
    ids = row['sample_ids']
    pos = row['_positions']
    if ids is not None and pos is not None:
        absent = {key[0] for key in pos}.difference(ids)
        if absent:
            return atom('CONFLICT', run=row['run'], step=row['optimizer_step'], src=row['src'],
                        line=row['_line'], sample_id=min(absent),
                        reason='observed target ID absent from complete update sample list')
    return None


def count_conflict(row):
    count = row['supervised_tokens']
    pos = row['_positions']
    if count is not None and pos is not None:
        complete = row['targets']['complete']
        if len(pos) > count or (complete and len(pos) != count):
            return atom('CONFLICT', run=row['run'], step=row['optimizer_step'],
                        src=row['src'], line=row['_line'], reported=count,
                        target_entries=len(pos), complete=complete)
    return None


def observed_count(row):
    count = row['supervised_tokens']
    if count is None and row['_positions'] is not None and row['targets']['complete']:
        return len(row['_positions'])
    return count


def compare_counts(a, b, context):
    exact = [observed_count(row) for row in (a, b)]
    if all(value is not None for value in exact):
        return compared(*exact, **context)
    bounds = []
    for row, value in zip((a, b), exact):
        bounds.append({'exact': value} if value is not None else {'at_least': len(row['_positions'] or {})})
    for known, partial in (bounds, bounds[::-1]):
        if 'exact' in known and known['exact'] < partial.get('at_least', 0):
            return atom('REFUTED', A=bounds[0], B=bounds[1],
                        reason='partial capture exceeds the other exact count', **context)
    return atom('UNKNOWN', A=bounds[0], B=bounds[1], reason='missing supervised count', **context)


def step_check(check, step, a, b):
    for row in (a, b):
        if row is not None:
            conflict = sample_scope_conflict(row)
            if not conflict and check != 'update_boundaries':
                conflict = count_conflict(row)
            if conflict:
                return conflict
    if a is None or b is None:
        return atom('UNKNOWN', step=step, missing_run='A' if a is None and b is not None else
                    'B' if b is None and a is not None else 'A/B', reason='missing update record')
    context = {'step': step, 'src': [a['src'], b['src']], 'lines': [a['_line'], b['_line']]}
    if check == 'update_boundaries':
        x, y = a['sample_ids'], b['sample_ids']
        if x is None or y is None:
            return atom('UNKNOWN', reason='missing complete sample list', **context)
        return compared(len(x), len(y), measure='sample occurrences in update', **context)
    if check == 'supervision_count':
        return compare_counts(a, b, context)
    ap, bp = a['_positions'], b['_positions']
    if ap is None or bp is None:
        return atom('UNKNOWN', reason='missing target positions', **context)
    at, bt = a['targets'], b['targets']
    if not at['coord_basis'] or at['coord_basis'] != bt['coord_basis']:
        return atom('UNKNOWN', reason='no verified common coordinate basis', **context)
    if check == 'supervision_labels' and (not at['vocab'] or at['vocab'] != bt['vocab']):
        return atom('UNKNOWN', reason='no verified common vocabulary', **context)
    for key in sorted(ap.keys() | bp.keys()):
        if key not in ap or key not in bp:
            other_complete = bt['complete'] if key in ap else at['complete']
            if other_complete:
                return atom('REFUTED', position=key, A_present=key in ap, B_present=key in bp, **context)
        elif check == 'supervision_labels' and ap[key] is not None and bp[key] is not None and ap[key] != bp[key]:
            return atom('REFUTED', position=key, A_label=ap[key], B_label=bp[key], **context)
    if not at['complete'] or not bt['complete']:
        return atom('UNKNOWN', reason='incomplete target capture', **context)
    if check == 'supervision_labels' and any(ap[k] is None or bp[k] is None for k in ap.keys() & bp.keys()):
        return atom('UNKNOWN', reason='missing label IDs', **context)
    return atom('VERIFIED')


def sequence(steps, arm, span):
    last = None
    for step in span:
        row = steps.get((arm, step))
        if row is None or row['sample_ids'] is None:
            yield 'gap', step, row['src'] if row else None
            return
        conflict = sample_scope_conflict(row)
        if conflict:
            yield 'conflict', conflict
            return
        last = (row['src'], row['_line'])
        for slot, sample in enumerate(row['sample_ids'], 1):
            yield 'sample', sample, row['src'], row['_line'], step, slot
    yield 'end', None, last


def order_check(steps, span):
    for i, (a, b) in enumerate(zip(*(sequence(steps, arm, span) for arm in ARMS)), 1):
        for observation in (a, b):
            if observation[0] == 'conflict':
                return observation[1]
        if 'gap' in (a[0], b[0]):
            return atom('UNKNOWN', offset=i, A=a, B=b, reason='gap before order can be aligned')
        if a[0] == b[0] == 'end':
            return atom('VERIFIED')
        if a[:2] != b[:2]:
            return atom('REFUTED', offset=i, A=a, B=b)
    raise AssertionError('sequence did not emit a terminator')


def denominator_check(runs, steps, arm, step):
    row = steps.get((arm, step))
    ctx = {'run': arm, 'step': step, 'src': row['src'] if row else None,
           'line': row['_line'] if row else None, 'basis_src': runs[arm]['src']}
    if runs[arm].get('loss_basis') != TOKEN_LOSS or row is None:
        return atom('UNKNOWN', reason='missing update or unsupported loss basis', **ctx)
    conflict = sample_scope_conflict(row) or count_conflict(row)
    if conflict:
        return conflict
    denom, count = row.get('loss_denominator'), observed_count(row)
    loss_sum = row.get('loss_sum')
    if denom == 0 and loss_sum is not None and loss_sum != 0:
        return atom('CONFLICT', denominator=denom, loss_sum=loss_sum,
                    reason='nonzero loss numerator with zero denominator', **ctx)
    if denom is None or count is None:
        return atom('UNKNOWN', reason='missing denominator or supervised count', **ctx)
    if denom != count:
        return atom('REFUTED', denominator=denom, supervised_tokens=count, **ctx)
    return atom('VERIFIED')


def intersection(first, second):
    lo, hi = max(first[0], second[0]), min(first[1], second[1])
    return [lo, hi] if lo <= hi else None


def setting_check(settings, change, arm, span):
    field = change['field']
    rows = [r for r in settings.get((arm, field), []) if intersection(r['step_range'], span)]
    runtime = [r for r in rows if r['source'] == 'runtime']
    config = [r for r in rows if r['source'] == 'config']
    ctx = {'run': arm, 'field': field, 'step_range': span, 'expected': change[arm]}
    if not runtime:
        return atom('UNKNOWN', reason='no runtime observation in scope', **ctx), None
    for i, first in enumerate(runtime):
        for other in runtime[i + 1:]:
            overlap = intersection(first['step_range'], other['step_range'])
            overlap = intersection(overlap, span) if overlap else None
            if overlap and not same(first['value'], other['value']):
                evidence = [{'value': r['value'], 'src': r['src'], 'line': r['_line']} for r in (first, other)]
                return atom('CONFLICT', observations=evidence, overlap=overlap, **ctx), None
    note = None
    for actual in runtime:
        for plan in config:
            overlap = intersection(actual['step_range'], plan['step_range'])
            overlap = intersection(overlap, span) if overlap else None
            if overlap and not same(actual['value'], plan['value']):
                note = {'run': arm, 'field': field, 'runtime': actual['value'], 'config': plan['value'],
                        'src': [actual['src'], plan['src']], 'overlap': overlap}
                break
        if note:
            break
    for actual in runtime:
        if not same(actual['value'], change[arm]):
            return atom('REFUTED', actual=actual['value'], src=actual['src'], line=actual['_line'],
                        observed_range=intersection(actual['step_range'], span), **ctx), note
    cursor = span[0]
    for lo, hi in sorted(r['step_range'] for r in runtime):
        if lo > cursor:
            break
        cursor = max(cursor, hi + 1)
    if cursor <= span[1]:
        return atom('UNKNOWN', first_uncovered_step=cursor, reason='incomplete runtime coverage', **ctx), note
    return atom('VERIFIED'), note


def summarize(check, atoms):
    counts = Counter()
    witnesses = {}
    for result in atoms:
        state = result['state']
        counts[state] += 1
        if state != 'VERIFIED':
            witnesses.setdefault(state, result)
    return {'check': check, 'state': next(s for s in STATES if counts[s]),
            'coverage': {s: counts[s] for s in STATES}, 'witnesses': witnesses}


def verify(contract_raw, evidence_raw):
    c = parse_contract(contract_raw)
    runs, steps, settings = parse_evidence(evidence_raw)
    lo, hi = c['step_range']
    span = range(lo, hi + 1)
    results, drift = [], []
    if c['change']:
        observations = []
        for arm in ARMS:
            verdict, note = setting_check(settings, c['change'], arm, c['step_range'])
            observations.append(verdict)
            if note:
                drift.append(note)
        results.append(summarize('intended_change', observations))
    for check in c['preserve']:
        if check == 'sample_order':
            atoms = [order_check(steps, span)]
        elif check == 'loss_denominator':
            atoms = (denominator_check(runs, steps, arm, step) for step in span for arm in ARMS)
        else:
            atoms = (step_check(check, step, *(steps.get((arm, step)) for arm in ARMS)) for step in span)
        results.append(summarize(check, atoms))
    state = next(s for s in STATES if any(r['state'] == s for r in results))
    first = next((r for r in results if r['state'] == 'REFUTED'), None)
    return {
        'state': state,
        'step_range': c['step_range'],
        'contract_sha256': sha256(contract_raw).hexdigest(),
        'evidence_sha256': sha256(evidence_raw).hexdigest(),
        'step_records': {arm: sum((arm, n) in steps for n in span) for arm in ARMS},
        'checks': results,
        'config_drift': drift,
        'counterexample': {'check': first['check'], **first['witnesses']['REFUTED']} if first else None,
        'missing_evidence_can_change_verdict': None if state == 'CONFLICT' else state == 'UNKNOWN',
    }


def to_json(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), default=str)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', type=Path)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    try:
        print(to_json(verify(args.contract.read_bytes(), args.evidence.read_bytes())))
    except (OSError, ValueError) as error:
        print(to_json({'error': str(error)}), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
