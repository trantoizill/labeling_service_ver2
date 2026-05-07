import unicodedata
import re
from typing import List, Tuple


def normalize(text: str) -> str:
    """
    Chuẩn hóa text nâng cao:
    - lower
    - bỏ dấu
    - bỏ ký tự đặc biệt
    - chuẩn hóa khoảng trắng
    - ⭐ map synonym (BDS, dia oc → bat dong san)
    """

    if not text:
        return ""
    text = re.sub(r"-\s*Ma giao dich/ Trace\s*\d{6}", "", text)
    text = re.sub(r"-\s*Trace\s*\d{6}", "", text)
    text = re.sub(r"Trace", "", text)
    text = re.sub(r"\b\d{6}\b", "", text)
    text = text.lower()
    text = re.sub(r"ma giao dich", "", text)
    # bỏ dấu
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    # bỏ ký tự đặc biệt
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # chuẩn hóa space
    text = re.sub(r"\s+", " ", text).strip()
    # ⭐ FIX từ bị tách kiểu "than  h", "bi  nh"
    text = text.replace("  ", " ")


    # ==================================================
    # ⭐⭐ SYNONYM MAP – QUAN TRỌNG NHẤT ⭐⭐
    # ==================================================
    REPLACE_MAP = {
        # BĐS
        "bds": "bat dong san",
        "dia oc": "bat dong san",
        "nha dat": "bat dong san",
        
        # # ⭐ thêm cực quan trọng
        # "pt": "phat trien",
        # "dv": "dich vu",
        # "ql": "quan ly",
        # "dt": "dau tu",

        # viết tắt công ty
        "cty": "cong ty",
        "ctcp": "cong ty co phan",
        "ct cp": "cong ty co phan",
        "tnhh": "trach nhiem huu han",

    }

    for k, v in REPLACE_MAP.items():
        # text = text.replace(k, v)
        text = re.sub(r"\b" + k + r"\b", v, text)

    return text



def load_keywords(path: str) -> list[str]:
    """
    Load keyword từ file txt
    - mỗi dòng 1 keyword
    - auto normalize
    """
    keywords = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            kw = normalize(line.strip())
            if kw:
                keywords.append(kw)
    return keywords


def keyword_match_score(text: str, keywords: list[str]) -> tuple[int, list[str]]:
    """
    Trả về:
    - số keyword match
    - danh sách keyword match
    """
    matched = []
    for kw in keywords:
        if kw in text:
            matched.append(kw)
    return len(matched), matched


# def contains_any(text: str, keywords: List[str]) -> bool:
#     """
#     True nếu text chứa ít nhất 1 keyword
#     """
#     if not text or not keywords:
#         return False

#     text = normalize(text)

#     for kw in keywords:
#         if kw in text:
#             return True

#     return False
def contains_any(text: str, keywords: List[str]) -> bool:
    """
    True nếu text chứa keyword theo WORD boundary
    tránh match kiểu: bv trong dbv
    """
    if not text or not keywords:
        return False

    text = normalize(text)

    for kw in keywords:
        kw = normalize(kw).strip()
        pattern = r"\b" + re.escape(kw) + r"\b"

        if re.search(pattern, text):
            return True

    return False


def is_person_name(text: str) -> bool:
    """
    Heuristic nhận diện tên người Việt
    """
    if not text:
        return False

    text = normalize(text)
    tokens = text.split()

    # tên người thường 2–4 từ
    if not (2 <= len(tokens) <= 4):
        return False

    # toàn chữ cái
    if not all(token.isalpha() for token in tokens):
        return False

    # từ khóa pháp nhân / tổ chức / bảo hiểm
    ORG_KEYWORDS = {
        "cong", "ty", "tnhh", "co", "ltd",
        "bao", "hiem", "insurance", "life",
        "aia", "pru", "prudential", "manulife",
        "daiichi", "sunlife", "hanwha", "generali",
        "group", "corp", "jsc"
    }

    if any(token in ORG_KEYWORDS for token in tokens):
        return False

    return True
def is_english_keyword(keyword: str) -> bool:
    """
    Keyword được coi là tiếng Anh nếu:
    - chỉ chứa a-z
    - không có dấu tiếng Việt
    """
    if not keyword:
        return False

    keyword = keyword.lower()

    return bool(re.fullmatch(r"[a-z0-9 .&-]+", keyword))

ORG_CONTEXT_KEYWORDS = [
    # tiếng Việt
    "cong ty", "cty", "tnhh", "co phan", "tap doan",
    "tong cong ty", "doanh nghiep",
    "van phong", "chi nhanh",
    "truong", "hoc vien", "dai hoc",

    # tiếng Anh
    "company", "co.", "corp", "corporation",
    "ltd", "limited", "inc", "incorporated",
    "group", "holding", "holdings",
    "services", "service", "enterprise"
]
def english_keyword_allowed_for_org(
    text: str,
    keyword: str,
    is_person: bool
) -> bool:
    """
    Keyword tiếng Anh chỉ được match nếu:
    - không phải tên người
    - có ngữ cảnh công ty / tổ chức
    """

    if is_person:
        return False

    text = text.lower()
    keyword = keyword.lower()

    if keyword not in text:
        return False

    for ctx in ORG_CONTEXT_KEYWORDS:
        if ctx in text:
            return True

    return False
