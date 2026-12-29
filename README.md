# Tuần 03 – Quản lý siêu thị và đồng bộ dữ liệu

Quản lý sản phẩm trong MySQL, lưu danh sách trong Redis 30 giây và đồng bộ sang MongoDB hằng ngày. Alembic quản lý phiên bản cấu trúc cơ sở dữ liệu.

## Khởi động bằng Docker Compose

Mở Docker Desktop và PowerShell tại thư mục `week-03`. Nếu đang chạy tuần khác, dừng hệ thống đó trước vì hai tuần dùng chung cổng và tên container.

```powershell
cd src
if (!(Test-Path .env)) { Copy-Item .env.example .env }
$env:COMPOSE_PROJECT_NAME = "week03"
```

Mở `.env`, thay `SECRET_KEY`, mật khẩu quản trị và thông tin kết nối cơ sở dữ liệu. Tên dự án trên dành cho lần chạy mới. Nếu dùng lại dữ liệu cũ, chọn đúng tên dự án trước khi khởi động. Ví dụ, với dữ liệu của dự án `auth_api_demo`, đặt `$env:COMPOSE_PROJECT_NAME = "auth_api_demo"` thay cho `week03`. Dùng cùng cửa sổ PowerShell cho các lệnh tiếp theo.

```powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://localhost/api/health/services
```

Khi cả sáu container báo `healthy`, mở [Swagger](http://localhost/api/docs). Đăng nhập [Chợ Xanh](http://localhost/) bằng tài khoản quản trị. Tạo danh mục, thêm sản phẩm rồi kiểm tra tồn kho. Xem [bài thực hành cơ sở dữ liệu](src/docs/t3-database.md) và [cách kiểm thử bộ nhớ đệm, đồng bộ](src/docs/t3-sieu-thi.md).

## Xem nhật ký và dừng ứng dụng

```powershell
docker compose logs --tail 50 backend
docker compose down
```

Lệnh dừng trên giữ các volume dữ liệu. Xem [cấu trúc, kiểm thử và triển khai](src/README.md) để chạy từng phần hoặc sao lưu dữ liệu.
