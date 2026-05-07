from process_cate.utils import normalize, load_keywords, keyword_match_score, contains_any
import re
KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_giao_dich/cate_08_cong_chung.txt"
)

CONG_CHUNG_CONTEXT = [
    "phi",
    "le phi",
    "tt",
    "thanh toan",
    "van phong",
    "vp",
    "hd",
    "hop dong",
    "the chap",
    "ho so",
    "uy quyen",
    "sao y",
    "cong chung vien",
    "Phong Cong Chung",
    "congchung",
    "ho so cong chung"
]
    
PERSON_BLOCK_WORDS = {
    "tien",
    "phi",
    "tt",
    "thanh",
    "toan",
    "chuyen",
    "hd",
    "hop",
    "dong",
    "cho",
    "cty",
    "cong",
    "ty"
}

STRONG_KEYWORDS = [
    "phi cong chung",
    "le phi cong chung",

    "tien cong chung",
    "tt tien cong chung",
    "thanh toan tien cong chung",
    "chuyen tien cong chung",

    "tt phi cong chung",
    "thanh toan phi cong chung",
    "chuyen tien phi cong chung"
]


def _has_cong_chung_context(text: str) -> bool:
    return any(k in text for k in CONG_CHUNG_CONTEXT)


# COMMON_LASTNAMES = {
#     "nguyen","tran","le","pham","hoang","phan",
#     "vu","vo","dang","bui","do","ho","ngo",
#     "duong","ly","truong",
#     "quach","ta","mai","cao","luu","chu","ton",
#     "trinh","ha","lam","dang","vuong"
# }

# def _is_person_cong_chung(text: str) -> bool:

#     tokens = text.split()

#     for i in range(len(tokens) - 2):

#         if tokens[i+1] == "cong" and tokens[i+2] == "chung":

#             if tokens[i] in COMMON_LASTNAMES:
#                 return True

#     return False
COMMON_LASTNAMES = {
    "nguyen","tran","le","pham","hoang","phan",
    "vu","vo","dang","bui","do","ho","ngo",
    "duong","ly","truong", "quach", "thuy", "ha", "dinh", "trang"
    "mai", "luong", "ta", "phung", "bach", "tu",
    "doan", "du", "dong", "ma", "mai", "phung",
    "thai", "to", "tong", "trinh", "tu", "van"
}

NONE_CONG_CHUNG = [
    "tien luong",
    "tt luong",
    "thanh toan tien mua",
    "tien ship cong chung",
    "thanh toan mot phan tien",
    "thanh toan cuoc",
    "chuyen tra tien",
    "thanh toan tien thue",
    "ship",
    "dong bhxh",
    "luong thang",
    "gui xe",
    "dich thuat",
    "grab",
    "ship",
    "van chuyen",
    "dat coc",
    "cho vay",
    "vay",
    "lai",
    "mua xe",
    "mua ban",
    "phat nguoi",
    "topup",
    "nap tien",
    "hoc phi",
    "hoc vien",
    "bao hiem"
]
LEGAL_CONTEXT_ONLY = [
    "hop dong",
    "dat coc",
    "the chap",
    "uy quyen",
    "cho vay"
]

def _is_person_cong_chung(text: str):

    tokens = text.split()

    for i in range(len(tokens) - 2):

        if tokens[i+1] == "cong" and tokens[i+2] == "chung":

            # check họ VN
            if tokens[i] in COMMON_LASTNAMES:
                return True

            # hoặc tên có 2-3 token trước
            if i >= 1:
                if tokens[i-1] in COMMON_LASTNAMES:
                    return True
            if "cong chung" in text:
                # nếu pattern giống tên người → reject
                if re.search(r"(nguyen|tran|le|pham)\s+\w+\s+cong\s+chung", text):
                    return True

    return False

def predict(ft_content, ten_kh=None):

    text = normalize(ft_content)
    ten_kh = normalize(ten_kh)
    if any(k in text for k in NONE_CONG_CHUNG):
        return None
    if "cong chung" in ten_kh and 2 < len(ten_kh.split()) < 5:
        if ten_kh in text:
            return None
        
        # 🚫 chặn tên người
    if _is_person_cong_chung(text):
        # ✅ nếu có context giao dịch → vẫn cho qua
        if not _has_cong_chung_context(text):
            # print("3")
            return None
    # nếu chỉ là context pháp lý → reject
    if contains_any(text, LEGAL_CONTEXT_ONLY) and not contains_any(text, ["phi", "le phi", "thanh toan"]):
        return None
    if "congchung" in text:
        if not contains_any(text, ["phi", "tt", "thanh toan", "chuyen tien"]):
            return None
        
    # print(text)
    if "congchung" in text:
        return {
            "cate": "phi_cong_chung",
            "proba": 0.95,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["strong_pattern"],
            "source": "cate_08_cong_chung_strong"
        }


    score, matched = keyword_match_score(ten_kh, KEYWORDS)

    if score >= 2:
        # 🔒 phải có context tổ chức
        if contains_any(ten_kh, ["van phong", "vp", "cong ty"]):
            return {
                "cate": "phi_cong_chung",
                "proba": round(min(1.0, 0.7 + 0.1 * score), 2),
                "used_tenkhdoiung": True,
                "used_ft_content": False,
                "matched_keywords": matched,
                "source": "cate_08_cong_chung"
            }
    # 🔥 strong keyword
    if any(k in text for k in STRONG_KEYWORDS):
        # print("1")
        return {
            "cate": "phi_cong_chung",
            "proba": 0.95,
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": ["strong_pattern"],
            "source": "cate_08_cong_chung_strong"
        }

    
    score, matched = keyword_match_score(text, KEYWORDS)
    
    if score >= 1:
        proba = min(0.9, 0.75 + 0.05 * score)

        # print("3")
        return {
            "cate": "phi_cong_chung",
            "proba": round(proba, 2),
            "used_ft_content": True,
            "used_tenkhdoiung": bool(ten_kh),
            "matched_keywords": matched,
            "source": "cate_08_cong_chung"
        }
    # print("4")
    return None