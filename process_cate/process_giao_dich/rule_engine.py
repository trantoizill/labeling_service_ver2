from process_cate.cate_01_bh_nhan_tho import predict as predict_bh
from process_cate.infer_transaction import infer_transaction_cate


def run_rule_engine(
    ft_content,
    ten_kh,
    cate_ten_kh,
    proba_ten_kh,
    amount,
    current_txn_cate="khong_thuoc_cate"
):
    
    # =========================
    # 1. STRONG FT RULE
    # =========================
    rs = predict_bh(ft_content, ten_kh, amount)
    if rs:
        rs["priority"] = 1
        return rs

    # =========================
    # 2. INFER COUNTERPARTY
    # =========================
    rs = infer_transaction_cate(
        ten_kh=ten_kh,
        cate_ten_kh=cate_ten_kh,
        proba_ten_kh=proba_ten_kh,
        ft_content=ft_content,
        current_txn_cate=current_txn_cate,
        amount=amount
    )

    if rs:
        rs["priority"] = 2
        return rs

    return None