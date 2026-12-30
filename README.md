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

## Luồng dữ liệu qua MySQL, Redis và MongoDB

MySQL giữ dữ liệu gốc. Redis giúp đọc nhanh danh sách sản phẩm và lưu trạng thái JWT. MongoDB giữ bản sao sản phẩm theo ngày, nên số lượng tồn kho ở đây có thể khác với số đang hiển thị trên giao diện.

```mermaid
flowchart LR
    UI["Chợ Xanh hoặc Swagger"] --> N["Nginx /api"]
    N --> API["FastAPI"]
    API <-->|"Đọc và ghi qua SQLAlchemy"| SQL[("MySQL")]
    API <-->|"Trạng thái JWT và danh sách sản phẩm"| R[("Redis")]
    SQL -->|"Đọc bảng products"| Job["Tác vụ nền"]
    Job -->|"Cập nhật products và sync_logs"| M[("MongoDB")]
```

### 1. Đăng nhập và kiểm tra quyền

1. Khi nhận `POST /login`, FastAPI kiểm tra tài khoản và mật khẩu trong MySQL. Nếu hợp lệ, API cấp access token và refresh token. Redis lưu trạng thái theo khóa `jwt:<jti>` đến khi từng token hết hạn.
2. Khi gọi API sản phẩm, ứng dụng gửi `Authorization: Bearer <access_token>`. FastAPI xác minh JWT, kiểm tra thu hồi và tra quyền của vai trò trước khi xử lý yêu cầu. Token không hợp lệ trả về `401`. Tài khoản thiếu quyền trả về `403`.
3. Khi đăng xuất, API ghi nhận thu hồi trong MySQL và đánh dấu `revoked` trong Redis. Nếu Redis chưa có dấu thu hồi, API vẫn kiểm tra MySQL.

Xem [đăng nhập và đăng xuất](src/routers/auth.py), [xử lý JWT](src/utils/jwt_handler.py) và [phân quyền sản phẩm](src/routers/products.py).

### 2. Đọc danh sách sản phẩm

Sau khi kiểm tra quyền, `GET /products` đọc khóa `products:list`. Có thể xem kết quả ở header `X-Cache` trong phản hồi API.

```mermaid
flowchart TD
    A["GET /products"] --> B{"Trạng thái Redis"}
    B -->|"HIT · Có dữ liệu hợp lệ"| C["Trả danh sách từ Redis"]
    B -->|"MISS · Thiếu, hết hạn hoặc dữ liệu lỗi"| D["Đọc sản phẩm từ MySQL"]
    B -->|"BYPASS · Redis không khả dụng"| E["Đọc trực tiếp từ MySQL và trả kết quả"]
    D --> F{"Phiên bản cache còn khớp?"}
    F -->|"Có"| G["Lưu vào Redis trong 30 giây"]
    F -->|"Không"| H["Trả kết quả truy vấn"]
    G --> H
```

### 3. Thêm, sửa và xóa sản phẩm

```mermaid
flowchart TD
    A["POST /products hoặc PUT, DELETE /products/{id}"] --> B["Kiểm tra quyền và dữ liệu"]
    B --> C{"Ghi vào MySQL thành công?"}
    C -->|"Không"| D["Hoàn tác giao dịch và trả lỗi"]
    C -->|"Có"| E["Tăng products:list:version trong Redis"]
    E --> F["Xóa products:list"]
    F --> G["Trả kết quả cho ứng dụng"]
```

Ví dụ, khi sửa tồn kho cá hồi từ 20 xuống 18, API xóa danh sách cũ sau khi MySQL lưu thành công. Việc tăng phiên bản ngăn một truy vấn bắt đầu trước lần sửa ghi lại dữ liệu cũ vào cache.

**Cách kiểm tra** — Sửa một sản phẩm rồi gọi `GET /products` hai lần liên tiếp trong 30 giây. Khi Redis hoạt động và không có yêu cầu khác xen vào, lần đầu trả `MISS`, lần sau trả `HIT`. Cả hai lần phải có cùng số tồn kho mới.

### 4. Đồng bộ sản phẩm sang MongoDB

Khi có `MONGO_URI`, [FastAPI](src/main.py) khởi chạy [tác vụ đồng bộ](src/utils/product_sync.py). Tác vụ kiểm tra ngay khi khởi động và lặp lại sau mỗi 5 phút. Khi đã có một lần thành công trong ngày UTC, các lượt tự động còn lại của ngày đó sẽ bỏ qua.

```mermaid
flowchart TD
    A["Kiểm tra sync_logs theo ngày UTC"] --> B{"Đã thành công hôm nay?"}
    B -->|"Có"| C["Chờ lượt kiểm tra tiếp theo"]
    B -->|"Chưa"| D{"Lấy được khóa sync_locks?"}
    D -->|"Không"| C
    D -->|"Có"| E["Ghi trạng thái running vào sync_logs"]
    E --> F["Đọc MySQL và cập nhật MongoDB theo ID sản phẩm"]
    F --> G["Xóa bản ghi không thuộc phiên đồng bộ mới"]
    G --> H["Ghi success, số bản ghi và thời điểm kết thúc"]
    H --> I["Giải phóng khóa"]
```

Nếu đồng bộ gặp lỗi, tác vụ ghi `failed`, giải phóng khóa và thử lại ở lượt sau. Để kiểm tra ngay sau khi nạp hàng mẫu, xem [lệnh đồng bộ thủ công và cách đối chiếu nhật ký](src/docs/t3-sieu-thi.md#kiểm-tra-dữ-liệu-mẫu).

## Xem nhật ký và dừng ứng dụng

```powershell
docker compose logs --tail 50 backend
docker compose down
```

Lệnh dừng trên giữ các volume dữ liệu. Xem [cấu trúc, kiểm thử và triển khai](src/README.md) để chạy từng phần hoặc sao lưu dữ liệu.
