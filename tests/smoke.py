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
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.route("**/*", lambda route: route.abort())
    page.set_content("""
    <textarea id="prompt-textarea"></textarea>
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
      const b=document.createElement('button');b.textContent='Download image';
      b.onclick=()=>{const a=document.createElement('a');a.download='test.png';
        a.href=img.src;a.click()};
      document.body.appendChild(b);document.querySelector('textarea').value='';
    }
    </script>""")
    source = root / "story.json"
    source.write_text(json.dumps(dict(caption="Test", cards=[
        dict(headline=color, visual=color, seconds=2) for color in ["Red", "Blue"]])))
    with patch.object(studio, "browser") as mock, patch.object(studio.shutil, "which", return_value=None):
        mock.return_value.__enter__.return_value = page
        with patch.object(page, "goto"):
            blocked(lambda: studio.run(source, "wrong"))
            studio.run(source)
        mock.assert_called_once_with("chat")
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
