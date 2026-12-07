"""Build-time word wrap for message text.

The engine breaks lines per character (mid-word for Korean). We insert the game's own
line-break character '＿' at spaces so that no line exceeds LIMIT px; the engine's
fallback wrap then never triggers. The speaker prefix before 「 is not displayed.

Measured in RPCS3: a 728 px line stays on one line, 756 px wraps. The engine counts the
'＿' itself (28 px) at the start of the line after it, so those lines have INDENT px less:
"되면 뒤를 밟고 다닐 것 같아서 싫단 말이지, 내가……." (728 px) after a '＿' wrapped (the
same holds in the monthly comment box).
"""
import re
import struct

LIMIT = 728
INDENT = 28
BREAK = '＿'
TAG = re.compile(r'《RUBY》(.*?)《RT》(.*?)《/RUBY》')
SPEAKER = re.compile(r'^[^「『（(]{1,16}?(?=[「『])')


class Metrics:
    def __init__(self, font_path, korean_adv):
        f = open(font_path, 'rb').read()
        count = struct.unpack_from('<I', f, 8)[0]
        o, s = struct.unpack_from('<II', f, 16 + (count - 1) * 8)
        self.w = {}
        for i in range(s // 10):
            code, page, x, y, w, h = struct.unpack_from('<HHHHBB', f, o + i * 10)
            self.w[chr(code)] = w
        self.kadv = korean_adv

    def width(self, text, is_korean):
        n = 0
        for ch in TAG.sub(r'\1', text):
            n += self.kadv if is_korean(ch) else self.w.get(ch, 28)
        return n


def _protect(text):
    """Hide spaces inside ruby tags so they never become break points."""
    return TAG.sub(lambda m: m.group(0).replace(' ', '\0'), text)


KEEP = re.compile(r'《[^》]*》|『[^』]{1,12}』|「[^」]{1,12}」')    # short spans never broken
UI_TAG = re.compile(r'《[^》]*》')                                   # colour tags, not drawn


def wrap_box(text, metrics, is_korean, limit, normalize=lambda t: t, indent=INDENT):
    """Word-wrap the text of a UI box (no speaker prefix) at `limit` px; existing '＿'
    breaks are kept. `normalize` maps the text to what is drawn before measuring.
    `indent`: px every line after a '＿' loses (the engine counts the break character
    itself, 28 px, at the start of the next line)."""
    width = lambda t: metrics.width(normalize(UI_TAG.sub('', TAG.sub(r'\1', t.replace('\0', ' ')))),
                                    is_korean)
    text = KEEP.sub(lambda m: m.group(0).replace(' ', '\0'), text)
    out = []
    for para in text.split(BREAK):
        words = para.split(' ')
        line = words[0]
        for w in words[1:]:
            room = limit - (indent if out else 0)
            if width(line + ' ' + w) > room and line:
                out.append(line)
                line = w
            else:
                line += ' ' + w
        out.append(line)
    return BREAK.join(out).replace('\0', ' ')


def wrap(text, metrics, is_korean, limit=LIMIT, indent=INDENT):
    m = SPEAKER.match(text)
    head, body = (text[:m.end()], text[m.end():]) if m else ('', text)
    out = []
    for para in _protect(body).split(BREAK):
        words = para.split(' ')
        line = words[0]
        for w in words[1:]:
            cand = line + ' ' + w
            room = limit - (indent if out else 0)
            if metrics.width(cand.replace('\0', ' '), is_korean) > room and line:
                out.append(line)
                line = w
            else:
                line = cand
        out.append(line)
    return head + BREAK.join(out).replace('\0', ' ')
