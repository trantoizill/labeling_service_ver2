from process_cate.utils import (
    normalize,
    load_keywords,
    keyword_match_score,
    is_person_name,
    contains_any
)

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_04_bao_hiem_khac.txt"
)
# ======================================
# HARD NEGATIVE – NHÂN THỌ (CỰC KỲ QUAN TRỌNG)
# ======================================
LIFE_INSURANCE_BRAND = [
    "hanwha life",
    "manulife",
    "prudential",
    "aia",
    "generali",
    "sun life",
    "chubb life",
    "bidv metlife",
    "dai ichi",
    "dai-ichi",
    "daiichi",
    "shinhan life",
    "mb ageas",
    "baoviet life",
    "aviva",
]

# =================================================
# HARD NEGATIVE  (chặn mạnh tay)
# =================================================
NEGATIVE_KEYWORDS = [
    # bảo hiểm khác loại
    "bao hiem nhan tho",
    "insurance life",
    "life insurance",
    "bao hiem xa hoi",
    "bhxh",
    "bao hiem xh",
    "bao viet nhan tho",
    "bh nhan tho",

    # 🚨 hospital / y tế
    "benh vien", "bv ", "bvd", "dk",
    "phong kham", "tram y te",

    # 🚨 nhà nước / thuế
    "kho bac", "kbn", "thue", "tk ns",

    # 🚨 shop / retail
    "shop", "store", "cua hang", "nha hang", "tap hoa"

]
FINANCE_NEGATIVE = [
    "tai chinh",
    "finance",
    "tieu dung",
    "consumer",
    "tin dung",
    "credit",
    "cho vay",
    "bank",
    "ngan hang",
    "securities",
    "chung khoan",
    "capital",
    "invest",
    "dau tu",
]


# =================================================
# ORG CONTEXT  (bắt buộc phải có)
# =================================================
ORG_HINT = [
    "cong ty", "cty", "tnhh", "cp", "co phan",
    "tong cong ty", "tcty", "jsc", "corp", "group",
    "chi nhanh", "cn", "tct", "ct", "ct tnhh",
    "ctcp", "cty co phan", "ct cp","cty cp","ct tnhh"
    
]
INSURANCE_CONTEXT = [
    "bao hiem",
    "bh ",
    "ct bh",
    "td bh",
    "phi bao hiem",
    "insurance"
]


# =================================================
# BRAND insurance
# ⚠️ chỉ dùng khi có context công ty
# =================================================
BRAND_HINT = [
    "pvi", "pti", "pjico", "bsh", "liberty",
    "fubon", "shinhan", "tasco",
    "bao viet", "bao long", "vbi", "mic", "dbv"
]
# =================================================
# STRONG BRAND (rất đặc thù bảo hiểm → an toàn hơn)
# =================================================
STRONG_INSURANCE_BRAND = [
    "pvi", "pti", "pjico", "mic", "bsh",
    "bao viet", "bao long", "vbi", "dbv", "liberty",
    "fwd", "hd"
]

# =================================================
# FT CONTENT HINT (ngữ cảnh giao dịch bảo hiểm)
# =================================================
FT_INSURANCE_HINT = [
    "thu phi", "phi bh", "bao hiem",
    "gia han", "tai tuc", "boi thuong",
    "hsbt", "ho so boi thuong", "tt bh"
]
INSURANCE_ABBREVIATION = [
    " bh ",          # có space tránh match 'banh'
    " bh.",
    " bh-",
    "bhbv",
    "td bh",
    "tap doan bh",
    "ct bh",
    "tct bh",
]



# =================================================
# regex-like code pattern (IDL PVI IZI02938811)
# =================================================
def _looks_like_policy_code(text: str) -> bool:
    import re
    return bool(re.search(r"\b(pvi|pti|pjico)\s+[a-z0-9]{6,}\b", text))

# =================================================
# MAIN
# =================================================
def predict(ten_kh, ft_content=None):

    if is_person_name(ten_kh):
        # print("no")
        return None

    text = normalize(ten_kh)
    ft = normalize(ft_content or "")
    # ------------------------------------------------
    # 0️⃣ CHẶN TUYỆT ĐỐI NHÂN THỌ (FIX HANWHA LIFE)
    # ------------------------------------------------
    if contains_any(text, LIFE_INSURANCE_BRAND):
        # print("1")
        return None

    # ------------------------------------------------
    # 1️⃣ HARD NEGATIVE
    # ------------------------------------------------
    if contains_any(text, NEGATIVE_KEYWORDS):
        # print("2")
        return None

    # ------------------------------------------------
    # 2️⃣ chặn policy code
    # ------------------------------------------------
    if ft and _looks_like_policy_code(ft):
        # print("ft")
        return None
    # ------------------------------------------------
    # 🚫 finance negative
    # ------------------------------------------------
    # 🚫 finance-only (không phải bảo hiểm)
    if contains_any(text, FINANCE_NEGATIVE) and "bao hiem" not in text:
        # print("no1")
        return None
    
    has_org = contains_any(text, ORG_HINT)
        # ------------------------------------------------
    # 3️⃣ STRONG BRAND + insurance context (FT hoặc "bao hiem")
    # precision rất cao, fix MIC/PVI/DBV
    # ------------------------------------------------
    if contains_any(text, STRONG_INSURANCE_BRAND) and (
        "bao hiem" in text or contains_any(ft, FT_INSURANCE_HINT)
    ):
        # print("4")
        return {
            "cate": "bao_hiem_khac",
            "proba": 0.96,
            "used_tenkhdoiung": True,
            "used_ft_content": bool(ft),
            "matched_keywords": ["strong_brand_context"],
            "source": "bao_hiem_strong_brand_rule"
        }

    # ------------------------------------------------
    # 3️⃣ BRAND + ORG (precision cao)
    # ------------------------------------------------
    if (
    has_org
    and contains_any(text, BRAND_HINT)
    and ("bao hiem" in text or contains_any(ft, FT_INSURANCE_HINT))
):
        # print("5")
        return {
            "cate": "bao_hiem_khac",
            "proba": 0.97,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["brand+org"],
            "source": "bao_hiem_brand_context_rule"
        }
    # ------------------------------------------------
    # 🔥 NEW: BH abbreviation + org (cực mạnh)
    # bắt DBV / BHBV / CT BH / TD BH ...
    # ------------------------------------------------
    if (
        has_org
        and (
            contains_any(text, INSURANCE_ABBREVIATION)
            or (
                contains_any(text, STRONG_INSURANCE_BRAND)
                and contains_any(text, INSURANCE_CONTEXT)
            )
        )
    ):

        # print("new")
        return {
            "cate": "bao_hiem_khac",
            "proba": 0.97,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["bh_abbrev+org"],
            "source": "bao_hiem_abbrev_rule_v1"
        }


    # ------------------------------------------------
    # 4️⃣ "bao hiem" + org context
    # ------------------------------------------------
    if "bao hiem" in text and (has_org or contains_any(text, BRAND_HINT)):
        # print("6")
        return {
            "cate": "bao_hiem_khac",
            "proba": 0.95,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["bao_hiem_org"],
            "source": "bao_hiem_org_rule"
        }

    # ------------------------------------------------
    # 5️⃣ fallback keyword scoring (có context)
    # ------------------------------------------------
    if has_org:
        score, matched = keyword_match_score(text, KEYWORDS)

        if score >= 2:
            # print("7")
            return {
                "cate": "bao_hiem_khac",
                "proba": min(0.9, 0.8 + 0.05 * score),
                "used_tenkhdoiung": True,
                "used_ft_content": False,
                "matched_keywords": matched,
                "source": "bao_hiem_keyword_score"
            }

    return None
