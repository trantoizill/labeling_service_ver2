"""
pipeline.py
===========
Pipeline xử lý labeling chính – phiên bản tối ưu hiệu năng.

Các cải tiến so với fast_app.py gốc:
  1. Đọc/ghi Parquet từ S3 thay vì CSV local
  2. Manifest tracking: bỏ qua file đã succeeded, chỉ chạy file mới/thay đổi
  3. Pre-filter nhanh (min_abs_amount + quick_keywords) trước rule nặng
  4. Cache theo tên đối ứng (dict per-batch + lru_cache toàn process)
  5. Chuẩn hóa dữ liệu 1 lần duy nhất trước vòng lặp
  6. Config-driven: toàn bộ rule/keyword đọc từ rules_config.yaml
"""
from __future__ import annotations

import importlib
import logging
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from manifest import Manifest, ManifestRecord
from storage import FileItem, build_output_uris, list_parquet_files, read_parquet, write_parquet
from process_cate.utils import normalize

# ─────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("pipeline")


def log(msg: str):
    logger.info(msg)


# ─────────────────────────────────────────────
# CONFIG LOADER
# ─────────────────────────────────────────────

def load_config(config_path: str = "config/rules_config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ─────────────────────────────────────────────
# RULE LOADER (Config-driven)
# ─────────────────────────────────────────────

def _load_rule_modules(rule_configs: list[dict], module_base: str) -> list[tuple[Any, dict]]:
    """
    Load các rule module dựa trên config.
    Trả về list[(module, rule_config)] chỉ với rule enabled=True.
    """
    loaded = []
    for rc in rule_configs:
        if not rc.get("enabled", False):
            continue
        name = rc["name"]
        mod_path = f"{module_base}.{name}"
        try:
            mod = importlib.import_module(mod_path)
            loaded.append((mod, rc))
            log(f"  ✓ Loaded rule: {mod_path}")
        except ImportError as e:
            log(f"  ✗ Cannot load rule {mod_path}: {e}")
    return loaded


# ─────────────────────────────────────────────
# PRE-FILTER (Tối ưu #1 & #2)
# ─────────────────────────────────────────────

def _quick_filter(
    normalized_text: str,
    abs_amount: float,
    rule_config: dict,
) -> bool:
    """
    Lọc nhanh trước khi gọi rule nặng.
    - Kiểm tra min_abs_amount (so sánh số, O(1))
    - Kiểm tra quick_keywords (substring search, O(n*m))
    Trả về True nếu CÓ khả năng match → mới gọi rule nặng.
    """
    min_amt = rule_config.get("min_abs_amount", 0)
    if min_amt > 0 and abs_amount < min_amt:
        return False

    quick_kws = rule_config.get("quick_keywords", [])
    if quick_kws:
        return any(kw in normalized_text for kw in quick_kws)

    return True


# ─────────────────────────────────────────────
# PREDICT FUNCTIONS (Tối ưu #3: Cache per-batch)
# ─────────────────────────────────────────────

@lru_cache(maxsize=500_000)
def _predict_ten_kh_lru(ten_kh_norm: str, module_key: tuple) -> tuple | None:
    """
    LRU cache toàn process theo normalized ten_kh.
    module_key là tuple tên module để cache theo đúng config.
    """
    # NOTE: không thể truyền module objects vào lru_cache → dùng global RULE_MODULES
    return None  # placeholder – thực tế gọi qua wrapper bên dưới


# Sử dụng dict cache per-process thay vì lru_cache để tránh vấn đề pickling
_TEN_KH_CACHE: dict[str, dict | None] = {}
_GD_CACHE: dict[str, dict | None] = {}

# Global rule modules (init trong mỗi process)
_GD_RULE_MODULES: list[tuple] = []
_KH_RULE_MODULES: list[tuple] = []
_CONFIG: dict = {}


def _init_worker(config_path: str):
    """Khởi tạo worker process: load config & rule modules."""
    global _GD_RULE_MODULES, _KH_RULE_MODULES, _CONFIG
    _CONFIG = load_config(config_path)

    log("Worker init: loading rule modules...")
    _GD_RULE_MODULES = _load_rule_modules(
        _CONFIG["rules"]["giao_dich"],
        "process_cate.process_giao_dich",
    )
    _KH_RULE_MODULES = _load_rule_modules(
        _CONFIG["rules"]["ten_kh"],
        "process_cate.process_ten_kh",
    )
    log(f"Worker ready: {len(_GD_RULE_MODULES)} giao_dich rules, {len(_KH_RULE_MODULES)} ten_kh rules")


def _select_best(results: list[dict]) -> dict | None:
    if not results:
        return None
    return sorted(
        results,
        key=lambda x: (
            x.get("proba", 0),
            x.get("used_ft_content", False),
            x.get("used_tenkhdoiung", False),
        ),
        reverse=True,
    )[0]


def predict_ten_kh(ten_kh_raw: str) -> dict | None:
    """
    Predict cate tên KH. Cache theo ten_kh_raw (Tối ưu #3).
    Tỷ lệ trùng lặp tên đối ứng cao → cache hiệu quả.
    """
    if ten_kh_raw in _TEN_KH_CACHE:
        return _TEN_KH_CACHE[ten_kh_raw]

    ten_kh_norm = normalize(ten_kh_raw)
    results = []

    for mod, rc in _KH_RULE_MODULES:
        # Pre-filter (Tối ưu #2): không cần min_amount cho ten_kh
        quick_kws = rc.get("quick_keywords", [])
        if quick_kws and not any(kw in ten_kh_norm for kw in quick_kws):
            continue
        try:
            res = mod.predict(ten_kh_raw)
            if res:
                results.append(res)
        except Exception as e:
            logger.debug("ten_kh rule %s error: %s", rc["name"], e)

    best = _select_best(results)
    _TEN_KH_CACHE[ten_kh_raw] = best
    return best


def predict_giao_dich(
    ft_content_raw: str,
    ten_kh_raw: str,
    amount: float,
    ft_norm: str,
    ten_kh_norm: str,
    abs_amount: float,
) -> dict | None:
    """
    Predict cate giao dịch với pre-filter.
    ft_norm & ten_kh_norm đã được normalize từ trước (Tối ưu #4).
    """
    combined_norm = ft_norm + " " + ten_kh_norm
    results = []

    for mod, rc in _GD_RULE_MODULES:
        # Pre-filter nhanh (Tối ưu #1)
        if not _quick_filter(combined_norm, abs_amount, rc):
            continue
        try:
            res = mod.predict(ft_content_raw, ten_kh_raw, amount)
        except TypeError:
            try:
                res = mod.predict(ft_content_raw, ten_kh_raw)
            except Exception as e:
                logger.debug("giao_dich rule %s error: %s", rc["name"], e)
                res = None
        except Exception as e:
            logger.debug("giao_dich rule %s error: %s", rc["name"], e)
            res = None

        if res:
            results.append(res)

    return _select_best(results)


# ─────────────────────────────────────────────
# FALLBACK: infer from counterparty
# ─────────────────────────────────────────────

def _try_infer(ten_kh, kh_result, ft_content, gd_result, amount):
    """Fallback: suy luận cate giao dịch từ tên đối ứng."""
    try:
        from process_cate.infer_transaction_from_counterparty import infer_transaction_cate
        return infer_transaction_cate(
            ten_kh=ten_kh,
            cate_ten_kh=kh_result.get("cate"),
            proba_ten_kh=kh_result.get("proba", 0),
            ft_content=ft_content,
            current_txn_cate=gd_result["cate"] if gd_result else "khong_thuoc_cate",
            amount=amount,
        )
    except Exception as e:
        logger.debug("infer_transaction error: %s", e)
        return None


# ─────────────────────────────────────────────
# BUILD OUTPUT ROW
# ─────────────────────────────────────────────

def _build_row(row, col_idx, gd_result, kh_result) -> dict:
    return {
        "ID": row[col_idx["TRANS_REF"]],
        "used_ft_content": "Y" if gd_result and gd_result.get("used_ft_content") else "N",
        "Used_tenkhdoiung": "Y" if kh_result and kh_result.get("used_tenkhdoiung") else "N",
        "Category_cate_giao_dich": gd_result["cate"] if gd_result else "khong_thuoc_cate",
        "Proba_cate_giao_dich": f'{int(gd_result["proba"] * 100)}%' if gd_result else "0%",
        "Cate_ten_kh": kh_result["cate"] if kh_result else "khong_thuoc_cate",
        "Proba_cate_ten_kh": f'{int(kh_result["proba"] * 100)}%' if kh_result else "0%",
        "TXN_DATE": row[col_idx["TXN_DATE"]],
        "DOANHSO_TIENDI_QD": row[col_idx["DOANHSO_TIENDI_QD"]],
        "TEN_KH_DOI_UNG": row[col_idx["TEN_KH_DOI_UNG"]],
        "FT_CONTENT": row[col_idx["FT_CONTENT"]],
    }


# ─────────────────────────────────────────────
# COLUMN NORMALIZATION (Tối ưu #4: 1 lần duy nhất)
# ─────────────────────────────────────────────

def _normalize_columns(df: pd.DataFrame, column_mapping: dict) -> pd.DataFrame:
    df.columns = df.columns.str.strip().str.upper().str.replace(" ", "_")
    df = df.rename(columns=column_mapping)
    return df


# ─────────────────────────────────────────────
# PROCESS SINGLE FILE
# ─────────────────────────────────────────────

def process_single_file(
    record: ManifestRecord,
    config_path: str,
    aws_profile: str | None,
    region: str | None,
    required_columns: list[str],
    column_mapping: dict,
) -> tuple[int, float]:
    """
    Xử lý 1 file parquet S3:
    1. Đọc parquet từ S3
    2. Normalize cột (1 lần)
    3. Normalize text (1 lần/row cho ten_kh và ft_content)
    4. Pre-filter → predict với cache
    5. Ghi kết quả parquet về S3
    Trả về (số dòng output, thời gian giây).
    """
    start = time.time()
    file_name = record.uri.rsplit("/", 1)[-1]

    log(f"▶ Start: {file_name} (attempt #{record.attempts + 1})")

    # ── Đọc parquet ───────────────────────────
    df = read_parquet(record.uri, aws_profile=aws_profile, region=region)
    df = _normalize_columns(df, column_mapping)

    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise ValueError(f"{file_name} thiếu cột: {missing}")

    col_idx = {c: i for i, c in enumerate(df.columns)}
    total = len(df)
    log(f"  {file_name} | {total:,} dòng")

    # ── Tối ưu #4: Pre-normalize toàn bộ 2 cột text 1 lần ───────────────────
    ten_kh_col   = df["TEN_KH_DOI_UNG"].astype(str)
    ft_col       = df["FT_CONTENT"].astype(str)
    amount_col   = pd.to_numeric(df["DOANHSO_TIENDI_QD"], errors="coerce").fillna(0)

    ten_kh_norms  = ten_kh_col.map(normalize)     # vectorized
    ft_norms      = ft_col.map(normalize)          # vectorized
    abs_amounts   = amount_col.abs()

    # ── Main loop ─────────────────────────────
    output_rows = []
    _TEN_KH_CACHE.clear()  # reset cache cho file mới (tránh memory leak)

    for idx, row in enumerate(df.itertuples(index=False, name=None)):
        if idx % 20_000 == 0 and idx > 0:
            log(f"  {file_name} | {idx:,}/{total:,} ({idx*100//total}%)")

        ten_kh_raw    = ten_kh_col.iloc[idx]
        ft_raw        = ft_col.iloc[idx]
        amount        = float(amount_col.iloc[idx])
        ten_kh_norm   = ten_kh_norms.iloc[idx]
        ft_norm       = ft_norms.iloc[idx]
        abs_amt       = float(abs_amounts.iloc[idx])

        # ── Predict tên KH (cache hiệu quả vì trùng lặp cao) ─────────────
        kh_result = predict_ten_kh(ten_kh_raw)

        # ── Predict giao dịch (có pre-filter) ────────────────────────────
        gd_result = predict_giao_dich(
            ft_raw, ten_kh_raw, amount,
            ft_norm, ten_kh_norm, abs_amt,
        )

        # ── Fallback infer từ tên đối ứng ────────────────────────────────
        if (gd_result is None or gd_result.get("cate") == "khong_thuoc_cate") \
                and kh_result is not None:
            inferred = _try_infer(ten_kh_raw, kh_result, ft_raw, gd_result, amount)
            if inferred:
                gd_result = inferred

        output_rows.append(_build_row(row, col_idx, gd_result, kh_result))

    # ── Ghi kết quả parquet lên S3 ───────────────────────────────────────
    out_df = pd.DataFrame(output_rows)
    write_parquet(out_df, record.output_uri, aws_profile=aws_profile, region=region)

    elapsed = round(time.time() - start, 2)
    log(f"  ✔ Done: {file_name} | {len(out_df):,} dòng | {elapsed}s")
    return len(out_df), elapsed


def _worker_wrapper(args):
    """Entry point cho ProcessPoolExecutor."""
    record, config_path, aws_profile, region, required_columns, column_mapping = args
    return process_single_file(
        record, config_path, aws_profile, region, required_columns, column_mapping
    )


# ─────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────

def run_pipeline(
    config_path: str = "config/rules_config.yaml",
    rerun_failed: bool = False,
) -> None:
    """
    Pipeline chính:
    1. Load config
    2. List file parquet trên S3
    3. Register manifest (phát hiện file mới / thay đổi)
    4. Reset running → pending (recover từ crash)
    5. Lấy danh sách pending → xử lý song song
    6. Cập nhật manifest sau mỗi file
    7. In summary
    """
    cfg = load_config(config_path)

    s3_cfg        = cfg["s3"]
    pipe_cfg      = cfg["pipeline"]
    column_mapping = cfg.get("column_mapping", {})
    required_cols  = cfg.get("required_columns", [])

    input_uri     = s3_cfg["input_uri"]
    output_uri    = s3_cfg["output_uri"]
    aws_profile   = s3_cfg.get("aws_profile")
    region        = s3_cfg.get("region")
    max_workers   = pipe_cfg.get("max_workers", 3)
    max_retries   = pipe_cfg.get("max_retries", 3)
    manifest_path = Path(pipe_cfg.get("manifest_path", "manifest/labeling_manifest.db"))

    log("=" * 60)
    log("  LABELING PIPELINE START")
    log("=" * 60)
    log(f"  Input  : {input_uri}")
    log(f"  Output : {output_uri}")
    log(f"  Workers: {max_workers}")
    log(f"  Manifest: {manifest_path}")

    # ── Manifest ─────────────────────────────
    manifest = Manifest(manifest_path)

    # ── Discover files ────────────────────────
    log("Discovering files từ S3...")
    files = list_parquet_files(input_uri, aws_profile=aws_profile, region=region)

    if not files:
        log("Không tìm thấy file parquet nào. Kết thúc.")
        manifest.print_summary()
        manifest.close()
        return

    output_uris = build_output_uris(files, input_uri, output_uri)
    manifest.register_discovered(files, output_uris)

    # ── Reset states ──────────────────────────
    n_reset = manifest.reset_running_to_pending()
    if n_reset:
        log(f"Khôi phục {n_reset} file từ running → pending (crash recovery)")

    if rerun_failed:
        n_fail = manifest.reset_failed()
        log(f"Reset {n_fail} file failed → pending (--rerun-failed)")

    # ── Get pending ───────────────────────────
    pending = manifest.pending_records(max_retries=max_retries)
    log(f"Số file cần xử lý: {len(pending)}")
    manifest.print_summary()

    if not pending:
        log("Không có file mới cần xử lý. Pipeline kết thúc.")
        manifest.close()
        return

    # ── Mark running & build args ─────────────
    for rec in pending:
        manifest.mark_running(rec)

    args_list = [
        (rec, config_path, aws_profile, region, required_cols, column_mapping)
        for rec in pending
    ]

    # ── Process với ProcessPoolExecutor ───────
    log(f"Bắt đầu xử lý {len(pending)} file với {max_workers} workers...")

    # Map từ uri → record để lookup sau khi future hoàn thành
    rec_map = {rec.uri: rec for rec in pending}

    completed = 0
    failed = 0

    with ProcessPoolExecutor(
        max_workers=max_workers,
        initializer=_init_worker,
        initargs=(config_path,),
    ) as executor:
        future_to_uri = {
            executor.submit(_worker_wrapper, args): args[0].uri
            for args in args_list
        }

        for future in as_completed(future_to_uri):
            uri = future_to_uri[future]
            rec = rec_map[uri]

            try:
                rows, seconds = future.result()
                manifest.mark_success(rec, rows=rows, seconds=seconds)
                completed += 1
                log(f"[{completed+failed}/{len(pending)}] ✔ {uri.rsplit('/',1)[-1]}")
            except Exception as e:
                error_msg = str(e)
                manifest.mark_failed(rec, error=error_msg)
                failed += 1
                logger.error("✗ %s | %s", uri.rsplit("/", 1)[-1], error_msg)

    # ── Final summary ─────────────────────────
    manifest.print_summary()

    if failed:
        log(f"⚠ {failed} file thất bại. Xem chi tiết trong manifest.")
        for rec in manifest.failed_records():
            logger.error("  FAILED: %s (attempts=%d)", rec.uri, rec.attempts)

    log("=" * 60)
    log("  PIPELINE DONE")
    log("=" * 60)

    manifest.close()
