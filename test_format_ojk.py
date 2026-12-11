import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from extractor import extract_metrics #type: ignore
from main import add_term_variants #type: ignore
from number_utils import get_sign_type #type: ignore


def _extract(text, base_lookup, bank_name):
    lookup = add_term_variants(base_lookup, bank_name)
    return {alias: value for _, alias, value, _ in extract_metrics(text, lookup, bank_name)}


def test_syariah_neraca_format_ojk_okt():
    text = (
        "8. Piutang ... e. Piutang sewa 100 f. Piutang lainnya 999 "
        "9. Pembiayaan bagi hasil a. Mudarabah 500 c. Lainnya 300 "
        "13. Ijarah 4.263 ... 2. Dana Simpanan Mudarabah 10.613.063 ... "
        "DANA INVESTASI 13. Akad Mudarabah 111 14. Akad Lainnya 222 "
        "TOTAL DANA INVESTASI 1.234.567 ... "
        "TOTAL LIABILITAS, DANA INVESTASI, DAN EKUITAS 15.877.868"
    )
    base_lookup = [
        ("TOTAL LIABILITAS DAN EKUITAS", "total_liabilities_and_equity", 50),
        ("Dana investasi non profit sharing", "non_profit_sharing_invetment_funds", 40),
        ("Dana investasi profit sharing", "profit_sharing_investment_funds", 45),
        ("Pembiayaan sewa", "lease_financing", 20),
        ("Piutang sewa", "lease_receivables", 15),
        ("Mudharabah", "mudharabah_financing", 18),
        ("Lainnya", "other_profit_sharing_financing", 19),
    ]
    res = _extract(text, base_lookup, "Bank Mega Syariah")
    assert res.get("lease_financing") == 4263
    assert res.get("mudharabah_financing") == 500
    assert res.get("other_profit_sharing_financing") == 300
    assert res.get("non_profit_sharing_invetment_funds") == 10613063
    assert res.get("profit_sharing_investment_funds") == 1234567
    assert res.get("total_liabilities_and_equity") == 15877868


def test_syariah_laba_rugi_format_ojk_okt():
    text = (
        "DANA INVESTASI 13. Akad Mudarabah 111 TOTAL DANA INVESTASI 1.234.567 ... "
        "Pendapatan bagi hasil a. Mudarabah 777 ... "
        "Pendapatan bank selaku mudharib dalam mudarabah muqayyadah 250 ... "
        "2. Bagi Hasil untuk Simpanan Mudarabah, Surat Berharga, Pembiayaan, dan Dana Investasi -/- 500 "
        "a. Simpanan Mudarabah, Surat Berharga, dan Pembiayaan 400 "
        "b. Dana Investasi 100"
    )
    base_lookup = [
        ("Pendapatan bank selaku mudharib dalam mudharabah muqayyadah", "mudharabah_muqayyadah_income", 62),
        ("Bagi Hasil untuk pemilik dana investasi", "profit_distribution_to_investment_fund_owners", 70),
        ("Non Profit Sharing", "non_profit_sharing_distribution", 71),
        ("Profit Sharing", "profit_sharing_distribution", 72),
        ("Mudharabah", "mudharabah_income", 60),
    ]
    res = _extract(text, base_lookup, "BTPN Syariah")
    assert res.get("mudharabah_income") == 777
    assert res.get("mudharabah_muqayyadah_income") == 250
    assert res.get("profit_distribution_to_investment_fund_owners") == 500
    assert res.get("non_profit_sharing_distribution") == 400
    assert res.get("profit_sharing_distribution") == 100


def test_syariah_distribusi_bagi_hasil_tanpa_untuk_dan_koma():
    text = (
        "2. Bagi Hasil Simpanan Mudarabah, Surat Berharga, Pembiayaan dan Dana Investasi -/- 500 "
        "a. Simpanan Mudarabah, Surat Berharga dan Pembiayaan 400 "
        "b. Dana Investasi 100"
    )
    base_lookup = [
        ("Bagi Hasil untuk pemilik dana investasi", "profit_distribution_to_investment_fund_owners", 70),
        ("Non Profit Sharing", "non_profit_sharing_distribution", 71),
        ("Profit Sharing", "profit_sharing_distribution", 72),
    ]
    res = _extract(text, base_lookup, "Aladin")
    assert res.get("profit_distribution_to_investment_fund_owners") == 500
    assert res.get("non_profit_sharing_distribution") == 400
    assert res.get("profit_sharing_distribution") == 100


def test_konvensional_cadangan_umum_dan_tujuan():
    text = (
        "13. Cadangan kerugian penurunan nilai aset keuangan -/- (31.198.035) ... "
        "19. Cadangan 4.268.903 a. Umum 4.268.903 b. Tujuan -"
    )
    base_lookup = [
        ("Cadangan umum", "general_reserves", 41),
        ("Cadangan tujuan", "appropriated_reserves", 42),
    ]
    res = _extract(text, base_lookup, "BCA")
    assert res.get("general_reserves") == 4268903
    assert "appropriated_reserves" in res
    assert res["appropriated_reserves"] is None


def test_konvensional_cadangan_tanpa_spasi_mandiri():
    text = "19.Cadangan 2.333.333 a.Umum 2.333.333 b.Tujuan -"
    base_lookup = [
        ("Cadangan umum", "general_reserves", 41),
        ("Cadangan tujuan", "appropriated_reserves", 42),
    ]
    res = _extract(text, base_lookup, "Mandiri")
    assert res.get("general_reserves") == 2333333
    assert "appropriated_reserves" in res
    assert res["appropriated_reserves"] is None


def test_konvensional_bunga_imbal_hasil_dan_operasional_selain_bunga():
    text = (
        "Pendapatan (Beban) Bunga / Imbal Hasil Bersih 61.199.751 ... "
        "Pendapatan (Beban) Operasional Selain Bunga Bersih (6.005.504)"
    )
    base_lookup = [
        ("Pendapatan (Beban) Operasional Lainnya Bersih", "net_other_operating_income", 85),
        ("Pendapatan (Beban) Bunga Bersih", "net_interest_income", 65),
    ]
    res = _extract(text, base_lookup, "BCA")
    assert res.get("net_interest_income") == 61199751
    assert res.get("net_other_operating_income") == 6005504


def test_konvensional_cimb_sep_labels():
    text = (
        "14. Aset takberwujud 5,452,229 "
        "Akumulasi amortisasi aset takberwujud -/- (3,476,074) "
        "b. Agunan yang diambil alih 1,688 ... "
        "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) (1,620,292)"
    )
    base_lookup = [
        ("(Beban) pemulihan kerugian penurunan nilai aset keuangan (impairment)", "impairment_loss_recovery", 80),
        ("Akumulasi amortisasi aset tidak berwujud", "accumulated_amortization_intangible_assets", 25),
        ("Aset yang diambil alih", "foreclosed_collateral", 28),
        ("Aset tidak berwujud", "intangible_assets", 24),
    ]
    res = _extract(text, base_lookup, "CIMB Niaga")
    assert res.get("intangible_assets") == 5452229
    assert res.get("accumulated_amortization_intangible_assets") == 3476074
    assert res.get("foreclosed_collateral") == 1688
    assert res.get("impairment_loss_recovery") == 1620292


def test_mandiri_okt_toottal_liabilitas():
    text = "TOOTTAL LIABILITAS 2.155.423.802"
    base_lookup = [("TOTAL LIABILITAS", "total_liabilities", 35)]
    res = _extract(text, base_lookup, "Mandiri")
    assert res.get("total_liabilities") == 2155423802


def test_non_operasional_terpisah_sign_type():
    assert get_sign_type("non_operating_income", "Pendapatan non operasional", "Pendapatan non operasional 159.988", "BCA") == "+"
    assert get_sign_type("non_operating_expense", "Beban non operasional", "Beban non operasional 602.996", "BCA") == "-"
    assert get_sign_type("non_operating_expense", "Beban non operasional", "Beban non operasional (19.807)", "Bank Mega") == "-"


def test_uob_okt_spot_derivatif_forward():
    text = "4 Keuntungan (kerugian) dari transaksi spot dan derivatif/forward (realised) (297,288)"
    base_lookup = [
        ("Keuntungan (kerugian) dari transaksi spot dan derivatif (realised)", "spot_derivative_realized_gain_loss", 75),
    ]
    res = _extract(text, base_lookup, "UOB")
    assert res.get("spot_derivative_realized_gain_loss") == 297288
