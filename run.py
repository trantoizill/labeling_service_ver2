"""
run.py
======
Entry point CLI cho labeling pipeline.

Cách dùng:
  python run.py                              # chạy bình thường
  python run.py --rerun-failed               # retry các file thất bại
  python run.py --config path/to/config.yaml # dùng config khác
  python run.py --status                     # chỉ xem trạng thái manifest

Cấu hình S3 và pipeline nằm trong config/rules_config.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Labeling Pipeline – phân loại tên KH và giao dịch từ S3 Parquet",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default="config/rules_config.yaml",
        help="Đường dẫn file config YAML (default: config/rules_config.yaml)",
    )
    parser.add_argument(
        "--rerun-failed",
        action="store_true",
        default=False,
        help="Reset tất cả file failed về pending và chạy lại",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        default=False,
        help="Chỉ in trạng thái manifest, không chạy pipeline",
    )
    parser.add_argument(
        "--reset-uri",
        metavar="S3_URI",
        nargs="+",
        help="Reset một số URI cụ thể về pending để chạy lại",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Kiểm tra file config
    config_path = args.config
    if not Path(config_path).exists():
        print(f"[ERROR] Không tìm thấy config: {config_path}")
        sys.exit(1)

    # ── Chỉ xem status ────────────────────────
    if args.status:
        import yaml
        from manifest import Manifest

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        manifest_path = Path(cfg["pipeline"].get("manifest_path", "manifest/labeling_manifest.db"))
        if not manifest_path.exists():
            print("Manifest chưa tồn tại. Chưa có lần chạy nào.")
            return

        m = Manifest(manifest_path)
        m.print_summary()

        # In danh sách file failed (nếu có)
        failed = m.failed_records()
        if failed:
            print(f"\nDanh sách {len(failed)} file FAILED:")
            for rec in failed:
                print(f"  [attempt={rec.attempts}] {rec.uri}")
        m.close()
        return

    # ── Reset specific URIs ───────────────────
    if args.reset_uri:
        import yaml
        from manifest import Manifest

        with open(config_path) as f:
            cfg = yaml.safe_load(f)

        manifest_path = Path(cfg["pipeline"].get("manifest_path", "manifest/labeling_manifest.db"))
        m = Manifest(manifest_path)
        n = m.reset_specific(args.reset_uri)
        print(f"Reset {n} URI về pending.")
        m.print_summary()
        m.close()
        return

    # ── Chạy pipeline ─────────────────────────
    from pipeline import run_pipeline

    run_pipeline(
        config_path=config_path,
        rerun_failed=args.rerun_failed,
    )


if __name__ == "__main__":
    main()
