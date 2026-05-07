from process_cate.utils import normalize, load_keywords, keyword_match_score

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_16_homestay_nghi_duong.txt"
)

STAY_CONTEXT = [
    "phong",
    "ks",
    "khach san",
    "homestay",
    "resort",
    "villa",
    "nghi duong",
    "booking",
    "dat phong",
]

def _has_stay_context(text: str) -> bool:
    return any(k in text for k in STAY_CONTEXT)

def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)

    score, matched = keyword_match_score(text, KEYWORDS)

    # 🚫 loại nhầm "tien phong" là tên người
    if "tien phong" in matched and not _has_stay_context(text):
        return None

    if score >= 2:
        proba = min(1.0, 0.75 + 0.05 * score)
        return {
            "cate": "homestay",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_16_homestay"
        }

    return None
