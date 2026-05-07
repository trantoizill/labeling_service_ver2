from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_16_marketing.txt"
)

def predict(ten_kh):
    text = normalize(ten_kh)

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 1:
        proba = min(1.0, 0.75 + 0.1 * score)
        return {
            "cate": "quang_cao",
            "proba": round(proba, 2),
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "cate_16_quang_cao"
        }
    return None
