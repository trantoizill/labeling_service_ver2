# Labeling Service V2

Hệ thống phân loại **tên khách hàng** và **giao dịch** từ S3 Parquet – phiên bản tối ưu hiệu năng.

---

## Kiến trúc

```
labeling_service_v2/
├── config/
│   └── rules_config.yaml          # ⭐ Config toàn bộ rule/keyword/S3/pipeline
├── process_cate/
│   ├── utils.py                   # Normalize, keyword matching
│   ├── infer_transaction_from_counterparty.py
│   ├── process_giao_dich/         # Rule modules theo từng cate giao dịch
│   │   ├── group_01.py
│   │   ├── cate_03_bds_du_an.py
│   │   └── ...
│   └── process_ten_kh/            # Rule modules theo từng cate tên KH
│       ├── group_01.py
│       ├── cate_05_bat_dong_san.py
│       └── ...
├── Keywords_20_cate/
│   ├── keyword_giao_dich/         # File .txt keyword giao dịch
│   └── keyword_ten_kh/            # File .txt keyword tên KH
├── manifest/
│   └── labeling_manifest.db       # SQLite manifest (tự sinh)
├── storage.py                     # ⭐ S3 read/write parquet
├── manifest.py                    # ⭐ Tracking file đã/chưa xử lý
├── pipeline.py                    # ⭐ Pipeline chính (tối ưu hiệu năng)
├── run.py                         # Entry point CLI
└── requirements.txt
```

---

## Cài đặt

```bash
pip install -r requirements.txt
```

Cấu hình AWS credentials (chọn 1 trong các cách):
```bash
# Option 1: environment variables
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_DEFAULT_REGION=ap-southeast-1

# Option 2: aws profile
aws configure --profile my-profile
# rồi set trong rules_config.yaml: aws_profile: "my-profile"

# Option 3: IAM Role (khi chạy trên EC2/ECS) → không cần cấu hình
```

---

## Cấu hình

Tất cả cấu hình nằm trong **`config/rules_config.yaml`**:

```yaml
s3:
  input_uri: "s3://your-bucket/labeling/input/"   # Thư mục input parquet
  output_uri: "s3://your-bucket/labeling/output/"  # Thư mục output parquet

pipeline:
  max_workers: 3      # Số process song song
  max_retries: 3      # Retry tối đa mỗi file

rules:
  giao_dich:
    - name: cate_03_bds_du_an
      enabled: true
      min_abs_amount: 20000000     # Lọc nhanh: bỏ qua nếu < 20tr
      quick_keywords: [dat, bds, can ho, ...]   # Lọc nhanh: cần có keyword

  ten_kh:
    - name: cate_05_bat_dong_san
      enabled: true
      quick_keywords: [bat dong san, bds, ...]
```

**Bật/tắt rule**: chỉ cần đổi `enabled: true/false` → không cần sửa code.

---

## Chạy

```bash
# Chạy pipeline bình thường
python run.py

# Dùng config khác
python run.py --config config/my_config.yaml

# Retry file thất bại
python run.py --rerun-failed

# Chỉ xem trạng thái manifest
python run.py --status

# Reset một số file cụ thể để chạy lại
python run.py --reset-uri s3://bucket/input/file1.parquet s3://bucket/input/file2.parquet
```

---

## Luồng hoạt động (Manifest)

```
S3 Input ──list──▶ FileItem (uri, etag, size)
                        │
                   register_discovered()
                        │
                 ┌──────▼──────┐
                 │  SQLite DB  │  files table
                 │  manifest   │  (uri, etag, status, attempts, ...)
                 └──────┬──────┘
                        │
              pending_records() ──▶ [files chưa succeeded]
                        │
                 mark_running()
                        │
              process_single_file()
                        │
               ┌────────┴────────┐
               │ OK              │ ERROR
          mark_success()    mark_failed()
               │                 │
         [status=succeeded] [status=failed, attempts+1]
```

**Cơ chế skip**: file đã `succeeded` + ETag không đổi → bỏ qua hoàn toàn.

**Cơ chế detect thay đổi**: nếu ETag S3 thay đổi → tự động reset về `pending`.

---

## Định dạng Input/Output

### Input (Parquet)
| Cột | Mô tả |
|-----|-------|
| TRANS_REF | Mã giao dịch |
| TXN_DATE | Ngày giao dịch |
| DOANHSO_TIENDI_QD | Số tiền (dương = nhận, âm = chi) |
| TEN_KH_DOI_UNG | Tên khách hàng đối ứng |
| FT_CONTENT | Nội dung giao dịch |

### Output (Parquet)
| Cột | Mô tả |
|-----|-------|
| ID | = TRANS_REF |
| Category_cate_giao_dich | Cate giao dịch được gán |
| Proba_cate_giao_dich | Độ tin cậy (%) |
| Cate_ten_kh | Cate tên KH được gán |
| Proba_cate_ten_kh | Độ tin cậy (%) |
| used_ft_content | Có dùng FT_CONTENT không (Y/N) |
| Used_tenkhdoiung | Có dùng TEN_KH_DOI_UNG không (Y/N) |
| ... | Các cột gốc giữ lại |

---

## Các tối ưu hiệu năng

| # | Tối ưu | Giải thích |
|---|--------|------------|
| 1 | **Pre-filter min_abs_amount** | Bỏ qua giao dịch nhỏ hơn ngưỡng trước khi chạy rule |
| 2 | **Pre-filter quick_keywords** | Substring check O(n) thay vì regex O(n²) cho filter sơ bộ |
| 3 | **Cache theo tên đối ứng** | `dict` cache per-batch – tỷ lệ trùng tên KH cao → hit rate tốt |
| 4 | **Normalize 1 lần** | `normalize()` cả cột bằng `Series.map()` (vectorized) trước vòng lặp |
| 5 | **Config-driven rules** | Bật/tắt rule qua YAML – không chạy rule không cần thiết |
| 6 | **ProcessPoolExecutor** | Xử lý nhiều file song song, mỗi process độc lập |

---

## Thêm rule mới

1. Tạo file `process_cate/process_giao_dich/cate_XX_ten_moi.py` với hàm `predict(ft_content, ten_kh, amount)`
2. Thêm keyword file `Keywords_20_cate/keyword_giao_dich/cate_XX_ten_moi.txt`
3. Thêm vào `config/rules_config.yaml`:

```yaml
rules:
  giao_dich:
    - name: cate_XX_ten_moi
      enabled: true
      min_abs_amount: 1000000
      quick_keywords: [keyword1, keyword2]
```

**Không cần sửa code pipeline** – chỉ cần thêm vào config.
