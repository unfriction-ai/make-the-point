# Make the Point

Make the Point helps you understand, construct, and communicate a central argument with the Minto Pyramid Principle. The canonical output is an ArgumentTree JSON document. Prose is a view of that tree. Replies show the tree as nested Markdown. Run `/make-the-point --debug <source>` to also show the JSON. The schema is `skills/make-the-point/argument-tree.schema.json`. The checker is `skills/make-the-point/scripts/validate-tree.py`. The plugin sends no data of its own. It uses only the text, link, or image you provide in the chat.

## Send a prompt

Send one of these prompts. Each of the first four prompts analyzes one source someone else wrote. The last prompt constructs a message you want to send.

### Read an arXiv paper

Replace `<id>` with the paper id. Send this prompt. If that page is missing, change `html` to `pdf` in the link.

```
Read https://arxiv.org/html/<id>

/make-the-point
```

<details>
<summary>See an example</summary>

Send this prompt.

```
Read https://arxiv.org/pdf/2611.03853

/make-the-point
```

> ### For a single portal with a stable interface, RPA is the better choice than an autonomous agent.

- `K1` **RPA classified exams more accurately than the agent.**\
  ↳ *Accuracy was 98.90% for RPA and 96.49% for APA over 456 decisions per solution.*\
  ↳ *F1-score was 98.27% for RPA and 94.48% for APA.*\
  ↳ *Precision was 96.60% versus 92.57%, and recall 100% versus 96.48%.*
* `K2` **RPA ran faster and cost less.**
  - `K2.1` RPA was about 13 times faster per patient. _evidence_\
    ↳ *Mean execution time was 16.07 s per patient for RPA and 207.21 s for APA.*
  - `K2.2` RPA cost about six times less per report. _evidence_\
    ↳ *Cost per report was USD 0.030 for RPA and USD 0.187 for APA.*
- `K3` **RPA was more stable across repeated runs.**\
  ↳ *Between T and T+7, RPA metrics varied by at most 1.31 percentage points.*\
  ↳ *APA metrics varied by 3.51 to 7.04 percentage points, with recall moving from 92.96% to 100%.*
* `K4` **The agent's reliability gave no offsetting advantage, because both completed the workflow equally well.**\
  ↳ *Both solutions reached 100% login, patient search and complete download rates for the 65 registered patients.*
- `K5` **The agent's adaptability advantage could not be tested, so the finding holds only for a stable interface.** _rebuttal_\
  ↳ *Both solutions ran on the same portal, which showed no structural layout changes during collection.*\
  ↳ *The study covers one laboratory portal and two collection rounds.*

**Caveats**

- The sample is small: 69 patients, 71 exams, one portal, one physician's patients, and one model (Gemini 2.5 Flash-lite), so a different model could change the cost and accuracy gap.
- The RPA false positives were traced to a frame-selection bug that was fixed after testing, and the reported metrics still include them.
- The APA cost was not split between LLM calls and infrastructure, so what drives the cost gap is unknown.
- The cause of the APA's variation between rounds was not investigated, and API quota batching may have played a part.
- The recommendation to prefer RPA applies to the stable-interface case; the paper offers no evidence on dynamic interfaces.

</details>

### Read a blog post

Replace `<post-url>` with the link to the post. Send this prompt.

```
Read <post-url>

/make-the-point
```

<details>
<summary>See an example</summary>

Send this prompt.

```
Read https://seths.blog/2026/11/not-yet/

/make-the-point
```

> ### Perfect isn't possible. Better always is.

- `K1` **The reason we train is to get better.**\
  ⚠ **Unsupported.** The post states this and names no training result.
* `K2` **Every successful product goes from version 1.0 to 2.0.**
  - `K2.1` Very few people still drive a Model T. _example_\
    ↳ *The post offers the Model T as a product people have moved on from.*\
    ⚠ **Weak support.** One product is offered for every successful product, and the post gives no count.

**Caveats**

- The post is four sentences. It does not say what to do next.

</details>

### Read a Slack message

Paste the Slack message in place of the first line. Send this prompt.

```
<paste the Slack message>

/make-the-point
```

<details>
<summary>See an example</summary>

Send this prompt.

These messages are the follow-the-sun memo from the test cases, written as Slack messages.

```
Hana Okafor
We should replace the night on-call shift with a follow-the-sun rotation across Dublin, Lisbon and Singapore starting in January.

Hana Okafor
Too much of our load lands on one person at night. The Q3 Zendesk export shows that 41% of escalations arrived between 22:00 and 06:00 CET, when a single on-call engineer covers the whole queue.

Hana Okafor
The night shift is also expensive. Finance's October review puts overtime pay for night on-call at EUR 186,000 a year.

Hana Okafor
People like working this way. Marta Lindqvist, who leads the Lisbon office, told me her team handled the late queue much better during the two weeks they tried a rotation in September.

Hana Okafor
A rotation will cut customer churn in half, because customers will never wait overnight for an answer again.

/make-the-point
```

> ### Replace the night on-call shift with a follow-the-sun rotation across Dublin, Lisbon and Singapore starting in January.

- `K1` **Too much of the load lands on one person at night.**\
  ↳ *The Q3 Zendesk export shows that 41% of escalations arrived between 22:00 and 06:00 CET, when a single on-call engineer covers the whole queue.*
- `K2` **The night shift is expensive.**\
  ↳ *Finance's October review puts overtime pay for night on-call at EUR 186,000 a year.*
- `K3` **People like working this way.**\
  ↳ *Marta Lindqvist, who leads the Lisbon office, told me her team handled the late queue much better during the two weeks they tried a rotation in September.*\
  ⚠ **Weak support.** One manager's report of two weeks, with no measure of much better.
- `K4` **A rotation will cut customer churn in half.**\
  ⚠ **Unsupported.** The messages assert the cut and name no churn figure.

**Caveats**

- The messages do not say who would cover Singapore.

</details>

### Read a pull request description

Replace `<pull-request-url>` with the link to the pull request. Send this prompt. If the page asks you to log in, paste the description in place of the Read line.

```
Read <pull-request-url>

/make-the-point
```

<details>
<summary>See an example</summary>

Send this prompt.

```
Read https://github.com/unfriction-ai/make-the-point/pull/30

/make-the-point
```

> ### Copy the renderer output into the reply character for character.

- `K1` **Retyping the diagram drops parts the renderer printed.**\
  ↳ *The description says headless runs dropped role tags or added a status line before the heading.*\
  ⚠ **Weak support.** The description says this happened sometimes and does not count how often.
- `K2` **The previous instruction did not require an exact copy.**\
  ↳ *The description says the skill already said to put nothing before the heading, and did not say to copy the renderer output exactly.*
- `K3` **One miss in twelve runs is too few to show that the new wording helps.**\
  ↳ *The diagram matched the renderer in 12 of 12 replies on this branch and 11 of 12 on main.*

**Caveats**

- The description expects a benefit on an earlier branch and says that benefit was not measured.

</details>

### Write a message you want to send

Paste your notes in place of the middle line. Send this prompt.

```
Write a message I can send from these notes.

<paste your notes>

/make-the-point
```

<details>
<summary>See an example</summary>

Send this prompt.

```
Write a message I can send from these notes.

Reply to a note about a role. Ask whether the work is testing product features or building shared tooling for engineering teams. Say the roles I want are in Developer Experience, Developer Productivity, or AI enablement.

/make-the-point
```

> ### Ask whether the role tests product features or builds shared tooling, and say the roles I want are in Developer Experience, Developer Productivity, or AI enablement.

- `K1` **The scope of the role is still unknown.**\
  ⚠ **Unsupported.** The notes do not include what the sender already said about the role.
- `K2` **The reply should name Developer Experience, Developer Productivity, and AI enablement.**\
  ↳ *The notes say to say the roles I want are in those three areas.*

**Caveats**

- The notes do not say how formal the reply should be.

</details>

## Install from GitHub (Claude Desktop)

1. Open **Customize → Plugins → Add → Add marketplace**.
2. Enter `unfriction-ai/make-the-point` or `https://github.com/unfriction-ai/make-the-point`.
3. Add the **make-the-point** plugin from that marketplace and enable it.
4. In a chat, type `/` and select **make-the-point**, or run `/make-the-point:make-the-point`.

## Install from GitHub (Claude Code)

```bash
claude plugin marketplace add unfriction-ai/make-the-point
claude plugin install make-the-point@make-the-point
```

Confirm with `claude plugin list`. Skills appear as `/make-the-point:make-the-point`.

## Install from GitHub (Codex)

```bash
codex plugin marketplace add unfriction-ai/make-the-point
codex plugin add make-the-point@make-the-point
```

Confirm with `codex plugin list`. The catalog is `.agents/plugins/marketplace.json`.

## Local development (Claude Code)

```bash
claude --plugin-dir .
```

## Upload without a marketplace (Claude Desktop)

Zip this repository so `.claude-plugin/plugin.json` sits at the archive root, or inside one top-level folder. In Claude Desktop, use **Add → Upload plugin**.

## Local IDE plugin host

Copy this repository, or symlink it, to `~/.cursor/plugins/local/make-the-point`. Reload the window so `.cursor-plugin/plugin.json` and `skills/` load.

## Check which version is running

Ask the skill itself. It answers from the instructions it actually loaded:

```
/make-the-point --version
```

The reply names the version and the folder it loaded from. A reply with `--debug` also ends with a `Plugin: make-the-point X.Y.Z` line.

Each host also reports what it has installed:

- Claude Code: `/plugin`, or `claude plugin list`.
- Codex: `codex plugin list`.
- ChatGPT and Claude Desktop: the version shown in the plugin or skill settings.
- Cursor with a symlinked checkout: `version` in `.cursor-plugin/plugin.json`.

A session keeps the version it loaded when it started. After an update, run `/reload-plugins` in Claude Code or start a new session, then ask `--version` again. If `--version` names a different version than your host lists as installed, the session is still on the old copy. Copies older than 0.3.1 have no version line, so their `--version` reply is only a guess. Reload or reinstall them.

## Run the self-test

From the repository root, run this command.

```bash
python3 skills/make-the-point/scripts/validate-tree.py --self-test
```

Exit code 0 means the packaged fixtures match the expected pass and the expected failure. It also means the example and the hand-writing template in `SKILL.md` match the renderer output.

## Releases

Each release is a tag, a commit, one version in every manifest, and a zip with its SHA-256. Both marketplace catalogs pin the latest release tag, so an install from GitHub gets released code, not the tip of `main`. [RELEASING.md](RELEASING.md) states the contract, how to cut a release, and how to verify an install.
