# ![Design Pilot](docs/images/design-pilot.jpg)

**Give your coding agent a design brief it can use again.**

Design Pilot is an open-source UI/UX skill for **Codex and Claude Code**. Start with a screenshot, a product brief, or an existing codebase. Compare layouts, test the trade-offs, and keep the decisions your team adopts in version control.

[Install](#install) · [Try a screenshot](#try-a-screenshot) · [Design Profile](#design-profile) · [Evaluations](evals/README.md) · [简体中文](README.md)

## Is a bigger preview worth an extra tap?

> I edit video on my phone. I need to judge the framing, but I also swap and crop clips all the time. What should stay in the toolbar?

![Two mobile video editor concepts. A shows six tools in two rows. B gives one row back to the preview and keeps only Replace, Crop and More visible.](docs/images/editor.jpg)

**For this editor, pick B.** Replace and Crop stay within reach. The preview gains a row. Speed moves under More, so a creator cutting a sequence of slow-motion shots might be better served by bringing it back.

To test the decision, ask someone to replace the second clip and play it at half speed. Watch where they look without naming the controls. Check which clip actually slowed down. The AI-generated concepts above illustrate the layout. Testing the interaction takes a working prototype.

The [sample profile](skills/design-pilot/examples/composition.yaml) records the reasoning and the test for the narrow layout.

## Install

On macOS or Linux, clone the repo and run the block for your host in the same shell. These commands preserve an existing installation.

```sh
git clone https://github.com/arnow117/design-pilot.git
cd design-pilot
skill="$PWD/skills/design-pilot"
```

**Codex**

```sh
mkdir -p "$HOME/.agents/skills"
dest="$HOME/.agents/skills/design-pilot"
if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
  ln -s "$skill" "$dest"
fi
```

**Claude Code**

```sh
mkdir -p "$HOME/.claude/skills"
dest="$HOME/.claude/skills/design-pilot"
if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
  ln -s "$skill" "$dest"
fi
```

Keep the clone in place and start a new session in your project. For a project-only install, copy the entire [skill directory](skills/design-pilot/) into that project's skills folder.

## Try a screenshot

Attach a screenshot of a screen that feels off. In Claude Code, use `/design-pilot` in place of `$design-pilot`.

```text
$design-pilot What is the user trying to do here? Does the first thing
you notice help them do it? Change one thing. Show the difference and
tell me how to test it. Keep the existing brand and functionality.
```

| Starting point | What to ask |
| --- | --- |
| A new feature | Design a reading view for saved passages. Compare leading with the quote and leading with my notes. Show what happens when I move to the next passage. |
| Two candidates | Organize a blind review. Capture first impressions before revealing the task. Then have reviewers try the same task and explain which design you would ship. |
| An established product | Inspect these components and screens. Which decisions should carry over to our next project? Cite the evidence and exceptions. Wait for approval before saving. |

The [workflow](skills/design-pilot/references/workflows.md) covers creation, improvement, review, and validation. A blind review requires independent observers with isolated context. Otherwise, record it as a walkthrough.

## Design Profile

Store approved decisions in `.design-pilot/config.yaml` in each repo. Pin shared product, brand, platform, and aesthetic profiles. Override a decision for a single surface, like the narrow video editor, without changing other screens. Personal preferences stay separate from team decisions.

<details>
<summary><strong>See which rule wins for the narrow editor</strong></summary>

Run from the repo root with [uv](https://docs.astral.sh/uv/), Python 3.10+ and PyYAML. The first run may download dependencies.

```sh
(
  set -eu
  trial="$(mktemp -d)"
  trap 'rm -rf "$trial"' EXIT
  mkdir -p "$trial/.design-pilot"
  cp skills/design-pilot/examples/composition.yaml "$trial/.design-pilot/config.yaml"
  uv run --no-project --python '>=3.10' --with pyyaml python -B \
    skills/design-pilot/design_pilot.py profile explain product.controls \
    --repo "$trial" --surface editor.narrow
)
```

Look for `top-two-and-more`. Remove `--surface editor.narrow` and rerun to see the default, `keep-common-actions-visible`.

</details>

[Two-repo walkthrough](skills/design-pilot/README.md) · [Profile format](skills/design-pilot/references/profile-format.md) · [Evidence and adoption](skills/design-pilot/references/evidence.md)

## See what changes

Give [the same screenshot](evals/aesthetic/materials/desk.png) and [task A01](evals/aesthetic/A01.md) to two fresh sessions using the same model. Load Design Pilot in only one. Open the [rubric](evals/aesthetic/guide.md) after collecting both responses. Which one points to a specific visual problem, explains its impact, and proposes a testable fix?

The [evaluation suite](evals/README.md) includes 11 judgment cases, 3 visual tasks, and 7 aesthetic exercises. Use [Evolve](skills/design-pilot/references/evolve.md) to investigate counterexamples before changing a shared rule. Detailed reference material and evaluation prompts are in Chinese.

## Resources and updates

- For numbers that shift, awkward line breaks, or icons that look off-center, use the [typography guide](skills/design-pilot/references/typography.md) to choose a small change and test it.
- The skill bundles [offline style search and visual diagnostics](skills/design-pilot/references/visual-system.md#随包参考). See the [resource index](skills/design-pilot/references/resources.md) for optional tools.
- Use it independently or [hand off design decisions](skills/design-pilot/references/workflows.md#sdlc-交接) to [SDLC Pilot](https://github.com/arnow117/sdlc-pilot) for prototyping and acceptance.
- Run `git pull --ff-only` on a clean `main` branch and start a new session. See the [changelog](CHANGELOG.md) and [testing guide](docs/testing.md) before contributing.

[MIT](LICENSE) © 2026 arnow117. Bundled third-party materials retain [their own licenses and attribution](skills/design-pilot/assets/NOTICE.md).
