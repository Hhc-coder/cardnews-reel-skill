"""Local payload comparison. No live models, browser or social accounts."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image
from tokens import compact, enc, full, helper, plan

sys.path.insert(0, str(helper.parent))
import cards


def count(value):
    return len(enc.encode(json.dumps(value, ensure_ascii=False, separators=(",", ":"))))


def replay(root, direct):
    root.mkdir()
    inbox = root / "inbox"
    inbox.mkdir()
    output = root / "out"
    path = root / "plan.json"
    # The direct route already carries expanded prompts. Normalize the render
    # metadata for the helper without asking either planner for another output.
    path.write_text(compact, encoding="utf-8")
    if direct:
        prompts = [c["prompt"] for c in full["cards"]]
    else:
        prompts = [p.read_text(encoding="utf-8") for p in
                   sorted(Path(cards.prompts(path)).glob("*.txt"))]
    assert len(prompts) == len(plan["cards"])
    for i, c in enumerate(plan["cards"]):
        source = inbox / c["image"]
        Image.new("RGB", (540, 960), (20, 45, 40 + i * 40)).save(source)
        shutil.move(source, root / source.name)
    cards.render(path, output)
    cards.record(output, "fixture", "submitting")
    cards.record(output, "fixture", "published", "https://www.instagram.com/reel/TEST_ONLY/")
    assert json.loads((output / "publication.json").read_text())["state"] == "published"
    return prompts, json.loads((output / "manifest.json").read_text())["digest"]


with tempfile.TemporaryDirectory() as folder:
    direct = replay(Path(folder) / "direct", True)
    browser = replay(Path(folder) / "browser", False)
    assert direct == browser
    texts = sum(len(enc.encode(p)) for p in direct[0])
    print("Planner JSON (direct / collector):", count(full), count(plan))
    print("Prompt text delivered to each image backend:", texts, texts)
    print("Additional model calls in local collection, rendering and mock posting: 0 / 0")
    print("Total service usage: unknown / unknown")
    for size in (count(full), count(plan)):
        print("Text across both handoffs:", size + texts)
    print(f"Reduction across handoffs: {(count(full)-count(plan))/(count(full)+texts):.1%}")
