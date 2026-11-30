"""Observation only for eager GPT-2 / Transformers 5.22.1, CPU float32."""

from collections import Counter
from contextlib import contextmanager
import sys
from time import perf_counter

import torch
from torch.nn.functional import cross_entropy
from transformers.loss.loss_utils import fixed_cross_entropy


class Recorder:
    def __init__(self, optimizer):
        self.rows = []
        self.handling_seconds = 0.0
        self.hooks = 0
        self.handle = optimizer.register_step_post_hook(self._after_step)

    def _after_step(self, _optimizer, _args, _kwargs):
        self.hooks += 1

    def close(self):
        self.handle.remove()

    @contextmanager
    def loss(self, micro, sample_ids, labels, optimizer_before):
        captured, numerators = [], []
        reducer, cross_entropy_code = fixed_cross_entropy.__code__, cross_entropy.__code__
        previous = sys.getprofile()
        if previous is not None:
            raise RuntimeError('recorder requires an unused thread profiler')

        def observe(frame, event, value):
            if event != 'return':
                return
            if frame.f_code is reducer:
                state = frame.f_locals
                captured.append((state['target'], state['ignore_index'],
                                 state['reduction'], state['num_items_in_batch'], value))
            elif frame.f_code is cross_entropy_code and frame.f_back.f_code is reducer:
                numerators.append(value)

        sys.setprofile(observe)
        try:
            yield
        finally:
            sys.setprofile(previous)

        started = perf_counter()
        event = {'kind': 'micro', 'micro': micro, 'sample_ids': list(sample_ids),
                 'optimizer_before': optimizer_before}
        unique = len(captured) == len(numerators) == 1 and captured[0][-1] is not None and numerators[0] is not None
        if not unique:
            self.rows.append(dict(event, targets=None, divisor=None, reason='native loss evidence UNKNOWN'))
            self.handling_seconds += perf_counter() - started
            return

        shifted, ignore_index, reduction, divisor, loss = captured[0]
        if torch.is_tensor(divisor) and divisor.ndim == 0 and divisor.device.type == 'cpu':
            divisor = divisor.item()
        if reduction != 'sum' or type(divisor) is not int or divisor <= 0:
            divisor = None
        if ignore_index != -100 or shifted.numel() != labels.numel():
            self.rows.append(dict(event, targets=None, divisor=None, reason='target coordinates UNKNOWN'))
            self.handling_seconds += perf_counter() - started
            return

        shifted = shifted.detach().reshape(labels.shape).tolist()
        targets, occurrences = [], Counter()
        for row, sample_id in enumerate(sample_ids):
            occurrences[sample_id] += 1
            for logit_position, label in enumerate(shifted[row]):
                if label != ignore_index:
                    targets.append([sample_id, occurrences[sample_id], logit_position + 1, label])
        event.update(ignore_index=ignore_index, reduction=reduction, targets=targets, divisor=divisor,
                     loss=loss.detach().item(), sum_loss=numerators[0].detach().item() if reduction == 'sum' else None)
        self.rows.append(event)
        self.handling_seconds += perf_counter() - started

    def boundary(self, attempt, micros, before, after, reason):
        started = perf_counter()
        hooks, self.hooks = self.hooks, 0
        if hooks == 1 and after == before + 1 and reason is None:
            status, step = 'COMMITTED', after
        elif hooks == 0 and after == before and reason in ('synthetic_explicit_skip', 'accelerate_reported_skip'):
            status, step = 'SKIPPED', None
        else:
            status, step, reason = 'UNKNOWN', None, 'unconfirmed_optimizer_boundary'
        self.rows.append({
            'kind': 'update', 'attempt': attempt, 'step': step, 'micros': micros,
            'optimizer_before': before, 'optimizer_after': after, 'post_hooks': hooks,
            'status': status, 'reason': reason,
        })
        self.handling_seconds += perf_counter() - started
