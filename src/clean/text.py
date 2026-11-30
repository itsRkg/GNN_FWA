"""Name normalisation (D14, bible §8) and hospital-name normalisation (D4)."""
import re


def normalise_name(s):
    """Person names: strip + upper-case + collapse spaces. '' for missing."""
    if s is None or (isinstance(s, float) and s != s):
        return ""
    return re.sub(r"\s+", " ", str(s)).strip().upper()


_HOSP_RULES = [
    (r"[.,]", " "),                                        # punctuation
    (r"\bPRIVATE LIMITED\b|\bPVT\s+LTD\b|\bLTD\b", " "),   # company suffixes
    (r"\bHOSP\b", "HOSPITAL"),                              # abbreviation
    (r"\bMULTI\s+SPECIALITY\b", "MULTISPECIALITY"),
    (r"\bSUPER\s+SPECIALITY\b", "SUPERSPECIALITY"),
]


def normalise_hospital_name(s):
    """Hospital names: normalise_name + generic spelling rules (punctuation, Pvt Ltd, Hosp., Multi Speciality)."""
    out = normalise_name(s)
    for pat, rep in _HOSP_RULES:
        out = re.sub(pat, rep, out)
    return re.sub(r"\s+", " ", out).strip()
