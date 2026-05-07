from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name
import re

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_09_logistics.txt"
)

# =========================
# 1️⃣ STRONG INDUSTRY SIGNAL
# =========================

STRONG_KEYWORDS = [
    "logistics",
    "logistic",
    "van tai",
    "van chuyen",
    "shipping",
    "giao nhan",
    "chuyen phat",
    "chuyen phat nhanh",
    "freight",
    "forwarder",
    "cargo",
    "hang hai",
    "tau bien",
    "container",
    "transportation",

    # thêm
    "kho van",
    "warehouse",
    "fulfillment",
    "fulfilment",
    "supply chain",
    "transport",
    "logistic service"
]


# =========================
# 2️⃣ WEAK SIGNAL (risky)
# =========================

WEAK_KEYWORDS = [
    "express",
    "delivery",
    "giao hang",
    "shipper",
    "shipping service",
    "van chuyen nhanh"
]


# =========================
# 3️⃣ LEGAL ENTITY SIGNAL
# =========================

LEGAL_ENTITY = [
    "cong ty",
    "cty",
    "ct",
    "tnhh",
    "co phan",
    "cp ",
    "ctcp",
    "ltd",
    "company",
    "chi nhanh",
    "mtv",
    "jsc",
    "inc",
    "limited"
]


# =========================
# 4️⃣ EXCLUDE F&B / RETAIL
# =========================

FNB_BLOCK = [
    "tea",
    "coffee",
    "tacos",
    "am thuc",
    "quan",
    "nha hang",
    "house",
    "restaurant",
    "espresso",
    "tra sua",

    # thêm
    "cafe",
    "milk tea",
    "bakery",
    "pizza",
    "food"
]
# loại bỏ ví điện tử
PAYMENT_BLOCK = [
    "momo",
    "zalopay",
    "airpay",
    "shopeepay",
    "vnpay"
]

SHOP_BLOCK = [
    "cua hang",
    "shop",
    "tap hoa",
    "ho kinh doanh"
]
# =========================
# 5️⃣ EXCLUDE E-COMMERCE
# =========================

ECOM_BLOCK = [
    "aliexpress",
    "dien tu",
    "thuong mai dien tu",
    "ecommerce"
]
OTHER_INDUSTRY_BLOCK = [
    "ngan hang",
    "tai chinh",
    "bao hiem",
    "xay dung",
    "benh vien",
    "hai san",
    "bat dong san",
    "thiet bi",
    "vat tu",
    
    # thêm
    "truong",
    "hoc vien",
    "academy",
    "university",
    "college"
    
]
CONTAINER_SIGNAL = [
    "container",
    "cont ",
    "cont.",
]
# BIG_LOGISTICS = [
#     "dhl",
#     "fedex",
#     "ups",
#     "maersk",
#     "cosco"
# ]

# =========================
# 6️⃣ HELPER FUNCTIONS
# =========================

def _has_any(text, keywords):
    return any(k in text for k in keywords)


def _is_valid_express_usage(text):
    """
    EXPRESS chỉ được chấp nhận nếu:
    - Có legal entity
    - Không thuộc F&B
    - Không thuộc ecommerce
    """
    if "express" not in text:
        return True

    if _has_any(text, FNB_BLOCK):
        return False

    if _has_any(text, ECOM_BLOCK):
        return False

    if not _has_any(text, LEGAL_ENTITY):
        return False

    return True

VIETNAMESE_LASTNAMES = [
    "nguyen","tran","le","pham","hoang","huynh","phan",
    "vu","vo","dang","bui","do","ho","ngo","duong","ly"
]

def _van_tai_is_person(text):
    words = text.split()

    # nếu là company name dài thì không phải person
    if len(words) > 3:
        return False
    pattern = r"\b(" + "|".join(VIETNAMESE_LASTNAMES) + r")\s+van tai\b"
    return bool(re.search(pattern, text))
# def _van_tai_is_person(text):
#     # Nguyen Van Tai, Le Van Tai...
#     return bool(re.search(r"\b[a-z]+\s+van tai\b", text))
#van tai + dia danh
def _van_tai_company_pattern(text):
    if _van_tai_is_person(text):
        return False
    return bool(re.search(r"\bvan tai\s+(tm|dv|xnk|quoc te|du lich)?\s*[a-z0-9]{2,}", text))

def _has_big_brand(text):
    return bool(re.search(r"\b(dhl|fedex|ups|maersk|cosco)\b", text))

def _has_ship_word(text):
    return bool(re.search(r"\bship\b", text))
# hàm cho vận tải viết tắt
def _has_vt_transport(text):
    return bool(
        re.search(
            r"\bvt\s+(tm|dv|xnk|quoc te|logistics|transport|cargo|shipping)",
            text
        )
    )

BANK_TRANSFER_BLOCK = [
    "tgtt",
    "tktt",
    "vnd-tgtt",
    "vnd-tktt",
    "tk.vnd",
    "tgtt-vnd"
]
# =========================
# 7️⃣ MAIN PREDICT
# =========================

def predict(ten_kh):
    text = normalize(ten_kh)

    # block payment
    if any(text.startswith(p + " ") for p in PAYMENT_BLOCK):
        # print("payment")
        return None
    # 1️⃣ Loại tên cá nhân
    if is_person_name(text):
        # print("1")
        return None
    
    # 2️⃣ block bank transfer pattern
    if _has_any(text, BANK_TRANSFER_BLOCK):
        # print("2")
        return None
    
    # 3️⃣ block VAN TAI as personal name
    if _van_tai_is_person(text):
        # print("3")
        return None
    # 4 block các ngành khác
    if _has_any(text, OTHER_INDUSTRY_BLOCK) and not _has_any(text, STRONG_KEYWORDS):
        # print("4")
        return None
    #block các shop, hkd
    if _has_any(text, SHOP_BLOCK) and not _has_any(text, STRONG_KEYWORDS):
        # print("shop")
        return None

    has_strong = _has_any(text, STRONG_KEYWORDS)
    has_weak = _has_any(text, WEAK_KEYWORDS) or _has_ship_word(text)
    has_legal = _has_any(text, LEGAL_ENTITY)

    
    #rule cho nhãn hàng vận chuyển lớn
    if _has_big_brand(text):
        # print("5")
        return {
            "cate": "van_chuyen",
            "proba": 0.95,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "big_brand",
            "source": "cate_09_van_chuyen_v3"
        }

    # 🚫 Block express sai ngữ cảnh
    if not _is_valid_express_usage(text):
        # print("6")
        return None
    # =============================
    # RULE 1: Strong industry signal
    # =============================
    if has_strong and has_legal:

        proba = 0.92 if has_legal else 0.82
        # print("7")

        return {
            "cate": "van_chuyen",
            "proba": proba,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "strong_signal",
            "source": "cate_09_van_chuyen_v3"
        }
    # rule bắt vận tải viết tắt VT
    if _has_vt_transport(text) and has_legal:
        # print("8")
        return {
            "cate": "van_chuyen",
            "proba": 0.88,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "vt_transport",
            "source": "cate_09_van_chuyen_v3"
        }
    # =============================
    # RULE 1.5: Container transport
    # =============================

    if _has_any(text, CONTAINER_SIGNAL) and has_legal:
        # print("9")
        return {
            "cate": "van_chuyen",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "container_signal",
            "source": "cate_09_van_chuyen_v3"
        }
    
    if _van_tai_company_pattern(text):
        # print("10")
        return {
            "cate": "van_chuyen",
            "proba": 0.88,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "van_tai_pattern",
            "source": "cate_09_van_chuyen_v3"
        }


    # =============================
    # RULE 2: Weak signal + legal entity
    # =============================
    if has_weak and has_legal:
        # print("11")
        return {
            "cate": "van_chuyen",
            "proba": 0.75,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "weak_plus_legal",
            "source": "cate_09_van_chuyen_v2"
        }

    # =============================
    # RULE 3: Keyword fallback
    # =============================

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2 and has_legal:
        # print("12")
        return {
            "cate": "van_chuyen",
            "proba": 0.72,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_type": "keyword_match",
            "source": "cate_09_van_chuyen_v3"
        }

    # print("13")
    return None
