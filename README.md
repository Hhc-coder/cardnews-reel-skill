# Cardnews Reel Skill

**Use AI for the story. Use scripts for the repetition.**

토큰 절약을 핵심으로 설계한 카드뉴스 릴스 스킬입니다. 시나리오와 이미지
프롬프트에 AI를 쓰고, 반복적인 파일 처리·검증·영상 합성은 스크립트로
처리합니다. 매번 대화 전체를 다시 읽고 편집을 지시하는 낭비를 줄입니다.

Topic → AI storyboard → browser ChatGPT card images → collection → Reel → publishing.

A skill for coding agents with browser control and local file tools. No voiceover
or timed subtitles. Headlines and explanations are designed into each card.
Optional background music comes from a local audio file you may use.

## Why token-efficient?

- Plan once; keep a reusable storyboard and one prompt per card.
- Reuse collected images rather than regenerate the entire sequence.
- Render, validate and record publication with deterministic Python/FFmpeg.
- With a configured collector, follow its progress instead of repeatedly sending
  screenshots and full conversations back to an agent.

Designed to cut repeated AI orchestration tokens substantially. **No percentage
savings benchmark has been measured.** ChatGPT image-generation allowances,
agent/browser usage and any third-party costs still apply. The skill itself
does not provide free or unlimited inference.

## Install

Copy `skills/cardnews-reel` into `~/.codex/skills/` (Codex) or the skill directory
supported by your agent. Install Python 3, Pillow (`python3 -m pip install Pillow`),
and ffmpeg/ffprobe. Browser generation needs your own signed-in ChatGPT session
and a supported browser-control tool or separately installed collector.

Example request:

> Use $cardnews-reel to make a six-card Korean Reel explaining how to add accent
> colors to a room. Use browser ChatGPT images. Save a preview first.

## Scope

The skill guides the executing agent; it is not a background daemon. The bundled
helper generates card prompts, renders collected cards and records publication
state. Your agent supplies research, browser image generation/downloads and
publishing through tools available in your environment. No Instagram uploader,
MCP server or ChatGPT account is bundled. Publication needs an explicit target
and a user request; the agent verifies the active account before sharing.

ChatGPT may have usage limits or require a paid plan. A subscription is not an
image API key. This project is not affiliated with OpenAI or Meta and does not
grant permission to automate their services; follow their applicable terms and
supported interfaces. No scraping of private APIs or sharing account sessions.

The skill stores no credentials. Keep generated work, tokens, cookies and browser
profiles outside the repository. See the skill's workflow reference for the JSON
format and commands. Tested local renderer: portrait cards → 1080×1920 H.264 MP4.
