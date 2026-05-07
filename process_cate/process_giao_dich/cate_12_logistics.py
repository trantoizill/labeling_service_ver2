from process_cate.utils import normalize, load_keywords, keyword_match_score

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_12_logistics.txt"
)

LOGISTICS_CONTEXT = [
    "phi",
    "cuoc",
    "van chuyen",
    "giao hang",
    "ship",
    "logistics",
    "don hang",
    "hd",
]

def _has_logistics_context(text: str) -> bool:
    return any(k in text for k in LOGISTICS_CONTEXT)

def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)

    score, matched = keyword_match_score(text, KEYWORDS)

    # 🚫 loại nhầm "phi van chuyen" là tên người (Phi Van, Phi Van Chuyen)
    if "phi van chuyen" in matched and not _has_logistics_context(text):
        return None

    if score >= 2:
        proba = min(1.0, 0.75 + 0.05 * score)
        return {
            "cate": "logistics",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_12_logistics"
        }

    return None
