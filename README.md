![Cardnews Reel](benchmarks/hero.svg)

<div align="center">

<h2>Save your Codex tokens.<br>Let ChatGPT generate the images.</h2>

Use your existing ChatGPT account in the browser. **No separate image API key required.**<br>
Render your Reel locally with FFmpeg using **zero AI tokens for video rendering**.

**기존 ChatGPT 계정으로 카드 이미지를 만들고, 별도 이미지 API 키 없이 릴스를 제작하세요.**<br>
반복되는 프롬프트는 Python이 채우고, 영상 합성은 AI 토큰 없이 FFmpeg가 처리합니다.

<sub>Planning and browser control can still use Codex tokens. ChatGPT image limits apply.</sub><br>
<sub>기획과 브라우저 제어에는 Codex 토큰이 쓰일 수 있으며, ChatGPT 이미지 생성 한도가 적용됩니다.</sub>

![Python](https://img.shields.io/badge/Python-3-6546ab) ![FFmpeg](https://img.shields.io/badge/FFmpeg-H.264-22685d) ![Video](https://img.shields.io/badge/1080×1920-24_fps-453280)

[Benchmark](#benchmark) · [Install](#install) · [Workflow](skills/cardnews-reel/references/workflow.md) · [Scope](#scope)

</div>

## Benchmark

**6장 예시에서 두 단계의 텍스트 합계는 1,675 → 1,114토큰으로 33.5% 감소했습니다.**
기획안과 이미지 요청문을 각각 한 번씩 센 로컬 모의 실험입니다.
실제 Codex와 ChatGPT의 전체 사용량 절감률은 아직 알 수 없습니다.

| Six-card local replay | Codex direct¹ | Codex + ChatGPT collector¹ |
| :--- | ---: | ---: |
| Planner JSON output | 887 | 326 |
| Image prompt text, six requests | 788 | 788 |
| Collection + MP4 rendering | 0 model calls | 0 model calls |
| Simulated publication journal | 0 model calls | 0 model calls |
| **Text across both handoffs** | **1,675** | **1,114** |
| Live end-to-end token usage | Unknown | Unknown |

¹ Both routes are simulations. The direct planner writes six full prompts.
The collector route expands a compact plan locally. The same 788 tokens of
prompt text reach the image step either way. Counting text at both boundaries
counts repeated words twice. A direct workflow using the same template could
save just as much.

**Where the 561 tokens disappear**

![Six-card example with 63.2% fewer planner output tokens, from 887 to 326](benchmarks/tokens.svg)

The chart isolates planner output. The table also counts image request text.
Neither measures billing, image inference, model context, browser actions,
retries or live publishing. A live comparison needs matched usage records
from both services through confirmed publication.

<details>
<summary>Reproduce the token comparison</summary>

The [benchmark](benchmarks/tokens.py) counts two possible planner outputs for
the same six Korean cards using `o200k_base`. Both use compact JSON and include
the same caption, filenames and durations. One contains all six expanded prompts.
The other stores shared instructions once and lets `cards.py prompts` produce
those same prompts locally.

```sh
python3 -m pip install tiktoken Pillow
python3 benchmarks/replay.py
```

Install FFmpeg and ffprobe first. The [replay](benchmarks/replay.py) compares prompt strings and input digests, collects placeholder images, renders two 18-second MP4s and tests the publication journal in temporary folders. No accounts are contacted.

These are text counts for a fixed example. Actual savings depend on the plan.
The browser still sends full prompts to ChatGPT. Input tokens, agent actions,
image generation and publishing are outside this comparison. Account limits
and third-party charges still apply.

</details>

## Workflow

Topic → AI storyboard → browser ChatGPT cards → collection → local MP4 → optional publishing.

Headlines are part of the artwork. Add a local music track if desired.
No voiceover or timed subtitles.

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
