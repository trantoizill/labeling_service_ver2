from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_15_be_thieu_nhi.txt"
)

def predict(ten_kh):
    text = normalize(ten_kh)

    # tránh nhầm shop cá nhân
    if is_person_name(text):
        return None

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 1:
        proba = min(1.0, 0.65 + 0.1 * score)
        return {
            "cate": "be_thieu_nhi",
            "proba": round(proba, 2),
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "cate_15_be_thieu_nhi"
        }
    return None
