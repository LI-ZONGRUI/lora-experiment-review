# LoRA Experiment Review

[![Package and scaffold](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml)
[![MIT license](https://img.shields.io/github/license/LI-ZONGRUI/lora-experiment-review)](LICENSE)
[![Alpha.1 CLI](https://img.shields.io/badge/CLI-v0.4.0--alpha.1-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)
[![Release v0.3.0-beta.2](https://img.shields.io/badge/release-v0.3.0--beta.2-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2)

[简体中文](README.zh-CN.md)

**Use the Alpha.1 CLI first for deterministic checks of supported LoRA SFT evidence.** It compares two local Recorder captures against a contract and returns a compact receipt with source locations. Verification uses only Python's standard library and keeps evidence local. An optional Claim Checker Skill turns receipts into natural-language explanations.

**The Beta.2 Skill remains available for read-only reviews of existing LoRA or QLoRA records in Codex**, including partial configurations, logs and evaluation results. It can identify evidence gaps and review task metrics. The Beta Skill runs without Python or model weights.

**Equal supervised-token totals can hide different training updates.** In Case 02, both runs supervise five tokens and score 1/2 on the same two items. The per-update token counts change from **[2, 3]** to **[3, 2]**. [Case 02 input](examples/case-02.md)

## Alpha.1 CLI quickstart

These POSIX commands use Python 3.9 or later with venv and pip, plus curl and shasum. They download and verify the exact wheel, then install it in a fresh virtual environment. The checksum command selects the wheel's entry from a manifest that also covers the source distribution.

```sh
mkdir lora-alpha-demo
cd lora-alpha-demo
base=https://github.com/LI-ZONGRUI/lora-experiment-review/releases/download/v0.4.0-alpha.1
wheel=lora_experiment_review-0.4.0a1-py3-none-any.whl
curl -fL "$base/$wheel" -o "$wheel" &&
curl -fL "$base/SHA256SUMS" -o SHA256SUMS &&
awk -v wheel="$wheel" '$2 == wheel' SHA256SUMS | shasum -a 256 -c - &&
python3 -m venv .venv &&
.venv/bin/python -m pip install --no-index "$wheel" &&
.venv/bin/lora-experiment-review example evidence &&
.venv/bin/lora-experiment-review verify evidence/A.jsonl evidence/B.jsonl --contract evidence/contract.json
```

The synthetic example returns **REFUTED** at optimizer update 4. Sample `4` changes from label 7 to 11 at zero-based target position 3. In each file, line 12 records the target and line 13 records the committed update.

```sh
for trace in evidence/A.jsonl evidence/B.jsonl; do
  printf '%s\n' "$trace"
  sed -n '12,13p;13q' "$trace"
done
```

| State | Meaning within the requested scope |
| --- | --- |
| `VERIFIED` | The available evidence supports every checked clause. |
| `REFUTED` | A counterexample disproves at least one checked clause. |
| `UNKNOWN` | Evidence is insufficient for a conclusion. |
| `CONFLICT` | Relevant records disagree. |

Exit `0` means the checker produced a usable verdict, including REFUTED, UNKNOWN or CONFLICT. Exit `2` indicates an input or command error, such as an unsupported format or missing file. Use `--details` for bounded witnesses. Ordinary Trainer summaries lack the effective loss-entry evidence needed by the CLI.

**Support and privacy.** Standalone verification was tested on macOS arm64 with CPython 3.9.6 and 3.12.14. The optional Recorder was tested with GPT-2, PEFT LoRA, native loss and AdamW on a fresh single-process CPU run with float32 training and unpacked examples. The training extra pins the tested stack. Alpha CLI installation on Linux and Windows, AMP automatic skips, packing, distributed training, checkpoint resume and long-run performance remain unverified. Captures can contain target token IDs, sample IDs and positions. Review both captures and receipts before sharing them or giving them to an agent. [Alpha guide](alpha/README.md) · [Optional Skill](alpha/skills/claim-checker-review/SKILL.md) · [Alpha.1 Pre-release](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)

## Beta.2 Skill for existing records

### Quickstart

With Codex, Git, Node.js 22.20 or later, and curl available, create a fresh project. These commands install the pinned Beta into that project and download the synthetic Case 02 input from the same tag.

```sh
mkdir lora-review-demo
cd lora-review-demo
git init --quiet
npx --yes skills@1.9.0 add LI-ZONGRUI/lora-experiment-review@v0.3.0-beta.2 --skill lora-experiment-review -a codex --copy -y
curl -fL --output input.md https://raw.githubusercontent.com/LI-ZONGRUI/lora-experiment-review/v0.3.0-beta.2/examples/case-02.md
```

In Windows PowerShell, use `npx.cmd` and `curl.exe` for those two commands. Open a new Codex session in `lora-review-demo` and send this request.

```text
$lora-experiment-review Review A and B in input.md. Compare supervised tokens per update and task scores. Cite the records and flag unknowns.
```

### What to expect

| Part of the review | Case 02 findings |
| --- | --- |
| Comparability | The two runs use the same evaluation items and scoring rule. Their supervision masks differ. |
| Actual differences | T21 changes from 2 to 3 supervised tokens. T22 changes from 3 to 2. The total stays at 5. |
| Results and evidence | E21 scores 1 and E22 scores 0 in both runs. Both task scores are 1/2. Training losses are reported separately. |
| Next step | Compare the masks from sample processing through batching. The cause of the mask change remains unverified. |

The table summarizes the [recorded Case 02 review](examples/acceptance.md). Below is a translated excerpt from a separate Beta Codex review of real public logs.

> The supplied records contain zero pairable items. The total number of evaluation items is unknown, and coverage is unverified.

The real logs report aggregate losses and runtimes. The review leaves per-item task quality unverified. [Actual Codex response](evals/beta/public-review.json) · [Full public-log case study](examples/public-run/review.md)

## Review your own records

Identify A and B, the variable you intended to change and the task metric. Supply the available configurations, training events and item-level evaluation records as paths or excerpts. Preserve stable IDs, checkpoint/update boundaries, label masks and the scoring rule when they are available. JSON, JSONL, CSV and readable tables can be combined. [Input guide](skills/lora-experiment-review/references/inputs.md) · [Framework field mappings](docs/adapters.md)

The response gives the experiment intent, then **Comparability**, **Actual differences**, **Results and evidence**, and **Next step**. It assesses training and evaluation comparability separately, identifies evidence gaps and limits each conclusion to the runs and items it covers. With only summaries it can report the recorded numbers and identify what would be needed to verify them.

## Support and evidence

- **Supported in Beta.** Read-only comparison of two LoRA or QLoRA runs in Codex, including partial records. The workflow uses the supplied files directly. The optional Python modules are maintainer scaffolds and do not run as part of the skill.
- **Verified on macOS.** Beta.2 covers installation from the public tag and project-level Codex discovery. The Beta.1 release records the earlier invocation and uninstall checks with a separate synthetic conflict case. [Beta.2 acceptance](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2#release-acceptance) · [Beta.1 acceptance](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.1#public-release-acceptance) · [Installation guide](docs/installation.md)
- **Platform limits.** CI passed packaging and copy-mode installation on Ubuntu, macOS and Windows. Codex discovery and invocation on Linux and Windows, review in other agent hosts, and generalization across framework versions or private datasets remain unverified. [Release CI](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/runs/46264511262)

## Benchmark

- **Historical CLI-first candidate.** In a four-session blind test of two synthetic cases with identical evidence, native Codex passed **15/16** assertions and the tool-assisted group passed **16/16**. Combined session time fell **22.9%**, uncached input fell **19.8%**, and output fell **30.5%**. Cached input rose **36.7%** and total input rose **24.2%**. These are earlier candidate results. They do not establish Alpha.1 agent performance, general cost savings or large-run performance. [Trial scope and release notes](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.4.0-alpha.1)
- **Release candidate.** All six matched RC comparisons tied, with 18/18 assertions per arm. With the skill, reported input tokens increased by **19.1%** and output tokens by **57.6%**. These two cases establish no general accuracy gain. The public-run example illustrates what can be concluded when step-level supervision and item-level scores are unavailable. [Benchmark and usage](evals/rc-results.md) · [Public-run evidence](examples/public-run/)
- **Adaptive review experiment.** Native Codex, Beta.2, and the adaptive candidate each passed **8/8** assertions across two cases. Compared with Beta.2, the candidate used **19.1% fewer uncached input tokens** and **38.5% fewer output tokens**. The comparison showed no benefit sufficient to offset its extra token use over native Codex. Beta.2 remains the pinned release of that Skill. [Full experiment report](evals/adaptive-review-results.md)

## Resources

| Resource | What it covers |
| --- | --- |
| [Public run case study](examples/public-run/) | Trace selected claims to publicly sourced artifacts. |
| [Release candidate evaluation](evals/rc-results.md) | Test conditions, observed results and limits for this candidate. |
| [Evaluation protocol](evals/README.md) | Inputs, assertions, blinded scoring and skill routing. |
| [Python development guide](docs/python-development.md) | Optional standard-library scaffold and the contracts left for contributors to implement. |

[Beta release notes](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
