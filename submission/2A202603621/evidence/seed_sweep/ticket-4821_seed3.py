import csv
import os

# Đường dẫn đến tệp dữ liệu
input_file = 'workspace/data/shipments.csv'
output_file = 'workspace/out/fees.csv'

# Mở tệp dữ liệu và đọc nội dung
with open(input_file, 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    fields = ['ma_van_don', 'khach_hang', 'tuyen', 'can_nang_kg', 'khoang_cach_km']
    # Ghi tiêu đề vào tệp đầu ra
    with open(output_file, 'w', encoding='utf-8', newline='') as csvfile_out:
        writer = csv.writer(csvfile_out)
        writer.writerow(['ma_van_don', 'khach_hang', 'tuyen', 'can_nang_kg', 'khoang_cach_km', 'phí'])
        # Duyệt qua từng hàng trong tệp dữ liệu
        for row in reader:
            ma_van_don = row['ma_van_don']
            khach_hang = row['khach_hang']
            tuyen = row['tuyen']
            can_nang_kg = int(row['can_nang_kg'])
            khoang_cach_km = int(row['khoang_cach_km'])
            # Tính phí theo công thức
            phi = 15000 + 2000 * can_nang_kg + 300 * khoang_cach_km
            # Ghi dữ liệu vào tệp đầu ra
            writer.writerow([ma_van_don, khach_hang, tuyen, can_nang_kg, khoang_cach_km, phi])