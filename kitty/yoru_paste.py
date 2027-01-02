"""Right click pastes text, sends image paste to Codex, or inserts a file path."""
import os
import shlex
import tempfile
from kittens.tui.handler import result_handler

def main(args):
    pass

@result_handler(no_ui=True)
def handle_result(args, answer, target_window_id, boss):
    window = boss.window_id_map.get(target_window_id)
    if window is None:
        return
    clipboard = boss.clipboard
    formats = {'image/png':'.png', 'image/jpeg':'.jpg', 'image/webp':'.webp', 'image/gif':'.gif'}
    types = clipboard.get_available_mime_types_for_paste()
    mime = next((m for m in formats if m in types), None)
    if not mime:
        return boss.paste_from_clipboard()
    cmd = window.child.foreground_cmdline
    if any(os.path.basename(arg) in ('codex','codex.js') for arg in cmd[:2]):
        window.send_key('ctrl+v')
        return
    data = clipboard.get_mime_data(mime)
    if not data:
        return
    with tempfile.NamedTemporaryFile(dir=os.getenv('XDG_RUNTIME_DIR') or None,
                                     prefix='yoru-image-',suffix=formats[mime],delete=False) as f:
        f.write(data)
    window.paste_text(shlex.quote(f.name))
