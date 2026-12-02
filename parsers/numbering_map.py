import bisect

KATEGORI_NERACA = {"Assets", "Liabilities", "Equity", "Financing"}


def assign_numbers(entries, items):
    starts = [item[2] for item in items]
    hasil = {}
    for alias, kategori, posisi in entries:
        if kategori not in KATEGORI_NERACA:
            continue
        k = bisect.bisect_right(starts, posisi) - 1
        if k < 0:
            continue
        bagian, nomor, start, _end = items[k]
        if posisi == start:
            hasil[alias] = (bagian, nomor)
    return hasil
