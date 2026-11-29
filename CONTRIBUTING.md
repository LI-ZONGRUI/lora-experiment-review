# Contributing

Use a branch from the candidate you intend to change. Keep edits to the review instructions in `skills/lora-experiment-review/`. Agent hosts install that directory and its relative references. Keep examples, evaluation answers, development scripts and fixtures in the repository outside the skill.

## Before opening a change

From the repository root, run these local checks with Python 3.9 or later (the CI configuration uses 3.12).

```sh
python3 checks/package.py
python3 -m unittest discover -s tests -p 'test_scaffold.py' -v
```

To check a real copy installed in another project, run `python3 checks/package.py --installed "/path/to/consumer/.agents/skills/lora-experiment-review"`. This compares all installed paths and bytes, checks internal Markdown references and rejects files outside the package manifest layout.

The separate business-contract suite is intentionally red while the Python components are stubs. Run it while implementing those components. Ordinary packaging/scaffold CI runs the two checks above. [Python development](docs/python-development.md)

```sh
python3 -m unittest discover -s tests -p 'test_contract*.py' -v
```

## Evidence for a change

For changes to a scientific judgment, provide a small input and show how the output follows from its fields, steps or IDs. Distinguish observed values, values you derived and any missing evidence. For a framework mapping, identify the source and version or snapshot, with the smallest excerpt needed to verify it. Use synthetic data or appropriately licensed, de-identified records. Keep raw credentials, identifying paths and private run logs out of contributions.

For evaluation changes, record the frozen candidate and test conditions, preserve failed attempts, and identify who saw the answers. Exposed inputs can continue as regression cases. Report standalone capability runs separately from paired comparisons. [Evaluation protocol](evals/README.md)

For an installation or compatibility claim, record the host and installer versions, OS, scope, install path, loaded source, and the action actually observed. A second host needs its own invocation evidence. Update both readmes when usage or compatibility changes. [Installation record](docs/installation.md)
