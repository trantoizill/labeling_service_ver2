from process_cate.utils import normalize, load_keywords, keyword_match_score

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_18_phi_chung_cu.txt"
)

CHUNG_CU_CONTEXT = [
    "chung cu",
    "can ho",
    "toa nha",
    "bqt",
    "ban quan tri",
    "phi chung cu",
    "phi dich vu chung cu",
]

def _has_chung_cu_context(text: str) -> bool:
    return any(k in text for k in CHUNG_CU_CONTEXT)

def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)

    score, matched = keyword_match_score(text, KEYWORDS)

    # 🚫 "thanh toan phi dich vu" nhưng KHÔNG liên quan chung cư
    if "thanh toan phi dich vu" in matched and not _has_chung_cu_context(text):
        return None

    if score >= 2:
        proba = min(1.0, 0.8 + 0.05 * score)
        return {
            "cate": "phi_chung_cu",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_18_chung_cu"
        }

    return None
