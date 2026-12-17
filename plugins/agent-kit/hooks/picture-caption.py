"""PreToolUse hook for SendUserFile: prints the call's caption in a white strip on top of the picture it sends, and
refuses a picture send with no caption (plans/discuss-picture-captions.md, "Owner's approval", points 1, 2 and 2a;
plans/discuss-readable-shots.md, "Owner's approval", point 1: centred rows, size matched to a web-kit pair's labels).

The stamped copy goes into a new temp folder per call and replaces the file in `updatedInput` with no permission
decision. Only a call with exactly one picture file is stamped (one call has one caption). Any failure while drawing
(no Pillow, an unreadable file) leaves the call unchanged, so the send never breaks.
"""
import json
import os
import re
import sys
import tempfile

PICTURE = ('.png', '.jpg', '.jpeg')
UNDERLINE = re.compile(r'</?u>')
# Emoji by code point: Arial draws them as empty boxes.
EMOJI = re.compile('[\U00010000-\U0010FFFF☀-➿️‍]')
DENY_REASON = 'Every picture sent to the owner needs a caption: add `caption` (its number and what it shows) and send again.'


def caption_lines(caption):
    """The caption's non-empty lines without <u> marks and emoji."""
    lines = []
    for line in (caption or '').splitlines():
        line = ' '.join(EMOJI.sub('', UNDERLINE.sub('', line)).split())
        if line:
            lines.append(line)
    return lines


def load_font(size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('arial.ttf', size)
    except OSError:
        return ImageFont.load_default(size)


def pair_label_px(info):
    """The label size web-kit pair.mjs writes into its PNG (text chunk `pair-label-px`), or None."""
    try:
        v = int(str(info.get('pair-label-px', '')).strip())
    except ValueError:
        return None
    return v if v > 0 else None


def balanced_rows(measure, lines, font, avail):
    """Each line in one row when it fits, else split into rows of about equal width."""
    rows = []
    for line in lines:
        full = measure.textlength(line, font=font)
        n = max(1, -(-int(full) // max(1, int(avail))))
        target = min(avail, full / n * 1.12) if n > 1 else avail
        cur = ''
        for word in line.split():
            t = (cur + ' ' + word).strip()
            if measure.textlength(t, font=font) <= target or not cur:
                cur = t
            else:
                rows.append(cur)
                cur = word
        if cur:
            rows.append(cur)
    return rows


def stamp(path, lines):
    from PIL import Image, ImageDraw
    with Image.open(path) as src:
        fmt = src.format
        im = src.convert('RGB')
        info = dict(src.info)
    w, h = im.size
    label = pair_label_px(info)
    measure = ImageDraw.Draw(im)
    if label:
        # A web-kit pair (plans/discuss-readable-shots.md, "Owner's approval", point 1): each line sized to fill
        # 96% of the width in one row, between the pair's label size and 1.25x it; balanced rows, centred.
        avail = w * 0.96
        probe = load_font(100)
        longest = max(measure.textlength(l, font=probe) for l in lines) / 100
        size = max(label, int(min(1.25 * label, avail / max(longest, 0.01))))
        font = load_font(size)
        rows = balanced_rows(measure, lines, font, avail)
        lh, pad = int(size * 1.15), max(4, size // 6)
    else:
        size = max(14, w // 40, min(w, int(h * 1.4)) // 28)
        font = load_font(size)
        rows = balanced_rows(measure, lines, font, w * 0.96)
        lh, pad = int(size * 1.15), max(4, size // 6)
    bar = pad * 2 + len(rows) * lh
    res = Image.new('RGB', (w, h + bar), (255, 255, 255))
    res.paste(im, (0, bar))
    draw = ImageDraw.Draw(res)
    for i, row in enumerate(rows):
        draw.text(((w - draw.textlength(row, font=font)) / 2, pad + i * lh), row, fill=(20, 20, 20), font=font)
    out = os.path.join(tempfile.mkdtemp(prefix='caption-'), os.path.basename(path))
    res.save(out, format=fmt)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return
    if not str(call.get('tool_name') or '').endswith('SendUserFile'):
        return
    tool_input = call.get('tool_input') or {}
    files = tool_input.get('files') or []
    if not isinstance(files, list):
        return
    pictures = [i for i, f in enumerate(files) if isinstance(f, str) and f.lower().endswith(PICTURE)]
    if not pictures:
        return
    raw = tool_input.get('caption')
    if not (isinstance(raw, str) and UNDERLINE.sub('', raw).strip()):
        json.dump({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                          'permissionDecisionReason': DENY_REASON}}, sys.stdout)
        return
    lines = caption_lines(raw)
    if len(pictures) != 1 or not lines:
        return
    index = pictures[0]
    try:
        new_path = stamp(files[index], lines)
    except Exception:
        return
    new_files = list(files)
    new_files[index] = new_path
    # No permissionDecision: the call still goes through the session's permission rules.
    json.dump({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'updatedInput': dict(tool_input, files=new_files)}},
              sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
