# Quản lý siêu thị và đồng bộ dữ liệu

Quản lý sản phẩm trong MySQL, lưu danh sách trong Redis 30 giây và đồng bộ sang MongoDB hằng ngày. Alembic quản lý phiên bản cấu trúc cơ sở dữ liệu.

Chạy các lệnh bên dưới từ thư mục `src`. Nếu chưa có cấu hình, làm theo [hướng dẫn khởi động](../README.md).

Thực hành [quản lý dự án và Alembic](docs/t3-database.md) và [quản lý sản phẩm siêu thị, phân quyền, bộ nhớ đệm, đồng bộ và đo hiệu năng](docs/t3-sieu-thi.md).

## Giao diện siêu thị

Mở [Chợ Xanh](http://localhost/) và đăng nhập để xem tồn kho, tìm sản phẩm theo tên hoặc SKU và lọc theo danh mục. Tài khoản staff và admin có thể tạo danh mục, thêm và sửa sản phẩm. Chỉ admin có thể xóa. Đăng ký tài khoản và kiểm tra kết nối tại [trang demo](http://localhost/demo).

## API sản phẩm siêu thị

Sau khi khởi động Docker Compose, mở [Swagger](http://localhost/api/docs), đăng nhập bằng `POST /login` và nhập access token vào **Authorize**. Các đường dẫn dưới đây dùng trực tiếp trong FastAPI. Khi gọi qua Nginx, thêm tiền tố `/api`.

| Thao tác | Vai trò được phép |
| --- | --- |
| `GET /products`, `GET /products/{id}`, `GET /categories` | user, customer, staff, admin |
| `POST /categories`, `POST /products`, `PUT /products/{id}` | staff, admin |
| `DELETE /products/{id}` | admin |

MySQL lưu dữ liệu gốc. Redis lưu tạm danh sách trong 30 giây và lưu trạng thái JWT theo hạn token. Backend đồng bộ sản phẩm sang MongoDB mỗi ngày và ghi `sync_logs`. Chạy `docker compose exec backend python -m scripts.benchmark_products` trong môi trường phát triển đã đặt `DEFAULT_ADMIN_PASSWORD` để so sánh 20 cặp MISS/HIT.

## Tổng quan kiến trúc hệ thống

```text
Trình duyệt
       │  (HTTP cổng 80 / HTTPS cổng 443)
       ▼
┌────────────────────────────────────────────────────────┐
│               Máy chủ trung gian Nginx (auth_nginx)         │
│   /      ──► frontend:3000 (Next.js 15 SSR + CSR)      │
│   /api/  ──► backend:8000  (FastAPI + Gunicorn/Uvicorn)│
└──────────────┬─────────────────────────┬───────────────┘
               │                         │
               ▼ (app_network)           ▼ (app_network)
     ┌──────────────────┐      ┌─────────────────────────┐
     │ Next.js 15 (SSR) │─────►│ Máy chủ FastAPI         │
     │ INTERNAL_API_URL │      │ /ping, /health/services │
     └──────────────────┘      └────┬───────┬───────┬────┘
                                    │       │       │
                    ┌───────────────┘       │       └──────────────┐
                    ▼                       ▼                      ▼
           MySQL 8.0 (:3306)        MongoDB 7 (:27017)      Redis 7 (:6379)
         (volume: mysql_data)     (volume: mongo_data)    (volume: redis_data)
```

## Cấu trúc thư mục

- `main.py` khởi tạo FastAPI, xử lý lỗi và ghi nhật ký. `gunicorn.conf.py` cấu hình tiến trình phục vụ khi triển khai.
- `routers/`, `schemas/`, `models/` lần lượt xử lý yêu cầu, kiểm tra dữ liệu và ánh xạ bảng bằng SQLAlchemy.
- `utils/` xử lý JWT, mật khẩu và kết nối dữ liệu. `tests/test_api.py` kiểm thử API.
- `frontend/` chứa giao diện Next.js 15. `nginx/` cấu hình chuyển tiếp yêu cầu đến giao diện và API.
- `database/` chứa tệp khởi tạo, sao lưu và khôi phục. `scripts/` có công cụ giám sát và đẩy ảnh lên Docker Hub.
- `Dockerfile.dev` và `Dockerfile.prod` lần lượt dùng cho phát triển và triển khai. Giao diện có bộ Dockerfile riêng trong `frontend/`.
- `docs/` chứa tài liệu thực hành. Cấu hình GitHub Actions và Render nằm ở thư mục cha của `src`.
- `migrations/` và `alembic.ini` quản lý các phiên bản cơ sở dữ liệu.
- `utils/product_sync.py` đồng bộ sản phẩm. Hai lệnh `python -m scripts.benchmark_products` và `python -m scripts.check_supermarket` phục vụ đo hiệu năng và kiểm thử. Chỉ chạy kiểm thử tích hợp trên dữ liệu tạm theo [hướng dẫn](docs/t3-sieu-thi.md).

## Truy cập ứng dụng qua Nginx

Nginx là điểm truy cập chung cho giao diện và API. Nginx lắng nghe trên **cổng 80 (HTTP)** và **cổng 443 (HTTPS)**, chuyển các yêu cầu có tiền tố `/api/` đến FastAPI và phục vụ giao diện Next.js tại `/`.

| Chức năng | HTTP | HTTPS |
|---|---|---|
| Giao diện Next.js 15 | [Trang chủ](http://localhost/) | [Trang chủ](https://localhost/) |
| Kiểm tra phản hồi của FastAPI | [`/api/ping`](http://localhost/api/ping) | [`/api/ping`](https://localhost/api/ping) |
| Xem và thử API bằng Swagger UI | [`/api/docs`](http://localhost/api/docs) | [`/api/docs`](https://localhost/api/docs) |
| Kiểm tra kết nối MySQL, Redis và MongoDB | [`/api/health/services`](http://localhost/api/health/services) | [`/api/health/services`](https://localhost/api/health/services) |

> Trong môi trường phát triển, Nginx mặc định dùng chứng chỉ tự ký cho `localhost`. Trình duyệt có thể hiển thị cảnh báo khi bạn truy cập qua HTTPS.

## Triển khai với cấu hình riêng

Dùng tệp cấu hình riêng cho môi trường triển khai. Kiểm tra cổng và tên dự án Compose để tránh dùng nhầm dữ liệu của môi trường phát triển.

```powershell
if (!(Test-Path .env.prod)) { Copy-Item .env.prod.example .env.prod }
# Thay SECRET_KEY và mật khẩu trong .env.prod trước khi chạy lệnh tiếp theo.
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

## Giám sát và sao lưu

```powershell
# Kiểm tra trạng thái container và nhật ký
.\scripts\monitor.ps1

# Sao lưu MySQL, MongoDB và Redis
.\database\backup.ps1
# Chỉ khôi phục sau khi xác nhận thư mục sao lưu và dữ liệu đích.
# .\database\restore.ps1 -BackupFolder .\database\backups\<mốc-thời-gian>
```

## Kiểm thử API và biên dịch giao diện trên máy

```powershell
# Tạo môi trường Python và chạy kiểm thử
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v

# Biên dịch giao diện để triển khai
cd frontend
npm ci
npm run build
```
