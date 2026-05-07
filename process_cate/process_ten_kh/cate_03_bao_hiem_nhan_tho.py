from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name, contains_any
import re

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_03_bao_hiem_nhan_tho.txt"
)

def contains_whole_word(text: str, words):
    for w in words:
        if re.search(rf"\b{re.escape(w)}\b", text):
            return True
    return False

NEGATIVE_KEYWORDS = [
    "phi nhan tho",
    "pnt",
    "pai",
    "hci",
    "tcgi",
    "bao hiem xe",
    "bao hiem tai san",
    "bao hiem suc khoe",
    "bao hiem du lich",
    "bao hiem hang hoa",
    "bao hiem trach nhiem"
]
LIFE_HARD_NEGATIVE = [
    "truong",
    "mam non",
    "tieu hoc",
    "thcs",
    "tap hoa",
    "banh my",
    "du lich",
    "quy dau tu"
]
LIFE_ENTITY_NEGATIVE = [
    # công đoàn / tổ chức nội bộ
    "cong doan",
    "bch",
    "cdcs",
    "chi doan",
    "doan thanh nien",

    # cửa hàng / điểm bán
    "cua hang",
    "shop",
    "tap hoa",
    "dai ly",
    "diem thu",
    "diem ban",

    # ví / trung gian thanh toán
    "momo",
    "zalopay",
    "vnpay",
    "payoo",

]


def predict(ten_kh):

    if is_person_name(ten_kh):
        # print("person")
        return None

    text = normalize(ten_kh)
    # 🚫 entity sai loại (công đoàn / shop / ví)
    if contains_any(text, LIFE_ENTITY_NEGATIVE):
        # print("no")
        return None
    # 🚫 hard negative
    if contains_any(text, LIFE_HARD_NEGATIVE):
        # print("loai")
        return None

    # -----------------------------
    # 1️⃣ HARD NEGATIVE (phi nhân thọ)
    # -----------------------------
    for neg in NEGATIVE_KEYWORDS:
        if neg in text:
            # print("1")
            return None

    LIFE_CORE = [
        "bao hiem nhan tho",
        "nhan tho",
        "life insurance",
    ]

    LIFE_BRAND = [
        "manulife",
        "aia",
        "shinhan life",
        "prudential",
        "generali",
        "chubb life",
        "sun life",
        "hanwha life",
        "bidv metlife",
        "dai-ichi",
        "chubb vn",
        "mb ageas life"
    ]
    # ⭐ FIX: whole word only
    has_core = contains_whole_word(text, LIFE_CORE)
    has_brand = contains_whole_word(text, LIFE_BRAND)

    if not (has_core or has_brand):
        # print("2")
        return None

    # -----------------------------
    # 3️⃣ keyword score (tăng độ tin cậy)
    # -----------------------------
    score, matched = keyword_match_score(text, KEYWORDS)

    proba = min(1.0, 0.85 + 0.05 * score)
    # print("3")

    return {
        "cate": "bao_hiem_nhan_tho",
        "proba": round(proba, 2),
        "used_tenkhdoiung": True,
        "used_ft_content": False,
        "matched_keywords": matched,
        "source": "cate_03_bao_hiem_nhan_tho_v2_life_required"
    }

