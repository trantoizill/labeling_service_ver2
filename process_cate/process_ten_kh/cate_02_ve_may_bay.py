from process_cate.utils import normalize, load_keywords, keyword_match_score,is_person_name, contains_any
import re
KEYWORDS = load_keywords("Keywords_20_cate/keyword_ten_kh/cate_02_ve_may_bay.txt")

VE_MB_CORE = [
    "ve may bay",
    "phong ve may bay",
    "dai ly ve may bay",
    "ban ve may bay",
    "ve may bay truc tuyen",
    "phong ve san bay",
    "quay ve may bay",
    "quay ve san bay",
    "ticket office",
    "ticketing office",
    "ban ve hang khong",
    "van phong ban ve",
    "ve bay",
    "vj web ticket glxp",
    "san bay quoc te"
]
VE_MB_CONTEXT = [
    "hang khong",
    "air",
    "bay",
    "flight",
    "airline",
    "airlines",
    "airways"
]
VE_MB_EXCLUDE = [
    "suat an",
    "nhien lieu",
    "hang hoa",
    "logistics",
    "van tai",
    "cang vu",
    "hoc vien",
    "dao tao",
    "xay dung",
    "ha tang",
    "cafe",
    "coffee",
    "construction",
    "capital",
    "service",
    "logistics",
    "ship",
    "cargo",
    "photocopy",
    "tap hoa",
    "hai quan cua khau",
    "hai quan ck"
    

]
AIR_TICKET_EN_CORE = [
    "air ticket",
    "airline",
    "aviation",
    "flight",
    "airport",
    "air service"
]

AIR_TICKET_BRAND = [
    "abay",
    "vietjet",
    "vietnam airlines",
    "bamboo",
    "traveloka",
    "gotadi",
    "bestprice"
]

COMPANY_SUFFIX = [
    "co",
    "company",
    "ltd",
    "limited",
    "jsc",
    "corp"
]
SPECIAL_TICKET_MERCHANT = [
    "abayvn"
]

HANG_MB = [
    "vietnam airlines",
    "vn airline",
    "vietnam airline",
    "vietjet",
    "vietjet air",
    "vietravel airlines",
    "bamboo airways",
    "pacific airlines",
    "jetstar pacific",
    "vietravel airlines",
    "vasco",
    "vietnam air services company",
    "sun air",
    "air mekong",
    "indochina airlines",
    "kiteair",
    "ve may bay",
    "vj app ticket"
]

# def is_air_ticket_company_en(text: str) -> bool:
#     return (
#         any(b in text for b in AIR_TICKET_BRAND)
#         or (
#             any(k in text for k in AIR_TICKET_EN_CORE)
#             and any(s in text for s in COMPANY_SUFFIX)
#         )
#     )

def _has_core(text: str) -> bool:
    # return any(k in text for k in VE_MB_CORE)
    return contains_any(text, VE_MB_CORE)

# def _has_context(text: str) -> bool:
#     return any(k in text for k in VE_MB_CONTEXT)
def _has_context(text: str) -> bool:
    return contains_any(text, VE_MB_CONTEXT)

def _has_exclude(text: str) -> bool:
    # return any(k in text for k in VE_MB_EXCLUDE)
    return contains_any(text, VE_MB_EXCLUDE)

def _has_brand(text: str) -> bool:
    # return any(b in text for b in AIR_TICKET_BRAND)
    return contains_any(text, AIR_TICKET_BRAND)

def predict(ten_kh):
    text = normalize(ten_kh)
    text_nospace = text.replace(" ", "")
    
    # 🚫 exclude trước
    if _has_exclude(text):
        # print("1")
        return None
        # 🔥 special known merchant (exact business)
    if contains_any(text, SPECIAL_TICKET_MERCHANT):
        # print("2")
        return {
            "cate": "ve_may_bay",
            "proba": 0.99,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["abayvn"],
            "source": "air_ticket_special_merchant_rule"
        }
    if "vemaybay" in text.replace(" ", ""):
        # print("7")
        return {
            "cate": "ve_may_bay",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["vemaybay"],
            "source": "air_ticket_token_rule"
        }
    # =================================================
    # RULE: "bay" nhưng có ngữ cảnh bán vé / travel
    # =================================================
    if "bay" in text:
        if (
            contains_any(text, ["ve", "vemaybay", "ticket", "booking"])
            or contains_any(text, ["travel", "du lich", "tour"])
            or contains_any(text, ["air", "airline", "airways"])
            or contains_any(text, ["sbay", "abay", "bayviet", "bay re"])
        ) and not _has_exclude(text):
            # print("company")
            return {
                "cate": "ve_may_bay",
                "proba": 0.87,
                "used_tenkhdoiung": True,
                "used_ft_content": False,
                "matched_keywords": ["bay_contextual"],
                "source": "bay_context_rule"
            }
    # =================================================
    # RULE: ticket office / ticketing office
    # =================================================
    if contains_any(text, VE_MB_CORE):
        # print("3")
        return {
            "cate": "ve_may_bay",
            "proba": 0.95,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["ticket_office"],
            "source": "air_ticket_office_rule"
        }
    if contains_any(text, ["airline", "airlines", "airways"]) and contains_any(text, ["ticket", "office", "ve"]):
        # print("4")
        return {
            "cate": "ve_may_bay",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["airline_ticket"],
            "source": "airline_ticket_rule"
        }
    # =================================================
    # RULE: airline style merchant name
    # =================================================
    if contains_any(text, ["airways", "airlines"]) and not _has_exclude(text):
        # print("airline style")
        return {
            "cate": "ve_may_bay",
            "proba": 0.9,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["airline_style"],
            "source": "airline_style_rule"
        }
    
    text_no_space = text.replace(" ", "").lower()
    for p in HANG_MB:
        p_no_space = p.replace(" ", "").lower()
        
        if p_no_space in text_no_space:
            if p == "vasco" and not contains_any(text, ["air", "airline", "hang khong"]):
                continue
            if p == "sun air" and not contains_any(text, ["ticket", "ve", "hang khong"]):
                continue
            # print("5")
            return {
                "cate": "ve_may_bay",
                "proba": 0.95,
                "used_tenkhdoiung": True,
                "used_ft_content": True,
                "matched_keywords": [p],
                "source": "khdu_strong_pattern"
            }
    # if is_person_name(text):
    #     print("no")
    #     return None

    has_core = _has_core(text)
    has_brand = _has_brand(text)
    has_context = _has_context(text)
    # ✅ nếu đã có dấu hiệu vé máy bay → KHÔNG check person
    if not (has_core):
        # nếu có context aviation thì không coi là person
        if not contains_any(text, VE_MB_CONTEXT ):
            if is_person_name(text):
                # print("6")
                return None


    score, matched = keyword_match_score(text, KEYWORDS)

    # =================================================
    # RULE 1: CORE bắt buộc (precision cực cao)
    # =================================================
    if has_core:
        # print("8")
        return {
            "cate": "ve_may_bay",
            "proba": 0.95,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["core_ticket_word"],
            "source": "air_ticket_core_rule"
        }

    # =================================================
    # RULE 2: brand + core
    # =================================================
    if has_brand and has_core:
        # print("9")
        return {
            "cate": "ve_may_bay",
            "proba": 0.8,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["brand+context"],
            "source": "air_ticket_brand_context_rule"
        }
    # =================================================
    # RULE: strong single keyword (domain-style merchant)
    # =================================================
    if score == 1 and any(k in text for k in ["abayre", "vemaybay", "ticketing"]):
        # print("merchant")
        return {
            "cate": "ve_may_bay",
            "proba": 0.85,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "air_ticket_single_strong_keyword"
        }
    if contains_any(text, HANG_MB):
        # print("hang mb")
        return {
            "cate": "ve_may_bay",
            "proba": 0.97,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": ["airline_brand"],
            "source": "airline_strong_rule"
        }

    # =================================================
    # RULE 3: keyword score fallback
    # =================================================
    if not (
        contains_any(text, ["ve", "ticket", "hang khong", "airline", "air", "airways"])
        or contains_any(text, AIR_TICKET_BRAND)
    ):
        score = 0
    if score >= 2:
        # print("10")
        return {
            "cate": "ve_may_bay",
            "proba": 0.75,
            "used_tenkhdoiung": True,
            "used_ft_content": False,
            "matched_keywords": matched,
            "source": "air_ticket_keyword_rule"
        }

    # print("11")
    return None
