# Bot tạo bài Facebook mỗi ngày (caption hài hước + ảnh ghép)

Mỗi sáng 7h, GitHub tự chạy: chọn sản phẩm của ngày, nhờ Gemini viết caption, ghép ảnh sản phẩm + ảnh của bạn.
Bạn mở trang web nhỏ, bấm **Copy caption** và **Tải ảnh**, rồi dán lên Facebook (đăng từ 7h45 trở đi).

## Cài đặt (làm một lần, khoảng 30 phút)

### Bước 1. Lấy khoá Gemini miễn phí
Vào https://aistudio.google.com/apikey, đăng nhập Google, bấm **Create API key**, copy lại.

### Bước 2. Tạo kho GitHub
1. Đăng ký/đăng nhập https://github.com.
2. Bấm **New repository**, đặt tên (ví dụ `bai-dang-hang-ngay`), chọn **Public** (cần để dùng GitHub Pages miễn phí), bấm Create.
3. Giải nén file zip này, kéo toàn bộ nội dung vào repo (nút **Add file > Upload files**). Nhớ tải lên cả thư mục `.github` (nếu bị ẩn, dùng GitHub Desktop hoặc tạo file `.github/workflows/daily.yml` bằng nút **Add file > Create new file** rồi dán nội dung).

### Bước 3. Chuẩn bị ảnh
- **Ảnh cá nhân:** bỏ ảnh gốc vào `assets/me_raw/`, chạy `python prepare_assets.py` trên máy (cần cài `pip install "rembg[cpu]" pillow`) để tách nền. Kết quả ở `assets/me/`, upload thư mục này lên repo. Nên có 5-10 ảnh nửa người, nhiều tư thế. Ảnh có nền cửa hàng như bạn gửi vẫn dùng được sau khi tách nền.
  - Cách không cần cài gì: tách nền bằng https://remove.bg hoặc tính năng "Xóa nền" của Canva, lưu PNG vào `assets/me/`.
- **Ảnh sản phẩm:** bỏ vào `assets/products/`, tên file ghi trong cột `image` của `products.csv`. Tốt nhất là PNG đã tách nền; ảnh JPG nền trắng vẫn được (bot tự đặt lên thẻ bo góc).

### Bước 4. Điền danh sách sản phẩm
Mở `products.csv`, mỗi dòng một sản phẩm: `category` (điện thoại / laptop / gia dụng / điện máy), `name`, `price` (để trống nếu không muốn in giá), `highlights` (điểm nổi bật thật, bot chỉ dùng thông tin này để khỏi bịa), `image`.
Sắp xếp xen kẽ các nhóm hàng để bài mỗi ngày đa dạng. Bot đi lần lượt từ trên xuống, hết thì quay lại đầu.

### Bước 5. Khai báo khoá và số liên hệ
Trong repo: **Settings > Secrets and variables > Actions**
- Tab **Secrets** > New repository secret: tên `GEMINI_API_KEY`, giá trị là khoá ở Bước 1.
- Tab **Variables** > New repository variable (tuỳ chọn): tên `CONTACT_LINE`, ví dụ `Nhắn mình 09xx xxx xxx nhé!` (dòng này in cuối ảnh và cuối caption).

### Bước 6. Bật trang xem bài
**Settings > Pages**: Source = **Deploy from a branch**, Branch = `main`, thư mục = `/docs`, Save.
Sau ít phút trang có địa chỉ dạng `https://TEN-BAN.github.io/TEN-REPO/`. Lưu địa chỉ này vào màn hình chính điện thoại.

### Bước 7. Chạy thử
Tab **Actions > Tao bai dang moi ngay > Run workflow**. Chờ khoảng 1 phút rồi mở trang ở Bước 6.
Từ hôm sau, bài tự tạo lúc 7h sáng (GitHub đôi khi trễ 5-30 phút, nên bài chắc chắn sẵn trước 7h45).

## Tuỳ chỉnh nhanh
- **Giọng văn:** sửa phần `prompt` trong `generate.py` (hàm `ask_ai`), ví dụ thêm "xưng mình - bạn", "hay chơi chữ".
- **Màu nền theo nhóm hàng:** sửa `THEMES` trong `generate.py`.
- **Model lỗi/đổi tên:** tạo Variable `GEMINI_MODEL` (xem tên model hiện hành trên aistudio.google.com) rồi thêm dòng `GEMINI_MODEL: ${{ vars.GEMINI_MODEL }}` vào mục `env` của `daily.yml`.
- **Không có khoá Gemini hoặc Gemini lỗi:** bot vẫn chạy, dùng caption mẫu.

## Lưu ý
- Repo Public nghĩa là ảnh và danh sách sản phẩm ai cũng xem được. Chỉ để thông tin bạn sẵn sàng đăng công khai (đừng để giá nhập, số điện thoại cá nhân nếu không muốn lộ).
- Facebook không cho bên thứ ba tự đăng lên trang cá nhân, nên bước đăng vẫn do bạn bấm (khoảng 30 giây).
- Kiểm tra lại giá, thông số trước khi đăng; AI chỉ dùng dữ liệu bạn nhập nhưng bạn vẫn là người chịu trách nhiệm nội dung.
