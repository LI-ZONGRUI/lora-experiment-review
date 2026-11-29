# Changelog

## 0.3.0-beta.2

- Standardize the English project name as LoRA Experiment Review and the Chinese name as LoRA 实验评审 in the docs and installed skill title. [Release](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2)

## 0.3.0-beta.1 — prepared for public prerelease

- Require key numerical conclusions to match the detailed comparison and its net change. Preserve both source values when conflicting counters lack enough evidence to identify the error.
- Add focused checks for the two defects found in cases 07 and 15. The 24-session benchmark remains evidence for the release candidate.
- Verify local copying and removal of the six-file package on macOS. Document the pinned GitHub install and clean-project acceptance steps. [Beta release checklist](docs/beta-release.md)
- Run one independent Codex review from the installed Beta against public LoRA artifacts. The review reports the observed runtime and marks step-level supervision and task quality as unverified. [Field review](evals/beta/README.md)

## 0.3.0-rc.1 — local release candidate

- Added English and Chinese entry points, a standalone package check and project-local installation instructions.
- Added a public-run case study and framework field mappings. [Case study](examples/public-run/) · [Adapters](docs/adapters.md)
- Added an optional Python development scaffold and acceptance contracts for future implementations. [Development guide](docs/python-development.md)
- Completed the 24-session candidate benchmark, including six matched comparisons and three held-out cases. Bundled the project MIT notice with the standalone install. [Candidate results](evals/rc-results.md) · [Installation evidence](docs/installation.md)

## 0.2 — evidence and evaluation

Extended LoRA/QLoRA review to actual loading and resume state, per-update supervision, loss denominators and evaluation coverage. Added a native multi-file fixture, regression and holdout inputs, routing prompts and a protocol for paired evaluations. [Evaluation results](evals/results.md)

## 0.1 — initial skill

Introduced the four-section review and three synthetic training/evaluation cases. The original acceptance record covers the version tested at commit `8faedf7`. [Acceptance record](examples/acceptance.md)
