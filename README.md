# LoRA Experiment Review

[简体中文](README.zh-CN.md)

Compare two LoRA or QLoRA runs using the records you already have. The skill checks which training conditions actually changed, which evaluation items gained or lost points, and how far the evidence supports your explanation. It cites files, fields, update steps and sample IDs. The review runs in your agent's conversation and needs no model weights or Python installation.

## Try a review

From a checkout of this release candidate (`0.3.0-rc.1`), open Codex at the repository root. Select `lora-experiment-review` from the `$` menu and enter the request below. To use it in a different project, install a project-local copy first. [Project installation and host checks](docs/installation.md)

```text
$lora-experiment-review Review A and B in examples/case-02.md. Did B reproduce A's training updates and item-level task scores? Cite the records and identify what remains unknown. Answer in English.
```

In this example both runs supervise five tokens and score 1/2. At update 1, however, B supervises an extra token in T21. At update 2 it skips a token in T22. The item scores reproduce even though the training conditions differ. [Example input](examples/case-02.md)

When a public repository contains this RC, replace the username below with its publisher and run this in the consuming project. Remote installation has not been tested.

```sh
npx skills add YOUR_GITHUB_USERNAME/lora-experiment-review --skill lora-experiment-review -a codex
```

## Review your own records

Identify A and B, the variable you intended to change and the task metric. Supply the available configurations, training events and item-level evaluation records as paths or excerpts. Preserve stable IDs, checkpoint/update boundaries, label masks and the scoring rule when they are available. JSON, JSONL, CSV and readable tables can be combined. [Input guide](skills/lora-experiment-review/references/inputs.md) · [Framework field mappings](docs/adapters.md)

The response gives the experiment intent, then **Comparability**, **Actual differences**, **Results and evidence**, and **Next step**. It assesses training and evaluation comparability separately, identifies evidence gaps and limits each conclusion to the runs and items it covers. With only summaries it can report the recorded numbers and identify what would be needed to verify them.

## Examples and validation

The macOS Codex benchmark completed 24 sessions. Both the skill and the control passed all 18 assertions across the six matched reviews per arm. On this sample the skill used more input and output tokens, with no observed score gain. The real-world example uses two public LoRA runs with only aggregate metrics. It illustrates why similar validation loss cannot establish item-level task quality. Project installation and invocation have been verified on macOS Codex. Native Linux/Windows operation and reviews by a second agent host are unverified. [Full results](evals/rc-results.md)

| Resource | What it covers |
| --- | --- |
| [Public run case study](examples/public-run/) | Trace selected claims to publicly sourced artifacts. |
| [Release candidate evaluation](evals/rc-results.md) | Test conditions, observed results and limits for this candidate. |
| [Evaluation protocol](evals/README.md) | Inputs, assertions, blinded scoring and skill routing. |
| [Python development guide](docs/python-development.md) | Optional standard-library scaffold and the contracts left for contributors to implement. |

The release candidate is developed locally. The GitHub backup is private. The installation record distinguishes package copying, host discovery and an actual invocation. [Installation status](docs/installation.md) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
