"""ICD format checks (D22): level2 = 4 chars no dot (K603), level1 = 3 chars (K60), block = K55-K64."""
ICD_PATTERNS = {
    "icd_level2": r"[A-Z]\d{3}",
    "icd_level1": r"[A-Z]\d{2}",
    "icd_block": r"[A-Z]\d{2}-[A-Z]\d{2}",
    "icd_chapter": r"[IVXL]+",          # A20: roman numeral
}


def check_icd_format(df):
    """Return {column: number of non-empty values that break the D22 pattern}."""
    out = {}
    for col, pat in ICD_PATTERNS.items():
        s = df[col].fillna("").astype(str).str.strip()
        s = s[s != ""]
        out[col] = int((~s.str.fullmatch(pat)).sum())
    lvl = df[(df["icd_level2"] != "") & (df["icd_level1"] != "")]
    out["level2_not_under_level1"] = int((lvl["icd_level2"].str[:3] != lvl["icd_level1"]).sum())
    return out
