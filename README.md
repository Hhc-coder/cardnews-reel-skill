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

## Install

**macOS / desktop Linux · Python 3.10+ with venv · Codex for topic planning**

```sh
git clone https://github.com/Hhc-coder/cardnews-reel-skill.git
cd cardnews-reel-skill
sh install.sh --login
```

**Experimental Chrome extension preview.** The local handshake worked, but the
two-card smoke test timed out before collection. End-to-end publishing is unverified.

1. Sign in to ChatGPT in regular Google Chrome. Leave Chrome open.
2. Go to `chrome://extensions`, enable Developer mode, choose **Load unpacked**
   and select the installed folder printed by setup (default `~/.cardnews-reel/extension`).
   The source folder in the checkout lacks the generated local pairing key.
3. In the terminal enter your Instagram handle and sign in to the separate
   Chromium window, or press Enter to skip Instagram.
4. Open a fresh Codex session. The extension checks for jobs every minute.
   Click its toolbar icon to check immediately. Reload it after installer updates.

**실험 버전입니다.** 일반 Chrome에서 ChatGPT에 로그인하고 `chrome://extensions` →
개발자 모드 → 압축해제된 확장 프로그램 로드에서 설치 시 출력된 폴더를 선택하세요.
인스타그램은 별도 창에서 로그인하며 생략할 수 있습니다.
로컬 연결 후 이미지 수집 테스트가 시간 초과되어 전체 동작은 아직 미확인입니다.

새 Codex 대화에서 `$cardnews-reel 방에 포인트 컬러를 넣는 법을 카드 4장으로 만들어줘`라고 요청하세요.
게시하려면 계정 이름과 게시 요청을 함께 적으세요. 세션 만료 시 다시 로그인하세요.

The installer adds a managed skill under `~/.codex/skills`, an isolated environment,
Pillow, Playwright, Chromium and a bundled FFmpeg fallback. Linux may need system
libraries for Chromium. Existing unmanaged skills are preserved. For updates,
pull the repo and rerun the installer. Native Windows is currently unsupported.

### Terminal controls

Use the [storyboard example](skills/cardnews-reel/references/workflow.md) as
`storyboard.json` outside the checkout. The CLI consumes a plan. Codex writes it.

```sh
~/.cardnews-reel/reel doctor
~/.cardnews-reel/reel login
~/.cardnews-reel/reel run storyboard.json
~/.cardnews-reel/reel dashboard
```

To **actually publish**, use `~/.cardnews-reel/reel run storyboard.json --publish YOUR_USERNAME`.
This submits without another confirmation. Use a unique caption. The runner
checks the configured handle, own-profile controls and AI switch before sharing.
The dashboard opens a local snapshot. Run it again to refresh.

### Recovery and privacy

- ChatGPT stays signed in through your Chrome profile. The Instagram profile,
  local pairing key, generated files and journals live in `~/.cardnews-reel`.
  Keep both locations private. The extension can access chatgpt.com and checks
  a loopback receiver on port 18768. Never share the installed extension folder.
- Prompts go to ChatGPT. Publishing sends video and caption to Instagram.
  No project server is required. Only automate where permitted by the services.
- Reuse the same plan to resume. If `pending.txt` exists, inspect the last chat
  before removing it. Save a completed image as the indicated PNG under the
  job's `cards/` first. Do not resend an uncertain request.
- A `submitting` record blocks retries. Check the profile manually. Changing the
  plan creates another job, so do not change it to bypass this protection.
- Browser UI support is experimental. Login challenges, quotas, changed controls
  and missing disclosure labels may stop the run. No bypasses or automatic retries.
- Offline smoke test with a synthetic browser page and simulated Share failure:
  `~/.cardnews-reel/venv/bin/python tests/smoke.py` from this checkout.
  Live account generation and posting have not been verified for this release.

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

Headlines are part of the artwork. The manual renderer supports local music. Automated runs are silent.
No voiceover or timed subtitles.
