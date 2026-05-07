from process_cate.utils import normalize, load_keywords, keyword_match_score, contains_any
import re

KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_01_bh_nhan_tho.txt")

EXCLUDE = ["bhxh", "bao hiem xa hoi", "bhyt", "than the"]

INSURANCE_PROVIDER_CODES = [
    "mbal", "mblife",
    "aia", "manulife", "prudential",
    "generali", "daiichi", "sunlife",
    "chubb", "hanwha"
]

INSURANCE_COMPANY_NAMES = [
    "mb ageas", "mbageas", "mb ageas life",
    "aia", "manulife", "prudential",
    "generali", "daiichi", "sunlife",
    "chubb", "hanwha"
]

INSURANCE_NEGATIVE = [
    "hoan tien", "refund", "boi thuong", "chi thuong", "agency",
    "claim", "chi tra", "quyen loi", "thu lao","thi chung chi","VAY TIEN MAT","Thanh toan thu nhap","RUT CO TUC",
    "thuong kinh doanh thang","tt luong","hoan phi du","aia chuyen ds", "internal",
    # 🔥 ADD NEW
    "bao tuc", "bao tuc dac biet",
    "hoa hong", "thuong dai ly",
    "tro cap", "phu cap",
    "ky quy", "hoan tra ky quy",
    "tam ung",
    "thi chung chi", "le phi thi",
    "chung chi dai ly",
    "cong tac phi", "viettel thuho"
]
SYSTEM_NEGATIVE_PATTERNS = [
    "claims payment",
    "surrender",
    "partial withdrawal",
    "full surrender",
    "withdrawal",
    "huy bo muc bao hiem",
    "cham dut hop dong"
]

WEAK_NEGATIVE = [
    "chuyen tien", "ck", "chuyen khoan",
    "transfer", "noi bo", "tam ung", "hoan ung"
]

STRONG_PATTERNS = [
    "tthdmbal","ttbhdk",
    "mblife", "s1tt", "ttbhmbal"
]

MOMO_PATTERNS = [
    "momo", "cashin", "nap tien", "vi dien tu"
]

INSURANCE_POSITIVE = [
    "dong phi", "nop phi", "phi bao hiem",
    "bao hiem", "premium", "phi dinh ky",
    "nop phi bh"
]
TRANSFER_INTENT = [
    "chuyen tien",
    "chuyen khoan",
    "ck",
    "transfer",
    "tt",
    "thanh toan"
]

# ------------------ HELPERS ------------------

# def has_provider_code(text):
#     return bool(re.search(r"\b(mbal|mblife|aia|manulife|prudential|generali|daiichi|sunlife|chubb|hanwha)\w*\b", text))
def has_provider_code(text):
    return bool(re.search(
        r"\b(mbal|mblife|ttbhmbal|tthdmbal|aia|manulife|prudential|generali|daiichi|sunlife|chubb|hanwha)\w*\b",
        text
    ))

def has_company_name(text):
    return contains_any(text, INSURANCE_COMPANY_NAMES)

def has_strong_pattern(text):
    return contains_any(text, STRONG_PATTERNS)

def has_positive_intent(text):
    return contains_any(text, INSURANCE_POSITIVE) or "dinh ky" in text or "dinhky" in text

def is_momo_noise(text):
    return contains_any(text, MOMO_PATTERNS)

ECOM_PATTERNS = ["ecom", "mbttqt", "mbttnd"]

def is_ecom(text):
    return contains_any(text, ECOM_PATTERNS)

# ------------------ MAIN ------------------

def predict(ft_content, ten_kh=None, amount=None):
    text = normalize(ft_content)
    # print(text)
    tenkh = normalize(ten_kh) if ten_kh else ""
    # print(tenkh)
    # print(len(text.split()))
    if "tttdmbal" in text:
        # print("1")
        return None
    if contains_any(text, SYSTEM_NEGATIVE_PATTERNS):
        # print("2")
        return None
    
    has_provider = has_provider_code(text) or has_company_name(tenkh)
    has_company = has_company_name(tenkh)
    strong_pattern = has_strong_pattern(text)
    positive_intent = has_positive_intent(text)
    if len(text.split()) < 5 and not (has_provider or has_company or strong_pattern):
        # print("thiếu chữ")
        # print("3")
        return None
    if "transfer to account no" in text:
        # print("4")
        return None
    if "chuyen tien" in text and len(text.split()) < 7 and not has_provider:
        # print("5")
        return None


    # ------------------ BLOCK ------------------

    if contains_any(text, EXCLUDE):
        # print("6")
        return None
    if contains_any(text, INSURANCE_NEGATIVE):
        # print("7")
        return None

    if has_provider and contains_any(text, INSURANCE_NEGATIVE):
        # print("8")
        return None

    # chặn momo noise
    if is_momo_noise(text) and not positive_intent:
        # print("9")
        return None

    # chặn transfer yếu
    if has_provider and contains_any(text, WEAK_NEGATIVE) and not positive_intent:
        # print("10")
        return None
    # ❌ tiền vào → không phải mua BH
    if amount is not None and amount > 0:
        # print("11")
        return None

    # ------------------ SCORE ------------------

    score, matched = keyword_match_score(text, KEYWORDS)

    # ------------------ DECISION ------------------

    pass_rule = False

    has_transfer = contains_any(text, TRANSFER_INTENT)

    # 🔥 STRONG RULE: merchant insurance + tiền ra
    if has_provider and amount is not None and amount < 0:
        pass_rule = True
        # 🔥 NEW RULE: merchant bảo hiểm + intent đóng phí (KHÔNG cần transfer)
    elif (has_provider or strong_pattern) and positive_intent:
        pass_rule = True
    # RULE 1: FT rõ + có bảo hiểm + có transfer
    if has_provider and has_transfer and positive_intent:
        pass_rule = True

    # RULE 2: TEN_KH là công ty BH + có transfer
    elif has_company and has_transfer:
        pass_rule = True

    # RULE 3: provider + strong pattern
    elif has_provider and strong_pattern:
        pass_rule = True

    # RULE 4: keyword mạnh
    elif score >= 2 and has_transfer:
        pass_rule = True
    # 🔥 NEW RULE: strong pattern + intent → accept
    elif strong_pattern and positive_intent:
        pass_rule = True

    # 🔥 RULE 2: provider + pattern hệ thống
    elif has_provider and strong_pattern:
        pass_rule = True

    # 🔥 RULE 3: keyword mạnh
    elif score >= 2 and (has_transfer or has_provider):
        pass_rule = True

    # # 🔥 RULE 4: provider + intent
    # elif has_provider and positive_intent:
    #     pass_rule = True
        
    elif has_provider and is_ecom(text):
        pass_rule = True

    # ------------------ OUTPUT ------------------

    if pass_rule:
        if has_provider or has_company:
            proba = max(0.85, 0.75 + 0.05 * score)
        else:
            proba = min(1.0, 0.75 + 0.05 * score)

        return {
            "cate": "bh_nhan_tho",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_01_bh_nhan_tho"
        }
    # print("12")
    return None