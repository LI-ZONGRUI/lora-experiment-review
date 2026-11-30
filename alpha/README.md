# LoRA Experiment Review CLI

v0.4.0-alpha.1 public preview · Python package version `0.4.0a1` · [简体中文](README.zh-CN.md)

The Recorder captures supervision evidence from a supported LoRA training run. The Checker compares two local capture files against a contract and gives you a verdict with original record locations. Verification uses Python's standard library. The CLI runs locally and keeps evidence on your machine.

## Install and verify an example

Use CPython 3.9 or newer for verification. The commands below use a POSIX shell. Create a fresh virtual environment and install the wheel downloaded from the [GitHub Pre-release](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index /path/to/lora_experiment_review-0.4.0a1-py3-none-any.whl
lora-experiment-review --version
```

To install from a source checkout, run `python -m pip install ./alpha` from the repository root. The wheel carries the small synthetic example and requires zero runtime dependencies.

```sh
lora-experiment-review example evidence
lora-experiment-review verify evidence/A.jsonl evidence/B.jsonl \
  --contract evidence/contract.json
```

The example command creates or reuses the destination directory. It stops if any of the three destination files already exists. This fixture returns `REFUTED`. At committed update 4, sample `4` has target ID `7` in A and `11` in B at zero-based position `3`. Line 12 of each capture contains the microbatch target and line 13 contains the update record. Read just those lines to confirm the witness.

```sh
for trace in evidence/A.jsonl evidence/B.jsonl; do
  printf '%s\n' "$trace"
  sed -n '12,13p;13q' "$trace"
done
```

`compare A.jsonl B.jsonl` runs the built-in checks for sample order, update boundaries, supervision count, positions, labels and loss denominator. Use `verify` to specify the contract and its update window. Both commands default to a compact JSON receipt with per-check coverage, one counterexample when available and `observed_committed_updates`, which gives the first and last observed commit anchors for each input within the contract window. The `src` values point into the original JSONL files. The coverage map lists nonzero counts. Add `--details` for bounded per-state witnesses and diagnostics. The command's first file is A and the second is B.

| Exit code | Meaning |
| --- | --- |
| `0` | The checker produced a usable verdict. Read `state` to decide how to continue. |
| `2` | Input or command error, such as a missing file, invalid contract, unsupported capture format or missing optional training dependency. Check stderr. |

`VERIFIED` means the checked claims have supporting evidence in scope. `REFUTED` gives a counterexample. `UNKNOWN` means the supplied evidence is insufficient. `CONFLICT` means the available records disagree. These states apply to the specified contract window. Ordinary Trainer summaries and planned settings lack the effective loss-entry evidence required by this format. Malformed JSONL, including duplicate keys, reports the original file and line. Exact decimal values in detailed witnesses appear as strings.

## Record a PEFT training run

The optional `train` extra pins PyTorch 2.15.0, Transformers 5.22.1, PEFT 0.22.0 and Accelerate 1.16.0. Use a separate CPython 3.12 environment for this path. From the repository root, install the extra with `python -m pip install './alpha[train]'`. You can also append `[train]` to the local wheel path inside quotes.

The Recorder's prior integration was exercised on macOS arm64 with CPython 3.12.14 and a fresh, single-process CPU Trainer run using GPT-2, PEFT LoRA, native causal-LM loss and AdamW. The validated path used unpacked examples and float32. Compatibility with other versions and models, GPU, AMP automatic skips, packing, distributed training, checkpoint resume and sustained-run overhead remains unverified.

The [minimal training example](src/lora_experiment_review/train_example.py) uses randomly initialized weights and synthetic data. You can also run the installed synthetic capture explicitly.

```sh
lora-experiment-review capture --arm A --output captured-A.jsonl
```

To adapt an existing script on the supported path, pass one stable integer `evidence_id` per example through the collator, set `remove_unused_columns=False`, then change the import and Trainer construction. Use the same sample IDs and vocabulary identity across both runs when they refer to the same samples and tokenizer revision.

```python
from lora_experiment_review.trainer import EvidenceTrainer

trainer = EvidenceTrainer(
    model=model,
    args=args,
    train_dataset=dataset,
    data_collator=collator,
    evidence_path="run-A.jsonl",
    evidence_vocab="tokenizer-revision-or-digest",
    capture_updates=4,
)
trainer.train()
```

The Recorder observes effective targets and the actual denominator in the existing loss reducer. The Recorder observes at most `capture_updates` update attempts. Use the observed commit count to check the completed window. Default captures omit source text, input sequences and logits. Persisted target IDs, sample IDs and positions can still expose training information. Review captures and receipts before sharing or supplying them to an agent.

## Optional Codex Skill

With the CLI available on `PATH`, copy [SKILL.md](skills/claim-checker-review/SKILL.md) from the source tree or source distribution into your project's `.agents/skills/claim-checker-review/` directory. The Skill uses the compact receipt for natural-language answers and reads original lines when a question requires inspection. The wheel installs the CLI, and the source distribution carries the optional Skill file.

## What the blind trial measured

In the frozen development blind trial, the native and tool-assisted groups received identical evidence in two cases, with four Codex sessions in all. Native Codex passed 15/16 assertions and the tool-assisted group passed 16/16. The tool-assisted group had 22.9% less combined session time, 19.8% fewer non-cached input tokens and 30.5% fewer output tokens. Cached input increased 36.7% and total input increased 24.2%. [Trial scope and release notes](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)

These figures describe the frozen two-case comparison. Alpha Skill session performance, general cost savings and large-scale training performance remain unverified. The Alpha wheel and source distribution are available on GitHub. The Beta.2 Skill is a separate release.
