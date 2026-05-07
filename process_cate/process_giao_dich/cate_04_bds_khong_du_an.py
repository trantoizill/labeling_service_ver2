import re
from process_cate.utils import normalize, load_keywords, keyword_match_score

# ===== LOAD KEYWORDS =====
KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_04_bds_khong_du_an.txt")

# Strong keywords (hard rule)
BDS_STRONG = [
    "chuyen tien mua dat",
    "chuyen tien mua nha",
    "thanh toan mua can ho",
    "chuyen tien lo dat",
    "chuyen tien thua dat",
    "dat coc can ho",
    "dat coc can chung cu",
    "dat coc thua dat",
    "dat coc lo dat",
    "thua dat",
    "thua dat so",
    "can ho so",
    "thanh toan lo dat",
    "thanh toan tien cho can ho",
    "coc lo dat thua",
    "coc mua nha dat",
]

# Exclude keywords
EXCLUDE_KEYWORDS = [
    "mua gcn",
    "coc tour",
    "coco",
    "tam ung",
    "chi thuong",
    "vat tu",
    "vat lieu",
    "thiet bi",
    "nha hang",
    "hoan tra",
    "xe",
    "tra lai",
    "dat hang",
    "muon tien",
    "dat san lap",
    "vay tien",
    "nhan cuoi",
    "nhan cong",
    "coca",
    "nop thue",
    "thue tncn",
    "le phi truoc ba",
    "tro cap",
    "binh chua",
    "so do",
    "tra coc",
    "coc don",
    "mst",
    "ban vang",
    "hoan 1 phan",
    "hoan thue",
    "nhan su",
    "ung tien",
    "tien thue",
    "coc hd",
    "khi ga",
    "thuoc da",
    "dat truoc",
    "vay tra",
    "hop tac",
    "thue thu nhap",
    "bo sung von",
    "xay nha",
    "xay dung",
    "thue dat",
    "thue nha",
    "phi cong chung",
    "nhap hang",
    "vay",
    "cho muon",
    "chuyen ho",
    "mua hang",
    "hop dong thue",
    "so tu phap", "hoa don so", "thi cong", "cong trinh", "tien cong", 
    "tra tien cho cty", "san xuat", "cho vay", "rut tien", "tien vay", "bu them", 
    "chuyen tien sang", "bu dap", "xuat khau", "hoan lai", "phi duy tri", "tien phong", "san lap",
]

# Regex cho trường hợp viết liền
REGEX_PATTERNS = [
    r"chuyen\s*tien\s*mua\s*(nha|dat|can\s*ho|canho|chung\s*cu|chungcu)",
    r"dat\s*coc\s*(nha|dat|can\s*ho|canho|chung\s*cu|chungcu)",
        # ===== NEW (SAFE) =====
    r"(ck|tt)\s*(mua)\s*(nha|dat|can\s*ho|lo\s*dat|thua\s*dat)",
    r"thanh\s*toan\s*(can\s*ho|nha|lo\s*dat|thua\s*dat)",
    r"(coc|dat\s*coc).*(dat|nha|can\s*ho|lo\s*dat|thua\s*dat)",
    r"thua\s*\d+.*to\s*(ban\s*do)?\s*\d+",
    r"mua\s*dat.*(thua\s*\d+|to\s*\d+)",
    r"(coc).*(lo\s*dat).*(thua\s*\d+|to\s*\d+)",
    r"gop\s*mua\s*(dat|nha)",
    r"hop\s*dong\s*mua\s*ban\s*(nha|dat)",
    r"(thua\s*\d+.*to\s*\d+|to\s*\d+.*thua\s*\d+)",
    r"(tra\s*het|tat\s*toan).*(mua\s*(dat|nha))",
    r"(coc).*(thua\s*\d+.*to\s*\d+)",
    # ===== NEW RECALL SAFE =====
    r"tat\s*toan.*(mua\s*(dat|nha)|hop\s*dong.*dat)",
    r"(con\s*lai).*(mua\s*(dat|nha))",
    r"(dot\s*\d+).*(mua\s*(dat|nha))",
    r"(ck|chuyen\s*khoan).*(mua\s*(dat|nha))",
    r"mua\s*dat\s*(tds|tdds)?",
    r"(gui).*(mua\s*(dat|nha))",
    r"(coc).*(nha\s*\w*\d+)",
    r"(tien\s*coc\s*(dat|nha))",
    # bổ sung case thực tế bị miss
    r"nop\s*tien\s*mua\s*(nha|can\s*ho|dat)",
    r"mua\s*(can\s*ho|nha).*\d+",
    r"ck\s*tien\s*mua\s*(dat|nha)",
    r"thanh\s*toan\s*tien\s*mua\s*(dat|nha|can\s*ho)",
    r"coc\s*(lo\s*dat|dat|nha)\s*\w*\d*",
    r"mua\s*lo\s*dat",
    r"(chuyen\s*nhuong).*(dat|nha)",
    r"mua\s*lai\s*quyen\s*su\s*dung\s*dat",
    r"hop\s*dong.*mua\s*ban.*(nha|dat|can\s*ho)",
    r"thanh\s*toan.*hop\s*dong.*(nha|dat|can\s*ho)",
    r"coc\s*(can\s*ho|nha|dat|lo\s*dat).*",
    r"(dat\s*coc).*(can\s*ho|nha|dat|lo\s*dat)",
    r"(coc).*(thua\s*\d+)",
    r"(coc).*(to\s*\d+)",
    r"(khach\s*coc).*(dat|nha|can\s*ho)?",
    r"\d+\s*thang\s*coc.*(nha|can\s*ho)?",
]

# ===== CONFIG =====
MIN_AMOUNT = 20_000_000


# ===== HELPER =====
def match_exclude(text):
    return any(k in text for k in EXCLUDE_KEYWORDS)
# def match_exclude(text):
#     k = next((k for k in EXCLUDE_KEYWORDS if k in text), None)
#     return k is not None, k
def is_real_estate_context(text):
    # ❌ chỉ loại các case rất chắc chắn KHÔNG phải BĐS
    if any(x in text for x in [
        "bhxh",
        "tro cap",
        "bao hiem",
    ]):
        return False

    # ❌ loại mua hàng rõ ràng
    if any(x in text for x in [
        "mua hang",
        "hoa don",
        "vat tu",
        "thiet bi",
        "gas",
        "nem",
        "camera"
    ]):
        return False
    # ❌ loại vay/mượn dù có BĐS
    if any(x in text for x in [
        "vay",
        "muon",
        "cho muon",
        "tra no",
        "tra tien muon",
    ]):
        return False
    # ❌ loại tat toan KHÔNG liên quan BĐS
    if "tat toan" in text:
        if not any(x in text for x in ["dat", "nha", "can ho", "hop dong"]):
            return False

    # ❗ FIX: cho phép "nop", "phi", "thue"
    # chỉ loại nếu KHÔNG có context BĐS
    if any(x in text for x in ["thue", "phi"]):
        if not any(x in text for x in ["dat", "nha", "can ho", "chuyen nhuong"]):
            return False

    return True

def match_strong(text):
    matched = []

    # match keyword cứng
    for kw in BDS_STRONG:
        if kw in text:
            matched.append(kw)

    # match regex
    for pattern in REGEX_PATTERNS:
        if re.search(pattern, text):
            matched.append(pattern)

    return matched


def valid_amount(amount):
    if amount is None:
        return False
    return abs(amount) >= MIN_AMOUNT

def is_valid_coc(text):
    if "coc" not in text:
        return True

    # ❌ loại nếu có dấu hiệu không phải BĐS
    if any(x in text for x in [
        "nhap hang",
        "tour",
        "xe",
        "vf",
        "hang",
        "san pham"
    ]):
        return False
    
    NON_BDS_OBJECTS = [
        "nem", "thep", "ca phe", "tom", "xe", "cerato",
        "hang", "san pham", "vat tu", "thiet bi",
        "tour", "pax", "khach san", "hotel",
    ]

    if any(x in text for x in NON_BDS_OBJECTS):
        return False

    # phải có context BĐS rõ
    if any(x in text for x in [
        "dat", "nha", "can ho", "lo dat", "thua dat", "bat dong san",
        "thua", "to ban do", "can", "lo"
    ]):
        return True
    
    # ✅ case: coc + số + format giống BĐS
    if re.search(r"coc.*\d+", text) and any(x in text for x in ["can", "lo", "thua"]):
        return True

    # thửa đất
    if re.search(r"thua\s*\d+.*to\s*\d+", text):
        return True

    return False


# ===== MAIN FUNCTION =====
def predict(ft_content, ten_kh=None, amount=None):
    text = normalize(ft_content)
    text = re.sub(r"(muadat)", "mua dat", text)
    text = re.sub(r"(tiencoc)", "tien coc", text)
    text = re.sub(r"(chuyenmuadat)", "chuyen mua dat", text)
    text = re.sub(r"(muacanho)", "mua can ho", text)
    text = re.sub(r"(chuyenkhoan)", "chuyen khoan", text)
    text = re.sub(r"(tiendat)", "tien dat", text)
    text = re.sub(r"(tiendatcoc)", "tien dat coc", text)
    text = re.sub(r"(chuyentiendat)", "chuyen tien dat", text)
    text = re.sub(r"(chuyentiendatcoc)", "chuyen tien dat coc", text)

    # ===== TẦNG 1: EXCLUDE =====
    if "du an" in text:
        return None
    
    if any(x in text for x in [
        "kho bac",
        "ubnd",
        "hoi dong nhan dan",
        "chung tu",
    ]):
        # print("1")
        return None
    
    if re.search(r"(muon\s*mua|tra\s*tien\s*muon)", text):
        return None

    # ===== TẦNG 2: AMOUNT FILTER =====
    if not valid_amount(amount):
        # print("2")
        return None
    
    if re.search(r"\b(mua nhan|hoan coc|dau gia|hoan tien|mua mu)\b", text):
        # print("3")
        return None
    
    if len(text.split()) < 3:
        if not any(x in text for x in ["mua dat", "mua nha", "mua can ho", "coc dat"]):
            # print("4")
            return None
        
    if "thanh toan lan" in text:
        if any(x in text for x in ["dat", "nha", "can ho", "lo dat", "thua dat", "bat dong san", "thua", "to ban do"]):
            if not match_exclude(text):
                return {
                "cate": "bds_khong_du_an",
                "proba": 0.95,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": "binh",
                "source": "rule_binh",
            }
        
    t = text.replace(" ", "")      
    if any(
        k in t
        for k in [
            "tiencocdat",
            "cocnha",
            "muadat",
            "thanhtoanmuacanho",
            "thanhtoanmuadat",
            "thanhtoanmuanha",
            "tiendatcocnhadat",
            "muabangcnqsddat",
            "coclodat",
            "tiencocthuadat",
            "muabannhao",
            "muacanho",
            "datcocnhadat",
            "tiendatcocthuadat",
            "tiendatcocnhadat",
            "muadatthua",
            "datcocbatdongsan",
            "datcocbds",
            "muadattds",
            "muanhadat",
            "muabatdongsan",
            "cocmuabatdong",
            "thanhtoanbatdongsan",
            "coccanho",
            "cocnhadat",
            "cocloddat",
            "cocdat",
            "cocmuanhadat",
            "coctiendat",
            "coctiennha",
            "tiencoctong",
            "ckdatcoclan",
            "cocbosung",
            "cocmuachungcu",
            "muabancanho",
            "tienmuanha",
            "tiencanho",
        ]
    ):
        if not match_exclude(text) or "tmcp tien phong" in text:
            return {
                "cate": "bds_khong_du_an",
                "proba": 0.95,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": "binh",
                "source": "rule_binh",
            }
    if "tnhh" not in text:
        if "hh" in text:
            # print("5")
            return None

    if not is_valid_coc(text):
        # print("6")
        return None
    
    if re.search(r'\bmua nha\b', text) and is_real_estate_context(text):
        if not match_exclude(text):
            return {
                "cate": "bds_khong_du_an",
                "proba": 0.95,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": "binh",
                "source": "rule_mua nha",
            }
    # print(text)
    # print(match_exclude(text))  
    if match_exclude(text):
        # print("xoa")
        return None


    # ===== TẦNG 3: STRONG KEYWORD =====
    strong_matched = match_strong(text)
    if strong_matched:
        return {
            "cate": "bds_khong_du_an",
            "proba": 0.95,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": strong_matched,
            "source": "cate_04_bds_khong_du_an_strong"
        }
    
    if not is_real_estate_context(text):
        return None

    # ===== TẦNG 4: FALLBACK KEYWORD =====
    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2 or (score >= 1 and any(x in text for x in ["dat", "nha", "can ho"])):
        proba = min(1.0, 0.85 + 0.05 * score)
        return {
            "cate": "bds_khong_du_an",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_04_bds_khong_du_an"
        }

    return None 