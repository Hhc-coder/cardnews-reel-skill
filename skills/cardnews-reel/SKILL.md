---
name: cardnews-reel
description: "Token-efficient card-news Reels: plan the story once, generate and collect card images in browser ChatGPT, then render with deterministic scripts instead of repeated AI editing. Publish when requested. No voiceover or timed subtitles."
---

# Cardnews Reel

Create visual card-news Reels from a topic or source material. The agent writes
the scenario; browser ChatGPT generates the cards; the helper renders an MP4.
This skill orchestrates the executing agent's tools. It is not an independently
running server or an image-generation model.

## Core value: reduce repeated AI token use

Spend AI reasoning on the scenario, factual verification and image prompts.
Reuse the saved storyboard and completed cards. Use deterministic helpers for
prompt export, file validation, video encoding and publication records instead
of repeatedly asking an AI to perform those transformations or reread the entire
conversation. When an existing collector/uploader is configured, use its progress
events and scripts instead of continuous model-driven browser inspection.

This architecture is designed to substantially reduce repeated orchestration
tokens, but no measured percentage reduction is claimed. Browser ChatGPT image
generation still consumes the account's applicable usage allowance. Research,
planning and agent-driven browser steps still use AI tokens; this is not a
zero-token or unlimited-generation workflow.

## Plan

Use the user's topic, audience, language and visual references. Choose a short
sequence (usually 4–8 cards): hook, context, useful explanation, takeaway.
Verify current factual claims against primary sources and retain source URLs
in the storyboard. Separate facts from suggestions. Write short, readable copy
for each card; headings and body text are part of the card artwork, not timed
subtitles. Do not add narration or speech captions.

Save `storyboard.json` using [references/workflow.md](references/workflow.md).
Prepare the scenario and prompts without asking for redundant approval. Honour
any user-requested planning checkpoint before generating or publishing.

## Run the installed studio

Use the installed launcher at `~/.cardnews-reel/reel` (or the user's configured
CARDNEWS_HOME). If missing, point to the repository installer. The user runs
`sh install.sh --login` in an interactive terminal and completes both sign-ins
directly in their browser. Use regular Chrome for ChatGPT. Load the installed
extension folder printed by setup at chrome://extensions in Developer mode.
Instagram uses a separate Chromium window. Collection is experimental.
Never request passwords, verification codes or cookies.

Write the plan outside the repository. Use the schema in references/workflow.md.
For preview, execute `~/.cardnews-reel/reel run storyboard.json`. For an explicit
publication request naming a target, use the same command with
`--publish ACCOUNT` only after confirming the requested handle. Never infer
an account from a session. Keep the same plan for a preview and its publication.
The runner normalizes card filenames, collects browser images, renders the MP4
and optionally uploads. Do not send additional prompts or clicks in parallel.

Report the printed job directory and actual status. On pending.txt stop for
manual inspection. On submitting, inspect recent posts before any further action.
Never delete journals to retry or assume publication from the existence of a video.
For local music use the manual render command with --music and deliver a preview.
The automatic publishing route currently renders silent video only.
