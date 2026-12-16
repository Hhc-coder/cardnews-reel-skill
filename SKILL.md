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

## Generate and collect

Use the user's signed-in **browser ChatGPT**, not an image API or a different
image tool unless the user chooses that alternative. Read the browser tool's
current documentation before using it. A functioning browser-control tool or
an installed local collector is required; do not claim that this skill supplies
those capabilities automatically.

Run `scripts/cards.py prompts --plan <storyboard.json>` to write one prompt per
card. Use one dedicated ChatGPT conversation per Reel, select image creation
when available, send prompts in order and keep the visual system consistent.
Collect each completed original into `cards/01.png`, `cards/02.png`, etc.
Use supported download/file tools or a configured collector. Do not scrape
private endpoints, export cookies or share ChatGPT sessions. Respect the
service's applicable terms and limits; stop on login, quota or access errors.

Keep a sent/completed checklist in the working directory. After interruption,
inspect the existing conversation and collected files before sending again.
Never overwrite an unrelated draft or duplicate an uncertain request.

## Render

Run `scripts/cards.py render --plan <storyboard.json> --output <output-dir>`.
Python 3, Pillow, ffmpeg and ffprobe must be available. The helper produces a
1080×1920 H.264 MP4, a caption file, and a manifest. No voice or timed subtitle
track is generated. Optional `--music <local-audio-file>` adds music the user
may use. Preserve the user's chosen background-music preference.

Check card order, readable text, image dimensions and file integrity. Do not
substitute lengthy creative review when the user has disabled it. If generated
card text is wrong, fix the affected card rather than silently publishing it.

## Publish

Publish only when the user requested publication to an identified account.
Otherwise deliver the local preview. A connector, supported browser tool or
separately configured uploader must perform publishing; this package contains
no Instagram credentials or bundled account connection.

Verify the active account before upload. Use the final caption and enable the
applicable AI disclosure. Record `submitting` with `scripts/cards.py record`
immediately before Share, then `published` with the observed post URL after
verification. Run `status` first: a `submitting` record requires reconciliation,
not another upload. A published record must not be silently resubmitted.

Report the local artifact or verified post URL and the actual completion state.
Do not advertise unattended execution, official API access or automatic
translation unless those features are separately configured and verified.
