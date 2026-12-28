"""Read stories, garage and style from the MOD-IV building description (for example 2SF2AG = 2 stories, frame, 2-car attached garage)."""
import re


def _clean(b):
    b = (b or '').upper()
    b = re.sub(r'(?<!\d)([12])1/2(?=S)', r'\g<1>.5', b)                # 11/2S = 1.5 stories, 21/2S = 2.5
    return re.sub(r'(?<!\d)1/2(?=S)', '', b)


def _garage_text(b):
    return re.sub(r'DWELLING|DWG|BUNGALOW|BUNG|HSG\.?|HOUSING|\bNG\b|[A-Z]*ING[A-Z]*(?:\s|$)', ' ', re.sub(r'U\.G\.?', 'UG', _clean(b)))


def stories(b):
    b = re.sub(r'G(\d)(?=\d(?:\.\d+)?S)', 'G ', _clean(b))              # FG11S = one garage space, one story
    m = re.search(r'(?<![\d.])([1-4](?:\.\d+)?)\s*S(?!PL|Q)', b)
    return float(m[1]) if m else None


def garage_spaces(b):
    b = _garage_text(b)
    m = re.search(r'(\d)\s*-?(?:A|D|U|B|BI|C|CB|CBI|CA|CD|CU|UD|V|\sB)?G(?![A-RT-Z])', b) or re.search(r'G ?(\d)(?![./])', b) or re.search(r'G-(\d)(?![./U])', b)
    return int(m[1]) if m else None


def garage_type(b):
    if garage_spaces(b) == 0: return 'No garage'
    b = _garage_text(b)
    if re.search(r'BIG|\d ?BG', b): return 'Built-in'
    if re.search(r'(?<![A-Z])\d?C?AG', b): return 'Attached'
    if re.search(r'(?<![A-Z])\d?C?[UD]G', b): return 'Detached'
    return 'Garage, type not stated' if re.search(r'G(?![A-RT-Z])', b) else ''


_WORDS = [(r'BI-?\s?LEV|BILEV', 'Bi-level'), (r'SPLIT', 'Split-level'), (r'COLONIAL|\bCOLN?\b', 'Colonial'), (r'RANCH', 'Ranch'), (r'\bCAPE', 'Cape Cod'),
          (r'BUNG', 'Bungalow'), (r'CONTEMP', 'Contemporary'), (r'TUDOR', 'Tudor')]
_CODES = {'L': 'Colonial', 'CL': 'Colonial', 'R': 'Ranch', 'S': 'Split-level', 'SL': 'Split-level', 'CC': 'Cape Cod'}
_MAT = r'(?:AL|ST|CB|BR|WD|[FBVSW]|A(?!L))'


def style(b):
    b0 = b; b = _clean(b)
    for rx, name in _WORDS:
        if re.search(rx, b): return name
    m = re.search(r'\dS[\s-]*(?:' + _MAT + r'(?:[\s-]+(CL|CC|SL|L|R|S)(?=[\s-]|$)|(L|R)(?=\d?[AU]?G|$|\s))|[^/]*/[\d./]*\d(CL|CC|SL|R)$)', b)
    code = next((g for g in m.groups() if g), None) if m else None
    return '' if code is None or (code == 'R' and stories(b0) != 1) else _CODES[code]      # 2SFR is frame, not a ranch


def living_area(b):
    """A few towns write only the living area, as in '1722 SF'."""
    m = re.fullmatch(r'\s*(\d{3,5})\s*SF\s*', b or '')
    return int(m[1]) if m else None
