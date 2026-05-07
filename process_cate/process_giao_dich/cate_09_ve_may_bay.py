from process_cate.utils import normalize, load_keywords, keyword_match_score, contains_any
import re

KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_09_ve_may_bay.txt")

TRANSACTION_ACTIONS = [
    "thanh toan",
    "chuyen tien",
    "ck",
    "tt",
    "mua",
    "ban"
]
FLIGHT_TICKET_TERMS = [
    "ve may bay",
    "ve maybay",
    "vemaybay",
    "vmb",
    "airticket",
    "airticket vj",
    "ve mb"
]

HANG_MB = [
    "vietnam airlines",
    "vn airline",
    "vietnam airline",
    "vietjet",
    "vietjet air",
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
    "hang khong",
    "vj app ticket"
]
AIRLINE_HARD_NEGATIVE = [
    "thu phi acv", "acv",
    "dich vu hang khong", "mat dat",
    "suat an", "ve sinh", "bao tri",
    "cargo", "van chuyen", "cuoc",
    "nhien lieu", "inap", "skypec",
    "noi bo", "ket chuyen", "dieu chuyen",
    "luong", "chi luong",
    "hoan ve", "refund ve may bay",
    "hoan tien", "refund",
    "hoan huy", "huy ve",
    "cancel", "void",
    "salary", "payroll",
    "mua hàng", "hoc bong",
    "vat tu", "cong no",
    "com trua", "cafe",
    "tien com", "an trua"
]

AIRLINE_SOFT_NEGATIVE = [
    "topup", "nop tien", "dai ly",
    "invoice", "inv", "hop dong", "hd",
    "top up", "nap quy", "nap tien",
    "up quy", "deposit", "recharge"
]
INTENT_PURCHASE = [
    "thanh toan",
    "mua",
    "dat ve",
    "book",
    "booking",
    "chuyen tien"
]
# 🔥 NEW: block merchant không phải airline thật
NON_AIRLINE_MERCHANT = [
    "coffee", "cafe",
    "livas", "momo", "baokim",
    "hoc vien", "y te",
    "benh vien", "phong kham"
]
def predict(ft_content, ten_kh=None, doanhso_tiendi_qd=None):
    text = normalize(ft_content)
    ten_kh = normalize(ten_kh)
    # print(ten_kh)     
    # 🔥 NEW: chặn doanh số tiền đi > 0
    # if doanhso_tiendi_qd is not None:
    #     try:
    #         if float(doanhso_tiendi_qd) > 0:
    #             return None
    #     except:
    #         pass
    
    if contains_any(text, FLIGHT_TICKET_TERMS) and contains_any(text, ["hd", "hoa don", "inv"]):
        return {
            "cate": "ve_may_bay",
            "proba": 0.96,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ve_hd_pattern"],
            "source": "ve_may_bay_hd_strong"
        }
    #giao dịch kp tt vmb
    if "topup" in text and "vietjet" in text:
        # print("1")
        return None
    if contains_any(ten_kh, NON_AIRLINE_MERCHANT):
        return None
    # hard block luôn
    if contains_any(text, AIRLINE_HARD_NEGATIVE):
        # print("2")
        return None
    if re.search(r"\bvmb\b", text):
        if contains_any(text, ["hoan", "refund", "phi", "topup"]):
            # print("3")
            return None
    if not contains_any(text, INTENT_PURCHASE + FLIGHT_TICKET_TERMS):
        # print("4")
        return None

    # soft block → chỉ block nếu KHÔNG có intent vé
    if contains_any(text, AIRLINE_SOFT_NEGATIVE):
        if not contains_any(text, FLIGHT_TICKET_TERMS):
            # print("5")
            return None
    # 🔥 NEW: ticket pattern (bypass intent gate - high precision)
    if contains_any(text, ["ticket", "airticket"]) and contains_any(text, ["vj", "vietjet", "vnpay", "app"]):
        return {
            "cate": "ve_may_bay",
            "proba": 0.93,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ticket_airline_pattern"],
            "source": "ticket_airline_bypass_intent_rule"
        }
    if contains_any(ten_kh, HANG_MB) and contains_any(text, ["thanh toan", "mua", "dat ve", "chuyen tien", "tt", "transfer"]):
        if not contains_any(text, AIRLINE_SOFT_NEGATIVE + AIRLINE_HARD_NEGATIVE):
            return {
                "cate": "ve_may_bay",
                "proba": 0.93,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": ["ticket_airline_pattern"],
                "source": "ticket_airline_bypass_intent_rule"
            }
    # 🔥 NEW: airline ancillary (hanh ly, kg, baggage)
    if contains_any(text, ["hanh ly ky gui", "kg hanh ly", "hành ly kg"]) and contains_any(text, ["mua", "tt", "thanh toan"]):
        return {
            "cate": "ve_may_bay",
            "proba": 0.88,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["baggage_purchase"],
            "source": "airline_ancillary_rule"
        }
    # 🔥 NEW: VJ + airticket pattern
    if contains_any(text, ["airticket","ticket"]) and contains_any(text, ["vj", "vietjet"]):
        return {
            "cate": "ve_may_bay",
            "proba": 0.94,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["vj_airticket"],
            "source": "vj_airticket_rule"
        }
    # =====================================================
    # ⭐ FAST PATH – STRONG PATTERN
    # =====================================================
    for p in HANG_MB:
        text_no_space = text.replace(" ", "").lower()
        p_no_space = p.replace(" ", "").lower()
        
        if p_no_space in text_no_space:
            if not contains_any(text, FLIGHT_TICKET_TERMS):
                return None
            # print("4")
            return {
                "cate": "ve_may_bay",
                "proba": 0.95,
                "used_tenkhdoiung": True,
                "used_ft_content": True,
                "matched_keywords": [p],
                "source": "khdu_strong_pattern"
            }
        kh_no_space = ten_kh.replace(" ", "").lower()
        if p_no_space in kh_no_space:
            # ❗ thêm điều kiện bắt buộc phải có intent mua vé
            if not contains_any(text, FLIGHT_TICKET_TERMS + TRANSACTION_ACTIONS):
                return None
            # print("4")
            return {
                "cate": "ve_may_bay",
                "proba": 0.95,
                "used_tenkhdoiung": True,
                "used_ft_content": True,
                "matched_keywords": [p],
                "source": "khdu_strong_pattern"
            }
    # ======================================================
    # FAST RULE – regex detect flight ticket
    # ======================================================
    if re.search(r"ve\s*may\s*bay", text):
        return {
            "cate": "ve_may_bay",
            "proba": 0.93,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ve_regex"],
            "source": "ve_may_bay_regex_rule"
        }
    if re.search(r"\bvmb\b", text):
        if contains_any(text, AIRLINE_HARD_NEGATIVE + AIRLINE_SOFT_NEGATIVE):
            return None
        return {
            "cate": "ve_may_bay",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["vmb_shortcut"],
            "source": "vmb_rule"
        }
    
    # ======================================================
    # FAST RULE – transaction for flight tickets
    # ======================================================
    if contains_any(text, FLIGHT_TICKET_TERMS) and contains_any(text, TRANSACTION_ACTIONS):
        return {
            "cate": "ve_may_bay",
            "proba": 0.92,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ve_may_bay_transaction"],
            "source": "ve_may_bay_transaction_rule"
        }
    # ======================================================
    # FAST RULE – airline ticket agency
    # ======================================================
    if contains_any(text, ["cty", "cong ty", "dai ly"]) and contains_any(text, FLIGHT_TICKET_TERMS):
        return {
            "cate": "ve_may_bay",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ve_may_bay_agency"],
            "source": "ve_may_bay_agency_rule"
        }

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 3:
        proba = min(1.0, 0.8 + 0.05 * score)
        return {
            "cate": "ve_may_bay",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_09_ve_may_bay"
        }
    return None


