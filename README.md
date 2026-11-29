# LoRA Experiment Review

[![Package and scaffold](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/workflows/check.yml)
[![MIT license](https://img.shields.io/github/license/LI-ZONGRUI/lora-experiment-review)](LICENSE)
[![Release v0.3.0-beta.2](https://img.shields.io/badge/release-v0.3.0--beta.2-blue)](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2)

[简体中文](README.zh-CN.md)

Compare two LoRA or QLoRA runs in Codex using the records you already have. The skill checks actual training conditions and evaluation results, cites files, fields, update steps and sample IDs, and flags missing evidence. A review requires neither model weights nor a Python environment.

**Equal supervised-token totals can hide different training updates.** In Case 02, both runs supervise five tokens and score 1/2 on the same two items. The per-update token counts change from **[2, 3]** to **[3, 2]**. [Case 02 input](examples/case-02.md)

## Quickstart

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

- **Release candidate.** All six matched RC comparisons tied, with 18/18 assertions per arm. With the skill, reported input tokens increased by **19.1%** and output tokens by **57.6%**. These two cases establish no general accuracy gain. The public-run example illustrates what can be concluded when step-level supervision and item-level scores are unavailable. [Benchmark and usage](evals/rc-results.md) · [Public-run evidence](examples/public-run/)
- **Adaptive review experiment.** Native Codex, Beta.2, and the adaptive candidate each passed **8/8** assertions across two cases. Compared with Beta.2, the candidate used **19.1% fewer uncached input tokens** and **38.5% fewer output tokens**. The comparison showed no benefit sufficient to offset its extra token use over native Codex. Beta.2 remains the recommended release. [Full experiment report](evals/adaptive-review-results.md)

## Resources

| Resource | What it covers |
| --- | --- |
| [Public run case study](examples/public-run/) | Trace selected claims to publicly sourced artifacts. |
| [Release candidate evaluation](evals/rc-results.md) | Test conditions, observed results and limits for this candidate. |
| [Evaluation protocol](evals/README.md) | Inputs, assertions, blinded scoring and skill routing. |
| [Python development guide](docs/python-development.md) | Optional standard-library scaffold and the contracts left for contributors to implement. |

[Beta release notes](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
