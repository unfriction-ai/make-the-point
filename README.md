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

### Read a blog post

Replace `<post-url>` with the link to the post. Send this prompt.

```
Read <post-url>

/make-the-point
```

### Read a Slack message

Paste the Slack message in place of the first line. Send this prompt.

```
<paste the Slack message>

/make-the-point
```

### Read a pull request description

Replace `<pull-request-url>` with the link to the pull request. Send this prompt. If the page asks you to log in, paste the description in place of the Read line.

```
Read <pull-request-url>

/make-the-point
```

### Write a message you want to send

Paste your notes in place of the middle line. Send this prompt.

```
Write a message I can send from these notes.

<paste your notes>

/make-the-point
```

<details>
<summary>See these prompts filled in</summary>

To read this paper, send this prompt.

```
Read https://arxiv.org/pdf/2611.00723

/make-the-point
```

To read the post "Not Yet", send this prompt.

```
Read https://reading-the-argument.adroithouse16.chatgpt.site/seths-blog

/make-the-point
```

To read this message, send this prompt.

```
Thanks for reaching out. Could you share a bit more about the scope of the role? Is it focused on testing product features, or does it involve building shared tooling and platforms for engineering teams? I'm primarily looking for software engineering roles in Developer Experience, Developer Productivity, or AI enablement, and I'd be keen to hear about any openings in those areas.

/make-the-point
```

To read the description of pull request 30, send this prompt.

```
Read https://github.com/unfriction-ai/make-the-point/pull/30

/make-the-point
```

To write a reply from these notes, send this prompt.

```
Write a message I can send from these notes.

Reply to a note about a role. Ask whether the work is testing product features or building shared tooling for engineering teams. Say the roles I want are in Developer Experience, Developer Productivity, or AI enablement.

/make-the-point
```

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
