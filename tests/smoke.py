"""Offline integration test. Only synthetic files and a local Chromium page."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/cardnews-reel/scripts"))
import studio


def blocked(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Expected execution to stop")


with TemporaryDirectory() as tmp, studio.sync_playwright() as pw:
    studio.HOME = root = Path(tmp)
    import shutil
    import secrets
    import threading
    key = secrets.token_hex(32)
    (root / "extension.key").write_text(key)
    ext = root / "extension"
    shutil.copytree(Path(__file__).resolve().parents[1] / "extension", ext)
    (ext / "local.js").write_text(f"const REEL_KEY='{key}';")
    browser = pw.chromium.launch_persistent_context(
        str(root / "browser"), channel="chromium", headless=True,
        args=[f"--disable-extensions-except={ext}", f"--load-extension={ext}"])
    mock_page = """<!doctype html><textarea id="prompt-textarea"></textarea>
    <button data-testid="send-button" onclick="draw()">Send</button>
    <script>
    function draw(){
      const canvas=document.createElement('canvas');
      canvas.width=540;canvas.height=960;
      const ctx=canvas.getContext('2d');
      ctx.fillStyle=document.images.length?'blue':'red';
      ctx.fillRect(0,0,540,960);
      const img=new Image();img.alt='Generated image';img.src=canvas.toDataURL();
      document.body.appendChild(img);
      document.querySelector('textarea').value='';
    }
    </script>"""
    browser.route("https://chatgpt.com/**", lambda r:r.fulfill(content_type="text/html",body=mock_page))
    worker = browser.service_workers[0] if browser.service_workers else browser.wait_for_event("serviceworker")
    source = root / "story.json"
    source.write_text(json.dumps(dict(caption="Test", cards=[
        dict(headline=color, visual=color, seconds=2) for color in ["Red", "Blue"]])))
    blocked(lambda: studio.run(source, "wrong"))
    with patch.object(studio.shutil, "which", return_value=None):
        from concurrent.futures import Future
        future = Future()

        def run_job():
            try:
                future.set_result(studio.run(source))
            except Exception as exc:
                future.set_exception(exc)

        threading.Thread(target=run_job, daemon=True).start()
        page = browser.new_page()
        page.wait_for_timeout(700)
        worker.evaluate("poll()")
        for i in range(40):
            page.wait_for_timeout(500)
            if future.done():
                break
        future.result(timeout=1)
    browser.close()
    folder = next((root / "jobs").iterdir())
    assert (folder / "cards/01.png").read_bytes() != (folder / "cards/02.png").read_bytes()
    out = folder / "output"
    assert (out / "reel.mp4").stat().st_size > 1000
    assert studio.cards.status(out)["state"] == "not_submitted"
    with patch.object(studio, "ig") as ig:
        fake = MagicMock()
        ig.checked.return_value = False
        blocked(lambda: studio.publish(fake, out, "demo", "Test"))
        ig.button.assert_not_called()
        ig.checked.return_value = True
        ig.button.return_value.click.side_effect = ValueError("Interrupted")
        blocked(lambda: studio.publish(fake, out, "demo", "Test"))
        assert studio.cards.status(out)["state"] == "submitting"
        blocked(lambda: studio.publish(fake, out, "demo", "Test"))
        ig.button.return_value.click.assert_called_once()
    print("Offline smoke test passed")
