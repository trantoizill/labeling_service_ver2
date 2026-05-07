from process_cate.utils import normalize, is_person_name, contains_any
import re

MIN_COUNTERPARTY_PROBA = 0.85

INFER_MAP = {
    "bao_hiem_khac": "bh_phi_nhan_tho",
    "bao_hiem_nhan_tho": "bh_nhan_tho"
}

NEGATIVE_FT_KEYWORDS = [
    "hoan tien",
    "boi thuong",
    "tra luong",
    "luong",
    "thu ho",
    "chi ho",
    "tam ung",
    "vay"
]
# ❗ các giao dịch KHÔNG phải mua bán BĐS
BDS_NON_SALE_KEYWORDS = [
    "tam ung",
    "hoan tien",
    "hoan ung",
    "hoa hong",
    "hhmg",
    "phi dich vu",
    "phi tu van",
    "phi thiet ke",
    "chi phi",
    "luong",
    "thuong",
    "cong tac",
    "su kien"
]
INSURANCE_NEGATIVE_FT = [
    "boi thuong", "claim", "claims",
    "refund", "hoan tien",
    "tam ung", "ung tien",
    "hoa hong", "commission",
    "tro cap", "quyen loi",
    "chi tra", "chi phi",
    "thanh toan chi phi",
    "surrender",
    "cham dut", "bhxh",
    "bhyt",
    "bao hiem y te",
    "bao hiem xa hoi",
    "bao hiem xh",
    "bao hiem yte",
]

INSURANCE_POSITIVE_FT = [
    "dong phi",
    "nop phi",
    "thu phi",
    "phi bao hiem",
    "phi hop dong",
    "mua bao hiem",
    "bao phi",
    "premium"
]


def _parse_amount(amount):
    if amount is None:
        return 0.0

    if isinstance(amount, (int, float)):
        return float(amount)

    s = str(amount).strip()

    if not s:
        return 0.0

    # (1,733,400) -> -1733400
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]

    s = s.replace(",", "").strip()

    try:
        val = float(s)
        return -val if negative else val
    except:
        return 0.0



def infer_transaction_cate(
    ten_kh,
    cate_ten_kh,
    proba_ten_kh,
    ft_content,
    current_txn_cate,
    amount   # 👈 thêm
):
    # chỉ infer khi giao dịch chưa được gán
    if current_txn_cate != "khong_thuoc_cate":
        return None

    # loại cá nhân
    if is_person_name(ten_kh):
        return None

    # độ tin cậy tên KH chưa đủ
    if proba_ten_kh < MIN_COUNTERPARTY_PROBA:
        return None

    text = normalize(ft_content)
    # =========================================
    # 🏠 BDS INFER (NON PROJECT)  🔥 NEW
    # =================================================
    if cate_ten_kh == "bat_dong_san":
        
        EXCLUDE_KEYWORDS = [
            "nha xuong","mua gcn","coc tour","dat truoc","tien phong","coco","hoan tien",
            "hoan coc","tam ung","chi thuong","vat tu","vat lieu","thiet bi","nha hang",
            "hoan tra","xe","tra lai","dat hang","muon tien","dat san lap","vay tien",
            "nhan cuoi","thue nha","dau gia","nhan cong","coca","nop thue","thue tncn",
            "le phi truoc ba","tro cap","binh chua","so do","tra coc","coc don","mst",
            "ban vang","hoan 1 phan","hoan thue","nhan su","ung tien","tien thue",
            "coc hd","khi ga","thuoc da","dat truoc","vay tra","hop tac","thue thu nhap",
            "bu dap","bo sung von","xay nha","xay dung","thue dat","thue nha","phi cong chung",
            "noi bo", "rut tien", "cong no", "thi cong", "tien hang", "don hang", "thanh toan phi",
            "ket chuyen", "bu dap", "salary", "thanh toan hop dong", "chuyen tien sang", "nhap hang",
            "vay", "xuat khau", "cho muon", "chuyen ho", "mua hang", "hop dong thue",
            "nap tien", "nop tien vao", "nop tk",
            "thanh toan hoa don", "hoa don",
            "phi duy tri", "phi dv", "phi dich vu",
            "tien nuoc", "tien dien",
            "shopee", "tiktok", "withdrawal",
            "luan chuyen von", "gop von",
            "tra tien", "tra no",
            "cong trinh", "tien cong", "be tong",
            "noi that", "vat lieu",
        ]

        amount_val = abs(_parse_amount(amount))
        
        if "du an" in text:
            return None
        
        if "xnk" in ten_kh or "trung gian" in ten_kh:
            return None

        keywords = [
            "tien dien",
            "pmg",
            "bao tri",
            "chuyen tien da",
            "mua mu",
            "mb sang",
            "mua hang",
            "sang tk",
            "phi hh",
            "tt hh",
            "phi nuoc",
        ]

        if any(k in text for k in keywords):
            return None

        # ❌ chặn giao dịch không phải mua bán BĐS
        if contains_any(text, BDS_NON_SALE_KEYWORDS):
            return None

        # ❌ chặn EXCLUDE (QUAN TRỌNG)
        if contains_any(text, EXCLUDE_KEYWORDS):
            return None
        
        if amount > 0:
            return None

        # ❌ chặn nhỏ tiền (tránh noise)
        if amount_val < 20_000_000:
            return None
        
        if re.search(r"\b(mua nhan|hoan coc|tien phong|dau gia|hoan tien)\b", text):
            return None

        # 🎯 detect transfer-only
        GENERIC_TRANSFER = [
            "chuyen tien",
            "chuyen khoan",
            "ck",
            "transfer",
            "tt"
        ]

        is_generic = contains_any(text, GENERIC_TRANSFER)

        # 🎯 detect code-only (rất hay gặp)
        is_code_only = bool(re.search(r"\b[a-z]{2,5}\d{5,}\b", text))

        # 🎯 detect hợp đồng / dự án nhẹ
        BDS_HINT = [
            "hd", "hop dong",
            "can", "lo", "p", "block", "toa"
        ]

        has_hint = contains_any(text, BDS_HINT)

        # =========================
        # CASE 1: generic transfer
        # =========================
        if is_generic:
            return {
                "cate": "bds_khong_du_an",
                "proba": round(min(0.85, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "infer_bds_generic_transfer"
            }

        # =========================
        # CASE 2: code only
        # =========================
        if is_code_only:
            return {
                "cate": "bds_khong_du_an",
                "proba": round(min(0.82, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "infer_bds_code_only"
            }

        # =========================
        # CASE 3: weak hint
        # =========================
        if has_hint:
            return {
                "cate": "bds_khong_du_an",
                "proba": round(min(0.83, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "infer_bds_hint"
            }

        # =========================
        # fallback
        # =========================
        return {
            "cate": "bds_khong_du_an",
            "proba": round(min(0.8, proba_ten_kh), 2),
            "used_ft_content": False,
            "used_tenkhdoiung": True,
            "source": "infer_bds_fallback"
        }

    # =================================================
    # 🧾 CONG CHUNG INFER
    # =================================================
    if cate_ten_kh == "cong_chung":

        GENERIC_TRANSFER = [
            "chuyen tien",
            "ck",
            "chuyen khoan",
            "transfer",
            "thanh toan"
        ]
        CONG_CHUNG_NEGATIVE = [
            # vận hành
            "tien mua", "mua", "van phong pham", "vpp",
            "cuoc", "van chuyen", "shipping",
            "tien nha", "thue nha",
            "bao hiem",
            "dien", "nuoc", "mobile",
            "timestamp", "chu ky so",

            # generic accounting
            "hoa don", "invoice",
            "thanh toan tien mua",

            # internal
            "rut tien", "noi bo"
        ]
        

        if contains_any(text, GENERIC_TRANSFER) or text.strip() == "":
            return {
                "cate": "phi_cong_chung",
                "proba": round(min(0.9, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "infer_from_counterparty_cong_chung"
            }
    # =================================================
    # 🎓 SCHOOL INFER (SUPPORT HIERARCHY)
    # =================================================
    if cate_ten_kh and cate_ten_kh.startswith("truong_hoc"):

        TRANSFER_HINT = [
            "chuyen tien",
            "ck",
            "chuyen khoan",
            "transfer",
            "tt"
        ]

        EDU_NEGATIVE_HINT = [
            # "tien an",
            # "an ban tru",
            # "ban tru",
            "dong phuc",
            "bao hiem",
            "y te",
            "giu tre",
            "trong tre",
            "hoc pham",
            "van phong pham",
            "phi giu xe",
            "giu xe",
            "nuoc uong",
            "sua",
            "le phi thi",
            "lai xe",
            "ho tro",
            "mien giam"
        ]

        EDU_POSITIVE_HINT = [
            "hoc phi",
            "tien hoc",
            "hoc them",
            "khoa hoc",
            "phi hoc",
            "tien an"
        ]

        amt = _parse_amount(amount)

        # ❌ chỉ lấy tiền ra
        if amt >= 0:
            return None

        # ❌ loại phí không phải học phí
        if contains_any(text, EDU_NEGATIVE_HINT):
            return None

        has_transfer = contains_any(text, TRANSFER_HINT)
        has_positive = contains_any(text, EDU_POSITIVE_HINT)

        # 🎯 CASE 1: có keyword học phí → STRONG
        if has_positive:
            return {
                "cate": "hoc_phi",
                "proba": round(min(0.9, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": f"infer_school_strong::{cate_ten_kh}"
            }

        # 🎯 CASE 2: generic transfer → MEDIUM
        if has_transfer:
            return {
                "cate": "hoc_phi",
                "proba": round(min(0.8, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": f"infer_school_generic::{cate_ten_kh}"
            }
        # 🎯 CASE 3: code-only transfer (QUAN TRỌNG)
        is_code_only = bool(re.search(r'\b[a-z]{2,5}\d{5,}\b', text))

        if is_code_only:
            return {
                "cate": "hoc_phi",
                "proba": round(min(0.75, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": f"infer_school_code_only::{cate_ten_kh}"
            }
                # trước fallback
        if re.search(r'\blop\s*\d+[a-z0-9]*\b', text):
            return {
                "cate": "hoc_phi",
                "proba": 0.82,
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": f"infer_school_class::{cate_ten_kh}"
            }
        # 🎯 CASE 4: default school transfer (fallback)  ✅ ĐÚNG CHỖ
        return {
            "cate": "hoc_phi",
            "proba": round(min(0.7, proba_ten_kh), 2),
            "used_ft_content": False,
            "used_tenkhdoiung": True,
            "source": f"infer_school_default::{cate_ten_kh}"
        }
    # =================================================
    # ✈️ AIRLINE INFER
    # =================================================
    if cate_ten_kh == "ve_may_bay":

        # các trường hợp KHÔNG phải mua vé
        AIRLINE_NEGATIVE = [
            # refund / reverse
            "hoan tien", "refund", "hoan ve", "huy ve", "cancel", "void",

            # internal / finance
            "topup", "top up", "nap quy", "nap tien", "deposit", "recharge",
            "noi bo", "dieu chuyen", "ket chuyen",

            # salary
            "luong", "salary", "payroll",

            # service / operation
            "service fee", "phi dich vu",
            "airport charge", "san bay",
            "cargo", "van chuyen", "cuoc",
            "nhien lieu", "bao tri", "suat an",
            "com trua", "tien hang", "up quy",

            # accounting
            "invoice", "inv", "thanh toan cong no",

            # agency operation
            "agency", "nap quy"
        ]

        if contains_any(text, AIRLINE_NEGATIVE):
            return None
        # 🔥 NEW: airline booking code / ticket id
        if re.search(r"\bdh\d{6,}\b", text.lower()):
            return {
                "cate": "ve_may_bay",
                "proba": round(min(0.88, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "airline_booking_code_rule_strict"
            }

        AIRLINE_WEAK_POSITIVE = [
            "ve", "ticket", "pnr", "booking",
            "han", "sgn", "dng", "hcm", "hn",
            "vj", "airticket", "hanh ly", "baggage", "vmb"# airport codes
        ]

        has_weak_signal = contains_any(text, AIRLINE_WEAK_POSITIVE)
        has_transfer = contains_any(text, ["chuyen tien", "ck", "transfer"])

        # ✅ chỉ infer khi có weak signal hợp lý
        if has_transfer and has_weak_signal:
            return {
                "cate": "ve_may_bay",
                "proba": round(min(0.88, proba_ten_kh), 2),
                "used_ft_content": False,
                "used_tenkhdoiung": True,
                "source": "airline_safe_infer_v2"
            }

        # fallback: vẫn infer vì merchant là airline
        return {
            "cate": "ve_may_bay",
            "proba": round(min(0.85, proba_ten_kh), 2),
            "used_ft_content": False,
            "used_tenkhdoiung": True,
            "source": "infer_from_counterparty_airline_fallback"
        }
    # =================================================
    # insurance infer (SMART HEURISTIC VERSION 🔥🔥🔥)
    # =================================================  
    TRANSFER_INTENT = [
        "chuyen tien",
        "chuyen khoan",
        "ck",
        "transfer",
        "tt"
    ]
    if cate_ten_kh not in INFER_MAP:
        return None

    amt = _parse_amount(amount)
    # 🚫 INTERNAL / NON-PURCHASE
    INTERNAL_HINT = [
        "ket chuyen", "kc cn", "noi bo",
        "tam ung", "hoan ung",
        "so du cuoi ngay",
        "bao tuc", "hoa hong", "tro cap",
        "ky quy", "tam ung",
        "thi chung chi", "le phi thi",
        "tttdmbal", "viettel thuho",
        "hoan phi", "agency"
    ]

    if contains_any(text, INTERNAL_HINT):
        # print("1")
        return None

    # ❌ tiền về / chi trả → chắc chắn KHÔNG mua bảo hiểm
    if contains_any(text, INSURANCE_NEGATIVE_FT):
        # print("2")
        return None

    # ❌ tiền vào (insurance trả tiền)
    if amt > 0:
        # print("3")
        return None
    # # ✅ bắt buộc phải có positive intent
    # if not contains_any(text, INSURANCE_POSITIVE_FT):
    #     # print("4")
    #     return None
    has_positive = contains_any(text, INSURANCE_POSITIVE_FT)
    has_transfer = contains_any(text, TRANSFER_INTENT)

    # ❌ nếu không có transfer → reject
    # if not has_transfer:
    #     return None

#     # 🎯 CASE 1: có intent rõ
#     if has_positive:
#         base_proba = 0.9

#     # 🎯 CASE 2: generic transfer → vẫn accept nhưng giảm confidence
#     else:
#         base_proba = 0.8
    # 🔥 NEW SCORING LOGIC
    if has_positive:
        base_proba = 0.9
    elif has_transfer:
        base_proba = 0.8
    else:
        # fallback: merchant-driven
        base_proba = 0.75


    # ✅ còn lại: tiền ra → khả năng cao đóng phí
    inferred_cate = INFER_MAP[cate_ten_kh]
    # print("4")
    # 🔥 nếu merchant là bảo hiểm + tiền ra → boost
    if cate_ten_kh in INFER_MAP and amt < 0:
        base_proba = max(base_proba, 0.85)
        return {
            "cate": inferred_cate,
            # "proba": round(min(0.9, proba_ten_kh), 2),
            "proba": round(min(base_proba, proba_ten_kh), 2),
            "used_ft_content": False,
            "used_tenkhdoiung": True,
            "source": "infer_from_counterparty_insurance_smart_v2"
        }


