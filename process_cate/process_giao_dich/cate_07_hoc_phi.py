from process_cate.utils import normalize, load_keywords, keyword_match_score
import re

# ===== LOAD KEYWORDS =====
KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_07_hoc_phi.txt")

# ===== REGEX RULE (CLEAN + PRODUCTION) =====
REGEX_PATTERN = r"""
(chuyen|nop|dong|ck|gui|thanh\s+toan)\s+(tien\s*)?hoc
(hoc\s+them)|
(ck\s+hoc(\s+them)?)|
(phi\s+hoc(\s+tap)?)|
(dong\s+tien\s*hoc)|
(chuyen\s+tien\s*hoc)|
(nop\s+tien\s*hoc)|
(tien\s+khoa\s+hoc)|
(chi\s+phi\s+hoc(\s+tap)?)|
(tien\s*hoc\s*thang(\s+\d{1,2})?)|
(tien\s*hoc\s*cho)|
(tien\s*hoc\s*them)|
(chuyen\s+tien\s+khoa\s+hoc)
"""

REGEX = re.compile(REGEX_PATTERN, re.VERBOSE)
TIEN_HOC = [
"tien hoc","chuyen tien hp","dhgtdj"
]
TRUONG_HOC = [
    "thcs","trung hoc co so","thpt","trung hoc pho thong"
]
def contains_any(text, keywords):
    return any(kw in text for kw in keywords)
# ===== NORMALIZE EXTEND (fix miss case) =====
def normalize_plus(text):
    text = normalize(text)
    
    # fix dính chữ phổ biến
    text = re.sub(r'tienhoc', 'tien hoc', text)
    # thay dấu . bằng space
    text = re.sub(r'[.\-]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    
    return text

def is_name_phi_hoc_case(text):
    """
    Detect case: tên người chứa 'phi hoc' + chuyen tien
    """
    # có 'phi hoc' và 'chuyen tien'
    if "phi hoc" in text and ("chuyen tien" in text or "chuyen khoan" in text):
        
        # KHÔNG có các từ học phí thật
        if not re.search(r'(tien hoc|hoc phi|dong hoc|nop hoc|hoc them)', text):
            
            # khoảng cách gần nhau → khả năng cao là tên người
            if re.search(r'phi hoc.{0,20}chuyen tien|chuyen tien.{0,20}phi hoc', text):
                return True

    return False
# ===== PREDICT =====
def predict(ft_content, ten_kh=None):
    text = normalize_plus(ft_content)
    ten_kh = normalize(ten_kh)
    # print(text)
    # ===== REMOVE FALSE POSITIVE =====
    if is_name_phi_hoc_case(text):
        return None
    if "hoc bong" in text:
        return None
    if "lai xe" in text or "laixe" in text:
        return None
    if "mien giam" in text or "ho tro" in text:
        return None
    
    if re.findall(r'hp\s*t\d+', text) or re.findall(r'hp\s*thang\d+', text.replace(" ","")):
        return {
            "cate": "hoc_phi",
            "proba": 0.1,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "binh",
            "matched_regex": None,
            "source": "rule_binh_ft"
        }
    if contains_any(text, TIEN_HOC):
        return {
            "cate": "hoc_phi",
            "proba": 0.1,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "binh",
            "matched_regex": None,
            "source": "rule_tien_hoc"
        }   
    
    #Binh check ten_kh
    
    if "truongtieuhoc" in ten_kh.replace(" ","") or "truong tieu hoc" in ten_kh:
        return {
            "cate": "hoc_phi",
            "proba": 0.1,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "binh",
            "matched_regex": None,
            "source": "rule_binh"
        } 
    # print(ten_kh)
    if contains_any(ten_kh, TRUONG_HOC):
        return {
            "cate": "hoc_phi",
            "proba": 0.1,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "binh",
            "matched_regex": None,
            "source": "rule_truong_hoc"
        }
    # ===== 1. KEYWORD MATCH =====
    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.9 + 0.05 * score)
        return {
            "cate": "hoc_phi",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "matched_regex": None,
            "source": "cate_07_hoc_phi_keyword"
        }
    if "hoc phi" in text:
        return {
            "cate": "hoc_phi",
            "proba": 0.95,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "matched_regex": None,
            "source": "cate_07_hoc_phi_in_text"
        }

    # ===== 2. REGEX MATCH (bắt miss case) =====
    regex_match = REGEX.search(text)
    if regex_match:
        return {
            "cate": "hoc_phi",
            "proba": 0.85,  # thấp hơn keyword 1 chút
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": [],
            "matched_regex": regex_match.group(),
            "source": "cate_07_hoc_phi_regex"
        }

    return None