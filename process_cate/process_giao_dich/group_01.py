from process_cate.process_giao_dich import (
    # cate_01_bh_nhan_tho
    # cate_02_bh_phi_nhan_tho
    cate_03_bds_du_an,
    cate_04_bds_khong_du_an
    # cate_05_ccq
    # cate_06_trai_phieu
    # cate_07_hoc_phi
    # cate_08_cong_chung,
    # cate_09_ve_may_bay
    # cate_10_du_lich
    # cate_11_quang_cao,
    # cate_12_logistics,
    # cate_13_tre_em,
    # cate_14_vang,
    # cate_15_an_uong
    # cate_16_homestay,
    # cate_17_tham_dinh,
    # cate_18_chung_cu,
    # cate_19_du_hoc,
    # cate_20_san_tmdt
)

RULES = [
    # cate_01_bh_nhan_tho
    # cate_02_bh_phi_nhan_tho
    cate_03_bds_du_an,
    cate_04_bds_khong_du_an
    # cate_05_ccq
    # cate_06_trai_phieu
    # cate_07_hoc_phi
    # cate_08_cong_chung,
    # cate_09_ve_may_bay
    # cate_10_du_lich
    # cate_11_quang_cao,
    # cate_12_logistics,
    # cate_13_tre_em,
    # cate_14_vang,
    # cate_15_an_uong
    # cate_16_homestay,
    # cate_17_tham_dinh,
    # cate_18_chung_cu,
    # cate_19_du_hoc,
    # cate_20_san_tmdt
]

# def run(ft_content, ten_kh=None):
#     results = []
#     for rule in RULES:
#         res = rule.predict(ft_content, ten_kh)
#         if res:
#             results.append(res)
#     return results
def run(ft_content, ten_kh=None, amount=None):
    results = []
    for rule in RULES:
        try:
            res = rule.predict(ft_content, ten_kh, amount)
        except TypeError:
            # rule cũ không có amount
            res = rule.predict(ft_content, ten_kh)

        if res:
            results.append(res)
    return results
