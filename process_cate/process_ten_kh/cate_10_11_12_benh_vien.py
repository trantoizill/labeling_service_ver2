from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name, contains_any
import re

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_10_11_12_benh_vien.txt"
)
SPECIALTY_MAP = {
    "phu_san": ["phu san", "san phu khoa", "san nhi", "phusan"],
    "nhi": ["nhi", "nhi dong", "tre em", "bvnhi"],
    "nam_khoa": ["nam khoa"],
    "phu_khoa": ["phu khoa"],
}

TYPE_MAP = {
    "trung_uong": ["trung uong", "198", "108", "175", "103", "viet duc", "thong nhat", "bach mai", "tw", "huu nghi", "cho ray", "c da nang", "bvbm", "bvtw"],
    "quoc_te": ["quoc te", "international", "qt", "dkqt"],
    "tu_nhan": ["tu nhan", "phong kham", "cty",
    "ctcp",
    "tnhh",
    "co phan",
    "cong ty",
    "tap doan", "ct", "cttnhh", "pk"]
}
# def _detect_subtypes(text: str):
#     specialties = []
#     types = []

#     # detect specialty
#     for name, kws in SPECIALTY_MAP.items():
#         if contains_any(text, kws):
#             specialties.append(name)

#     # detect type
#     for name, kws in TYPE_MAP.items():
#         if contains_any(text, kws):
#             types.append(name)

#     return specialties, types
def _match_keyword(text, text_ns, kw):
    kw_ns = kw.replace(" ", "")

    # keyword ngắn (<=3 ký tự) → phải match whole word
    if len(kw) <= 3:
        return re.search(rf"\b{re.escape(kw)}\b", text) is not None

    # keyword dài → cho phép match substring
    return kw in text or kw_ns in text_ns
def _detect_subtypes(text: str):
    specialties = []
    types = []

    text_ns = text.replace(" ", "")

    # ===== SPECIALTY =====
    for name, kws in SPECIALTY_MAP.items():
        for kw in kws:
            if _match_keyword(text, text_ns, kw):  # ✅ FIX HERE
                specialties.append(name)
                break

    # ===== TYPE =====
    for name, kws in TYPE_MAP.items():
        for kw in kws:
            if _match_keyword(text, text_ns, kw):  # ✅ FIX HERE
                types.append(name)
                break

    return specialties, types

# =================================================
# helpers
# =================================================
def contains_whole_word(text: str, words):
    for w in words:
        if re.search(rf"\b{re.escape(w)}\b", text):
            return True
    return False

# Ngữ cảnh xác nhận "Tâm Anh" là bệnh viện
TAM_ANH_CONTEXT = [
    "benh vien",
    "bv",
    "da khoa",
    "hospital",
    "y khoa",
    "phu san",
    "nhi",
    "rang ham mat",
]

def _is_valid_tam_anh_context(text: str) -> bool:
    """
    'tam anh' chỉ hợp lệ nếu có ngữ cảnh bệnh viện
    """
    if "tam anh" not in text:
        return True

    return any(ctx in text for ctx in TAM_ANH_CONTEXT)


# =================================================
# HARD NEGATIVE (lọc vendor/supplier/hospitality)
# =================================================
HARD_NEGATIVE = [

    # hospitality / food / momo / zalopay
    "hospitality", "restaurant", "coffee", "tea", "food",
    "cantin", "cang tin", "cangteen", "nha an", "quan an",
    "zalopay", "baokim", "9pay", "cangtin",
    "nha thuoc", "can tin", "bep an", "suat an", "b ep an",

    # education
    "hoc vien",
    "truong",
    "thcs", "thpt",
    "cao dang",
    "vien dao tao",
    "thu vien",
    "trung tam tin hoc",

    # gov / admin
    "so y te",
    "cuc y te",
    "ban quan ly",
    "phong quan ly",
    "bch",
    "cdcs",

    # supplier / vendor / distributor
    "thiet bi",
    "tb",
    "ttb",
    "tbi",
    "trang tb",
    "vat tu",
    "dung cu",
    "xuat nhap khau",
    "san xuat",
    "thuong mai",
    "cong nghe y te",
    "duoc",
    "duoc pham",
    "hoa chat",
    "group",
    "logistics",
    "technology",
    
    # vien tong, telecom
    "vien thong",
    "truyen thong",
    "buu chinh",
    "tap doan vien thong",
    "cong nghe thong tin",
]
Y_TE_PROVIDER_NEGATIVE = [
    "thiet bi",
    "vat tu",
    "dung cu",
    "trang tb",
    "xuat nhap khau",
    "thuong mai",
    "cong nghe",
    "duoc",
    "hoa chat",
]
CLINIC_VALID_CONTEXT = [
    "medical",
    "y te",
    "benh",
    "hospital",
    "da khoa",
    "phong kham"
]
def _valid_clinic(text: str):
    if "clinic" not in text:
        return False

    return contains_any(text, CLINIC_VALID_CONTEXT)

# def _is_y_te_provider(text: str) -> bool:
#     if "y te" not in text:
#         return False

#     if contains_any(text, Y_TE_PROVIDER_NEGATIVE):
#         return False

#     return True



# =================================================
# CORE bắt buộc
# =================================================
HOSPITAL_CORE = [
    "benh vien",
    "phong kham",
    "trung tam y te",
    "tt y te",
    "medical center",
    "hospital",
    "bv",
    "vien huyet hoc"
]
def _is_invalid_momo(text: str) -> bool:
    """
    Nếu có momo thì BẮT BUỘC phải có benh vien / phong kham
    """
    if "momo" not in text:
        return False

    return not contains_any(text, ["benh vien", "phong kham", "clinic", "hospital", "bv"])

MEDICAL_PROVIDER_CORE = [
    # "tiem chung",
    "trung tam y te",
    "phong kham",
    "benh vien",
    "hospital",
    "medical center"
]

# def _has_medical_provider(text):
#     if not contains_any(text, MEDICAL_PROVIDER_CORE):
#         return False

#     if contains_any(text, Y_TE_PROVIDER_NEGATIVE):
#         return False

#     return True
def _has_medical_provider(text):
    text_ns = text.replace(" ", "")

    # ✅ case đầy đủ
    if contains_any(text, MEDICAL_PROVIDER_CORE):
        if not contains_any(text, Y_TE_PROVIDER_NEGATIVE):
            return True

    # ✅ case PK nhưng phải có ngữ cảnh y tế
    if "pk" in text.split():
        if contains_any(text, ["khoa", "da lieu", "rang ham mat", "y te"]):
            return True

    # ✅ case viết liền
    if "phongkham" in text_ns:
        return True

    return False
# def _has_compact_bv_pattern(text: str) -> bool:
#     if not re.search(r"\bbv[a-z0-9]{2,}", text):
#         return False

#     # ❗ loại vendor / tech / thiết bị
#     if contains_any(text, Y_TE_PROVIDER_NEGATIVE):
#         return False

#     return True
def _has_compact_bv_pattern(text: str) -> bool:
    text_ns = text.replace(" ", "")  # ✅ ADD

    if (
        re.search(r"\bbv[a-z0-9]{2,}", text)
        or "benhvien" in text_ns  # ✅ ADD
        or "hospital" in text_ns
        or "phongkham" in text_ns # ✅ ADD
    ):
        if contains_any(text, Y_TE_PROVIDER_NEGATIVE):
            return False
        return True

    return False
# =================================================
# MAIN
# =================================================
def predict(ten_kh):

    text = normalize(ten_kh)

    # 1️⃣ person
    # ✅ nếu có tín hiệu bệnh viện thì KHÔNG được coi là person
    if is_person_name(text):
        if not (
            _has_compact_bv_pattern(text)
            or contains_any(text, HOSPITAL_CORE)
            or contains_any(text.replace(" ", ""), ["benhvien", "phongkham", "bv"])
        ):
            # print("1")
            return None
    # keyword momo
    if _is_invalid_momo(text):
        # print("2")
        return None

    # 2️⃣ tam anh name
    if not _is_valid_tam_anh_context(text):
        # print("3")
        return None

    # 3️⃣ HARD NEGATIVE
    if contains_any(text, HARD_NEGATIVE):
        # print("4")
        return None   
    text_ns = text.replace(" ", "")  # ✅ ADD

    has_core = (
        contains_whole_word(text, HOSPITAL_CORE)
        or contains_any(text_ns, [k.replace(" ", "") for k in HOSPITAL_CORE])  # ✅ NEW
        or _valid_clinic(text)
        or _has_compact_bv_pattern(text)
    )
    # has_core = contains_whole_word(text, HOSPITAL_CORE) or _valid_clinic(text) or _has_compact_bv_pattern(text)   # ✅ ADD
    has_provider = _has_medical_provider(text)
    
    text_ns = text.replace(" ", "")
    if text_ns.startswith("bv") and not contains_any(text, HARD_NEGATIVE):
        # tránh các case noise kiểu bv + random
        if len(text_ns) >= 6:  # đủ dài để là tổ chức
             has_core = True
                
    if not (has_core or has_provider):
        # print("5")
        return None

    # 5️⃣ optional scoring (tăng confidence thôi, KHÔNG quyết định)
    score, matched = keyword_match_score(text, KEYWORDS)
    proba = min(1.0, 0.9 + 0.03 * score)
#     subtype = _detect_subtype(text)

#     if subtype:
#         cate_name = f"benh_vien_{subtype}"
#     else:
#         cate_name = "benh_vien"
    specialties, types = _detect_subtypes(text)
    type_set = set(types)
    text_ns = text.replace(" ", "")

    # ===== FIX COMPACT BV PATTERN =====
    if text_ns.startswith("bv"):
        if "nhi" in text_ns and "nhi" not in specialties:
            specialties.append("nhi")

        if ("tw" in text_ns or "trunguong" in text_ns) and "trung_uong" not in types:
            types.append("trung_uong")
    # ===== RULE NGOẠI LỆ =====
#     # Nếu có cả quoc_te và tu_nhan
#     if "quoc_te" in type_set and "tu_nhan" in type_set:
#         # print("quoc_te")
#         cate_name = "benh_vien_quoc_te"
#     elif "tu_nhan" in type_set and "trung_uong" in type_set:
#         # print("tu_nhan")
#         cate_name = "benh_vien_tu_nhan"
#     else:

#         cate_parts = []

#         # Ưu tiên specialty trước
#         for sp in specialties:
#             cate_parts.append(f"benh_vien_{sp}")

#         # Sau đó đến type
#         for tp in types:
#             cate_parts.append(f"benh_vien_{tp}")

#         if cate_parts:
#             cate_name = "_".join(cate_parts)
#         else:
#             cate_name = "benh_vien"

    cate_parts = []

    # 1️⃣ Specialty luôn ưu tiên giữ nếu có
    for sp in specialties:
        # print("6")
        cate_parts.append(f"benh_vien_{sp}")

    # 2️⃣ Xử lý type theo priority

    if "quoc_te" in type_set:
        # print("7")
        cate_parts.append("benh_vien_quoc_te")

    elif "tu_nhan" in type_set and "trung_uong" in type_set:
        # print("8")
        cate_parts.append("benh_vien_tu_nhan")

    else:
        for tp in types:
            # print("9")
            cate_parts.append(f"benh_vien_{tp}")

    if cate_parts:
        # print("10")
        cate_name = ".".join(cate_parts)
    else:
        # print("11")
        cate_name = "benh_vien"


    # print("12")
    return {
        "cate": cate_name,
        "proba": round(proba, 2),
        "used_tenkhdoiung": True,
        "used_ft_content": False,
        "matched_keywords": matched + ["hospital_core"],
        "source": "benh_vien_strong_core_rule_v2"
    }
