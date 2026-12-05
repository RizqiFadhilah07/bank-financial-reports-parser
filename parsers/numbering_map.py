import bisect
from contextlib import contextmanager

KATEGORI_NERACA = {"Assets", "Liabilities", "Equity", "Financing"}
BAGIAN_NERACA = {"ASET", "LIABILITAS", "EKUITAS", "DANA INVESTASI"}
KATEGORI_LABA_RUGI = {
    "Operating Income",
    "Operating Expense",
    "Non Operating Income & Expense",
    "Profit or Loss",
    "Other Comprehensive Income",
    "Profit Distribution",
}
BAGIAN_LABA_RUGI = {
    "PENDAPATAN DAN BEBAN OPERASIONAL",
    "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "PENGHASILAN KOMPREHENSIF LAIN",
}
BAGIAN_KOMITMEN = {"LAPORAN KOMITMEN DAN KONTINJENSI"}

BAGIAN_PER_KATEGORI = {
    **{k: BAGIAN_NERACA for k in KATEGORI_NERACA},
    **{k: BAGIAN_LABA_RUGI for k in KATEGORI_LABA_RUGI},
    "Commitments & Contingencies": BAGIAN_KOMITMEN,
}


def assign_numbers(entries, items):
    starts = [item[2] for item in items]
    hasil = {}
    for alias, kategori, posisi in entries:
        bagian_formal = BAGIAN_PER_KATEGORI.get(kategori)
        if bagian_formal is None:
            continue
        k = bisect.bisect_right(starts, posisi) - 1
        if k < 0:
            continue
        bagian, nomor, start, _end = items[k]
        if posisi == start and bagian in bagian_formal:
            hasil[alias] = (bagian, nomor)
    return hasil


@contextmanager
def record_blank_out(modul):
    asli = modul.blank_out
    calls = []

    def recorder(text, start, end):
        calls.append((start, end))
        return asli(text, start, end)

    modul.blank_out = recorder
    try:
        yield calls
    finally:
        modul.blank_out = asli


def item_positions(numbered, text, bersihkan):
    items = []
    cursor = 0
    for bagian, nomor, rest in numbered:
        r = bersihkan(rest)
        if not r:
            continue
        p = text.find(r, cursor)
        if p < 0:
            continue
        items.append((bagian, nomor, p, p + len(r)))
        cursor = p + len(r)
    return items


def compute_numbers(modul, text, lookup, bank_name, cat, numbered, bersihkan):
    with record_blank_out(modul) as calls:
        results = modul.extract_metrics(text, lookup, bank_name)

    non_fb = [r for r in results if not r[3].startswith("[fallback")]
    if len(non_fb) != len(calls):
        return None

    posmap = {r[1]: calls[i] for i, r in enumerate(non_fb)}
    items = item_positions(numbered, text, bersihkan)
    entries = [
        (alias, cat[alias], start)
        for alias, (start, _end) in posmap.items()
        if alias in cat
    ]
    return assign_numbers(entries, items)


def build_nomor_json(hasil):
    out = {}
    for bank, periode, numbers in hasil:
        if numbers is None:
            continue
        out.setdefault(bank, {})[periode.isoformat()] = {
            alias: {"bagian": bagian, "nomor": nomor}
            for alias, (bagian, nomor) in numbers.items()
        }
    return out
