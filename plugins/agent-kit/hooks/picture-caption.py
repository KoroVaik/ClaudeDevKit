"""PreToolUse hook for SendUserFile: prints the call's caption in a white strip on top of the picture it sends, and
refuses a picture send with no caption, or with a sign that cannot be printed, naming it (docs/tech/hooks.md, "Picture caption"). Rows are centred, the text size is
matched to a web-kit pair's labels; rows break between phrases, not mid-sentence, a narrow picture gets a wider strip,
a line wrapped in asterisks (`*[...]*`, the form of the rules) is italic with the asterisks taken off, a plain line is
bold, a <u> line (the old form, sessions on older rules) is italic and grey under a bold title.

The stamped copy goes into a new temp folder per call and replaces the file in `updatedInput` with no permission
decision. Only a call with exactly one picture file is stamped (one call has one caption). Any failure while drawing
(no Pillow, an unreadable file) leaves the call unchanged, so the send never breaks.
"""
import json
import os
import re
import sys
import tempfile
import unicodedata

PICTURE = ('.png', '.jpg', '.jpeg')
UNDERLINE = re.compile(r'</?u>')
# Markdown emphasis; a lone or spaced asterisk (3 * 4) is a sign of the text and stays.
EMPHASIS = re.compile(r'(?<![\w*])(\*{1,3})(?=[^\s*])([^*]*[^\s*])\1(?![\w*])')
# Emoji by code point: Arial draws them as empty boxes.
EMOJI = re.compile('[\U00010000-\U0010FFFF☀-➿️‍]')
BRACKETED = re.compile(r'\*(\[.*\])\*')  # the form of the rules; an asterisk inside it is text
DENY_REASON = 'Every picture sent to the owner needs a caption: add `caption` (one line in square brackets and italic, `*[...]*`: the subject, the value that differs, your opinion in a few words in round brackets; a number first, `*[2. ...]*`, only when the owner chooses between several pictures) and send again.'
SIGN_REASON = ('The caption holds signs that cannot be printed on the picture: {signs}. Write each as a word (for example '
               '«хрестик» for ✕) or remove it, and send again.')
INVISIBLE = re.compile('[\ufe0e\ufe0f\u200d]')  # they only shape the sign before them, so they are dropped silently


def unmarked(line):
    """The line without its emphasis asterisks, and whether the whole line was in italic ones."""
    whole = BRACKETED.fullmatch(line)
    if whole:
        return whole.group(1), True
    whole = EMPHASIS.fullmatch(line)
    return EMPHASIS.sub(r'\2', line), bool(whole and len(whole.group(1)) != 2)  # two asterisks are bold


def missing_glyphs(text, font):
    """The characters of `text` the font has no picture for: they come out as its empty box."""
    def look(char):
        mask = font.getmask(char)
        return mask.size, bytes(mask)
    box = look('\uffff')
    return [c for c in dict.fromkeys(text) if unicodedata.category(c)[0] not in 'CZ' and look(c) == box]


def lost_signs(caption):
    """The visible signs of the caption that would not reach the picture, in their order."""
    text = INVISIBLE.sub('', UNDERLINE.sub('', caption))
    lost = set(EMOJI.findall(text))
    try:
        for line, style in caption_lines(caption):
            lost.update(missing_glyphs(line, load_font(20, style)))
    except Exception:
        pass  # no Pillow: nothing is printed, only the known signs are named
    return [c for c in dict.fromkeys(text) if c in lost]


def deny(reason):
    json.dump({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                      'permissionDecisionReason': reason}}, sys.stdout, ensure_ascii=False)


def caption_lines(caption):
    """The caption's non-empty lines without emoji and marks, as (text, style): 'desc' for a <u> line, 'italic' for a line
    wholly in asterisks, else 'title'."""
    lines = []
    for line in (caption or '').splitlines():
        style = 'desc' if UNDERLINE.search(line) else 'title'
        line = ' '.join(EMOJI.sub('', UNDERLINE.sub('', line)).split())
        line, italic = unmarked(line)
        if italic and style == 'title':
            style = 'italic'
        if line:
            lines.append((line, style))
    return lines


FONT_FILES = {'title': 'arialbd.ttf', 'italic': 'ariali.ttf', 'desc': 'ariali.ttf'}
COLOURS = {'title': (20, 20, 20), 'italic': (20, 20, 20), 'desc': (70, 70, 70)}
SENTENCE = re.compile(r'(?<=[.!?;:])\s+|(?<= [-–])\s+|\s+(?=\()')
MIN_STRIP = 640  # a narrower picture gets a wider white strip before a sentence is cut


def load_font(size, style='title'):
    from PIL import ImageFont
    for name in (FONT_FILES[style], 'arial.ttf'):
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
    """[(row, style)] for all lines at this size, and whether any phrase was cut mid-phrase."""
    out, cut = [], False
    for text, style in lines:
        rows, c = wrap_line(measure, text, load_font(size, style), avail)
        cut = cut or c
        out += [(r, style) for r in rows]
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
        # A web-kit pair: sized to fill 96% of the width in one row, between the pair's label size and 1.25x it.
        probe = max(measure.textlength(t, font=load_font(100, st)) for t, st in lines) / 100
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
    if len({st == 'desc' for _, st in rows}) == 2:
        gap = max(3, size // 3)  # air between the title and the description
        bar += gap
    res = Image.new('RGB', (width, h + bar), (255, 255, 255))
    res.paste(im, ((width - w) // 2, bar))
    draw = ImageDraw.Draw(res)
    y = pad
    prev = None
    for row, style in rows:
        if prev not in (None, 'desc') and style == 'desc':
            y += gap
        font = load_font(size, style)
        draw.text(((width - draw.textlength(row, font=font)) / 2, y), row, fill=COLOURS[style], font=font)
        y += lh
        prev = style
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
    if not (isinstance(raw, str) and UNDERLINE.sub('', raw).strip('*[] \t\r\n')):
        deny(DENY_REASON)
        return
    if len(pictures) != 1:
        return
    signs = lost_signs(raw)
    if signs:
        deny(SIGN_REASON.format(signs=' '.join(signs)))
        return
    lines = caption_lines(raw)
    if not lines:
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
