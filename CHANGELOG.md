# Changelog

## 0.3.0-rc.1 — local release candidate

- Added English and Chinese entry points, a standalone package check and project-local installation instructions.
- Added a public-run case study and framework field mappings. [Case study](examples/public-run/) · [Adapters](docs/adapters.md)
- Added an optional Python development scaffold and acceptance contracts for future implementations. [Development guide](docs/python-development.md)
- Completed the 24-session candidate benchmark, including six matched comparisons and three held-out cases. Bundled the project MIT notice with the standalone install. [Candidate results](evals/rc-results.md) · [Installation evidence](docs/installation.md)

## 0.2 — evidence and evaluation

Extended LoRA/QLoRA review to actual loading and resume state, per-update supervision, loss denominators and evaluation coverage. Added a native multi-file fixture, regression and holdout inputs, routing prompts and a protocol for paired evaluations. [Evaluation results](evals/results.md)

## 0.1 — initial skill

Introduced the four-section review and three synthetic training/evaluation cases. The original acceptance record covers the version tested at commit `8faedf7`. [Acceptance record](examples/acceptance.md)
