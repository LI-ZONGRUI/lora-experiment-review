"""Explicit, local CPU training example with only synthetic data."""

import json
from importlib.resources import files
from tempfile import TemporaryDirectory

from peft import LoraConfig, TaskType, get_peft_model
import torch
from transformers import GPT2Config, GPT2LMHeadModel, TrainingArguments

from .trainer import EvidenceTrainer


def capture(arm, output):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(2317)
    model = GPT2LMHeadModel(GPT2Config(
        vocab_size=13, n_embd=8, n_head=2, n_layer=1, n_positions=8, n_ctx=8,
        bos_token_id=1, eos_token_id=12, resid_pdrop=0, embd_pdrop=0, attn_pdrop=0,
        use_cache=False,
    ))
    model.loss_type = 'ForCausalLM'
    model = get_peft_model(model, LoraConfig(
        task_type=TaskType.CAUSAL_LM, r=2, lora_alpha=4,
        target_modules=['c_attn'], fan_in_fan_out=True,
    ))

    fixture = json.loads(files(__package__).joinpath('data').joinpath('fixture.json').read_bytes())[arm]
    dataset = [
        {'evidence_id': int(row['sample_ids'][0][1:]), 'input_ids': row['input_ids'][0],
         'labels': row['source_labels'][0]}
        for row in fixture
    ]
    with TemporaryDirectory(prefix='lora-review-') as scratch:
        args = TrainingArguments(
            output_dir=scratch, use_cpu=True, seed=2317, data_seed=2317,
            per_device_train_batch_size=1, gradient_accumulation_steps=2, max_steps=4,
            optim='adamw_torch', learning_rate=0.003, lr_scheduler_type='constant',
            fp16=False, bf16=False, torch_compile=False, remove_unused_columns=False,
            save_strategy='no', report_to=[], logging_strategy='no', disable_tqdm=True,
        )
        trainer = EvidenceTrainer(
            model=model, args=args, train_dataset=dataset, evidence_path=output,
            evidence_vocab='synthetic-ids-0-to-12', capture_updates=4,
        )
        result = trainer.train()

    return {'kind': 'CAPTURED', 'arm': arm, 'file': str(output), 'trainer_steps': result.global_step}
