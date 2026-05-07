"""
manifest.py
===========
SQLite-based manifest để theo dõi trạng thái xử lý từng file parquet S3.
- Chỉ chạy file chưa xử lý (pending) hoặc thất bại (failed, nếu --rerun-failed)
- Bỏ qua file đã succeeded
- Tự động detect file thay đổi qua ETag
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from storage import FileItem


# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

STATUS_PENDING   = "pending"
STATUS_RUNNING   = "running"
STATUS_SUCCEEDED = "succeeded"
STATUS_FAILED    = "failed"


# ─────────────────────────────────────────────
# DATA CLASS
# ─────────────────────────────────────────────

@dataclass(frozen=True)
class ManifestRecord:
    uri: str
    etag: str
    size: int
    output_uri: str
    attempts: int
    status: str


# ─────────────────────────────────────────────
# MANIFEST CLASS
# ─────────────────────────────────────────────

class Manifest:
    """
    Quản lý trạng thái xử lý file qua SQLite.

    Workflow:
    1. `register_discovered(files, output_uris)` → đăng ký file mới / detect thay đổi
    2. `reset_running_to_pending()` → khôi phục sau crash
    3. `pending_records(max_retries)` → lấy danh sách chờ xử lý
    4. `mark_running(record)` → đánh dấu đang chạy
    5. `mark_success(record, rows, seconds)` → hoàn thành
    6. `mark_failed(record, error)` → thất bại
    7. `reset_failed()` → reset để retry (--rerun-failed)
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self.conn.close()

    # ─── REGISTER ────────────────────────────────────────────────────────────

    def register_discovered(
        self,
        files: list[FileItem],
        output_uris: dict[str, str],
    ) -> None:
        """
        Đăng ký file mới hoặc cập nhật nếu ETag thay đổi.
        File đã succeeded và ETag không đổi → giữ nguyên (bỏ qua khi chạy).
        """
        now = _now()
        with self.conn:
            for item in files:
                existing = self.conn.execute(
                    "SELECT uri, etag, status FROM files WHERE uri = ?",
                    (item.uri,),
                ).fetchone()

                output_uri = output_uris[item.uri]

                if existing is None:
                    # File hoàn toàn mới → pending
                    self.conn.execute(
                        """
                        INSERT INTO files(
                            uri, etag, size, last_modified, output_uri,
                            status, attempts, discovered_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            item.uri, item.etag, item.size, item.last_modified,
                            output_uri, STATUS_PENDING, now, now,
                        ),
                    )
                elif existing["etag"] != item.etag:
                    # File đã thay đổi (ETag mới) → reset về pending
                    self.conn.execute(
                        """
                        UPDATE files
                        SET etag = ?, size = ?, last_modified = ?, output_uri = ?,
                            status = ?, attempts = 0, error = NULL, updated_at = ?
                        WHERE uri = ?
                        """,
                        (
                            item.etag, item.size, item.last_modified,
                            output_uri, STATUS_PENDING, now, item.uri,
                        ),
                    )
                # else: ETag không đổi → giữ nguyên status

    # ─── RESET ───────────────────────────────────────────────────────────────

    def reset_running_to_pending(self) -> int:
        """
        Sau crash / restart: reset các file đang running → pending để retry.
        """
        now = _now()
        with self.conn:
            cur = self.conn.execute(
                "UPDATE files SET status = ?, updated_at = ? WHERE status = ?",
                (STATUS_PENDING, now, STATUS_RUNNING),
            )
        return cur.rowcount

    def reset_failed(self) -> int:
        """
        Reset tất cả failed → pending (dùng với flag --rerun-failed).
        """
        now = _now()
        with self.conn:
            cur = self.conn.execute(
                "UPDATE files SET status = ?, attempts = 0, error = NULL, updated_at = ? WHERE status = ?",
                (STATUS_PENDING, now, STATUS_FAILED),
            )
        return cur.rowcount

    def reset_specific(self, uris: list[str]) -> int:
        """Reset một số file cụ thể về pending để chạy lại."""
        now = _now()
        count = 0
        with self.conn:
            for uri in uris:
                cur = self.conn.execute(
                    "UPDATE files SET status = ?, attempts = 0, error = NULL, updated_at = ? WHERE uri = ?",
                    (STATUS_PENDING, now, uri),
                )
                count += cur.rowcount
        return count

    # ─── QUERY ───────────────────────────────────────────────────────────────

    def pending_records(self, max_retries: int = 3) -> list[ManifestRecord]:
        """Lấy danh sách file cần xử lý (pending và chưa vượt max_retries)."""
        rows = self.conn.execute(
            """
            SELECT uri, etag, size, output_uri, attempts, status
            FROM files
            WHERE status = ? AND attempts < ?
            ORDER BY uri
            """,
            (STATUS_PENDING, max_retries),
        ).fetchall()
        return [_to_record(row) for row in rows]

    def get_record(self, uri: str) -> ManifestRecord | None:
        row = self.conn.execute(
            "SELECT uri, etag, size, output_uri, attempts, status FROM files WHERE uri = ?",
            (uri,),
        ).fetchone()
        return _to_record(row) if row else None

    # ─── MARK STATUS ─────────────────────────────────────────────────────────

    def mark_running(self, record: ManifestRecord) -> None:
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                UPDATE files
                SET status = ?, attempts = attempts + 1,
                    started_at = ?, updated_at = ?, error = NULL
                WHERE uri = ? AND etag = ?
                """,
                (STATUS_RUNNING, now, now, record.uri, record.etag),
            )

    def mark_success(self, record: ManifestRecord, rows: int, seconds: float) -> None:
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                UPDATE files
                SET status = ?, rows = ?, seconds = ?,
                    finished_at = ?, updated_at = ?, error = NULL
                WHERE uri = ? AND etag = ?
                """,
                (STATUS_SUCCEEDED, rows, seconds, now, now, record.uri, record.etag),
            )

    def mark_failed(self, record: ManifestRecord, error: str) -> None:
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                UPDATE files
                SET status = ?, error = ?, finished_at = ?, updated_at = ?
                WHERE uri = ? AND etag = ?
                """,
                (STATUS_FAILED, error[:4000], now, now, record.uri, record.etag),
            )

    # ─── SUMMARY ─────────────────────────────────────────────────────────────

    def summary(self) -> dict[str, int]:
        """Thống kê số lượng file theo từng status."""
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM files GROUP BY status"
        ).fetchall()
        return {row["status"]: int(row["n"]) for row in rows}

    def failed_records(self) -> list[ManifestRecord]:
        """Lấy danh sách file thất bại để review."""
        rows = self.conn.execute(
            """
            SELECT uri, etag, size, output_uri, attempts, status
            FROM files WHERE status = ?
            ORDER BY updated_at DESC
            """,
            (STATUS_FAILED,),
        ).fetchall()
        return [_to_record(row) for row in rows]

    def print_summary(self) -> None:
        s = self.summary()
        total = sum(s.values())
        print("\n" + "=" * 50)
        print("  MANIFEST SUMMARY")
        print("=" * 50)
        print(f"  Total files   : {total}")
        print(f"  Succeeded     : {s.get(STATUS_SUCCEEDED, 0)}")
        print(f"  Pending       : {s.get(STATUS_PENDING, 0)}")
        print(f"  Running       : {s.get(STATUS_RUNNING, 0)}")
        print(f"  Failed        : {s.get(STATUS_FAILED, 0)}")
        print("=" * 50 + "\n")

    # ─── SCHEMA ──────────────────────────────────────────────────────────────

    def _init_schema(self) -> None:
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    uri          TEXT PRIMARY KEY,
                    etag         TEXT NOT NULL,
                    size         INTEGER NOT NULL,
                    last_modified TEXT,
                    output_uri   TEXT NOT NULL,
                    status       TEXT NOT NULL,
                    attempts     INTEGER NOT NULL DEFAULT 0,
                    rows         INTEGER,
                    seconds      REAL,
                    error        TEXT,
                    discovered_at TEXT,
                    started_at   TEXT,
                    finished_at  TEXT,
                    updated_at   TEXT
                )
                """
            )
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_files_status ON files(status)"
            )


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _to_record(row: sqlite3.Row) -> ManifestRecord:
    return ManifestRecord(
        uri=row["uri"],
        etag=row["etag"],
        size=int(row["size"]),
        output_uri=row["output_uri"],
        attempts=int(row["attempts"]),
        status=row["status"],
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
