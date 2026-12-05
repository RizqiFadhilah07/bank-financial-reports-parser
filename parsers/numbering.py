import re

SECTION_TITLES = {
    "ASET",
    "LIABILITAS",
    "EKUITAS",
    "DANA INVESTASI",
    "PENDAPATAN DAN BEBAN OPERASIONAL",
    "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "PENGHASILAN KOMPREHENSIF LAIN",
    "LAPORAN KOMITMEN DAN KONTINJENSI",
}
DOT_RE = re.compile(r"^(\d{1,2}|[A-Za-z]|[ivx]{2,4}|[IVX]{2,4})\.(?!\d)\s*(.+)$")
SPACE_RE = re.compile(r"^(\d{1,2}|[A-Za-z]|[ivx]{2,4}|[IVX]{2,4})\s+(.+)$")
DATE_RE = re.compile(
    r"^\d{1,2}\s+(?:jan|feb|mar|apr|mei|jun|jul|agu|agt|sep|okt|nov|des)[a-z]*\s+20\d{2}\b",
    re.IGNORECASE,
)
VALUE_ONLY_RE = re.compile(r"^[\d.,()\s/-]+$")
CODE_PREFIX_RE = re.compile(r"^\d{2}[a-z]\s+")
PAGE_NOISE_RE = re.compile(
    r"^((Tabel|Form) \d+\.|Laporan .+ (Publikasi )?Bulanan$|Aplikasi Pelaporan Online|Rutin$|"
    r"Nama Lembaga Jasa Keuangan|Posisi Laporan|(No\. )?POS-POS INDIVIDUAL$|"
    r"Pos-Pos Individual$|Tanggal Cetak)"
)
TITLE_ALIASES = {
    "PENDAPATAN/BEBAN NON OPERASIONAL": "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "PENDAPATAN (BEBAN) NON OPERASIONAL": "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "1. PENGHASILAN KOMPREHENSIF LAIN": "PENGHASILAN KOMPREHENSIF LAIN",
    "LAPORAN KOMITMEN DAN KONTINJEN": "LAPORAN KOMITMEN DAN KONTINJENSI",
    "LAPORAN KOMITMEN DAN KONTINJENSI": "LAPORAN KOMITMEN DAN KONTINJENSI",
}


def rank_of(mark, stack):
    if mark.isdigit():
        return 1
    if mark.isupper():
        return 0
    if len(mark) > 1:
        return 3
    if mark in "ivx" and stack:
        top_rank, top_mark = stack[-1]
        if top_rank == 3:
            return 3
        if top_rank == 2 and ord(mark) != ord(top_mark) + 1:
            return 3
    return 2


def normalize_title(line):
    text = re.sub(r"\s*/\s*", "/", line.strip())
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r" (PUBLIKASI )?BULANAN$", "", text, flags=re.IGNORECASE)
    return TITLE_ALIASES.get(text.upper(), text)


def number_lines(lines):
    result = []
    section = None
    stack = []
    for line in lines:
        line = CODE_PREFIX_RE.sub("", line.strip())
        if DATE_RE.match(line):
            continue
        title = normalize_title(line)
        if title in SECTION_TITLES:
            if title != section:
                section = title
                stack = []
            continue
        if PAGE_NOISE_RE.match(line):
            continue
        m = DOT_RE.match(line) or SPACE_RE.match(line)
        if m is None and line[:1].isupper():
            stack=[]
        if m is None or section is None:
            continue
        mark, rest = m.groups()
        if len(mark) == 1 and mark.isupper() and rest.isupper() and " " not in rest:
            continue
        if VALUE_ONLY_RE.match(rest):
            continue
        rank = rank_of(mark, stack)
        while stack and stack[-1][0] >= rank:
            stack.pop()
        stack.append((rank, mark))
        number = ".".join(item[1] for item in stack)
        result.append((section, number, rest))
    return result