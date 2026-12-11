import re

# --- PDF ---
TWO_COLUMN_BANKS = {"BTPN Syariah"}
SPLIT_X = 391.5

SECTION_WINDOW = 400

SECTION_ANCHORED_METRICS = {
    "other_commitment_receivables": "TAGIHAN KOMITMEN",
    "other_commitment_obligations": "KEWAJIBAN KOMITMEN",
    "other_accrued_income": "Pendapatan dalam penyelesaian",
    "other_contingent_receivables": "TAGIHAN KONTINJENSI",
    "other_contingent_obligations": "KEWAJIBAN KONTINJENSI",
    "other_non_reclassifiable_oci": "Pos-pos yang tidak akan direklasifikasi ke laba rugi",
    "other_reclassifiable_oci": "Pos-pos yang akan direklasifikasi ke laba rugi",
    "other_additional_paid_in_capital": "Tambahan modal disetor",
    "other_fund_distribution_income": "Pendapatan Sewa",
    "other_profit_sharing_financing": "Pembiayaan bagi hasil",
    "mudharabah_financing": "Pembiayaan bagi hasil",
    "mudharabah_income": "Pendapatan bagi hasil",
}

LETTERED_SUBITEM_FALLBACK = {
    "revaluation_gain_fixed_assets": ("Pos-pos yang tidak akan direklasifikasi ke laba rugi", 1, True),
    "remeasurement_defined_benefit_gain_loss": ("Pos-pos yang tidak akan direklasifikasi ke laba rugi", 2, True),
    "foreign_currency_translation_gain_loss": ("Pos-pos yang akan direklasifikasi ke laba rugi", 1, True),
    "fair_value_oci_gain_loss": ("Pos-pos yang akan direklasifikasi ke laba rugi", 2, True),
    "current_tax_expense": ("Pajak penghasilan", 1, False),
}


PURE_HEADER_METRICS = {
    "BSI": {"income_tax"},
}

DEFER_TO_FALLBACK_IF_EMPTY = {"current_tax_expense"}

SECTION_HEADER_METRICS = {
    "commitment_receivables", "commitment_payables",
    "contingent_receivables", "contingent_payables",
}


NEGATIVE_ALIASES = {
    "interest_expense", "personnel_expense", "promotion_expense",
    "other_operating_expense", "impairment_loss_recovery", "operational_risk_loss",
    "wadiah_bonus_expense", "other_non_financial_asset_impairment",
    "unpaid_capital", "treasury_stock", "dividends_paid",
    "other_comprehensive_income_loss", "impairment_allowance",
    "held_securities_impairment", "loans_and_sharia_financing_impairment",
    "other_asset_impairment", "accumulated_amortization_intangible_assets",
    "accumulated_depreciation_fixed_assets", "current_tax_expense",
    "share_discount", "istishna_progress_billing", "income_tax",
    "profit_distribution_to_investment_fund_owners",
    "non_profit_sharing_distribution", "profit_sharing_distribution",
    "profit_distribution_to_investment_fund_owners",
    "non_profit_sharing_distribution", "profit_sharing_distribution",
    "non_operating_expense",
}


GLOBAL_TERM_VARIANTS = {
    # Bank Konvensional (format OJK Sep/Okt)
    "net_interest_income": [
        "Pendapatan (Beban) Bunga / Imbal Hasil Bersih",
    ],
    "net_other_operating_income": [
        "Pendapatan (Beban) Operasional Selain Bunga Bersih",
    ],
    "foreclosed_collateral": [
        "Agunan yang diambil alih",
    ],
    "intangible_assets": [
        "Aset takberwujud",
    ],
    "accumulated_amortization_intangible_assets": [
        "Akumulasi amortisasi aset takberwujud",
    ],
    "impairment_loss_recovery": [
        "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment)",
    ],
    "general_reserves": [
        "a. Umum",
    ],
    "appropriated_reserves": [
        "b. Tujuan",
    ],
    # Bank Syariah (format OJK Okt)
    "lease_financing": [
        "Ijarah",
    ],
    "mudharabah_financing": [
        "Mudarabah",
    ],
    "mudharabah_income": [
        "Mudarabah",
    ],
    "mudharabah_muqayyadah_income": [
        "Pendapatan bank selaku mudharib dalam mudarabah muqayyadah",
    ],
    "non_profit_sharing_invetment_funds": [
        "Dana Simpanan Mudarabah",
    ],
    "profit_sharing_investment_funds": [
        "TOTAL DANA INVESTASI",
    ],
    "total_liabilities_and_equity": [
        "TOTAL LIABILITAS, DANA INVESTASI, DAN EKUITAS",
    ],
    "profit_distribution_to_investment_fund_owners": [
        "Bagi Hasil untuk Simpanan Mudarabah, Surat Berharga, Pembiayaan, dan Dana Investasi",
        "Bagi Hasil untuk Simpanan Mudarabah, Surat Berharga, Pembiayaan dan Dana Investasi",
        "Bagi Hasil Simpanan Mudarabah, Surat Berharga, Pembiayaan, dan Dana Investasi",
        "Bagi Hasil Simpanan Mudarabah, Surat Berharga, Pembiayaan dan Dana Investasi",
    ],
    "non_profit_sharing_distribution": [
        "Simpanan Mudarabah, Surat Berharga, dan Pembiayaan",
        "Simpanan Mudarabah, Surat Berharga dan Pembiayaan",
    ],
    "profit_sharing_distribution": [
        "b. Dana Investasi",
    ],
}


TERM_VARIANTS = {
    "UOB": {
        "profit_before_tax": ["LABA (RUGI) PERIODE BERJALAN SEBELUM PAJAK"],
        "net_profit": ["LABA (RUGI) BERSIH PERIODE BERJALAN"],
        "other_comprehensive_income_after_tax": [
            "PENGHASILAN KOMPREHENSIF LAIN PERIODE BERJALAN SETELAH PAJAK"],
        "total_comprehensive_income": [
            "TOTAL LABA (RUGI) KOMPREHENSIF PERIODE BERJALAN"],
        "current_tax_expense": ["Taksiran pajak periode berjalan"],
        "spot_derivative_realized_gain_loss": [
            "Keuntungan (kerugian) dari transaksi spot dan derivatif/forward (realised)"],
    },
    "Mandiri": {
        "unused_credit_commitments": [
            "Fasilitas kredit/pembiayaan kepada nasabah yang belum ditarik"],
        "deferred_tax_income_expense": ["(Pendapatan) beban pajak tangguhan"],
        "total_liabilities": ["TOOTTAL LIABILITAS"],
    },
}

SIGN_FLIP_PATTERNS = {
    "Mandiri": {
        "deferred_tax_income_expense": re.compile(
            r"\(\s*Pendapatan\s*\)\s*beban", re.IGNORECASE),
        "operational_risk_loss": re.compile(
            r"-/-\s*\(\s*\d[\d.,]*\s*\)"),
    },
}

NUMBER_RE = re.compile(r"\(?-?\d[\d.,]*\)?")
NEG_RE = re.compile(r"\b(beban|rugi|kerugian|biaya)\b", re.IGNORECASE)
POS_RE = re.compile(r"\b(laba|keuntungan|pendapatan|penghasilan)\b", re.IGNORECASE)
PAREN_NUM_RE = re.compile(r"\(\s*\d[\d.,]*\s*\)")
RECOVERY_RE = re.compile(r"\bpemulihan\b", re.IGNORECASE)
DOUBLE_NEG_RE = re.compile(r"-/-\s*\(\s*\d[\d.,]*\s*\)")
PAREN_EXPENSE_BANKS = {"BTPN Syariah"}


# --- Numbering ---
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

TITLE_ALIASES = {
    "PENDAPATAN/BEBAN NON OPERASIONAL": "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "PENDAPATAN (BEBAN) NON OPERASIONAL": "PENDAPATAN DAN BEBAN NON OPERASIONAL",
    "1. PENGHASILAN KOMPREHENSIF LAIN": "PENGHASILAN KOMPREHENSIF LAIN",
    "LAPORAN KOMITMEN DAN KONTINJEN": "LAPORAN KOMITMEN DAN KONTINJENSI",
    "LAPORAN KOMITMEN DAN KONTINJENSI": "LAPORAN KOMITMEN DAN KONTINJENSI",
}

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