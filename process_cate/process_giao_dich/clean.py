def remove_duplicate_codes(input_file, output_file):
    seen = set()
    unique_codes = []

    with open(input_file, "r", encoding="utf-8") as f:
        for line in f:
            code = line.strip().upper()  # chuẩn hóa

            if not code:
                continue  # bỏ dòng trống

            if code not in seen:
                seen.add(code)
                unique_codes.append(code)

    with open(output_file, "w", encoding="utf-8") as f:
        for code in unique_codes:
            f.write(code + "\n")


# dùng
remove_duplicate_codes("ccq.txt", "ccq_clean.txt")