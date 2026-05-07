from process_cate.utils import normalize, load_keywords, keyword_match_score

# keyword đầy đủ (bao gồm cả yếu)
KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_01_bao_hiem_xa_hoi.txt"
)

# keyword định danh mạnh (anchor)
STRONG_BHXH_KEYWORDS = [
    "bao hiem xa hoi",
    "bhxh",
    "bao hiem xh",
    "bh xh"
]

POST_OFFICE_KEYWORDS = [
    "buu dien",
    "bd tinh",
    "bdtt",
    "trung tam buu dien",
    "tct buu dien",
    "buu dien vn",
    "buu dien viet nam",
]

def _is_post_office(text: str) -> bool:
    return any(k in text for k in POST_OFFICE_KEYWORDS)

def _has_strong_bhxh(text: str) -> bool:
    return any(k in text for k in STRONG_BHXH_KEYWORDS)

def predict(ten_kh):
    text = normalize(ten_kh)

    # 🚫 loại trừ bưu điện (đơn vị thu hộ)
    if _is_post_office(text):
        return None

    # 🔒 MATCH MẠNH → GÁN CỨNG
    if _has_strong_bhxh(text):
        return {
            "cate": "bao_hiem_xa_hoi",
            "proba": 0.98,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": STRONG_BHXH_KEYWORDS,
            "source": "cate_01_bao_hiem_xa_hoi_strong"
        }

    # fallback: score-based (chặt hơn)
    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.75 + 0.1 * score)
        return {
            "cate": "bao_hiem_xa_hoi",
            "proba": round(proba, 2),
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "cate_01_bao_hiem_xa_hoi"
        }

    return None
