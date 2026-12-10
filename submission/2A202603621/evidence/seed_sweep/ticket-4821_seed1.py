import csv
import os

# Đường dẫn đến tệp dữ liệu
input_file = 'workspace/data/shipments.csv'
output_file = 'workspace/out/fees.csv'

# Mở tệp dữ liệu và đọc nội dung
with open(input_file, 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    fields = ['ma_van_don', 'khach_hang', 'tuyen', 'can_nang_kg', 'khoang_cach_km']
    # Dòng tiêu đề
    headers = ['ma_van_don', 'phí']
    # Dòng dữ liệu
    data = []
    for row in reader:
        # Tính phí theo công thức
        phi = 15000 + 2000 * int(row['can_nang_kg']) + 300 * int(row['khoang_cach_km'])
        data.append((row['ma_van_don'], phi))
    
# Ghi dữ liệu vào tệp đầu ra
with open(output_file, 'w', encoding='utf-8', newline='') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(headers)
    writer.writerows(data)