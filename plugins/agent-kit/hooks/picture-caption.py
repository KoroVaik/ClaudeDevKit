"""PreToolUse hook for SendUserFile: prints the call's caption in a white strip on top of the picture it sends, and
refuses a picture send with no caption (plans/discuss-picture-captions.md, "Owner's approval", points 1, 2 and 2a;
plans/discuss-readable-shots.md, "Owner's approval", point 1: centred rows, size matched to a web-kit pair's labels;
plans/caption-wrap.md: rows break between phrases, not mid-sentence, a narrow picture gets a wider strip, the <u>
description line is italic and grey under a bold title).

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
    """The caption's non-empty lines without emoji, as (text, is_description); a <u> line is the description."""
    lines = []
    for line in (caption or '').splitlines():
        desc = bool(UNDERLINE.search(line))
        line = ' '.join(EMOJI.sub('', UNDERLINE.sub('', line)).split())
        if line:
            lines.append((line, desc))
    return lines


FONT_FILES = {False: 'arialbd.ttf', True: 'ariali.ttf'}  # title bold, description italic (plans/caption-wrap.md)
COLOURS = {False: (20, 20, 20), True: (70, 70, 70)}
SENTENCE = re.compile(r'(?<=[.!?;:])\s+|(?<= [-–])\s+|\s+(?=\()')
MIN_STRIP = 640  # a narrower picture gets a wider white strip before a sentence is cut


def load_font(size, desc=False):
    from PIL import ImageFont
    for name in (FONT_FILES[desc], 'arial.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def pair_label_px(info):
    """The label size web-kit pair.mjs writes into its PNG (text chunk `pair-label-px`), or None."""
    try:
        v = int(str(info.get('pair-label-px', '')).strip())
    except ValueError:
        return None
    return v if v > 0 else None


def wrap_line(measure, line, font, avail):
    """Rows of whole phrases (cut at sentence ends, dashes, brackets); returns (rows, cut) where cut means a phrase
    itself had to break between words."""
    rows, cur, cut = [], '', False
    for part in SENTENCE.split(line):
        t = (cur + ' ' + part).strip()
        if measure.textlength(t, font=font) <= avail:
            cur = t
            continue
        if cur:
            rows.append(cur)
        cur = ''
        if measure.textlength(part, font=font) <= avail:
            cur = part
            continue
        cut = True
        for word in part.split():
            t = (cur + ' ' + word).strip()
            if measure.textlength(t, font=font) <= avail or not cur:
                cur = t
            else:
                rows.append(cur)
                cur = word
    if cur:
        rows.append(cur)
    return rows, cut


def layout(measure, lines, size, avail):
    """[(row, desc)] for all lines at this size, and whether any phrase was cut mid-phrase."""
    out, cut = [], False
    for text, desc in lines:
        rows, c = wrap_line(measure, text, load_font(size, desc), avail)
        cut = cut or c
        out += [(r, desc) for r in rows]
    return out, cut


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
        # A web-kit pair (plans/discuss-readable-shots.md, "Owner's approval", point 1): sized to fill 96% of the
        # width in one row, between the pair's label size and 1.25x it.
        probe = max(measure.textlength(t, font=load_font(100, d)) for t, d in lines) / 100
        size = max(label, int(min(1.25 * label, w * 0.96 / max(probe, 0.01))))
        floor = label
    else:
        size = max(14, w // 40, min(w, int(h * 1.4)) // 28)
        floor = max(14, int(size * 0.8))
    # Whole phrases first: shrink to the floor, then widen a narrow strip, before a phrase breaks between words.
    width = w
    rows, cut = layout(measure, lines, size, width * 0.96)
    s = size
    while cut and s > floor:
        s -= 1
        rows, cut = layout(measure, lines, s, width * 0.96)
    if cut and w < MIN_STRIP:
        width = MIN_STRIP
        s = size
        rows, cut = layout(measure, lines, s, width * 0.96)
        while cut and s > floor:
            s -= 1
            rows, cut = layout(measure, lines, s, width * 0.96)
    size = s
    lh, pad = int(size * 1.15), max(4, size // 6)
    gap = 0
    bar = pad * 2 + len(rows) * lh
    if any(d for _, d in rows) and not all(d for _, d in rows):
        gap = max(3, size // 3)  # air between the title and the description
        bar += gap
    res = Image.new('RGB', (width, h + bar), (255, 255, 255))
    res.paste(im, ((width - w) // 2, bar))
    draw = ImageDraw.Draw(res)
    y = pad
    prev = None
    for row, desc in rows:
        if prev is False and desc:
            y += gap
        font = load_font(size, desc)
        draw.text(((width - draw.textlength(row, font=font)) / 2, y), row, fill=COLOURS[desc], font=font)
        y += lh
        prev = desc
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
