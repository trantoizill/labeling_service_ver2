from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_18_tham_dinh.txt"
)

def predict(ten_kh):
    text = normalize(ten_kh)

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 1:
        proba = min(1.0, 0.8 + 0.1 * score)
        return {
            "cate": "tham_dinh_tai_san",
            "proba": round(proba, 2),
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "cate_18_tham_dinh_tai_san"
        }
    return None
