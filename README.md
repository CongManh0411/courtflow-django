# CourtFlow – Hệ thống Quản lý Cụm Sân Cầu Lông, Đặt Sân Trực Tuyến & POS

Đồ án Cơ sở ngành Công nghệ Thông tin – Nhóm 5 thành viên (M1–M5), triển khai trong 8 tuần.

## 1. Công nghệ cố định
- **Backend:** Python 3.12+, Django 5.x (MVT + ORM + Auth)
- **Database:** MySQL 8.0 (InnoDB, `utf8mb4`)
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, JavaScript (Fetch/AJAX), Chart.js
- **In hóa đơn:** HTML + CSS `@media print`

## 2. Cấu trúc thư mục dự án
```text
.
├── config/                 # settings.py (.env), urls.py gốc, wsgi/asgi, PyMySQL fallback
├── apps/
│   ├── accounts/           # Custom User Model (role), RBAC permissions, Auth
│   ├── catalog/            # Sân, Bảng giá, Dịch vụ/Kho, pricing_service
│   ├── bookings/           # Lưới lịch 30p (ẩn PII), booking_service, expiration_service
│   ├── pos/                # POS quầy lễ tân, inventory_service, checkout_service
│   └── reports/            # Dashboard Chart.js, analytics_service, seed_demo
├── templates/              # base.html, home.html, 403.html & thư mục con theo 5 apps
├── static/                 # CSS/JS tĩnh
├── docs/week1/             # Tài liệu phân tích nghiệp vụ Tuần 1 (W1.1 – W1.6)
├── manage.py
├── requirements.txt
└── .env.example
```

## 3. Khởi chạy nhanh (Tuần 1)
1. Tạo môi trường ảo và cài đặt thư viện:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Sao chép `.env.example` thành `.env` và cấu hình MySQL 8.0 (`courtflow_db`).
3. Kiểm tra & chạy server:
   ```powershell
   python manage.py check
   python manage.py runserver
   ```
Xem hướng dẫn chi tiết cài đặt & bài Lab Tuần 1 tại [docs/week1/W1.6_setup_and_lab1_guide.md](docs/week1/W1.6_setup_and_lab1_guide.md).

## 4. Quy trình Git & Migration
- Nhánh cố định: `main`, `develop`.
- Nhánh tính năng: `feature/W<tuần>-<mã>-<tên-ngắn>` (tách từ `develop`).
- Commit prefix: `[W<tuần>.<task>] Mô tả ngắn`.
- **Migration Keeper:** Chỉ duy nhất **M1** chạy `makemigrations` và đẩy file migration lên `develop`.
