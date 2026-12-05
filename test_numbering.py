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

def test_header_tanggal_tidak_jadi_butir():
    lines = [
        "ASET",
        "1. Kas 18.245.240",
        "31 Okt 2026",
        "2. Penempatan pada Bank Indonesia 67.726.743",
        "31 Oktober 2026",
        "3. Penempatan pada bank lain 40.508.208",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["1", "2", "3"]


def test_romawi_kapital_komitmen_bca():
    lines = [
        "LAPORAN KOMITMEN DAN KONTINJENSI",
        "I. TAGIHAN KOMITMEN",
        "1. Fasilitas pinjaman/pembiayaan yang belum ditarik -",
        "II. KEWAJIBAN KOMITMEN",
        "1. Fasilitas kredit/pembiayaan yang belum ditarik",
        "a. Committed 348.732.640",
        "b. Uncommitted 83.813.335",
        "2. Irrevocable L/C yang masih berjalan 14.241.761",
        "III. TAGIHAN KONTINJENSI",
        "1. Garansi yang diterima 120.341",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == [
        "I", "I.1", "II", "II.1", "II.1.a", "II.1.b", "II.2", "III", "III.1",
    ]


def test_induk_tanpa_nomor_pajak_bca():
    lines = [
        "PENDAPATAN DAN BEBAN NON OPERASIONAL",
        "1. Keuntungan (kerugian) penjualan aset tetap dan inventaris (4.168)",
        "2. Pendapatan non operasional 159.988",
        "3. Beban non operasional 602.996",
        "LABA (RUGI) NON OPERASIONAL ( 447.176)",
        "LABA (RUGI) PERIODE BERJALAN SEBELUM PAJAK 61.622.602",
        "Pajak Penghasilan 11.243.302",
        "a. Taksiran pajak periode berjalan 11.444.772",
        "b. Pendapatan (beban) pajak tangguhan 201.470",
        "LABA (RUGI) BERSIH PERIODE BERJALAN 50.379.300",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["1", "2", "3", "a", "b"]



def test_romawi_kecil_dan_kapital_tanpa_titik_bsn():
    lines = [
        "PENDAPATAN DAN BEBAN OPERASIONAL",
        "A Pendapatan dan Beban Operasional dari Penyaluaran Dana",
        "1 Pendapatan dari Penyaluran Dana 2 .767.167",
        "a Pendapatan dari Piutang 1 .948.974",
        "i Murabahah 1 .639.589",
        "ii Istishna' 3 08.153",
        "iii Multijasa 1 .232",
        "iv Ujrah -",
        "v Lainnya -",
        "b Pendapatan dari Bagi Hasil 3 98.775",
        "B Pendapatan dan Beban Operasional Selain dari Penyaluran Dana",
        "1 Keuntungan/kerugian dari peningkatan/penurunan nilai wajar aset keuangan 21.28",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == [
        "A", "A.1", "A.1.a", "A.1.a.i", "A.1.a.ii", "A.1.a.iii",
        "A.1.a.iv", "A.1.a.v", "A.1.b", "B", "B.1",
    ]


def test_romawi_kapital_tanpa_titik_komitmen_bsn():
    lines = [
        "LAPORAN KOMITMEN DAN KONTINJENSI",
        "I TAGIHAN KOMITMEN -",
        "1 Fasilitas Pembiayaan yang Belum Ditarik -",
        "II KEWAJIBAN KOMITMEN 1 .100.994",
        "1 Fasilitas Pembiayaan yang Belum Ditarik 1 .100.994",
        "a Committed 1 .009.496",
        "III TAGIHAN KONTINJENSI 1 .487.550",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == [
        "I", "I.1", "II", "II.1", "II.1.a", "III",
    ]


def test_sisa_judul_halaman_bukan_butir():
    lines = [
        "EKUITAS",
        "19. Laba / rugi",
        "a. Tahun-tahun lalu 8 .110.221",
        "N",
        "N",
        "H TBK",
        "PENDAPATAN DAN BEBAN OPERASIONAL",
        "A Pendapatan dan Beban Operasional dari Penyaluran Dana",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["19", "19.a", "A"]


def test_judul_non_operasional_variasi_garis_miring():
    for judul in [
        "PENDAPATAN/BEBAN NON OPERASIONAL",
        "PENDAPATAN/ BEBAN NON OPERASIONAL",
    ]:
        lines = [
            "PENDAPATAN DAN BEBAN OPERASIONAL",
            "A Pendapatan dan Beban Operasional dari Penyaluran Dana",
            judul,
            "1 Keuntungan/kerugian penjualan aset tetap dan inventaris 3 4",
            "2 Pendapatan/beban non operasional lainnya ( 15.573)",
        ]
        hasil = number_lines(lines)
        assert [(b, n) for b, n, _ in hasil] == [
            ("PENDAPATAN DAN BEBAN OPERASIONAL", "A"),
            ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "1"),
            ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "2"),
        ]


def test_judul_komitmen_variasi_bulanan_dan_kontinjen():
    for judul in [
        "LAPORAN KOMITMEN DAN KONTINJEN BULANAN",
        "LAPORAN KOMITMEN DAN KONTINJENSI BULANAN",
    ]:
        lines = [
            judul,
            "I TAGIHAN KOMITMEN -",
            "1 Fasilitas Pembiayaan yang Belum Ditarik -",
        ]
        hasil = number_lines(lines)
        assert [(b, n) for b, n, _ in hasil] == [
            ("LAPORAN KOMITMEN DAN KONTINJENSI", "I"),
            ("LAPORAN KOMITMEN DAN KONTINJENSI", "I.1"),
        ]


def test_judul_komitmen_publikasi_bulanan_mega_syariah():
    lines = [
        "LAPORAN KOMITMEN DAN KONTINJENSI PUBLIKASI BULANAN",
        "I TAGIHAN KOMITMEN 662.831",
        "1 Fasilitas pembiayaan yang belum ditarik -",
    ]
    hasil = number_lines(lines)
    assert [(b, n) for b, n, _ in hasil] == [
        ("LAPORAN KOMITMEN DAN KONTINJENSI", "I"),
        ("LAPORAN KOMITMEN DAN KONTINJENSI", "I.1"),
    ]


def test_dana_investasi_bagian_sendiri_mega_syariah():
    lines = [
        "LIABILITAS",
        "12. Liabilitas lainnya 303.345",
        "13. Dana investasi profit sharing -",
        "TOTAL LIABILITAS 15.808.502",
        "DANA INVESTASI",
        "13 Akad Mudarabah -",
        "14 Akad Lainnya -",
    ]
    hasil = number_lines(lines)
    assert [(b, n) for b, n, _ in hasil] == [
        ("LIABILITAS", "12"),
        ("LIABILITAS", "13"),
        ("DANA INVESTASI", "13"),
        ("DANA INVESTASI", "14"),
    ]


def test_baris_nilai_saja_bukan_butir():
    lines = [
        "LAPORAN KOMITMEN DAN KONTINJENSI",
        "I. TAGIHAN KOMITMEN 662.831",
        "1. Fasilitas pembiayaan yang belum ditarik -",
        "2. Posisi valas yang akan diterima dari transaksi spot dan",
        "6 62.831",
        "forward",
        "3. Lainnya -",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["I", "I.1", "I.2", "I.3"]



def test_kaki_halaman_tidak_memutus_sub_butir_aladin():
    lines = [
        "LIABILITAS",
        "2. Dana investasi non profit sharing 10.886.168",
        "a. Giro 6.263",
        "Tanggal Cetak 13/02/2026 11.14.09 WIB Dicetak Oleh pengguna 2 dari 4",
        "Tabel 01. A",
        "Laporan Posisi Keuangan Publikasi Bulanan",
        "Aplikasi Pelaporan Online OJK (APOLO)",
        "Rutin",
        "Nama Lembaga Jasa Keuangan : PT Bank ALADIN SYARIAH Tbk",
        "Posisi Laporan : Januari 2026",
        "Pos-Pos Individual",
        "b. Tabungan 1.306.765",
        "c. Deposito 9.573.140",
        "3. Uang elektronik 0",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["2", "2.a", "2.b", "2.c", "3"]


def test_header_halaman_format_april_aladin():
    lines = [
        "LIABILITAS",
        "2. Dana investasi non profit sharing 10.932.755",
        "a. Giro 8.825",
        "Tanggal Cetak 19/05/2026 17.23.20 WIB Dicetak Oleh pengguna 2 dari 5",
        "Form 01. A",
        "Laporan Posisi Keuangan Bulanan",
        "Aplikasi Pelaporan Online OJK (APOLO)",
        "Rutin",
        "Nama Lembaga Jasa Keuangan : PT Bank ALADIN SYARIAH Tbk",
        "Posisi Laporan : April 2026",
        "No. POS-POS INDIVIDUAL",
        "b. Tabungan 1.656.955",
        "c. Deposito 9.266.975",
        "3. Uang elektronik 0",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["2", "2.a", "2.b", "2.c", "3"]


def test_awalan_kode_baris_cimb_dibuang():
    lines = [
        "ASET",
        "13. Cadangan kerugian penurunan nilai aset keuangan -/-",
        "22a a. Surat berharga yang dimiliki (2,595)",
        "22b b. Kredit yang diberikan dan pembiayaan syariah (3,852,042)",
        "22c c. Lainnya (7,354)",
        "14. Aset tidak berwujud 1,431,379",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["13", "13.a", "13.b", "13.c", "14"]
    assert hasil[1][2].startswith("Surat berharga")



def test_judul_non_operasional_dengan_kurung_konvensional():
    # BNI, Mandiri, CIMB Niaga, dst.: 'PENDAPATAN (BEBAN) NON OPERASIONAL'
    lines = [
        "PENDAPATAN DAN BEBAN OPERASIONAL",
        "A. Pendapatan dan Beban Bunga",
        "PENDAPATAN (BEBAN) NON OPERASIONAL",
        "1. Keuntungan (kerugian) penjualan aset tetap dan inventaris 2,625",
        "2. Pendapatan (beban) non operasional lainnya 35,227",
    ]
    hasil = number_lines(lines)
    assert [(b, n) for b, n, _ in hasil] == [
        ("PENDAPATAN DAN BEBAN OPERASIONAL", "A"),
        ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "1"),
        ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "2"),
    ]


def test_judul_oci_diawali_angka_bsi():
    # BSI: judul bagian tertulis '1. PENGHASILAN KOMPREHENSIF LAIN'
    lines = [
        "PENDAPATAN DAN BEBAN NON OPERASIONAL",
        "1. Keuntungan/kerugian penjualan aset tetap dan inventaris 435",
        "2. Pendapatan/beban non operasional lainnya (174.684)",
        "1. PENGHASILAN KOMPREHENSIF LAIN",
        "Pos-pos yang tidak akan direklasifikasi ke laba rugi 60.822",
        "a. Keuntungan yang berasal dari revaluasi aset tetap -",
        "b. Keuntungan/kerugian pengukuran kembali program pensiun 60.822",
        "2. Pos-pos yang akan direklasifikasi ke laba rugi (490.524)",
    ]
    hasil = number_lines(lines)
    assert [(b, n) for b, n, _ in hasil] == [
        ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "1"),
        ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "2"),
        ("PENGHASILAN KOMPREHENSIF LAIN", "a"),
        ("PENGHASILAN KOMPREHENSIF LAIN", "b"),
        ("PENGHASILAN KOMPREHENSIF LAIN", "2"),
    ]


def test_judul_komitmen_title_case_aladin():
    # Aladin: judul bagian Title Case; jangan dibuang sebagai judul halaman
    lines = [
        "PENGHASILAN KOMPREHENSIF LAIN",
        "c. Lainnya 0",
        "Laporan Komitmen dan Kontinjensi Bulanan",
        "I. TAGIHAN KOMITMEN 0",
        "1. Fasilitas pinjaman/pembiayaan yang belum ditarik 0",
    ]
    hasil = number_lines(lines)
    assert [(b, n) for b, n, _ in hasil] == [
        ("PENGHASILAN KOMPREHENSIF LAIN", "c"),
        ("LAPORAN KOMITMEN DAN KONTINJENSI", "I"),
        ("LAPORAN KOMITMEN DAN KONTINJENSI", "I.1"),
    ]


def test_judul_bagian_berulang_di_halaman_lanjutan_tidak_memutus_induk():
    # Aladin: judul bagian diulang di halaman berikutnya, sub-butir tetap milik induknya
    lines = [
        "Laporan Komitmen dan Kontinjensi Bulanan",
        "III. TAGIHAN KONTINJENSI 579",
        "1. Garansi yang diterima 0",
        "Laporan Komitmen dan Kontinjensi Bulanan",
        "2. Pendapatan bunga dalam penyelesaian 579",
        "a. Pendapatan murabahah 100",
    ]
    hasil = number_lines(lines)
    assert [nomor for _, nomor, _ in hasil] == ["III", "III.1", "III.2", "III.2.a"]
