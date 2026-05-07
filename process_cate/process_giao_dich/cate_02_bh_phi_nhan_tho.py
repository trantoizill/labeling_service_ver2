from process_cate.utils import normalize, load_keywords, keyword_match_score, contains_any
import re

KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_02_bh_phi_nhan_tho.txt")

EXCLUDE = [
    "mbal1","acsp","phi dich vu",
    "mu bao hiem","non bao hiem", "non bh","mu bh",
    "hoan tra tien phi",
    "quyen loi",
    "nop phi bao hiem",
    "bao hiem dinh ky",
    "btxh",
    "bhsk"
    "bdkv",
    "nhan tho",
    "hanwha",
    "manulife",
    "aia",
    "life insurance",
    "shinhan life",
    "mb ageas life",
    "prudential",
    "generali",
    "bhtt",
    "bhxh",
    "bhyt",
    "bao hiem y te",
    "bao hiem xa hoi",
    "bao hiem xh",
    "bao hiem yte",
    "bao hiem hd"

    "thu lao ctv",
    "thu nhap ctv",
    "mu bao hiem",

    "hoan lai", "chi luong",
    "hoan tien",
    "tam ung",
    "boi thuong","thuong kinh doanh thang","tt luong","hoan phi du","aia chuyen ds", "internal",
    "RUT THU NHAP", "RUT CO TUC","chi tra thu nhap", "bh yte","bhyte","chuyen tien ct tu",
    "bao hiem yte", "bh y te","sinh nhat","vat dung bh",
    "tra lai tien",
    "chi phi giao dich",
    "mic thu",
    "tien cuoc","phibh","hoa hong",
    "bh thang","bao hiem quy","tiep khach","kinh doanh","cong tac","chuyen bh","bao hiem ct",
    "phi luu kho", "ban hang", "chi thuong", "chi tra thuong", "hsbt"
]

INSURANCE_COMPANIES = [
    "pti",
    "dbv",
    "pvi",
    "bsh",
    "mic",
    "vni"
]
INSURANCE_PAYMENT = [
    "phi bao hiem",
    "dong bao hiem",
    "nop bao hiem",
    "thu phi bao hiem",
    "phi bh",
    "nop bh",
    "dong bh",
    "tt bh"
]

INSURANCE_NEGATIVE = [
    "hoan tien", "refund", "boi thuong",
    "claim", "chi tra", "quyen loi", "thu lao","thi chung chi","VAY TIEN MAT","Thanh toan thu nhap","RUT CO TUC",
    "thuong kinh doanh thang","tt luong","hoan phi du","aia chuyen ds", "internal", "chi luong", "chi thuong",
    "chi phi tiep khach"
]
def remove_long_words(text, max_len=12):
    words = text.split()
    filtered = [w for w in words if len(w) <= max_len]
    return " ".join(filtered)

def predict(ft_content, ten_kh=None):

    text = normalize(ft_content)
    text = text.replace("ma gd","")
    text = remove_long_words(text)
    if len(text.split()) < 5:
        return None 
    if "bh pvi tt ho so" in text:
        return None
    if "thanh toan bao hiem" in text and len(text.split()) < 9:
        return None
    # BLOCK RULE
    if re.search(r"\b(chl\s*)?tt\s*pbh\b", text):
        return None
    if contains_any(text, EXCLUDE):
        # print("1")
        return None
    if contains_any(ten_kh, EXCLUDE):
        return None

    # ======================================================
    # FAST RULE – insurance regex (~90% recall)
    # ======================================================
    if re.search(r"\b(phi\s*)?(bao hiem|bh)\b", text):
        # print("2")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["insurance_regex"],
            "source": "bh_regex_rule_v2"
        }
    # ======================================================
    # FAST RULE – BH product code
    # ======================================================
    if re.search(r"\bbh(ll|vc|tt|ld|hs|xe|dl)\b", text):
        # print("bh code")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["bh_code"],
            "source": "bh_product_code_rule"
        }
    # ======================================================
    # FAST RULE – TT BH (very common insurance payment)
    # ======================================================
    if re.search(r"\btt\s*bh\b", text):
        # print("3")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.91,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["tt_bh"],
            "source": "bh_tt_rule"
        }
    # ======================================================
    # FAST RULE – insurance product codes
    # ======================================================
    if re.search(r"\bbh\s*(tnds|vcx|dlqt|dlnd|bhtt|bhvc|bhld|bhcn)\b", text):
        # print("4")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.92,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["bh_product"],
            "source": "bh_product_rule"
        }
    # ======================================================
    # FAST RULE – khien bh package
    # ======================================================
    if "khien bh" in text:
        # print("5")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.93,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["khien_bh"],
            "source": "bh_package_rule"
        }
    # ======================================================
    # FAST RULE – phi bh payment
    # ======================================================
    if re.search(r"\b(phi|nop|dong|tt)\s*bh\b", text):
        # print("6")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["bh_payment_short"],
            "source": "bh_payment_short_rule"
        }
    # ======================================================
    # FAST RULE – marine insurance (tau / hang hoa)
    # ======================================================
    if re.search(r"\bbao hiem\s*(tau|hang hoa|hang hai|cargo)\b", text):
        # print("7")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.93,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["marine_insurance"],
            "source": "bh_marine_rule"
        }

    # ======================================================
    # FAST RULE – insurance contract
    # ======================================================
    if "bao hiem" in text and "hop dong" in text:
        # print("8")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.92,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["bao_hiem_hop_dong"],
            "source": "bh_contract_rule"
        }

    # ======================================================
    # FAST RULE – insurance company code
    # ======================================================
    if contains_any(text, INSURANCE_COMPANIES) and re.search(r"\bphi\b|\bdong\b|\bthu\b", text):
        # print("9")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["insurance_company_code"],
            "source": "bh_company_rule"
        }
    # ======================================================
    # FAST RULE – insurance PAYMENT
    # ======================================================
    if contains_any(text, INSURANCE_PAYMENT):
        # print("10")
        return {
            "cate": "bh_phi_nhan_tho",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["insurance_payment"],
            "source": "bh_payment_rule"
        }

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.7 + 0.05 * score)
        # print("11")

        return {
            "cate": "bh_phi_nhan_tho",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_02_bh_phi_nhan_tho"
        }
    # print("12")
    return None