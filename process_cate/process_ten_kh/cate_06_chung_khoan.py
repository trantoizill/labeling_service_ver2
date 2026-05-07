from process_cate.utils import (
    normalize,
    is_person_name,
    contains_any,
    load_keywords,
    keyword_match_score
)
import re


KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_06_chung_khoan_quy.txt"
)



# ============================================
# HARD NEGATIVE  (lọc sai trước)
# ============================================
HARD_NEGATIVE = [
    # food / momo / retail
    "momo", "zalopay", "tra sua", "coffee", "tea", "food",
    "restaurant", "nha hang", "seafood",
    "passio", "passion", "cong doan",
    

    # # investment fund (KHÔNG phải broker)
    # "fund", "capital", "equity", "vinacapital",

    # ngành khác hay dính chữ CK
    "co khi", "che tao", "xay dung", "thuong mai", "san xuat",
    "medical", "duoc", "pharma", "hospital", "logistic",
    "phong kham", "truong", "benh vien",
    "pk ",
    "da lieu",
    "rhm",
    "tri lieu",
    #block ngành cntt
    "energy",
    "cong nghe",
    "technology",
    "tech",
    "software",
    "it",
    "system",
    "digital"
]


# ============================================
# STRONG CORE
# ============================================

CORE_PHRASES = [
    "chung khoan",
    "cong ty chung khoan",
    "ctcp chung khoan",
    "cty cp chung khoan",
    "quy dau tu co phieu",
    "quy dau tu trai phieu",
    "quy dt co phieu",
    "quy dt trai phieu"
]
#address company 
FOREIGN_ADDR = [
    "add:",
    "china",
    "russia",
    "japan",
    "singapore",
    "usa"
]

# broker codes thật trên thị trường VN
# BROKER_CODES = [
#     "ssi", "hsc", "vcbs", "vndirect", "dnse",
#     "fpts", "tcbs", "mbs", "kbs", "vps", "vix",
#     "mb securities", "ck mb"
# ]
# BROKER_CODES = [
#     "ssi","hsc","vcbs","vndirect","dnse","fpts",
#     "tcbs","mbs","kbs","vps","vix",

#     "kis","phs","agr","acbs","bvsc",
#     "shs","aps","tvsi","yuanta","guotai"
# ]
MAJOR_BROKERS = [
    "ssi","hsc","vcbs","vndirect",
    "dnse","fpts","tcbs","mbs","vps",
    "vpbanks"
]

MINOR_BROKERS = [
    "kis","phs","agr","acbs","bvsc",
    "shs","aps","tvsi","yuanta","guotai"
]

# ============================================
# helpers
# ============================================

def contains_whole_word(text, words):
    for w in words:
        if re.search(rf"\b{re.escape(w)}\b", text):
            return True
    return False

# def broker_prefix(text):
#     return bool(re.match(rf"^({'|'.join(BROKER_CODES)})\b", text))
def broker_prefix(text):
    brokers = MAJOR_BROKERS + MINOR_BROKERS
    return bool(re.match(rf"^({'|'.join(brokers)})(\b|\s)", text))
# # CK viết tắt phải kiểm soát
# def _is_valid_ck(text):
#     """
#     chỉ coi 'ck' là chứng khoán nếu đi với context tài chính
#     """
#     if " ck " not in f" {text} ":
#         return False

#     return any(k in text for k in ["chung khoan", "vcbs", "ssi", "hsc", "vnd", "dnse"])

# def _has_ck_code(text: str):
#     return bool(re.search(r"\bck\s*[a-z]{2,6}\b", text))
# def _valid_ck_context(text):

#     if not re.search(r"\bck\b", text):
#         return False

#     finance_context = [
#         "chung khoan",
#         "co phieu",
#         "thi truong",
#         "tai chinh",
#         "dau tu"
#     ]
#     # bắt các trường hợp ck ssi, ck vnd...
#     broker_context = BROKER_CODES

#     return any(k in text for k in finance_context + broker_context)
def _valid_ck_context(text):

    if not re.search(r"\bck\b", text):
        return False

    finance_context = [
        "chung khoan",
        "co phieu",
        "thi truong",
        "tai chinh",
        "dau tu"
    ]

    broker_context = MAJOR_BROKERS + MINOR_BROKERS

    return any(k in text for k in finance_context + broker_context)
def broker_with_context(text):

    for b in MAJOR_BROKERS:
        if re.search(rf"\b{b}\b", text):

            finance_context = [
                "chung khoan",
                "tai khoan",
                "co phieu",
                "dau tu",
                "securities",
                "tai khoan ck",
                "tai khoan chung khoan"
            ]

            if any(k in text for k in finance_context):
                return True

            # hoặc broker đứng đầu
            if text.startswith(b):
                return True

    # minor broker phải có context tài chính
    if contains_whole_word(text, MINOR_BROKERS):

        finance_context = [
            "chung khoan",
            "tai khoan",
            "co phieu",
            "dau tu",
            "securities"
        ]

        return any(k in text for k in finance_context)

    return False

# ============================================
# MAIN
# ============================================

def predict(ten_kh):

    text = normalize(ten_kh)

    #bypass person rule nếu có broker
    # if is_person_name(text) and not (
    #     contains_whole_word(text, BROKER_CODES) or broker_prefix(text)
    # ):
    #     # print("1")
    #     return None
    if is_person_name(text) and not (
        broker_with_context(text) or broker_prefix(text)
    ):
        # print("1")
        return None
    # 2. HARD NEGATIVE
    if contains_any(text, HARD_NEGATIVE):
        # print("2")
        return None
    #block address nước ngoài
    if contains_any(text, FOREIGN_ADDR):
        # print("3")
        return None
    
    #Block CK ngành khác
    # if re.search(r"\bck\s+(xd|xl|va|cang|tung|son|tu|hai quan)\b", text):
    #     # print("3")
    #     return None
    if re.search(r"\bck\s+(o to|oto|co khi|cknn|chinh xac|xay dung|lap may)",text):
        # print("4")
        return None

#     has_core = contains_whole_word(text, CORE_PHRASES)
#     has_broker = contains_whole_word(text, BROKER_CODES)
#     # has_ck_valid = _has_ck_code(text)

#     # 3. must have strong signal
#     if not (has_core or has_broker):
#         # print("3")
#         return None

    has_core = contains_whole_word(text, CORE_PHRASES)
    # has_broker = contains_whole_word(text, BROKER_CODES)
    has_broker = broker_with_context(text)
    has_major_prefix = broker_prefix(text)
    has_ck = _valid_ck_context(text)
    has_broker_prefix = broker_prefix(text)
    
    if re.search(r"(cty|ctcp|cong ty).{0,8}ck", text):
        has_core = True
        
    signal = sum([
        has_core,
        has_broker,
        has_major_prefix,
        has_ck
    ])


    # rule_score = sum([has_core, has_broker])
    rule_score = signal
    kw_score, matched = keyword_match_score(text, KEYWORDS)
    if signal == 0:
        # print("5")
        return None

    proba = min(1.0, 0.85 + 0.03 * rule_score + 0.02 * kw_score)

    # print("6")
    return {
        "cate": "chung_khoan",
        "proba": round(proba, 2),
        "used_tenkhdoiung": True,
        "used_ft_content": False,
        "matched_keywords": matched + ["broker_rule"],
        "source": "chung_khoan_strong_rule_v3"
    }