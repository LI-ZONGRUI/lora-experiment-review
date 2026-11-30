"""Command line interface for local training evidence."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
import sys

from .capture_format import encoded, jsonl, normalize
from .checker import CHECKS, to_json, verify


def compare(a, b, contract, details=False):
    hashes, updates, evidence, spans = {}, {}, [], []
    for arm, path in [('A', a), ('B', b)]:
        raw = path.read_bytes()
        hashes[arm] = sha256(raw).hexdigest()
        span, rows = normalize(raw, arm, path.name)
        spans.append(span)
        evidence.extend(rows)
        updates[arm] = [row for row in rows if row['kind'] == 'step']
    if contract is None:
        contract = encoded({'step_range': [1, max(span[1] for span in spans)], 'change': None,
                            'preserve': list(CHECKS)})

    receipt = verify(contract, jsonl(evidence))
    start, end = receipt['step_range']
    anchors = {}
    for arm, steps in updates.items():
        covered = sorted((row for row in steps if start <= row['optimizer_step'] <= end),
                         key=lambda row: row['optimizer_step'])
        anchors[arm] = {
            key: {'step': row['optimizer_step'], 'src': row['src']} if covered else None
            for key, row in [('first', covered[0] if covered else None), ('last', covered[-1] if covered else None)]
        }
    receipt['source_hashes'] = hashes
    receipt['observed_committed_updates'] = anchors
    if not details:
        receipt['checks'] = [
            {'check': row['check'], 'state': row['state'],
             'coverage': {state: count for state, count in row['coverage'].items() if count}}
            for row in receipt['checks']
        ]
        if receipt['counterexample']:
            receipt['counterexample'].pop('lines', None)
    return receipt


def export_example(directory):
    resources = files(__package__).joinpath('data')
    names = ('A.jsonl', 'B.jsonl', 'contract.json')
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        target = directory / name
        if target.exists() or target.is_symlink():
            raise FileExistsError(f'example file already exists: {target}')

    created = []
    try:
        for name in names:
            target = directory / name
            with target.open('xb') as output:
                created.append(target)
                output.write(resources.joinpath(name).read_bytes())
    except OSError:
        for target in created:
            target.unlink(missing_ok=True)
        raise
    return {'kind': 'EXAMPLE', 'directory': str(directory), 'files': list(names)}


def command_parser():
    parser = argparse.ArgumentParser(prog='lora-experiment-review', description=__doc__)
    parser.add_argument('--version', action='version', version=version('lora-experiment-review'))
    commands = parser.add_subparsers(dest='command', required=True)
    example = commands.add_parser('example', help='copy the bundled synthetic evidence and contract')
    example.add_argument('directory', type=Path)

    capture = commands.add_parser('capture', help='train the bundled synthetic CPU example (train extra)')
    capture.add_argument('--arm', choices=('A', 'B'), required=True)
    capture.add_argument('--output', type=Path, required=True)
    for name in ('compare', 'verify'):
        command = commands.add_parser(name, help=f'{name} two local evidence files')
        command.add_argument('a', type=Path)
        command.add_argument('b', type=Path)
        command.add_argument('--details', action='store_true', help='include bounded per-check witnesses')
        if name == 'verify':
            command.add_argument('--contract', type=Path, required=True)
    return parser


def main(argv=None):
    args = command_parser().parse_args(argv)
    try:
        if args.command == 'example':
            result = export_example(args.directory)
        elif args.command == 'capture':
            try:
                from .train_example import capture
            except ImportError as error:
                raise ValueError(f'capture requires the optional train dependencies: {error}') from error
            with redirect_stdout(sys.stderr):
                result = capture(args.arm, args.output)
        else:
            contract = args.contract.read_bytes() if args.command == 'verify' else None
            result = compare(args.a, args.b, contract, args.details)
        print(to_json(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError, RuntimeError) as error:
        print(to_json({'kind': 'INPUT_ERROR', 'error': str(error)}), file=sys.stderr)
        return 2
    return 0
