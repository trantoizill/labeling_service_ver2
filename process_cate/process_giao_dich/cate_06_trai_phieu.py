from process_cate.utils import normalize, load_keywords, keyword_match_score
import re 
KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_06_trai_phieu.txt")

CODES = load_keywords("process_cate/process_giao_dich/traiphieu.txt")
def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)
    ten_kh = normalize(ten_kh)
    if "ccq" in text:
        return None
    if "trai phieu bat" in text or "hoa hong" in text:
        return None
    
    if any(re.search(rf"\b{re.escape(code.lower())}\b", text) for code in CODES):
        return {
            "cate": "trai_phieu",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": "fund_transaction",
            "source": "cate_06_trai_phieu"
        }
    
    if len(text.split()) < 3: 
        return None
    # print(text)
    if len(text) < 7:
        text = ""
    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.8 + 0.05 * score)
        return {
            "cate": "trai_phieu",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_06_trai_phieu"
        }
    
    if "trai phieu" in text or "traiphieu" in text:
         return {
        "cate": "trai_phieu",
        "proba": 0.9,
        "used_ft_content": True,
        "used_tenkhdoiung": bool(ten_kh),
        "matched_keywords": "fund_transaction",
        "source": "cate_06_trai_phieu"
        }  
        
    if "bond" in text or "abond" in text:
        if "chung khoan" in ten_kh:
            return {
                "cate": "trai_phieu",
                "proba": score,
                "used_ft_content": True,
                "used_tenkhdoiung": bool(ten_kh),
                "matched_keywords": "fund_transaction",
                "source": "cate_06_trai_phieu"
            }
    
    return None
