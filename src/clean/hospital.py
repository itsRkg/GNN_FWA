"""Hospital key (D4): rohinicode -> hospital_code -> normalised name + pincode.

Simple entity resolution by co-occurrence: if a row has no rohinicode, but OTHER rows show that its
hospital_code (or its normalised name + pincode) belongs to a known rohinicode, the row gets that
rohinicode's key. Only when nothing links it do we fall back to a code-only or name-only key.

key_method tells how each row was keyed:
  rohini       rohinicode on the row
  via_code     rohinicode found through hospital_code
  via_name     rohinicode found through normalised name + pincode
  code_only    no rohinicode anywhere -> keyed on hospital_code
  name_only    keyed on normalised name + pincode (weakest)
"""
import pandas as pd

from src.clean.text import normalise_hospital_name


def _mode_map(df, src, dst):
    d = df[(df[src] != "") & (df[dst] != "")]
    if d.empty:
        return {}
    return d.groupby(src)[dst].agg(lambda x: x.value_counts().index[0]).to_dict()


def assign_hospital_keys(claims):
    """Return a DataFrame (index aligned with claims) with hospital_key, hospital_key_method, hospital_name_norm."""
    c = pd.DataFrame({
        "roh": claims["rohinicode"].fillna("").astype(str).str.strip().str.upper(),
        "code": claims["hospital_code"].fillna("").astype(str).str.strip().str.upper(),
        "name": claims["hospital_name"].map(normalise_hospital_name),
        "pin": claims["hospital_pincode"].fillna("").astype(str).str.strip(),
    })
    c["name_pin"] = c["name"] + "|" + c["pin"]
    code2roh = _mode_map(c, "code", "roh")
    name2roh = _mode_map(c[c["pin"] != ""], "name_pin", "roh")
    keys, methods = [], []
    for roh, code, name_pin in zip(c["roh"], c["code"], c["name_pin"]):
        if roh:
            k, m = roh, "rohini"
        elif code in code2roh:
            k, m = code2roh[code], "via_code"
        elif name_pin in name2roh:
            k, m = name2roh[name_pin], "via_name"
        elif code:
            k, m = "CODE:" + code, "code_only"
        else:
            k, m = "NAME:" + name_pin, "name_only"
        keys.append(k)
        methods.append(m)
    return pd.DataFrame({"hospital_key": keys, "hospital_key_method": methods,
                         "hospital_name_norm": c["name"]}, index=claims.index)
