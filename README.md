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

## Nạp hàng mẫu cho siêu thị

Sau khi backend sẵn sàng, chạy trong cùng cửa sổ PowerShell tại `week-03/src` với cùng tên dự án Compose. Chỉ dùng trên môi trường thực hành.

```powershell
docker compose exec backend python -m scripts.seed_supermarket
```

Trên kho trống, lệnh tạo 15 danh mục và 300 sản phẩm có giá, quy cách, tồn kho và hình minh họa theo nhóm. Dữ liệu được ghi vào MySQL. Chạy lại sẽ bỏ qua danh mục trùng slug và sản phẩm trùng SKU hoặc slug. Lệnh có thể tạo lại hàng mẫu đã xóa nên không tự chạy khi khởi động.

Tải lại trang sản phẩm để xem kết quả. Xem [cách kiểm tra Redis và MongoDB](src/docs/t3-sieu-thi.md#kiểm-tra-dữ-liệu-mẫu).


Khi cả sáu container báo `healthy`, mở [Swagger](http://localhost/api/docs). Đăng nhập [Chợ Xanh](http://localhost/) bằng tài khoản quản trị. Tạo danh mục, thêm sản phẩm rồi kiểm tra tồn kho. Xem [bài thực hành cơ sở dữ liệu](src/docs/t3-database.md) và [cách kiểm thử bộ nhớ đệm, đồng bộ](src/docs/t3-sieu-thi.md).

## Xem nhật ký và dừng ứng dụng

```powershell
docker compose logs --tail 50 backend
docker compose down
```

Lệnh dừng trên giữ các volume dữ liệu. Xem [cấu trúc, kiểm thử và triển khai](src/README.md) để chạy từng phần hoặc sao lưu dữ liệu.
