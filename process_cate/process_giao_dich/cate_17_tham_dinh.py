from process_cate.utils import normalize, load_keywords, keyword_match_score

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_17_tham_dinh_gia.txt"
)

THAM_DINH_CONTEXT = [
    "phi",
    "nop",
    "dong",
    "thanh toan",
    "tt",
    "tham dinh",
    "hop dong",
    "hd",
    "ho so",
]

def _has_tham_dinh_context(text: str) -> bool:
    return any(k in text for k in THAM_DINH_CONTEXT)

def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)

    score, matched = keyword_match_score(text, KEYWORDS)

    # 🚫 loại nhầm "phi dinh gia" là tên người (Phi Dinh Giap, Phi Dinh Giang…)
    if "phi dinh gia" in matched and not _has_tham_dinh_context(text):
        return None

    if score >= 2:
        proba = min(1.0, 0.85 + 0.05 * score)
        return {
            "cate": "phi_tham_dinh",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_17_tham_dinh"
        }

    return None
