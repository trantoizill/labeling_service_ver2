from process_cate.utils import (
    normalize,
    load_keywords,
    keyword_match_score,
    is_person_name,
    is_english_keyword,
    english_keyword_allowed_for_org,
    contains_any
)
import re

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_05_bat_dong_san.txt"
)

# =========================================================
# CORE KEYWORDS
# =========================================================
# BDS_CORE = [
#     "bat dong san",
#     "bds",
#     "du an",
#     "khu do thi",
#     "can ho",
#     "chung cu",
#     "dat nen",
#     "nha o",
#     "nha pho",
#     "biet thu",
#     "san giao dich",
#     "moi gioi",
#     "kinh doanh bds",
#     "dau tu bds",
# ]
BDS_CORE = [
    "bat dong san",
    "bds",
    "real estate",
    "property",
    "du an",
    "khu do thi",
    "can ho",
    "chung cu",
    "dat nen",
    "nha o",
    "nha pho",
    "biet thu",
    "san giao dich",
    "moi gioi",
    "kinh doanh bds",
    "dau tu bds",
    "dia oc"
]
TECH_HINT = [
    "cong nghe",
    "chuyen giao",
    "vina",
    "topup",
    "viettel",
    "vinaphone"
]
NON_BDS_HOME_LAND = [
    "credit",
    "finance",
    "tai chinh",
    "bank",
    "health",
    "care",
    "textile",
    "market",
    "coffee",
    "cafe",
    "wood",
    "pccc",
    "kitchen",
    "bep",
    "clean",
    "safe",
    "design"
]

# =========================================================
# EXCLUDE (nội thất/xây dựng dễ false positive)
# =========================================================
BDS_EXCLUDE = [
    "noi that",
    "ngoai that",
    "thiet ke",
    "trang tri",
    "xay dung",
    "thi cong",
    "kien truc"
]
INTERIOR_STRONG = [
    "noi that",
    "ngoai that",
    "trang tri",
    "thiet ke noi that",
    "thi cong noi that",
    "tu van noi that"
]

# =========================================================
# FUND / CHỨNG KHOÁN → loại
# =========================================================
INVESTMENT_FUND_KEYWORDS = [
    "quy dau tu",
    "co phieu",
    "trai phieu",
    "ccq",
    "chung khoan",
    "fund",
    "investment fund",
    "asset management",
]
BDS_BRANDS = [
    "vinhomes",
    "novaland",
    "dat xanh",
    "hung thinh land",
]

# =========================================================
# ⭐ STRONG PATTERN (game changer – match cực mạnh)
# =========================================================
BDS_STRONG_PATTERNS = [
    "bat dong san",
    "dau tu bat dong san",
    "quan ly bat dong san",
    "phat trien bat dong san",
    "kinh doanh bat dong san",
    "dich vu bat dong san",
    "real estate",
    "real estate jsc",
    "real estate co",
    "dau tu dat"
]


# =========================================================
# HELPERS
# =========================================================
def _clean_extra_noise(text: str) -> str:
    """
    Fix text bẩn kiểu:
    HIGHGA  TE
    BI  NH
    THAN  H
    """
    import re
    text = re.sub(r"\s+", " ", text)
    # fix broken "dia oc"
    text = re.sub(r"\bd\s*i\s*a\s*o\s*c\b", "dia oc", text)
    return text.strip()


def _is_investment_fund(text: str) -> bool:
    return any(k in text for k in INVESTMENT_FUND_KEYWORDS)


# def _has_bds_core(text: str) -> bool:
#     return any(k in text for k in BDS_CORE)
# def _contains_bds_token(text: str) -> bool:
#     import re
#     return bool(re.search(r"\bbds\b", text)) or bool(re.search(r"bds[0-9a-z]", text))
def _contains_bds_token(text: str) -> bool:
    import re
    return bool(
        re.search(r"\bbds\b", text)
        or re.search(r"bds[0-9a-z]", text)
        or re.search(r"[a-z]bds\b", text)
        or re.search(r"[a-z]{2,}bds\b", text)   #tvbds, qlbds
    )

def _has_bds_core(text: str) -> bool:
    if _contains_bds_token(text):
        return True
    return any(k in text for k in BDS_CORE if k != "bds")


def _has_bds_exclude(text: str) -> bool:
    return any(k in text for k in BDS_EXCLUDE)

def _is_interior_company(text: str) -> bool:
    return any(k in text for k in INTERIOR_STRONG)
#land+home +context công ty
def _has_home_land_company_pattern(text: str) -> bool:
    import re

    # phải là company
    if not any(x in text for x in ["cong ty", "cty", "cp", "co phan", "tnhh"]):
        return False

    # loại ngành khác
    if any(x in text for x in NON_BDS_HOME_LAND):
        return False

    # HOME pattern (từ phía sau có "home")
    if re.search(r"\b[a-zA-Z0-9]+home\b", text, re.IGNORECASE):
        return True
    if re.search(r"\b[a-z]{2,}\s+home\b", text):
        return True

    # LAND pattern (từ phía sau có "land")
    if re.search(r"\b[a-zA-Z0-9]+land\b", text, re.IGNORECASE):
        return True
    
    # LAND pattern cần thêm context BĐS
    if re.search(r"\b[a-z]{2,}land\b", text):
        if any(x in text for x in ["real", "group", "invest", "bds", "property"]):
            return True

    # HOME LAND dạng tách
    if re.search(r"\b(home|land)\s+[a-z]{2,}", text):
        return True
    if re.search(r"\b[a-z]{2,}\s+(home|land)\b", text):
        return True

    return False

# =========================================================
# MAIN PREDICT
# =========================================================
def predict(ten_kh):

    text = normalize(ten_kh)
    text = _clean_extra_noise(text)
    # 🚫 interior companies
    # if _is_interior_company(text):
    #     # print("noi that")
    #     return None
    if is_person_name(ten_kh):
        if not (
            contains_any(text, ["property", "land", "real estate"])
            or _contains_bds_token(text)
        ):
            # print("1")
            return None 
    if _is_interior_company(text):
        if not ("real estate" in text or "property" in text):
            # print("2")
            return None
    if any(b in text for b in BDS_BRANDS):
        # print("brand")
        return {
            "cate": "bat_dong_san",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["brand_bds"],
            "source": "bds_brand_rule"
        }

    # =====================================================
    # ⭐ FAST PATH – STRONG PATTERN
    # =====================================================
    for p in BDS_STRONG_PATTERNS:
        text_no_space = text.replace(" ", "").lower()
        p_no_space = p.replace(" ", "").lower()
        if p_no_space in text_no_space:
            # print("3")
            return {
                "cate": "bat_dong_san",
                "proba": 0.95,
                "used_tenkhdoiung": True,
                "used_ft_content": False,
                "matched_keywords": [p],
                "source": "bds_strong_pattern"
            }

    # =====================================================
    # 🚫 loại quỹ / chứng khoán
    # =====================================================
    if _is_investment_fund(text):
        # print("4")
        return None
    # =====================================================
    # 🚫 loại HOME CREDIT
    # =====================================================
    if "home credit" in text:
        # print("5")
        return None
    
    if "health land" in text:
        # print("6")
        return None
    # loại các từ liên quan đến công nghệ
    if contains_any(text, TECH_HINT):
        # print("7")
        return None
    
    if _has_bds_exclude(text) and "bat dong san" not in text:
        # print("exclude")  # 🔥 moved up
        return None
    # =====================================================
    # FAST RULE – BDS token
    # =====================================================
    if _contains_bds_token(text):
        # print("8")
        return {
            "cate": "bat_dong_san",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["bds"],
            "source": "bds_token_rule"
        }
    
    # FAST RULE – property company
    if re.search(r"\b[a-z]{1,}\s+property\b", text) and not _has_bds_exclude(text):
        # print("9")
        return {
            "cate": "bat_dong_san",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["property"],
            "source": "bds_property_rule"
        }
    # =====================================================
    # FAST RULE – HOME / LAND real estate company
    # =====================================================
    if _has_home_land_company_pattern(text) and not _has_bds_exclude(text):
        # print("10")
        return {
            "cate": "bat_dong_san",
            "proba": 0.88,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["home_land_pattern"],
            "source": "bds_home_land_rule"
        }
    # =========================================
    # must have core BĐS
    # =========================================
    has_core = _has_bds_core(text)

    if not has_core:
        # print("no core")
        return None


    # =====================================================
    # ⭐ FAST PATH – STRONG PATTERN
    # =====================================================
    for p in BDS_STRONG_PATTERNS:
        text_no_space = text.replace(" ", "").lower()
        p_no_space = p.replace(" ", "").lower()
        if p_no_space in text_no_space:
            # print("11")
            return {
                "cate": "bat_dong_san",
                "proba": 0.95,
                "used_tenkhdoiung": True,
                "used_ft_content": False,
                "matched_keywords": [p],
                "source": "bds_strong_pattern"
            }

    # =====================================================
    # WEIGHTED SCORING
    # =====================================================
    score = 0
    matched = []

    for kw in KEYWORDS:
        if kw not in text:
            continue

        # English keyword cần context
        if is_english_keyword(kw):
            if not english_keyword_allowed_for_org(
                text=text,
                keyword=kw,
                is_person=False
            ):
                continue
            score += 2
        else:
            score += 1

        matched.append(kw)

    # ⭐ boost mạnh nếu có "bat dong san"
    if "bat dong san" in text:
        score += 3
        matched.append("bat dong san")
    if "dia oc" in text:
        score += 3
        matched.append("dia oc")

#     if "dau tu" in text:
#         score += 1

#     if "quan ly" in text:
#         score += 1

#     if "phat trien" in text:
#         score += 1

    # =====================================================
    # SAFETY CHECK (nội thất giả BĐS)
    # =====================================================
    if "nha dat" in matched:
        if _has_bds_exclude(text) and not _has_bds_core(text):
            # print("12")
            return None

        if not _has_bds_core(text):
            # print("13")
            return None

    # =====================================================
    # FINAL DECISION
    # =====================================================
    if score >= 2:   # threshold mới (chặt hơn)
        proba = min(1.0, 0.7 + 0.08 * score)
        # print("14")

        return {
            "cate": "bat_dong_san",
            "proba": round(proba, 2),
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": list(set(matched)),
            "source": "cate_05_bat_dong_san_v3_strong_pattern"
        }

    # print("15")
    return None
