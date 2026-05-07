from process_cate.utils import normalize, load_keywords, keyword_match_score

# ========================
# LOAD KEYWORDS
# ========================
KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_10_du_lich_tour.txt")

# ========================
# CONFIG
# ========================

STRONG_TRAVEL_BRANDS = [
    "traveloka", "agoda", "booking", "airbnb",
    "vntravel", "vietravel", "trip.com"
]

TRAVEL_COMPANY_HINTS = [
    "du lich", "travel", "tour"
]

STRONG_HINTS = [
    "travel", "tour", "du lich",
    "booking", "agoda", "airbnb",
    "nghi duong"
]

NEGATIVE_HINTS = [
    "hoc",
    "dao tao",
    "y te",
    "benh vien",
    "thue xe du lich",
    "phi tham gia",
    "ve may bay",
    "toan dv",
    "toan cn",
    "tien dau",
    "booking hd",
    "tien ve",
    "vien thong",
    "van chuyen",
    "tien huong dan",
    "vmb",
    "ve xe","mat bang",
    "du lich nhom",
    "quy du lich",
    "gop tien",
    "xe du lich", "tien xe", "tt xe", "xe 16c",
    "ngoai te", "ve mb", "tien xe",
    "cuoc xe",
    "phi xe",
    "thue xe",
    "tt xe",
    "ck xe",
    "tra xe", "hdv", "vetc", "hoi thao", "du thuyen", "don hang",
    "dich vu"
]

NON_TRAVEL_INTENTS = [
    "luong", "salary", "thuong",
    "rut", "rut tm", "rut tien",
    "nop", "nop tien",
    "chuyen noi bo", "noi bo",
    "topup", "nap tien",
    "hoan tien", "refund",
    "bhxh", "bao hiem",
    "thue", "nop thue",

    "tien hang", "hang hoa",
    "cong no",
    "invoice", "hop dong",

    "dien", "tien dien",
    "nuoc", "tien nuoc",
    "hoa hong", "no vay",
    "gop von", "hoan tour",
    "hoan ung", "tip",
    "mua xe", "vat tu", "bao duong",
    "may lanh", "thiet bi",
    "van hanh", "spa", "golf", "gala", "media", "team building",
    "hoan lai", "tra lai", "tam ung", "tien an", "an trua",
    "dong gop", "hotel payment"
]

GENERIC_TEXT = [
    "chuyen tien", "chuyen khoan", "ck", "unc"
]

TRAVEL_INTENT_KEYWORDS = [
    "booking", "dat phong", "khach san", "hotel",
    "tour", "dat tour", "lich trinh",
    "ve may bay", "flight",
    "resort", "villa", "homestay",
    "xe du lich",
    "dat coc", "coc",
    "agoda", "traveloka", "klook",
    "bk", "checkincode", "code",
    "supplier payment",
    "booking no",
    "pop supplier",
    "pay for booking",
]

OUTBOUND_HINTS = [
    "pay for", "payment for", "supplier",
    "chuyen tien", "ck", "unc",
    "tra tien", "thanh toan cho",
    "doi tac", "phi dich vu", "phi hdv"
]

# ========================
# UTIL
# ========================

def contains_any(text, keywords):
    return any(kw in text for kw in keywords)


def is_strong_travel_brand(ten_kh):
    if not ten_kh:
        return False
    return any(x in ten_kh for x in STRONG_TRAVEL_BRANDS)


def is_travel_company(ten_kh):
    if not ten_kh:
        return False
    return any(x in ten_kh for x in TRAVEL_COMPANY_HINTS)

def has_travel_intent(text):
    return contains_any(text, TRAVEL_INTENT_KEYWORDS)


# def is_code_like(text):
#     return (
#         len(text.split()) <= 5 or
#         "ma gd" in text or
#         "trace" in text or
#         "inv" in text
#     )
def is_code_like(text):
    tokens = text.split()

    has_code_pattern = any(x in text for x in [
        "ma gd", "ma giao dich", "trace", "inv", "ref"
    ])

    has_alphanumeric_code = any(
        any(c.isdigit() for c in t) and any(c.isalpha() for c in t)
        for t in tokens
    )

    return (
        has_code_pattern
        or has_alphanumeric_code
        or len(tokens) <= 6
    )
def is_generic_text(text):
    return contains_any(text, GENERIC_TEXT)


def is_amount_sensitive_case(text):
    return is_generic_text(text) or is_code_like(text)

# ========================
# MAIN PREDICT
# ========================

def predict(ft_content, ten_kh=None, amount=None):
    text = normalize(ft_content)
    ten_kh_norm = normalize(ten_kh)

    # 🔥 AMOUNT RULE (SMART)
    # ========================
    if is_travel_company(ten_kh_norm) and is_amount_sensitive_case(text):
        if amount is None or amount >= 0:
            return None
    # ========================
    # HARD FILTER
    # ========================
    if contains_any(text, NEGATIVE_HINTS):
        return None

    if contains_any(text, NON_TRAVEL_INTENTS):
        return None
    
    if "tham quang" in text:
        return None
    # 1. Tên người thường ngắn (2-4 từ)
    if "du lich" in ten_kh_norm and len(ten_kh_norm.split()) <= 4: 
        return None
    # loại trường học và truyền hình có tour
    if (
        all(x in ten_kh_norm for x in ["truong", "du lich"]) or
        any(x in ten_kh_norm for x in ["th cap", "truyen hinh", "truyen h inh", "coffee", "sbay", "vetc", "xd", "cdcs", "xay dung"])
    ):
        return None
    text = text.replace("ma gd acsp", "")
    if (
        "chuyen tien" in text
        and not any(c.isdigit() for c in text)   # không có số
        and len(text.split()) <= 5
        and not is_travel_company(ten_kh_norm)
    ):
        return None
    
    if "zalo" in text:
        if not (is_travel_company(ten_kh_norm) or is_strong_travel_brand(ten_kh_norm)):
            return None
    
    if "xe du lich" in text:
        return None
    
    if (
        ("di du lich" in text or "tham quan" in text)
        or ("tour" in text and not contains_any(text, NON_TRAVEL_INTENTS))
    ):
            return {
                "cate": "du_lich",
                "proba": 0.95,
                "matched_keywords": ["strong_travel_brand"],
                "source": "binh"
            }     
    # ========================
    # 🔥 3. TRAVEL COMPANY OVERRIDE (CODE-LIKE)
    # ========================
    if is_travel_company(ten_kh_norm):
        if (amount is not None and amount < 0) and is_code_like(text):
            return {
                "cate": "du_lich",
                "proba": 0.9,
                "matched_keywords": ["travel_company_code"],
                "source": "v5_override_company"
            }
    if "du lich" in text and is_code_like(text):
        return {
                "cate": "du_lich",
                "proba": 0.9,
                "matched_keywords": ["travel_company_code"],
                "source": "v5_override_company"
            }
    # ========================
    # 0. BASIC FILTER
    # ========================
    if not text or len(text) < 10:
        return None

    if "so du" in text or "sang mb" in text:
        return None

    if "du lich" in text and len(text.split()) > 3:
        return {
                "cate": "du_lich",
                "proba": 0.95,
                "matched_keywords": ["strong_travel_brand"],
                "source": "binh"
            }

    # ========================
    # 4. SHORT TEXT (SAFE HANDLE)
    # ========================
    if len(text.split()) < 3:
        if not (is_travel_company(ten_kh_norm) or is_strong_travel_brand(ten_kh_norm)):
            return None

    # ========================
    # 🔥 5. STRONG BRAND OVERRIDE
    # ========================
    if is_strong_travel_brand(ten_kh_norm):
        if not contains_any(text, OUTBOUND_HINTS + NON_TRAVEL_INTENTS):
            return {
                "cate": "du_lich",
                "proba": 0.95,
                "matched_keywords": ["strong_travel_brand"],
                "source": "v5_override_strong_brand"
            }


    # ========================
    # 6. SCORING
    # ========================
    score, matched = keyword_match_score(text, KEYWORDS)

    total_score = score
    all_matched = list(matched)

    # TEN_KH BOOST
    if ten_kh_norm:
        score_kh, matched_kh = keyword_match_score(ten_kh_norm, KEYWORDS)
        total_score += score_kh * 1.2
        all_matched += matched_kh

        if contains_any(ten_kh_norm, STRONG_HINTS):
            total_score += 1.0

        if is_travel_company(ten_kh_norm):
            total_score += 2.0

    # ========================
    # 7. TEXT SIGNAL
    # ========================
    if contains_any(text, STRONG_HINTS):
        total_score += 0.5

    if has_travel_intent(text):
        total_score += 1.5

    # ========================
    # 8. GENERIC HANDLE
    # ========================
    is_generic = contains_any(text, GENERIC_TEXT)

    if is_generic and not (is_travel_company(ten_kh_norm) or has_travel_intent(text) or score > 0):
        return None

    # ========================
    # 9. FINAL DECISION
    # ========================
    if is_travel_company(ten_kh_norm) and total_score >= 1.5:
        proba = min(1.0, 0.75 + 0.05 * total_score)

    elif total_score >= 2.5:
        proba = min(1.0, 0.7 + 0.05 * total_score)

    else:
        return None

    return {
        "cate": "du_lich",
        "proba": round(proba, 2),
        "used_ft_content": score > 0,
        "used_tenkhdoiung": bool(ten_kh),
        "matched_keywords": list(set(all_matched)),
        "source": "cate_10_du_lich_v5"
    }
 