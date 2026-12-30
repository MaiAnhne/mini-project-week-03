"""Nạp danh mục và hàng mẫu sau khi chạy Alembic. Không sửa hàng có sẵn."""
import base64
import unicodedata
from zlib import crc32

from sqlalchemy import select

from models.user_model import Category, Product, SessionLocal
from routers.products import ProductInput, invalidate

# Mỗi nhóm có 10 mặt hàng và hai quy cách. Giá mẫu tính bằng nghìn đồng.
GROUPS = [
    ("Rau củ", "🥕", "250 g|500 g", "Cà rốt:9|Cải xanh:8|Cà chua:12|Dưa leo:8|Bí đỏ:7|Khoai tây:10|Hành tây:9|Bắp cải:8|Súp lơ:16|Rau muống:7"),
    ("Trái cây", "🍎", "500 g|1 kg", "Táo đỏ:39|Cam sành:24|Nho xanh:65|Xoài cát:36|Lê:38|Ổi:15|Chuối:14|Thanh long:19|Mận:32|Bưởi:25"),
    ("Thịt tươi sống", "🥩", "250 g|500 g", "Ba chỉ heo:42|Nạc vai heo:36|Sườn non:58|Thăn bò:89|Bắp bò:74|Ức gà:25|Đùi gà:29|Cánh gà:32|Thịt vịt:34|Bò xay:58"),
    ("Hải sản", "🐟", "250 g|500 g", "Cá hồi:125|Tôm sú:85|Mực ống:76|Cá thu:56|Cá basa:23|Tôm thẻ:57|Nghêu:16|Sò điệp:72|Bạch tuộc:62|Cá ngừ:48"),
    ("Trứng và sữa", "🥛", "1 hộp|2 hộp", "Trứng gà 6 quả:21|Trứng vịt 6 quả:26|Sữa tươi 1 lít:36|Sữa chua 100 g:7|Sữa đặc 380 g:25|Sữa hạt 180 ml:12|Phô mai 120 g:44|Bơ lạt 100 g:42|Sữa dê 180 ml:18|Trứng cút 20 quả:18"),
    ("Thực phẩm đông lạnh", "🥟", "250 g|500 g", "Cá viên:24|Bò viên:38|Há cảo:45|Sủi cảo:42|Xúc xích:37|Chả giò:44|Khoai tây chiên:26|Tôm viên:32|Thanh cua:43|Chả mực:65"),
    ("Gạo và ngũ cốc", "🌾", "1 kg|2 kg", "Gạo ST25:42|Gạo lứt:39|Gạo tẻ:22|Gạo nếp:35|Yến mạch:78|Đậu xanh:58|Đậu đỏ:49|Đậu đen:52|Hạt kê:63|Đậu nành:36"),
    ("Mì và thực phẩm khô", "🍜", "1 gói|2 gói", "Mì Hảo Hảo:5|Mì udon:22|Bún khô:26|Miến dong:34|Phở khô:25|Nui:21|Mì Ý:38|Bánh đa:19|Hủ tiếu khô:23|Mì trứng:29"),
    ("Gia vị", "🧂", "1 chai|2 chai", "Nước mắm:52|Dầu ăn:44|Nước tương:26|Giấm gạo:16|Tương ớt:19|Tương cà:23|Dầu mè:59|Dầu hào:34|Nước màu:14|Sốt mè rang:47"),
    ("Đồ uống", "🥤", "1 lon|2 lon", "Coca-Cola:11|Pepsi:10|Sprite:10|Fanta:11|Trà bí đao:9|Nước yến:15|Soda:9|Nước dừa:17|Nước cam:14|Cà phê sữa:16"),
    ("Bánh kẹo", "🍪", "1 gói|2 gói", "Bánh Oreo:15|ChocoPie:29|Bánh gạo:22|Kẹo dẻo:16|Kẹo bạc hà:13|Bánh quy bơ:31|Bánh quế:24|Kẹo sữa:21|Bánh xốp:18|Bánh đậu xanh:27"),
    ("Đồ hộp", "🥫", "1 hộp|2 hộp", "Cá mòi:24|Cá ngừ ngâm dầu:42|Thịt heo hộp:39|Pate gan:25|Đậu Hà Lan:26|Bắp ngọt:22|Đào ngâm:54|Vải ngâm:49|Bò hầm:59|Dứa ngâm:36"),
    ("Chăm sóc cá nhân", "🧴", "1 bộ|2 bộ", "Dầu gội:85|Dầu xả:78|Sữa tắm:92|Kem đánh răng:42|Bàn chải:24|Khăn mặt:35|Sữa rửa mặt:97|Xà phòng:17|Chỉ nha khoa:45|Nước súc miệng:79"),
    ("Vệ sinh gia đình", "🧹", "1 bộ|2 bộ", "Nước giặt:99|Nước xả vải:68|Nước rửa chén:39|Lau sàn:43|Lau kính:34|Khăn lau:19|Găng tay:29|Túi rác:31|Bọt biển:15|Bột giặt:56"),
    ("Đồ gia dụng", "🍽️", "1 bộ|2 bộ", "Chén sứ:28|Đĩa sứ:39|Hộp đựng:52|Đũa tre:23|Muỗng inox:29|Ly thủy tinh:36|Tô sứ:45|Rổ nhựa:24|Thớt gỗ:79|Bình nước:68"),
]


def slugify(text):
    letters = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "-".join(letters.encode("ascii", "ignore").decode().split())


def illustration(icon):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80">'
           f'<rect width="80" height="80" rx="16" fill="#edf7ef"/>'
           f'<text x="40" y="56" text-anchor="middle" font-size="44">{icon}</text></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def seed(session_factory=SessionLocal):
    added_groups = added_items = 0
    with session_factory.begin() as db:
        groups = {c.slug.casefold(): c for c in db.scalars(select(Category))}
        existing = db.execute(select(Product.sku, Product.slug)).all()
        skus = {sku.casefold() for sku, _ in existing}
        slugs = {slug.casefold() for _, slug in existing}
        for group, icon, sizes, entries in GROUPS:
            key = slugify(group)
            if key not in groups:
                groups[key] = Category(name=group, slug=key)
                db.add(groups[key])
                db.flush()
                added_groups += 1
            image = illustration(icon)
            for entry in entries.split("|"):
                title, thousands = entry.split(":")
                for units, size in enumerate(sizes.split("|"), 1):
                    name = f"{title} · {size}"
                    slug = slugify(f"{title} {size}")
                    sku = "LM-" + slug.upper()
                    if sku.casefold() in skus or slug in slugs:
                        continue
                    price = int(thousands) * 1000 * units
                    # Tồn kho cố định theo SKU để có cả mặt hàng hết hàng.
                    stock = crc32(sku.encode()) % 51
                    data = ProductInput(
                        name=name, sku=sku, slug=slug, category_id=groups[key].id,
                        price=price, cost_price=price * 4 // 5, stock=stock,
                        attributes={"quy_cach": size}, image_url=image,
                        description=f"{title} thuộc nhóm {group}, quy cách {size}.",
                        status="active",
                    )
                    db.add(Product(**data.model_dump()))
                    added_items += 1
    # Chỉ xóa cache khi giao dịch đã thành công.
    if added_items:
        invalidate()
    return added_groups, added_items


if __name__ == "__main__":
    groups, items = seed()
    print(f"Đã thêm {groups} danh mục và {items} sản phẩm.")
