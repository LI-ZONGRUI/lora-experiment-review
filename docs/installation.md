# Installing the skill in a project

The installable directory is `skills/lora-experiment-review/`. It contains `SKILL.md`, four relative Markdown references and a copy of the MIT license. A consumer supplies its own experiment records. Examples, graders, Python tools and CI files stay in the source repository.

## Install the public Beta

Run this from the project you want to use with Codex. Use Node.js 22.20 or later. On Windows PowerShell, use `npx.cmd`.

```sh
npx --yes skills@1.9.0 add LI-ZONGRUI/lora-experiment-review@v0.3.0-beta.2 --skill lora-experiment-review -a codex --copy -y
```

Open a new Codex session in that project. The Quickstart includes a download command for the pinned synthetic example and a prompt to try it. [Quickstart](../README.md#quickstart) · [Beta.2 acceptance](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2#release-acceptance)

## Install from a local checkout

Open a terminal **in the consuming project**, separate from the checkout. Use Node.js 22.20 or later for the pinned installer. Substitute the path to the source checkout. The first invocation of `npx` may download the installer from npm. Both commands request a project-local copy, including on filesystems that cannot create links. [Installer reference](https://github.com/vercel-labs/skills) · [Codex skill discovery](https://developers.openai.com/codex/skills/)

**macOS or Linux**

```sh
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx --yes skills@1.9.0 add "/path/to/lora-experiment-review" --skill lora-experiment-review -a codex --copy -y
```

**Windows PowerShell**

```powershell
$env:DISABLE_TELEMETRY = "1"
$env:DO_NOT_TRACK = "1"
npx.cmd --yes skills@1.9.0 add "C:\src\lora-experiment-review" --skill lora-experiment-review -a codex --copy -y
```

The resulting path is `.agents/skills/lora-experiment-review/SKILL.md` (Windows: `.agents\skills\lora-experiment-review\SKILL.md`). When using a physical checkout as a source, the project-level `skills-lock.json` may name its local source path. Review the lock before sharing it. Open a new Codex session **in the consumer**, enter `$` and select the skill. Supply paths to the consumer's own inputs.

The source checkout also has a Git-tracked relative symlink, `.agents/skills/lora-experiment-review`, pointing to `../../skills/lora-experiment-review`. Git can materialize this as a plain file when symlinks are disabled. In that case, install from the actual `skills/lora-experiment-review` directory into a separate project using the command above with the full skill directory as the source. The copy-mode install needs no link privilege. [Git symlink configuration](https://git-scm.com/docs/git-config#Documentation/git-config.txt-coresymlinks)

For an offline installation with no installer available, copy the complete `skills/lora-experiment-review` directory into `.agents/skills/` of a new consumer. Keep the `references/` folder and `LICENSE` beside `SKILL.md`. This manual copy has no installer-managed lock entry. The following command compares a copy with its source.

```sh
python3 "/path/to/lora-experiment-review/checks/package.py" --installed ".agents/skills/lora-experiment-review"
```

## Upgrade and remove

Choose the desired release tag or update a local source checkout, then repeat the scoped `add` command in the consumer. The installer replaces the named copy. To remove the project's registration for this skill, close sessions using it and run the following from that same project.

```sh
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx --yes skills@1.9.0 remove lora-experiment-review -y
```

On Windows use the same environment settings and `npx.cmd` as above. Verify that `.agents/skills/lora-experiment-review/` is gone and that the project lock no longer contains that entry. In the macOS probe, `remove ... -a codex -y` alone reported success while leaving both the universal directory and the entry. Omitting the agent filter removed both from the dedicated single-skill project. For an untracked manual copy, delete just that skill directory from the consumer.

## Observed compatibility

| Surface | Evidence and scope |
| --- | --- |
| macOS local project install | macOS 27.2.1 arm64, Node 24.21.0, Skills CLI 1.9.0. npm's offline index did not resolve the pinned package via `npx --offline`. The already-cached official CLI entry point ran `add <local checkout> --skill lora-experiment-review -a codex --copy -y` with telemetry disabled. A fresh Git project with a space in its path received the skill and its references. Its subtree matched the source byte for byte. |
| macOS upgrade/removal | A disposable project first received the v0.2 skill, then the candidate. Its copied entry changed to `0.3.0-rc.1`. Project removal without an agent filter cleared the entry and its lock record. |
| Final package | A second clean consumer received the final six-file package using the same project-local installer. All six paths and file contents matched the source, including a byte-identical copy of the repository MIT license. The earlier case 04 invocation used the same instructions and references, before the license was bundled. |
| Codex discovery | Codex CLI `0.171.0-alpha.13.2`; a forced app-server `skills/list` for the clean consumer returned one matching name with `scope=repo`, `enabled=true`, and a path ending in the consumer's `.agents/skills/lora-experiment-review/SKILL.md`. |
| Codex invocation | The same isolated consumer received case 04 as `input.json`. A 79.03 s Codex review read the installed `SKILL.md` and its inputs, training and outcomes references. The report earned 3/3 content assertions and passed both the evidence and operation gates. This was one installed-copy invocation. [RC results](../evals/rc-results.md) |
| Second host | WorkBuddy 5.11.3 with its bundled CodeBuddy package 2.176.0 was present on this Mac. Skills CLI installed an identical project-scoped copy for `-a codebuddy --copy` at `.codebuddy/skills/lora-experiment-review/`. An offline ACP initialization probe returned no skill listing. Host discovery, routing and actual review remain unverified. The VS Code Copilot CLI shim reported that the standalone CLI was unavailable. DeepSeek Harness CLI 0.2.2-rc.5 was present. No model endpoint answered on the checked local LM Studio or Ollama ports, and included inference access on another host was unverified. |
| Linux and Windows | Hosted Ubuntu and Windows CI passed the package and copy-mode installation checks. Codex discovery and invocation on Linux and Windows remain unverified. [Release CI](https://github.com/LI-ZONGRUI/lora-experiment-review/actions/runs/46264511262) |
| Beta.2 public GitHub release | A clean macOS project installed the exact public tag without GitHub credentials. All six installed files matched the release tree. The installed title and version matched Beta.2, and Codex discovered the enabled project skill. [Beta.2 acceptance](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.2#release-acceptance) |
| Beta.1 public GitHub release | The earlier public-tag test covered Codex invocation and uninstall on macOS. Uninstall cleared the directory and lock entry, and a fresh discovery check confirmed the entry was gone. [Beta.1 acceptance](https://github.com/LI-ZONGRUI/lora-experiment-review/releases/tag/v0.3.0-beta.1#public-release-acceptance) |

For release evidence, distinguish an installer exit code, equality of installed content, a host discovery entry and a response from the installed skill. They verify different parts of the workflow.
