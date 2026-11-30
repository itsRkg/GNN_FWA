"""Task 2: ICD master built from the simple-icd-10 package (WHO ICD-10).

Nothing is typed from memory: codes come from config/synthetic.yaml and every code, its ancestors
and all descriptions are checked and pulled from the package. An invalid code stops the run.

Output columns (D22):
  icd_chapter (roman numeral, e.g. XI) + icd_chapter_desc       [ASSUMPTION A20] real chapter format unknown
  icd_block   (innermost block, e.g. K55-K64) + icd_block_desc  [ASSUMPTION A20] innermost block when nested
  icd_level1  (3 chars, e.g. K60) + icd_level1_desc
  icd_level2  (4 chars, no dot, e.g. K603) + icd_level2_desc
plus the synthetic parameters (weight, base_amount, los_mean, proc, older) and chronic-family flags.
"""
import pandas as pd
import simple_icd_10 as icd


def _innermost_block(ancestors):
    # get_ancestors returns nearest first, e.g. ['C50', 'C50-C50', 'C00-C75', 'C00-C97', 'II']
    for a in ancestors:
        if icd.is_block(a):
            return a
    raise ValueError("no block among ancestors %s" % ancestors)


def build_icd_master(cfg):
    rows = []
    for spec in cfg["icd_codes"]:
        code = spec["code"]
        if not icd.is_valid_item(code) or not icd.is_subcategory(code):
            raise ValueError("ICD code %s is not a valid 4-character subcategory in simple-icd-10" % code)
        anc = icd.get_ancestors(code)
        level1 = anc[0]
        block = _innermost_block(anc)
        chapter = [a for a in anc if icd.is_chapter(a)][0]
        level2 = icd.remove_dot(code)
        if len(level2) != 4 or len(level1) != 3:
            raise ValueError("D22 format violated for %s" % code)
        rows.append({
            "icd_chapter": chapter, "icd_chapter_desc": icd.get_description(chapter),
            "icd_block": block, "icd_block_desc": icd.get_description(block),
            "icd_level1": level1, "icd_level1_desc": icd.get_description(level1),
            "icd_level2": level2, "icd_level2_desc": icd.get_description(code),
            "weight": float(spec["weight"]), "base_amount": float(spec["base_amount"]),
            "los_mean": float(spec["los_mean"]), "proc": spec["proc"],
            "older": bool(spec.get("older", False)),
        })
    df = pd.DataFrame(rows)

    # chronic-family flag per code: which member indicator it relates to (or '')
    fam = cfg["chronic_families"]
    df["chronic_family"] = ""
    for indicator, rule in fam.items():
        mask = pd.Series(False, index=df.index)
        if "block" in rule:
            mask |= df["icd_block"] == rule["block"]
        if "level1" in rule:
            mask |= df["icd_level1"].isin(rule["level1"])
        df.loc[mask, "chronic_family"] = indicator
    if df["icd_level2"].duplicated().any():
        raise ValueError("duplicate ICD codes in config")
    return df
