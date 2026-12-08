"""Rule-of-thumb confirmation estimator (same logic as the web app).

NOT trained on railway data. Replace `estimate` with a calibrated model once
enough outcomes exist; keep this as the cold-start fallback.
"""
import math
import re

CLASS_SCALE = {"SL": 38, "3A": 22, "3E": 20, "2A": 12, "1A": 7, "CC": 14}
QUOTA_MULT = {"GNWL": 1.0, "PQWL": 0.6, "RLWL": 0.5, "TQWL": 0.4}
TYPE_MULT = {"rajdhani": 0.8, "shatabdi": 0.8, "superfast": 1.0, "mail": 1.1, "other": 1.1}
DEMAND_MULT = {"high": 0.7, "normal": 1.0, "low": 1.3}


def detect_type(text: str) -> str:
    s = (text or "").lower()
    m = re.search(r"\b(\d{5})\b", s)
    n = m.group(1) if m else ""
    if re.search(r"rajdhani|duronto", s):
        return "rajdhani"
    if re.search(r"shatabdi|vande|tejas", s):
        return "shatabdi"
    if re.search(r"superfast|humsafar|garib", s):
        return "superfast"
    if re.search(r"express|mail", s):
        return "mail"
    if n:
        p = n[:2]
        if p == "20":
            return "shatabdi"
        if p in ("12", "22"):
            return "superfast"
        if re.match(r"^(1[13-9]|0|5)", n):
            return "mail"
    return "other"


def _prob(cls, quota, ttype, demand, pos, days, peak, m):
    if pos <= 0:
        return 1.0
    if quota == "RAC":
        return max(0.5, min(0.98, 0.98 - 0.012 * pos + (m - 1) * 0.1))
    d = max(0, min(60, days))
    s = (CLASS_SCALE[cls] * TYPE_MULT[ttype] * QUOTA_MULT[quota] * DEMAND_MULT[demand]
         * (0.6 if peak else 1.0) * (0.7 + 0.3 * d / 60) * m)
    x = max(-50.0, min(50.0, (pos - s) / (s * 0.35)))
    return 1 / (1 + math.exp(x))


def label(p: float) -> str:
    return "likely" if p >= 0.7 else "uncertain" if p >= 0.35 else "unlikely"


def estimate(cls, quota, ttype, pos, days, demand="normal", peak=False) -> dict:
    p = _prob(cls, quota, ttype, demand, pos, days, peak, 1.0)
    lo = _prob(cls, quota, ttype, demand, pos, days, peak, 0.75)
    hi = _prob(cls, quota, ttype, demand, pos, days, peak, 1.25)
    return {"p": round(p, 3), "lo": round(lo, 3), "hi": round(hi, 3), "label": label(p)}
