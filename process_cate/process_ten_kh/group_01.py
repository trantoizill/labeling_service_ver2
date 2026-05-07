from process_cate.process_ten_kh import (
    # cate_01_bao_hiem_xa_hoi,
    # cate_02_ve_may_bay,
    # cate_03_bao_hiem_nhan_tho,
    # cate_04_bao_hiem_khac,
    cate_05_bat_dong_san
    # cate_06_chung_khoan
    # cate_07_08_truong_hoc
    # cate_09_van_chuyen
    # cate_10_11_12_benh_vien
    # cate_13_cong_chung
    # cate_14_vang_bac,
    # cate_15_be_thieu_nhi,
    # cate_16_quang_cao,
    # cate_17_quy_dau_tu
    # cate_18_tham_dinh_tai_san,
    # cate_19_du_hoc,
    # cate_20_san_tmdt
)

RULES = [
    # cate_01_bao_hiem_xa_hoi,
    # cate_02_ve_may_bay,
    # cate_03_bao_hiem_nhan_tho,
    # cate_04_bao_hiem_khac,
    cate_05_bat_dong_san
    # cate_06_chung_khoan
    # cate_07_08_truong_hoc
    # cate_09_van_chuyen
    # cate_10_11_12_benh_vien
    # cate_13_cong_chung
    # cate_14_vang_bac,
    # cate_15_be_thieu_nhi,
    # cate_16_quang_cao,
    # cate_17_quy_dau_tu
    # cate_18_tham_dinh_tai_san,
    # cate_19_du_hoc,
    # cate_20_san_tmdt
]

def run(ten_kh):
    results = []
    for rule in RULES:
        res = rule.predict(ten_kh)
        if res:
            results.append(res)
    return results
