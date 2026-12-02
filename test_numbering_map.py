import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from numbering_map import assign_numbers

# butir: (bagian, nomor, start, end) di teks gabungan, urut menurut start
ITEMS = [
    ("LIABILITAS", "1.a", 100, 115),
    ("LIABILITAS", "2.a", 200, 215),
    ("ASET", "9.c", 300, 309),
    ("ASET", "15", 400, 440),
]


def test_posisi_tepat_dapat_nomor():
    hasil = assign_numbers([("giro", "Liabilities", 200)], ITEMS)
    assert hasil == {"giro": ("LIABILITAS", "2.a")}


def test_label_di_dalam_butir_tanpa_nomor():
    # seperti a21 di BTPN Oktober: label 'lainnya' ada di ekor 'Piutang lainnya'
    hasil = assign_numbers([("other_profit_sharing_financing", "Financing", 305)], ITEMS)
    assert hasil == {}


def test_baris_setelah_butir_tanpa_nomor():
    # seperti 'Termin istishna' di bawah ASET 15: di luar [start, end) butir
    hasil = assign_numbers([("istishna_progress_billing", "Financing", 450)], ITEMS)
    assert hasil == {}


def test_kategori_laba_rugi_tanpa_nomor_walau_tepat():
    # seperti a97 di BTPN Oktober: mendarat tepat di ASET 9.c, tetapi kategorinya laba rugi
    hasil = assign_numbers([("other_receivable_income", "Operating Income", 300)], ITEMS)
    assert hasil == {}


def test_kategori_tidak_dicocokkan_ke_bagian():
    # seperti minority_interest: kategori Equity, butir LIABILITAS 14, tetap bernomor
    items = ITEMS + [("LIABILITAS", "14", 500, 540)]
    hasil = assign_numbers([("minority_interest", "Equity", 500)], items)
    assert hasil == {"minority_interest": ("LIABILITAS", "14")}


def test_sebelum_butir_pertama_tanpa_nomor():
    assert assign_numbers([("x", "Assets", 10)], ITEMS) == {}