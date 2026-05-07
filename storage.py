"""
storage.py
==========
S3 storage layer – đọc/ghi Parquet từ S3.
Cung cấp FileItem (dùng cho Manifest) và các hàm thao tác S3.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Generator

import boto3
import pandas as pd

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# DATA CLASS
# ─────────────────────────────────────────────

@dataclass(frozen=True)
class FileItem:
    """Đại diện cho một file parquet trên S3."""
    uri: str           # s3://bucket/key
    etag: str          # ETag từ S3 (dùng để detect thay đổi)
    size: int          # bytes
    last_modified: str # ISO string


# ─────────────────────────────────────────────
# S3 HELPER
# ─────────────────────────────────────────────

def _parse_s3_uri(uri: str) -> tuple[str, str]:
    """Tách s3://bucket/key → (bucket, key)."""
    assert uri.startswith("s3://"), f"URI không hợp lệ: {uri}"
    parts = uri[5:].split("/", 1)
    bucket = parts[0]
    key = parts[1] if len(parts) > 1 else ""
    return bucket, key


def _s3_client(aws_profile: str | None = None, region: str | None = None):
    """Tạo boto3 S3 client."""
    session = boto3.Session(profile_name=aws_profile) if aws_profile else boto3.Session()
    return session.client("s3", region_name=region)


# ─────────────────────────────────────────────
# LIST FILES
# ─────────────────────────────────────────────

def list_parquet_files(
    s3_prefix_uri: str,
    aws_profile: str | None = None,
    region: str | None = None,
) -> list[FileItem]:
    """
    List tất cả file .parquet trong s3://bucket/prefix/.
    Trả về danh sách FileItem.
    """
    bucket, prefix = _parse_s3_uri(s3_prefix_uri)
    s3 = _s3_client(aws_profile, region)

    paginator = s3.get_paginator("list_objects_v2")
    items: list[FileItem] = []

    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key: str = obj["Key"]
            if not key.endswith(".parquet"):
                continue
            uri = f"s3://{bucket}/{key}"
            etag = obj["ETag"].strip('"')
            size = int(obj["Size"])
            last_modified = obj["LastModified"].isoformat()
            items.append(FileItem(uri=uri, etag=etag, size=size, last_modified=last_modified))

    logger.info("Tìm thấy %d file parquet tại %s", len(items), s3_prefix_uri)
    return items


# ─────────────────────────────────────────────
# READ PARQUET
# ─────────────────────────────────────────────

def read_parquet(
    s3_uri: str,
    aws_profile: str | None = None,
    region: str | None = None,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """
    Đọc một file parquet từ S3 vào DataFrame.
    Nếu truyền `columns`, chỉ đọc các cột đó (tiết kiệm bộ nhớ).
    """
    bucket, key = _parse_s3_uri(s3_uri)
    s3 = _s3_client(aws_profile, region)

    logger.debug("Đọc parquet: %s", s3_uri)
    response = s3.get_object(Bucket=bucket, Key=key)
    body = response["Body"].read()

    df = pd.read_parquet(io.BytesIO(body), columns=columns)
    logger.debug("Đọc xong: %s | %d dòng", s3_uri, len(df))
    return df


# ─────────────────────────────────────────────
# WRITE PARQUET
# ─────────────────────────────────────────────

def write_parquet(
    df: pd.DataFrame,
    s3_uri: str,
    aws_profile: str | None = None,
    region: str | None = None,
    compression: str = "snappy",
) -> None:
    """
    Ghi DataFrame ra file parquet lên S3.
    """
    bucket, key = _parse_s3_uri(s3_uri)
    s3 = _s3_client(aws_profile, region)

    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False, compression=compression, engine="pyarrow")
    buffer.seek(0)

    s3.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())
    logger.info("Đã ghi parquet: %s | %d dòng", s3_uri, len(df))


# ─────────────────────────────────────────────
# BUILD OUTPUT URI
# ─────────────────────────────────────────────

def build_output_uris(
    items: list[FileItem],
    input_prefix_uri: str,
    output_prefix_uri: str,
) -> dict[str, str]:
    """
    Map từ input URI → output URI.
    Ví dụ: s3://in/data/2024/01/file.parquet
         → s3://out/results/2024/01/file.parquet
    """
    _, in_prefix = _parse_s3_uri(input_prefix_uri.rstrip("/"))
    _, out_prefix_key = _parse_s3_uri(output_prefix_uri.rstrip("/"))
    out_bucket, _ = _parse_s3_uri(output_prefix_uri)

    result: dict[str, str] = {}
    for item in items:
        _, item_key = _parse_s3_uri(item.uri)
        # Giữ cấu trúc thư mục tương đối
        rel = item_key[len(in_prefix):].lstrip("/")
        out_key = f"{out_prefix_key}/{rel}"
        result[item.uri] = f"s3://{out_bucket}/{out_key}"

    return result
