# ================================
# IMPORTS
# ================================
import re
from process_cate.utils import normalize, load_keywords, keyword_match_score

# ================================
# LOAD KEYWORDS (FALLBACK)
# ================================
KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_03_bds_du_an.txt"
)

# ================================
# CONFIG
# ================================
MIN_AMOUNT = 20_000_000

# BDS keywords
STRONG_BDS_KEYWORDS = [
    "mua dat",
    "dat coc",
    "coc mua dat",
    "chuyen nhuong dat",
    "mua nha",
    "coc mua nha",
    "bat dong san",
    "chuyen tien mua",
    "chuyen tien dat",
    "bo sung tien can",
    "nop tien dot",
    "thanh toan dot",
    "tt dot",
    "booking",
    "mua can ho",
    "coc tien mua can ho",
    "thanh toan mua",
    "mua lo",
    "nop tien mua lo",
    "coc thien chi",
    "dam bao ma can",
    "ma can",
    "ban giao",
    "nhan ban giao",
    "quyen so huu",
    "so huu can ho",
    "coc phong",
]

MEDIUM_BDS_KEYWORDS = [
    "thua dat",
    "to ban do",
    "dien tich",
    "hop dong",
    "lo dat",
    "nen dat",
    "can ho",
    "can cc",
    "chung cu",
    "phong ngu",
    "block",
    "toa",
    "tang",
    "stu",
    "lk",
]

# Explicit project keywords
PROJECT_KEYWORDS = [
    "du an",
    "duan",
]

# Not enough to confirm "project"
RESIDENTIAL_AREA_KEYWORDS = [
    "khu do thi",
    "kdt",
    "khu dan cu",
    "kdc",
    "khu a",
    "khu b",
    "khu c",
    "khu 1",
    "khu 2",
    "khu 3",
    "khu 4",
    "khu 5",
    "khu 6",
    "khu 7",
    "khu 8",
]

KNOWN_PROJECT_NAMES = {
    "lapura": "LaPura",
    "noble palace": "Noble Palace",
    "vista": "Vista",
    "noxh": "NOXH",
    "vhgg": "VHGG",
    "vhcg": "VHCG",
    "kcn dai thang": "KCN Dai Thang",
    "landmark": "Landmark",
    "sunwah": "Sunwah",
    "sacomreal": "Sacomreal",
    "thao dien": "Thao Dien",
    "vincom": "Vincom",
    "vinhomes": "Vinhomes",
    "phuc khang": "Phuc Khang",
    "goldmark": "Goldmark",
    "eco smart city": "Eco Smart City",
    "amata": "Amata",
    "simona heights": "Simona Heights",
    "picity": "PiCity",
    "thang long phuoc an": "Thang Long Phuoc An",
    "msq": "MSQ",
    "mtr ocp3": "MTR OCP3",
    "hpomr": "HPOMR",
    "homie city": "Homie City",
    "lumiere bayfront ocp1": "Lumiere Bayfront OCP1",
    "hado charm villas": "Hado Charm Villas",
    "vhsc": "VHSC",
    "ijc hoa loi": "IJC Hoa Loi",
}

KNOWN_PROJECT_ABBREVIATIONS = [
    "vhgg",
    "vhcg",
    "noxh",
    "msq",
    "vhsc",
    "hpomr",
    "mtr",
    "ocp1",
    "ocp3",
]

GEOGRAPHIC_KEYWORDS = [
    "ha noi",
    "tp hcm",
    "ho chi minh",
    "sai gon",
    "can tho",
    "hai phong",
    "da nang",
    "hue",
    "nha trang",
    "phan rang",
    "long an",
    "tien giang",
    "dong nai",
    "binh duong",
    "ba ria",
    "vung tau",
    "quang nam",
    "quang ngai",
    "binh dinh",
    "phu yen",
    "khanh hoa",
    "nui thanh",
    "rach xuyen",
    "tam tien",
    "tam xuan",
    "lang giang",
    "dien ban",
    "dien nam",
    "lai nghi",
    "phuoc thanh",
]

NEGATIVE_KEYWORDS = [
    "hoan tien",
    "tra lai",
    "hoan coc",
    "huy coc",
    "refund",
    "vay",
    "muon",
    "chuyen tien ho",
    "tam ung",
    "ung von",
    "hoan phi",
    "hoan lai phi",
    "tra phi",
    "ung truoc",
    "ung tien",
    "phi dich vu",
    "phi dv",
    "hhmg",
    "hoan tra",
    "hoan booking",
]

NON_REAL_ESTATE_CONTEXT = [
    "hoc phi",
    "vien phi",
    "benh vien",
    "bao hiem",
    "xang dau",
    "cuoc van chuyen",
    "ship hang",
    "mua xe",
    "sua xe",
    "dich vu internet",
]

# Đây là các ngữ cảnh có chữ "du an" nhưng thường không phải giao dịch mua bán BĐS dự án
PROJECT_NON_PURCHASE_CONTEXT = [
    "ban quan ly du an dau tu ha tang",
    "dau tu ha tang",
    "thanh toan cho so chung tu",
    "khoi luong hoan thanh",
    "khoi luong xay lap",
    "thi cong",
    "lap dat",
    "tu van",
    "hddv",
    "bao tri",
    "kinh phi bao tri",
    "vat tu",
    "thiet bi",
    "tram",
    "tba",
    "22kv",
    "kcn",
    "hoa hong du an",
    "chien dich truyen thong",
    "quang ba thuong hieu",
    "thue khoan",
]

# Tín hiệu ý định mua/cọc/booking BĐS
TRANSACTION_INTENT_KEYWORDS = [
    "mua",
    "dat coc",
    "coc",
    "booking",
    "chuyen nhuong",
    "nop tien",
    "thanh toan dot",
    "tt dot",
    "dot",
    "dam bao ma can",
    "ma can",
    "coc thien chi",
]

# ================================
# REGEX PATTERNS
# ================================
PATTERN_THUA_DAT = re.compile(r"\bthua\s*\d+\b", re.IGNORECASE)
PATTERN_TO_BANDO = re.compile(r"\bto\s*ban\s*do\s*\d+\b", re.IGNORECASE)
PATTERN_DIEN_TICH = re.compile(r"\b\d+\s*m2\b", re.IGNORECASE)

PATTERN_TAM_UNG = re.compile(
    r"(?:tam\s*ung|ung\s*von|ung\s*tien|ung\s*truoc)",
    re.IGNORECASE,
)
PATTERN_HOAN_PHI = re.compile(
    r"(?:hoan\s*phi|tra\s*phi|hoan\s*lai\s*phi)",
    re.IGNORECASE,
)

# pattern 1: du an / duan
# PATTERN_DU_AN = re.compile(r"\bdu\s*an\b|\bduan\b", re.IGNORECASE)
PATTERN_DU_AN = re.compile(r"\bdu\s*an\b|\bduan\b|du\s*an[a-z0-9]+", re.IGNORECASE)
# extract after du an / duan
PATTERN_PROJECT_NAME_DU_AN = re.compile(
    r"(?:du\s*an|duan)\s+(?P<name>[a-z\d\s\.\-]{2,}?)(?:\s+(?:ma|trace|gd|giao dich)\b|$)",
    re.IGNORECASE,
)

# pattern 2: DA abbreviation
PATTERN_DA_TOKEN = re.compile(r"\bda\b", re.IGNORECASE)
PATTERN_PROJECT_NAME_DA = re.compile(
    r"\bda\s+(?P<name>[a-z\d\s\.\-]{2,}?)(?:\s+(?:ma|trace|gd|giao dich)\b|$)",
    re.IGNORECASE,
)

PATTERN_GEOGRAPHIC = re.compile(
    r"\b(?:%s)\b" % "|".join(re.escape(x) for x in GEOGRAPHIC_KEYWORDS),
    re.IGNORECASE,
)

PATTERN_ADDRESS_LIKE = re.compile(
    r"\b(?:xa|phuong|quan|huyen|tinh|duong|ap|thon|kp)\b",
    re.IGNORECASE,
)

PATTERN_LO_BLOCK = re.compile(
    r"\blo\s*[a-z]?\d+\b|\bcan\s*\d+([./]\d+)*\b|\bch\d{2,}\b|\blk\d+[-./]?\d*\b",
    re.IGNORECASE,
)

PATTERN_DOT_PAYMENT = re.compile(
    r"\b(?:tt\s*dot|dot\s*\d+|thanh\s*toan\s*dot)\b",
    re.IGNORECASE,
)

PATTERN_CAN_CODE = re.compile(
    r"\b(?:ma\s*can|ch\d{2,}|lk\d+[-./]?\d*)\b",
    re.IGNORECASE,
)

# ================================
# UTILS
# ================================
def contains_any(text, keywords):
    return any(k in text for k in keywords)


def has_transaction_intent(text):
    if contains_any(text, TRANSACTION_INTENT_KEYWORDS):
        return True
    if PATTERN_DOT_PAYMENT.search(text):
        return True
    if PATTERN_CAN_CODE.search(text):
        return True
    return False


def is_non_purchase_project_context(text):
    return contains_any(text, PROJECT_NON_PURCHASE_CONTEXT)


def bds_score(text):
    score = 0
    matched = []

    for kw in STRONG_BDS_KEYWORDS:
        if kw in text:
            score += 2
            matched.append(kw)

    for kw in MEDIUM_BDS_KEYWORDS:
        if kw in text:
            score += 1
            matched.append(kw)

    if PATTERN_THUA_DAT.search(text):
        score += 2
        matched.append("regex:thua_dat")
    if PATTERN_TO_BANDO.search(text):
        score += 2
        matched.append("regex:to_bando")
    if PATTERN_DIEN_TICH.search(text):
        score += 1
        matched.append("regex:dien_tich")
    if PATTERN_LO_BLOCK.search(text):
        score += 1
        matched.append("regex:lo_block")
    if PATTERN_DOT_PAYMENT.search(text):
        score += 1
        matched.append("regex:dot_payment")
    if PATTERN_CAN_CODE.search(text):
        score += 1
        matched.append("regex:can_code")
    if PATTERN_DOT_PAYMENT.search(text) and PATTERN_CAN_CODE.search(text):
        score += 2
        matched.append("combo:dot_can")
    if "mua dat" in text and PATTERN_DU_AN.search(text):
        score += 2
        matched.append("combo:mua_dat_du_an")

    return score, matched


def is_known_project_name(name):
    name = (name or "").strip().lower()
    if not name:
        return False, 0.0

    for key in KNOWN_PROJECT_NAMES:
        if key == name or key in name:
            return True, 0.95

    if name in KNOWN_PROJECT_ABBREVIATIONS:
        return True, 0.90

    if len(name) <= 2:
        return False, 0.05

    if PATTERN_GEOGRAPHIC.search(name) and not re.search(
        r"\b(?:heights|city|tower|vista|park|landmark|charm|lumiere|homie|ocp)\b",
        name,
    ):
        return False, 0.10

    if PATTERN_ADDRESS_LIKE.search(name):
        return False, 0.10

    if any(c.isdigit() for c in name):
        if re.search(r"(?:td|lo|lk|tbd)\s*\d+", name):
            return False, 0.15
        return True, 0.65
    
    if re.search(r"\b[a-z]+\s*\d{2,}\b", name):
        return True, 0.7

    return True, 0.55


def is_rejection_pattern(text):
    if PATTERN_TAM_UNG.search(text):
        return True, "tam_ung_pattern"
    if PATTERN_HOAN_PHI.search(text):
        return True, "hoan_phi_pattern"
    if contains_any(text, NEGATIVE_KEYWORDS):
        return True, "negative_keyword"
    if contains_any(text, NON_REAL_ESTATE_CONTEXT):
        return True, "non_real_estate_context"
    return False, None


def extract_du_an_signal(text):
    """
    Pattern 1: 'du an/duan' + context BDS
    """
    if not PATTERN_DU_AN.search(text):
        return False, None, 0.0, "no_du_an"

    pm = PATTERN_PROJECT_NAME_DU_AN.search(text)
    if not pm:
        return True, None, 0.75, "du_an_no_name"

    project_name = pm.group("name").strip()
    known, conf = is_known_project_name(project_name)
    if known:
        return True, project_name, max(conf, 0.78), "du_an_with_project"

    return True, project_name, 0.62, "du_an_soft"


def extract_da_signal_strict(text, bds_s):
    """
    Pattern 2: 'DA' + context BDS (STRICT)
    """
    if not PATTERN_DA_TOKEN.search(text):
        return False, None, 0.0, "no_da"

    # Giảm ngưỡng nhẹ để bắt thêm case thiếu
    if bds_s < 2 and not has_transaction_intent(text):
        return False, None, 0.0, "da_bds_too_weak"

    has_property_object = bool(
        re.search(
            r"\b(can ho|can|lo dat|lo|thua|nen dat|chung cu|cc|phong ngu|stu|lk|ch\d+|p\d+\.\d+|[a-z]\d{3,4})\b",
            text,
        )
    ) or bool(PATTERN_CAN_CODE.search(text))

    if not has_property_object:
        return False, None, 0.0, "da_no_property_object"

    pm = PATTERN_PROJECT_NAME_DA.search(text)
    if not pm:
        return False, None, 0.0, "da_no_project_tail"

    project_name = pm.group("name").strip()

    looks_geo_only = PATTERN_GEOGRAPHIC.search(project_name) and not re.search(
        r"\b(?:tower|heights|vista|city|park|block|msq|vhgg|vhcg|noxh|picity|homie|ocp)\b",
        project_name,
    )

    if looks_geo_only:
        high_conf_struct = bds_s >= 4 and bool(
            PATTERN_LO_BLOCK.search(text) or PATTERN_CAN_CODE.search(text)
        )
        if not high_conf_struct:
            return False, project_name, 0.12, "da_geo_only_reject"

    known, conf = is_known_project_name(project_name)
    if known:
        return True, project_name, max(conf, 0.82), "da_strict_known"

    if bds_s >= 4 and has_property_object:
        return True, project_name, 0.74, "da_strict_high_bds"

    return False, project_name, 0.20, "da_unknown_reject"


def calculate_proba(score, base=0.80):
    return min(0.98, round(base + 0.035 * score, 2))

NEGATIVE_SOFT = [
    "hoa don", "xay lap", "chuyen nhuong", "vat tu", "xay dung", "tu van"
]

def valid_amount(amount):
    if amount is None:
        return False
    return abs(amount) >= MIN_AMOUNT


# ================================
# MAIN PREDICT
# ================================
def predict(ft_content, ten_kh=None, amount=None):
    if not ft_content:
        return None

    text = normalize(ft_content)
    # print(text)

    if len(text) < 16:
        return None 
    
    # doanh số phải lớn hơn hoặc bằng 20tr
    if not valid_amount(amount):
        # print("2")
        return None

    if "chuyen tien" in text and len(text.split()) < 7:
        if not (
            "du an" in text
            or "mua dat" in text
            or "can ho" in text
        ):
            return None
    if any(k in text for k in NEGATIVE_SOFT) and "du an" not in text:
        return None

    if "hop dong" in text:
        if "thanh toan" in text:
            if "mua" not in text and not has_transaction_intent(text):
                return None 

    if any(
        keyword in text
        for keyword in [
            "laptop", "bu dap", "baotri", "ho tro", "nhan cong", "sal",
            "phi in", "dien nuoc", "giai ngan", "tien an", "gia cong",
            "cong no", "toan phi thue",
            "pcdt", "bao tri", "thuong du an", "pdv",
            "vay thanh toan", "tien luong", "thuong nong", "phi dich",
            "hoa hong", "hhmg", "tam ung hh", "phi hh",
            "an uong", "thi cong", "hoan lai coc", "hoan ung",
            "hoan coc", "hoan tien", "hoan tra", "thanh toan vat",
            "tien thue", "van chuyen", "nop lai",
            "toan luong", "chi phi", "da thanh toan", "phi gioi thieu", "o to", 
            "tam ung", "tien dien", "thep", "thiet bi", "goi thau", "moi gioi", 
            "chiet khau", "khao sat", "lap dat", "da chuyen du"
        ]
    ):
        return None

    keywords1 = [
        "tt dot", "thanh toan dot", "can", "coc", "nha o",
        "hdmb", "dknv", "dat cho lo", "mua dat", "tien dot",
        "nop tien mua", "nop tien lo"
    ]

    keywords2 = [
        "tt dot", "thanh toan dot", "hdmb", "nha o",
        "dknv", "tt lo", "nop tien mua", "nop tien lo", "booking"
    ]

    if any(re.search(rf"\b{k1}\b", text) for k1 in keywords1) and "du an" in text:
        return {
            "cate": "bds_du_an",
            "proba": 1.0,
            "score": 100,
            "amount": amount,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "can du an",
            "source": "rule_binh",
        }

    if any(k1 in text for k1 in keywords2) and re.search(r"\bda\b", text):
        return {
            "cate": "bds_du_an",
            "proba": 1.0,
            "score": 100,
            "amount": amount,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "can du an",
            "source": "rule_binh",
        }
    # Quick reject
    if "tt cho ct" in text:
        return None
    if "chi phi" in text and "mua" not in text:
        return None
    if "van duan" in text:
        return None

    # reject non-related patterns first
    is_reject, reject_reason = is_rejection_pattern(text)
    if is_reject:
        return None

    # reject các ngữ cảnh "du an" mang tính thi công/hạ tầng/dịch vụ
    # trừ khi có ý định giao dịch BĐS rõ ràng
    if is_non_purchase_project_context(text) and not has_transaction_intent(text):
        return None

    # base BDS detection
    bds_s, bds_matched = bds_score(text)
    if bds_s == 0:
        return None

    has_strong_keyword = any(kw in text for kw in STRONG_BDS_KEYWORDS)
    if not has_strong_keyword and bds_s < 2:
        return None

    has_intent = has_transaction_intent(text)

    # Pattern 1: du an / duan
    has_du_an, du_an_name, du_an_conf, du_an_reason = extract_du_an_signal(text)
    if has_du_an:
        # Siết điều kiện để giảm false positive
        allow_du_an = (bds_s >= 3) or (has_intent and bds_s >= 2)  or (du_an_conf >= 0.78)
        if allow_du_an and bds_s >= 2:
            total_score = bds_s + 3
            proba = max(0.90, calculate_proba(total_score, base=0.82))
            return {
                "cate": "bds_du_an",
                "proba": proba,
                "score": total_score,
                "amount": amount,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": bds_matched + [f"du_an:{du_an_name}_{du_an_conf}_{du_an_reason}"],
                "source": "rule_engine_bds_du_an_v11_duan_da_intent_guard",
            }

    # Pattern 2: DA + BDS context (strict)
    has_da, da_name, da_conf, da_reason = extract_da_signal_strict(text, bds_s)
    if has_da:
        total_score = bds_s + 2  # DA thấp hơn DU AN để giữ precision
        proba = max(0.90, calculate_proba(total_score, base=0.80))
        return {
            "cate": "bds_du_an",
            "proba": proba,
            "score": total_score,
            "amount": amount,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": bds_matched + [f"da:{da_name}_{da_conf}_{da_reason}"],
            "source": "rule_engine_bds_du_an_v11_duan_da_intent_guard",
        }

    # Fallback keywords: chỉ mở cho DU AN/DUAN
    kw_score, kw_matched = keyword_match_score(text, KEYWORDS)
    if kw_score >= 2 and PATTERN_DU_AN.search(text) and bds_s >= 2 and has_intent:
        proba = min(0.95, 0.80 + 0.04 * kw_score)
        return {
            "cate": "bds_du_an",
            "proba": round(proba, 2),
            "score": kw_score + bds_s,
            "amount": amount,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": bds_matched + kw_matched,
            "source": "keyword_fallback_bds_du_an_v11",
        }

    return None