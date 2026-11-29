# LoRA Experiment Review

[简体中文](README.zh-CN.md)

Compare two LoRA or QLoRA runs using the records you already have. The skill checks which training conditions actually changed, which evaluation items gained or lost points, and how far the evidence supports your explanation. It cites files, fields, update steps and sample IDs. The review runs in your agent's conversation and needs no model weights or Python installation.

## Try a review

From a checkout of `0.3.0-beta.1`, open Codex at the repository root. Select `lora-experiment-review` from the `$` menu and enter the request below. To use it in a different project, install a project-local copy first. [Project installation and host checks](docs/installation.md)

```text
$lora-experiment-review Review A and B in examples/case-02.md. Did B reproduce A's training updates and item-level task scores? Cite the records and identify what remains unknown. Answer in English.
```

In this example both runs supervise five tokens and score 1/2. At update 1, however, B supervises an extra token in T21. At update 2 it skips a token in T22. The item scores reproduce even though the training conditions differ. [Example input](examples/case-02.md)

Once the repository is public and its default branch contains the Beta, run this from your project. GitHub installation is pending verification.

```sh
npx skills add LI-ZONGRUI/lora-experiment-review --skill lora-experiment-review -a codex --copy
```

## Review your own records

Identify A and B, the variable you intended to change and the task metric. Supply the available configurations, training events and item-level evaluation records as paths or excerpts. Preserve stable IDs, checkpoint/update boundaries, label masks and the scoring rule when they are available. JSON, JSONL, CSV and readable tables can be combined. [Input guide](skills/lora-experiment-review/references/inputs.md) · [Framework field mappings](docs/adapters.md)

The response gives the experiment intent, then **Comparability**, **Actual differences**, **Results and evidence**, and **Next step**. It assesses training and evaluation comparability separately, identifies evidence gaps and limits each conclusion to the runs and items it covers. With only summaries it can report the recorded numbers and identify what would be needed to verify them.

## Support and evidence

- **Supported in Beta.** Read-only comparison of two LoRA or QLoRA runs in Codex, including partial records. The workflow uses the supplied files directly. The optional Python modules are maintainer scaffolds and do not run as part of the skill.
- **Verified on macOS.** Project-local copy installation, discovery, invocation and removal. The 24-session benchmark and direct discovery listing belong to RC 1. Beta has targeted offline checks on two archived answers and one independent invocation on public logs. [Installation evidence](docs/installation.md) · [Beta checks](evals/beta/README.md)
- **Preliminary evidence.** All six matched RC comparisons tied, with 18/18 assertions per arm. With the skill, reported input tokens increased by **19.1%** and output tokens by **57.6%**. These two cases establish no general accuracy gain. The public-run example illustrates what can be concluded when step-level supervision and item-level scores are unavailable. [Benchmark and usage](evals/rc-results.md) · [Public-run evidence](examples/public-run/)
- **Unverified.** GitHub installation, native Linux and Windows behavior, review in another agent host, and generalization across framework versions or private datasets.

| Resource | What it covers |
| --- | --- |
| [Public run case study](examples/public-run/) | Trace selected claims to publicly sourced artifacts. |
| [Release candidate evaluation](evals/rc-results.md) | Test conditions, observed results and limits for this candidate. |
| [Evaluation protocol](evals/README.md) | Inputs, assertions, blinded scoring and skill routing. |
| [Python development guide](docs/python-development.md) | Optional standard-library scaffold and the contracts left for contributors to implement. |

[Beta release notes and checks](docs/beta-release.md) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
