from process_cate.utils import normalize, load_keywords, keyword_match_score

KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_11_quang_cao_online.txt")

def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.8 + 0.05 * score)
        return {
            "cate": "quang_cao_mkt",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_11_quang_cao"
        }
    return None
