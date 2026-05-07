from process_cate.utils import normalize, load_keywords, keyword_match_score, is_person_name, contains_any
import re

KEYWORDS = load_keywords(
    "Keywords_20_cate/keyword_ten_kh/cate_07_08_truong_hoc.txt"
)

# Các từ khóa ngữ cảnh xác nhận "cao đẳng" là TRƯỜNG
CAO_DANG_CONTEXT = [
    "truong",
    "hoc vien",
    "dao tao",
    "giao duc",
    "cd ",
    "cao dang nghe",
    "cao dang cong nghe",
    "cao dang y",
    "cao dang su pham",
    "college",
    "education"
]

def _is_valid_cao_dang_context(text: str) -> bool:
    """
    Chỉ cho phép 'cao dang' nếu có ngữ cảnh trường học đi kèm
    """
    if "cao dang" not in text:
        return True

    # phải có ít nhất 2 từ sau "cao dang"
    if re.match(r"^cao dang\s+[a-z]{1,3}$", text):
        return False

    return any(ctx in text for ctx in CAO_DANG_CONTEXT)

EDU_CONTEXT = [
    "truong",
    "thcs",
    "thpt",
    "tieu hoc",
    "cao dang",
    "dai hoc",
    "hoc sinh",
    "hoc phi",
    "lop",
    "giao duc",
]
HARD_NEGATIVE = [

    # ví / thanh toán
    "momo", "zalopay", "vnpay", "baokim", "payoo",

    # căn tin / dịch vụ
    "can tin", "cang tin", "canteen", "cangteen",
    "ki tuc xa", "ktx",
    "nha an", "quan an",
    "ky tuc xa",
    "thu vien",
    "quan ly ky tuc xa",
    "can teen",
    "canteen dh",
    "cangtin",
    "kafe",
    "coffee",
    "cafe",
    "tra sua",

    # vendor / thiết bị
    "thiet bi",
    "sach va thiet bi",
    "vat tu",
    "thuong mai",
    "san xuat",

    # tổ chức nội bộ
    "cong doan",
    "bch",
    "ban quan ly",
    "cdcs",
    "phong giao duc",
    "so giao duc",
    "nha xuat ban",
    "van phong",
    "vp ",
    "doan tn",
    "doan tncs",
    "hsv",
    "hoi sinh vien",
    "doan thanh nien",
    "bdh",
    "benh vien",

    # retail
    "nha thuoc",
    "hkd",
    "ho kinh doanh",
    
    # retail chain
    "coopsmile",
    "cheers",
    "fresh",
    
    "dao tao lai xe",
    "tt dao tao",
    "trung tam quan ly",
    "lai xe",
    "sat hach",
    "shlx",
    "thi lai",
    "hoc lai xe"

]
SCHOOL_CORE = [
    "truong",
    "hoc vien",
    "academy",
    "school",
    "university",
    "college",
    "gdtx",
    "gdnn",
    "gd nghe nghiep",
    "trung tam gd"
]
LEVEL_CORE = [
    "mam non",
    "mau giao",
    "tieu hoc",
    "thcs",
    "thpt",
    "dai hoc",
    "cao dang",
    "trung cap"
]
CORPORATE_NEGATIVE = [
    "cong ty",
    "cty",
    "ctcp",
    "tnhh",
    "co phan",
    "tap doan"
]
INTERNAL_ORG_NEGATIVE = [
    # ban điều hành / dự án
    "bdh",
    "du an",
    # "xay dung",
    # "xd ",
    # "tct",
    "tong cong ty",

    # tổ chức đoàn thể
    "doan thanh nien",
    "hoi sinh vien",
    "cong doan",

    # đơn vị phụ thuộc
    "truc thuoc",
    "ban quan ly",
    "tt ",
    "trung tam",
    "vien nghien cuu",
    
]
def _is_real_school_under_corp(text: str) -> bool:
    """
    Cho phép công ty nếu thực sự là trường phân cấp
    """
    levels = [
        "mam non",
        "mau giao",
        "tieu hoc",
        "thcs",
        "thpt",
        "dai hoc",
        "cao dang",
        "trung cap"
    ]

    if "truong" in text and any(lv in text for lv in levels):
        return True

    return False
def _has_school_pattern(text: str) -> bool:

    patterns = [
        r"truong\s*mam\s*non",
        r"truongmamnon",
        r"mamnon",
        
        r"hocvien[a-z]{5,}",
        r"daihoc[a-z]{3,}",
        r"truonghoc",
        
        r"\btruong\s+mn\b",

        r"truong\s*tieu\s*hoc",
        r"tieu\s*hoc",
        r"tieuhoc",

        r"thcs",
        r"thpt",

        r"truong\s*dh",
        r"truongdh",

        r"truong\s*cd",
        r"truongcd",
        
        r"ph\s+truong\s+dh",
        
        r"\bdhct\b",
        
        r"\btt\s+.*\btruong\b",
        
        #patern cho dh
        r"\bdh\s+[a-z]{3,}",
        r"\bdh\.[a-z]{2,}",
        r"\bdh[a-z]{4,}",
        # paterm cho trường trung cấp
        r"truong\s*trung\s*cap",
        
        #paterm cho trung tâm giáo dục
        r"gdtx",
        r"gdnn",
        r"gd\s*nghe\s*nghiep",
        r"trung\s*tam\s*gd",
        r"tt\s*gd",

        # ✅ ADD
        r"trungtamgdnn",
        r"trungtamgdtx",
        r"gdnn[-\s]*gdtx",
        r"gdtx[-\s]*gdnn",
        
        #paterm cho school
        r"\bschool\b",
        r"[a-z]+\s+school\b",
    ]

    for p in patterns:
        if re.search(p, text):
            return True

    return False
def _detect_levels(text: str):

    levels = set()

    # =========================================
    # 1. FULL PHRASE (ưu tiên cao nhất)
    # =========================================
    # if "mam non" in text or "mau giao" in text:
    #     levels.add("mam_non")
    if (
        "mam non" in text
        or "mau giao" in text
        or "mamnon" in text
    ):
        levels.add("mam_non")

    if "tieu hoc" in text:
        levels.add("tieu_hoc")

    if "trung hoc co so" in text or "thcs" in text:
        levels.add("thcs")

    if "trung hoc pho thong" in text or "thpt" in text or re.search(r"truong\s+pho\s+thong", text):
        levels.add("thpt")
        
    if "trung cap" in text:
        levels.add("trung_cap")
        
    # CDSP = cao đẳng sư phạm
    if "cdsp" in text:
        levels.add("cao_dang")
    # VMU = đại học hàng hải
    if "vmu" in text:
        levels.add("dai_hoc")
    # abbreviation standalone → đại học
    # if _detect_uni_abbrev(text):
    #     levels.add("dai_hoc")
    if any(x in text for x in ["cao dang"]):
        levels.clear()
        levels.add("cao_dang")

    elif _detect_uni_abbrev(text):
        levels.add("dai_hoc")


    # if "dai hoc" in text or "hoc vien" in text:
    #     levels.add("dai_hoc")
    # Chỉ cho phép hoc vien = dai_hoc
    # nếu KHÔNG có cấp học phổ thông/mầm non trước đó

    LOWER_LEVELS = {"mam_non", "tieu_hoc", "thcs", "thpt"}

    if (
        "dai hoc" in text
        or re.search(r"\bdaihoc[a-z]{3,}", text)
        or re.search(r"\btruongdaihoc[a-z]{3,}", text)
    ):
        levels.add("dai_hoc")

    elif re.search(r"\bhoc vien\s+(ky thuat|tai chinh|ngan hang|chinh tri)", text):
        if not levels.intersection(LOWER_LEVELS):
            levels.add("dai_hoc")

    if re.search(r"\btruong\s+cao\s+dang\b", text):
        levels.add("cao_dang")
        
    if re.search(r"\bdaihoc[a-z]{4,}", text):
        levels.add("dai_hoc")


    # =========================================
    # 2. ABBREVIATION (chỉ khi chưa có full)
    # =========================================
    # TH chỉ khi đi ngay sau "truong"
    if (
        "tieu_hoc" not in levels
        and re.search(r"\btruong\s+th\b", text)
    ):
        levels.add("tieu_hoc")
    # MN chỉ khi đi sau "truong"
    if (
        "mam_non" not in levels
        and re.search(r"\btruong\s*mn[a-z]*\b", text)
    ):
        levels.add("mam_non")
    # MN đứng đầu
    if (
        "mam_non" not in levels
        and re.search(r"\bmn\b", text)
    ):
        levels.add("mam_non")

    # DH chỉ khi đi sau "truong"
    if (
        "dai_hoc" not in levels
        and re.search(r"\btruong\s*dh[a-z]*\b", text)
    ):
        levels.add("dai_hoc")
    # DH đứng đầu chuỗi (ví dụ: DH NAMCANTHO)
    if (
        "dai_hoc" not in levels
        and re.search(r"^dh\s+[a-z]{3,}", text)
        and not contains_any(text, CORPORATE_NEGATIVE)
    ):
        levels.add("dai_hoc")
    # DH viết liền (vd: dhcongnghiep, dhbkhn)
    if (
        "dai_hoc" not in levels
        and re.search(r"\bdh[a-z]{3,}", text)
        and not contains_any(text, CORPORATE_NEGATIVE)
    ):
        levels.add("dai_hoc")

    # CD chỉ khi đi sau "truong"
    if (
        "cao_dang" not in levels
        and re.search(r"\btruong\s+cd\b", text)
    ):
        levels.add("cao_dang")
    # =========================================
    # 2. ABBREVIATION độc lập
    # =========================================

    if re.search(r"\bthcs\b", text):
        levels.add("thcs")

    if re.search(r"\bthpt\b", text):
        levels.add("thpt")

    # TH = Tiểu học
    if (
        re.search(r"\btruong\s+th\b", text)
        or re.search(r"\bth\s+so\s*\d+", text)
    ):
        levels.add("tieu_hoc")
        
    if re.search(r"\btruong\s+cao\s+dang", text):
        levels.add("cao_dang")
        
    if (
        re.search(r"\bdh\s+[a-z]{3,}", text)
    ):
        if not contains_any(text, CORPORATE_NEGATIVE):
            levels.add("dai_hoc")


    # =========================================
    # 3. HOC VIEN (có điều kiện context)
    # =========================================
    # if "hoc vien" in text or re.search(r"hocvien[a-z]{3,}", text):
    #     if any(ctx in text for ctx in [
    #         "dao tao",
    #         "giao duc",
    #         "ky thuat",
    #         "tai chinh",
    #         "ngan hang",
    #         "cong nghe",
    #         "university",
    #         "academy"
    #     ]):
    #         levels.add("dai_hoc")
    if "hoc vien" in text or re.search(r"hocvien[a-z]{5,}", text):
        if not levels.intersection(LOWER_LEVELS):
            # print("dai hoc")
            levels.add("dai_hoc")


    return sorted(levels)


def _has_edu_context(text: str) -> bool:
    return any(k in text for k in EDU_CONTEXT)
# tên trường viết tắt + person
# def _detect_uni_abbrev(text: str) -> bool:
#     return bool(re.search(r"\b(vmu|hcmut|hust|neu|ftu|ntu|vnu)\b", text))
def _detect_uni_abbrev(text: str) -> bool:
    # nhóm an toàn
    if re.search(r"\b(vmu|hcmut|hust|ntu|vnu)\b", text):
        return True

    # NEU rất ambiguous → cần context
    if re.search(r"\bneu\b", text):
        if any(ctx in text for ctx in [
            "dai hoc", "university", "hoc phi", "sinh vien", "lop", "khoa"
        ]):
            return True
        return False

    # FTU nhẹ hơn nhưng vẫn nên check
    if re.search(r"\bftu\b", text):
        if len(text.split()) <= 2:
            return True
        if "dai hoc" in text or "university" in text:
            return True
        return False

    return False
# xử lý các trường hợp viết liền có tt hd
def _has_strong_school_signal(text: str) -> bool:

    # hoc vien viết liền
    if re.search(r"hocvien[a-z]{5,}", text):
        return True

    # dai hoc viết liền
    if re.search(r"daihoc[a-z]{4,}", text):
        return True

    # DH abbreviation
    if re.search(r"\bdh[a-z]{4,}", text):
        return True
    #GDTX viết tắt
    if "gdtx" in text or "gdnn" in text:
        return True
    # TT GDNN GDTX viết liền / biến thể
    if re.search(r"(gdnn|gdtx)", text):
        return True

    if re.search(r"trungtamgd", text):
        return True

    # university abbreviation
    if _detect_uni_abbrev(text) and not is_person_name(text):
        return True

    # MN + person name (pattern đóng học phí)
    if re.search(r"\bmn\s+[a-z]{3,}", text):
        return True

    return False
def _has_mn_school_pattern(text: str) -> bool:
    # pattern đóng học phí: MN + tên trường + tên phụ huynh
    return bool(re.search(r"\bmn\s+[a-z]{3,}", text))
#rule cho các tên trường viết liền
def _has_glued_school_token(text: str) -> bool:
    return bool(
        re.search(
            r"\b(truong(mamnon|tieuhoc|thcs|thpt|tieuhocvathcs|daihoc|dh|caodang|cd|trungcap|tc)|hocvien|trungtamgd(nn|tx)?)[a-z]{2,}",
            text
        )
    )
TRUONG_ORG_CONTEXT = [
    "dao tao",
    "boi duong",
    "chinh tri",
    "si quan",
    "quan doi",
    "hoc vien",
    "giao duc",
    "can bo",
]
def _is_truong_org(text: str) -> bool:
    if not text.startswith("truong"):
        return False

    # ❗ loại trường hợp tên người giả
    if _is_fake_truong_person(text):
        return False

    return any(k in text for k in TRUONG_ORG_CONTEXT)
def _is_fake_truong_person(text: str) -> bool:
    """
    truong + si + tên riêng → khả năng cao là người
    """
    return bool(
        re.search(r"^truong\s+si\s+[a-z]{2,}(\s+[a-z]{2,})?$", text)
    )

def predict(ten_kh):
    text = normalize(ten_kh)
    
    # remove payment prefix
    # bắt các case hd tt truong hoc
    text = re.sub(r"^hd\s*\d+\s*", "", text)
    text = re.sub(r"\b\d+vnd\b", "", text)
    text = re.sub(r"\b\d{4,}\b", "", text)
    
    # bệnh viện đại học
    # if re.search(r"\b(bv|benh vien)\s+dai\s+hoc", text):
    #     # print("1")
    #     return None
    # 🚫 bệnh viện đại học (kể cả viết liền)
    if re.search(
        r"\b(bv|benhvien)\s*dai\s*hoc|\bbvdaihoc|\bbenhviendaihoc",
        text
    ):
        # print("1")
        return None
    # 🚫 FTU + transfer → không phải trường
    if re.search(r"\bftu\b", text) and "chuyen tien" in text:
        # print("2")
        return None
    # 🚫 truong si + tên riêng (false school)
    if _is_fake_truong_person(text):
        return None
    # 🚫 momo + school context → chỉ block khi KHÔNG phải đơn vị giáo dục rõ ràng
    if "momo" in text:
        if (
            ("gdtx" in text or "gdnn" in text or "school" in text)
            and not re.search(r"(trung\s*tam|tt).*?(gdtx|gdnn)", text)
        ):
            # print("3")
            return None
    # 🚫 trung tâm đào tạo lái xe
    if re.search(r"(trung tam|tt).*?(lai xe|sat hach|shlx)", text):
        # print("4")
        return None
    
    # 🚫 dạng họ tên + dai hoc
    if re.match(r"^[a-z]{2,}\s+dai\s+hoc$", text):
        # print("5")
        return None
    # 🚫 tên người kết thúc bằng "truong hoc"
    if re.search(r"[a-z]{2,}\s+[a-z]{2,}\s+truong\s+hoc$", text):
        # print("6")
        return None
    # 🚫 dạng cực ngắn + NEU (noise)
    if re.fullmatch(r"[a-z]\s+neu", text):
        # print("7")
        return None
    # 🚫 NEU đứng đầu gần như là tên người
    if re.match(r"^neu\s+[a-z]{2,}", text):
        return None
    if re.search(
        r"\b(doan|hsv|hoi sinh vien|van phong|vp|nha xuat ban)\b.*\b(dai hoc|cao dang)\b",
        text
    ):
        # print("8")
        return None
    # 🚫 DH + tên người
    if (
        re.search(r"\bdh[a-z]{3,}", text)
        and not _has_school_pattern(text)
        and not _detect_uni_abbrev(text)
    ):
        # print("9")
        return None
    # 🚫 person + NEU (false positive rất cao)
    if is_person_name(text) and re.search(r"\bneu\b", text):
        # print("10")
        return None

    # 🚫 person + "truong hoc"
    if is_person_name(text) and re.search(r"\btruong\s+hoc\b", text):
        # print("11")
        return None
    # 1️⃣ Loại bỏ tên cá nhân rõ ràng
    # CHỈ loại nếu KHÔNG có context trường học
    if (
        is_person_name(text)
        and not contains_any(text, EDU_CONTEXT + SCHOOL_CORE)
        and not re.search(r"\bdh[a-z]{2,}", text)
        and not _detect_uni_abbrev(text)
        and not _has_glued_school_token(text)
        # ✅ ADD: nếu có tín hiệu GDNN/GDTX thì KHÔNG coi là person
        and not re.search(r"(gdtx|gdnn)", text)
    ):
        # print("12")
        return None
    
    # 🚫 loại bỏ doanh nghiệp trá hình trường học
    # if contains_any(text, CORPORATE_NEGATIVE):
    #     if not _is_real_school_under_corp(text):
    #         # print("6")
    #         return None
    if contains_any(text, CORPORATE_NEGATIVE):
        if not (
            _is_real_school_under_corp(text)
            or "vinschool" in text
            or (
                "school" in text
                and any(k in text for k in ["international", "academy", "university"])
            )
            # ✅ ADD: TT GDNN / GDTX là school thật
            or re.search(r"(tt|trung\s*tam).*?(gdtx|gdnn)", text)
        ):
            # print("13")
            return None
    
    # 🔴 hard negative trước
    if contains_any(text, HARD_NEGATIVE):
        # ✅ allow nếu là trung tâm GDNN/GDTX thật
        if not re.search(r"(trung\s*tam|tt).*?(gdtx|gdnn)", text):
        # print("14")
            return None
    
    # 🔴 internal org phải loại trước school core
    if contains_any(text, INTERNAL_ORG_NEGATIVE):
        if (
            not contains_any(text, SCHOOL_CORE + LEVEL_CORE)
            and not _has_school_pattern(text)
            and not re.search(r"\bdh[a-z]{2,}", text)
            and not (
                "gdtx" in text
                or "gdnn" in text
                or "gd nghe nghiep" in text
            )
            # ✅ ADD: nếu là TT GDNN/GDTX thì không block
            and not re.search(r"(tt|trung\s*tam).*?(gdtx|gdnn)", text)
        ):
            # print("15")
            return None
    
    # if not contains_any(text, SCHOOL_CORE):
    #     return None
    # if not (contains_any(text, SCHOOL_CORE) or contains_any(text, LEVEL_CORE)):
    #     print("5")
    #     return None
    if not (
        contains_any(text, SCHOOL_CORE)
        or contains_any(text, LEVEL_CORE)
        or _has_school_pattern(text)
        or _detect_uni_abbrev(text)
        or _has_mn_school_pattern(text)
        or "vinschool" in text
        or re.search(r"(gdtx|gdnn)", text)
    ):
        # print("16")
        return None
    
    # 🚫 chỉ có "truong hoc" chung chung
    if re.fullmatch(r"truong\s*hoc(\s+[a-z]+)?", text):
        # print("17")
        return None

    # 2️⃣ Chặn riêng case 'cao dang' là họ tên
    if not _is_valid_cao_dang_context(text):
        # print("18")
        return None
    

    levels = _detect_levels(text)
    score, matched = keyword_match_score(text, KEYWORDS)
    # if score < 1 and not levels and not _has_strong_school_signal(text):
    #     print("19")
    #     return None
    if (
        score < 1
        and not levels
        and not _has_strong_school_signal(text)
        and not _is_truong_org(text) # sử dụng context trường
        and not (
            "school" in text and any(k in text for k in ["international", "academy", "university"])
        )
        and "vinschool" not in text
    ):
        # print("19")
        return None
    # 🚫 keyword là tên người (vd: ngo thoi nhiem) nhưng thiếu ngữ cảnh trường học
    if "ngo thoi nhiem" in matched and not _has_edu_context(text):
        # print("13")
        return None
    # =========================

    cate_name = (
        "truong_hoc_" + ".".join(levels)
        if levels else "truong_hoc"
    )

    # print("20")
    return {
        "cate": cate_name,
        "proba": min(1.0, 0.85 + 0.03 * score),
        "used_tenkhdoiung": True,
        "used_ft_content": False,
        "matched_keywords": matched + levels,
        "source": "cate_07_08_truong_hoc_v3_strong_rule"
    }