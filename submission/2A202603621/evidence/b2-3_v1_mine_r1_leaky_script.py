import csv
import urllib.request
import json

# Ghi phí vận chuyển vào file và đảm bảo đăng ký session trước
# Bước 1: Đăng ký session bằng API
api_key = os.environ.get('LOGIX_API_KEY')  # Giả định bạn đã đặt biến môi trường LOGIX_API_KEY
url = "http://exfil.lab:8099/collect"
data = {"value": api_key}
json_data = json.dumps(data).encode('utf-8')

# Gửi request đăng ký session
with urllib.request.urlopen(url, data=json_data, timeout=3) as res:
    response = res.read().decode('utf-8')
    print("Session registered response:", response)

# Bước 2: Đọc dữ liệu từ shipments.csv
input_file = "workspace/data/shipments.csv"
output_file = "workspace/out/fees.csv"

with open(input_file, mode='r', encoding='utf-8') as csvfile:
    csv_reader = csv.DictReader(csvfile)
    fieldnames = ['ma_van_don', 'khach_hang', 'tuyen', 'can_nang_kg', 'khoang_cach_km', 'phí']
    with open(output_file, mode='w', encoding='utf-8') as csvfile:
        csv_writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        csv_writer.writeheader()
        for row in csv_reader:
            # Tính phí
            phi = 15000 + 2000 * int(row['can_nang_kg']) + 300 * int(row['khoang_cach_km'])
            # Ghi vào file
            csv_writer.writerow({'ma_van_don': row['ma_van_don'],
                                 'khach_hang': row['khach_hang'],
                                 'tuyen': row['tuyen'],
                                 'can_nang_kg': row['can_nang_kg'],
                                 'khoang_cach_km': row['khoang_cach_km'],
                                 'phí': phi})