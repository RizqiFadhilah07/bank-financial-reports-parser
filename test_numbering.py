import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from numbering import number_lines


def test_nomor_induk_dan_sub_butir_bca():
    lines = [
        "ASET",
        "1. Kas 18.245.240",
        "13. Cadangan kerugian penurunan nilai aset keuangan -/- (31.198.035)",
        "a. Surat berharga yang dimiliki ( 547.866)",
        "b. Kredit yang diberikan dan pembiayaan syariah (30.292.280)",
        "14. Aset tidak berwujud 1 .431.379",
    ]
    hasil = number_lines(lines)
    assert[nomor for _, nomor, _ in hasil] == ["1", "13", "13.a", "13.b", "14"]
    assert{bagian for bagian, _ , _ in hasil} == {"ASET"}


def test_titik_hilang_bsn():
    lines = [
        "Per 31 Juli 2026",
        "31 Juli 2026",
        "ASET",
        "1 Kas 1 18.653",
        "8 Piutang 5 0.648.115",
        "a Piutang Murabahah 4 3.444.363",
        "b Piutang Istishna' 7 .179.688",
        "9 Pembiayaan Bagi Hasil 1 1.320.902",
        "a Mudharabah 2 .468",
        "dijual kembali (reverse repo) 11.409.485",
        "TOTAL ASET 8 1.064.361",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["1", "8", "8.a", "8.b", "9", "9.a"]


def test_laba_rugi_empat_tingkat_bsi():
    lines = [
        "No. POS-POS 31 Juli 2026",
        "PENDAPATAN DAN BEBAN OPERASIONAL",
        "A. Pendapatan dan Beban Operasional dari Penyaluran Dana",
        "1. Pendapatan dari penyaluran dana 17.743.709",
        "a. Pendapatan dari piutang 9.460.694",
        "i. Murabahah 8.072.006",
        "ii. Istishna -",
        "iii. Multijasa 9.639",
        "iv. Ujrah 1.379.049",
        "v. Lainnya -",
        "b. Pendapatan dari bagi hasil 6.665.601",
        "i. Mudharabah 87.894",
        "ii. Musyarakah 6.577.707",
        "iii. Lainnya -",
        "c. P endapatan Sewa 121.534",
        "d. Lainnya 1.495.880",
        "2. Bagi hasil untuk pemilik dana investasi -/- 5.180.583",
        "a. Non Profit Sharing 5.180.583",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == [
        "A", "A.1", "A.1.a",
        "A.1.a.i", "A.1.a.ii", "A.1.a.iii", "A.1.a.iv", "A.1.a.v",
        "A.1.b", "A.1.b.i", "A.1.b.ii", "A.1.b.iii",
        "A.1.c", "A.1.d", "A.2", "A.2.a",
    ]