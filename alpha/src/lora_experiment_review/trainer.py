"""Optional evidence for a pinned single-process CPU Trainer and native GPT-2 NLL."""

from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from peft import PeftModel
from transformers import GPT2LMHeadModel, Trainer, TrainerCallback

from .capture_format import write_capture
from .recorder import Recorder

VERSIONS = {'torch': '2.15.0', 'transformers': '5.22.1', 'peft': '0.22.0', 'accelerate': '1.16.0'}


class EvidenceBoundary(TrainerCallback):
    def __init__(self, trainer):
        self.trainer = trainer
        self.attempt = 0
        self.last_micro = 0

    def on_train_begin(self, args, state, control, optimizer=None, **kwargs):
        import torch

        native_optimizer = getattr(optimizer, 'optimizer', optimizer)
        if not isinstance(native_optimizer, torch.optim.AdamW):
            raise ValueError('evidence capture requires native AdamW')
        if state.global_step != 0:
            raise ValueError('evidence capture currently requires a fresh training run')
        self.optimizer = native_optimizer
        self.anchor = native_optimizer.param_groups[0]['params'][0]
        self.trainer.recorder = Recorder(native_optimizer)

    def step_count(self):
        step = self.optimizer.state.get(self.anchor, {}).get('step')
        return int(step.item()) if step is not None else 0

    def on_optimizer_step(self, args, state, control, **kwargs):
        trainer = self.trainer
        if self.attempt >= trainer.capture_updates:
            return
        self.attempt += 1
        current = self.step_count()
        micros = list(range(self.last_micro + 1, trainer.observed_micros + 1))
        reason = 'accelerate_reported_skip' if trainer.accelerator.optimizer_step_was_skipped else None
        trainer.recorder.boundary(self.attempt, micros, trainer.optimizer_before, current, reason)
        trainer.optimizer_before = current
        self.last_micro = trainer.observed_micros


class EvidenceTrainer(Trainer):
    def __init__(self, *args, evidence_path=None, evidence_vocab=None, capture_updates=4, **kwargs):
        super().__init__(*args, **kwargs)
        self.evidence_path = Path(evidence_path) if evidence_path is not None else None
        self.evidence_vocab = evidence_vocab
        self.capture_updates = capture_updates
        self.recorder = None
        self.observed_micros = self.optimizer_before = 0
        self.capture_timing = {}
        if self.evidence_path is not None:
            if {name: version(name) for name in VERSIONS} != VERSIONS:
                raise ValueError(f'evidence capture requires {VERSIONS}')
            if (self.args.device.type != 'cpu' or self.accelerator.num_processes != 1 or self.args.fp16
                    or self.args.bf16 or self.args.torch_compile or self.args.dataloader_num_workers
                    or self.args.remove_unused_columns or self.capture_updates < 1
                    or self.compute_loss_func is not None or self.label_smoother is not None):
                raise ValueError('evidence capture requires single-process, eager CPU and preserved evidence_id')
            if not isinstance(self.model, PeftModel) or not isinstance(self.model.get_base_model(), GPT2LMHeadModel):
                raise ValueError('evidence capture requires PEFT with GPT-2 causal LM')
            self.boundary = EvidenceBoundary(self)
            self.add_callback(self.boundary)

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        inputs = dict(inputs)
        sample_ids = inputs.pop('evidence_id', None)
        if (self.recorder is None or not model.training
                or self.boundary.attempt >= self.capture_updates):
            return super().compute_loss(model, inputs, return_outputs, num_items_in_batch=num_items_in_batch)
        if 'shift_labels' in inputs or 'position_ids' in inputs:
            raise ValueError('pre-shifted or packed examples are unsupported; supervision UNKNOWN')
        ids = sample_ids.tolist() if sample_ids is not None and sample_ids.ndim == 1 else None
        if ids is None or len(ids) != len(inputs['labels']) or any(type(item) is not int for item in ids):
            raise ValueError('each training row requires one collated integer evidence_id')
        self.observed_micros += 1
        with self.recorder.loss(self.observed_micros, [str(item) for item in ids],
                                inputs['labels'], self.optimizer_before):
            return super().compute_loss(model, inputs, return_outputs, num_items_in_batch=num_items_in_batch)

    def train(self, *args, **kwargs):
        if self.evidence_path is not None and self.evidence_path.exists():
            raise FileExistsError(self.evidence_path)
        try:
            result = super().train(*args, **kwargs)
        finally:
            if self.recorder is not None:
                self.recorder.close()
        if self.recorder is not None:
            started = perf_counter()
            scope = [1, max(1, self.boundary.attempt)]
            self.capture_timing = write_capture(self.evidence_path, self.recorder.rows, scope, self.evidence_vocab)
            self.capture_timing['handling_seconds'] = self.recorder.handling_seconds
            self.capture_timing['export_seconds'] = perf_counter() - started
        return result
