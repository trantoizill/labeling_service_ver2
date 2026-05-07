from process_cate.utils import normalize, load_keywords, keyword_match_score, contains_any
import re

KEYWORDS = load_keywords("Keywords_20_cate/keyword_giao_dich/cate_05_ccq.txt")
CCQ_CODES = load_keywords("process_cate/process_giao_dich/ccq.txt")
FUND_CONTEXT = [
    "ccq",
    "chung chi quy",
    "quy dau tu"
]
TRANSACTION_WORDS = [
    "mua",
    "ban",
    "thanh toan",
    "rut",
    "nhan tien",
    "giao dich",
    "chi tra",
    "chuyen khoan"
]
def predict(ft_content, ten_kh=None):
    text = normalize(ft_content)
    
    ten_kh = normalize(ten_kh)
    if "quan ly quy dau tu mb" in ten_kh or "mbamc" in ten_kh or "mbam co ltd" in ten_kh:
        # print(ten_kh)
        return None 
    if "green" in ten_kh or "food" in ten_kh:
        return None 
    if "rut von ut" in text or "nap von ut" in text:
        return None
    if "payoo dc" in ten_kh or "coffee" in ten_kh:
        return None
    if any(re.search(rf"\b{re.escape(code.lower())}\b", ten_kh) for code in CCQ_CODES):
        return {
            "cate": "chung_chi_quy",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["fund_transaction"],
            "source": "ccq_fund_code_rule"
        }
    if len(text.split()) < 3: 
        return None
    # print(text)
    if len(text) < 7:
        text = ""
    # ======================================================
    # FAST RULE – CCQ transaction
    # ======================================================

    if contains_any(text, ["ccq", "chung chi quy","mbvf"]):
        return {
            "cate": "chung_chi_quy",
            "proba": 0.95,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ccq"],
            "source": "ccq_token_rule"
        }
    # rule bán ccq
    if "tien ban ccq" in text:
        return {
            "cate": "chung_chi_quy",
            "proba": 0.97,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["tien ban ccq"],
            "source": "ccq_redemption_rule"
        }
    
    # ======================================================
    # FAST RULE – fund code detection
    # ======================================================
    if contains_any(text, FUND_CONTEXT) and contains_any(text, TRANSACTION_WORDS):
        return {
            "cate": "chung_chi_quy",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["fund_transaction"],
            "source": "ccq_fund_code_rule"
        }
    
    # ======================================================
    # FAST RULE – detect CCQ transaction
    # ======================================================
    if any(re.search(rf"\b{re.escape(code)}\b", text) for code in CCQ_CODES) and contains_any(text, TRANSACTION_WORDS):
        return {
            "cate": "chung_chi_quy",
            "proba": 0.93,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["ccq_code"],
            "source": "ccq_token_rule"
        }
    # ======================================================
    # FAST RULE – fund transaction
    # ======================================================
    if "quy dau tu" in text and contains_any(text, TRANSACTION_WORDS):
        return {
            "cate": "chung_chi_quy",
            "proba": 0.9,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["quy dau tu"],
            "source": "ccq_fund_transaction_rule"
        }

    score, matched = keyword_match_score(text, KEYWORDS)

    if score >= 2:
        proba = min(1.0, 0.8 + 0.05 * score)
        return {
            "cate": "chung_chi_quy",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_05_chung_chi_quy"
        }
    return None
