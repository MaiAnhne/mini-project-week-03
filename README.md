# Tuần 03 – Database Layer

Quản lý siêu thị, cache Redis và đồng bộ MySQL sang MongoDB.

Mốc gốc `f4853c48f9793e0575313fa87885bcfd3b96b7c8`. Xem [hướng dẫn chi tiết](src/README.md).

## Chạy trong PowerShell

Từ thư mục tuần, tạo cấu hình riêng rồi thay các giá trị mẫu trong `src/.env` trước khi chạy.

```powershell
cd src
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Dùng môi trường Python riêng cho mỗi tuần.

```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
docker compose up -d --build
```

Mở [ứng dụng](http://localhost/).
