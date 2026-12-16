"""Compare two planner output formats for the same six-card Reel."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import tiktoken

rows = [
    ("포인트 컬러 하나로 달라지는 방", "같은 거실에서 파란색만 바꿔 볼게요.", "Split view of one neutral living room before and after styling"),
    ("바탕색은 두 가지", "회색 소파와 흰 벽에서 시작해요.", "Gray sofa against a white wall in soft morning light"),
    ("먼저 쿠션 하나", "코발트블루 쿠션을 놓아 보세요.", "Close up of a cobalt linen cushion on the same sofa"),
    ("시선을 이어 주세요", "반대편 선반에 같은 색 꽃병을 놓아요.", "Wide angle with a matching blue vase across the room"),
    ("작은 소품으로 마무리", "테이블 위 책 한 권에도 파란색을 더해요.", "Overhead view of a blue art book on an oak table"),
    ("어느 쪽이 더 좋아요?", "차분한 회색과 선명한 파랑 중 골라 보세요.", "Matching before and after views of the complete room"),
]
plan = dict(language="Korean", style="Minimal editorial photography, bold sans serif",
            caption="Which room would you choose?", cards=[
                dict(headline=h, body=b, visual=v, image=f"{i:02}.png", seconds=3)
                for i, (h, b, v) in enumerate(rows, 1)])
compact = json.dumps(plan, ensure_ascii=False, separators=(",", ":"))
helper = Path(__file__).resolve().parents[1] / "skills/cardnews-reel/scripts/cards.py"
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "plan.json"
    path.write_text(compact, encoding="utf-8")
    subprocess.run([sys.executable, helper, "prompts", "--plan", path], check=True,
                   stdout=subprocess.DEVNULL)
    # Both formats supply the same prompts, filenames, timings and caption.
    full = dict(caption=plan["caption"], cards=[
        dict(image=c["image"], seconds=c["seconds"],
             prompt=(path.parent / f"prompts/{i:02}.txt").read_text(encoding="utf-8"))
        for i, c in enumerate(plan["cards"], 1)])
enc = tiktoken.get_encoding("o200k_base")
a = len(enc.encode(json.dumps(full, ensure_ascii=False, separators=(",", ":"))))
b = len(enc.encode(compact))
print(f"Planner output: {a} -> {b} tokens, {a-b} saved ({1-b/a:.1%})")
