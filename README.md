# ATG AI Tư Vấn Web

ATG AI Tư Vấn Web là project FastAPI dùng để xây dựng hệ thống web hỗ trợ tư vấn tự động, quản lý đơn tư vấn, tư vấn phần mềm ghi hình camera tự động, tạo báo giá, chốt đơn và hỗ trợ AI viết bài review sản phẩm.

Phase-9 bổ sung AI mock tạo bài review sản phẩm dạng nháp từ dữ liệu sản phẩm, có luồng admin duyệt/đăng và trang public cho bài đã đăng.

## Công nghệ

- Backend: Python FastAPI
- Giao diện: Jinja2 template + Bootstrap 5
- Database: MariaDB qua SQLAlchemy + PyMySQL
- Migration: Alembic
- Auth: SessionMiddleware
- Password hash: bcrypt
- Module đơn tư vấn: public form + admin quản lý
- Module phần mềm ghi hình: lead form + rule-based package suggestion
- Module báo giá phần mềm: tạo báo giá từ lead + quản lý hạng mục báo giá
- Module link báo giá public: public token + khách xác nhận báo giá
- Module triển khai phần mềm: quản lý thanh toán, cài đặt, machine ID và license
- Module quản lý sản phẩm: camera, đầu ghi, switch PoE, router, NAS, máy tính và laptop
- Module bài review sản phẩm: AI mock tạo nháp, admin duyệt/đăng, public review
- Cấu hình: `.env`
- Chạy dev: Uvicorn trên Windows

## Yêu cầu cài đặt

- Python 3.10 trở lên
- MariaDB Server
- Windows PowerShell hoặc Command Prompt

## Tạo môi trường ảo

```bat
python -m venv .venv
.venv\Scripts\activate
```

Nếu dùng PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Cài thư viện

```bat
pip install -r requirements.txt
```

## Tạo database MariaDB

Đăng nhập MariaDB bằng tài khoản có quyền quản trị, sau đó chạy:

```sql
CREATE DATABASE atg_ai_tuvan_web
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

CREATE USER 'atg_tuvan_app'@'localhost' IDENTIFIED BY 'CHANGE_STRONG_PASSWORD';

GRANT ALL PRIVILEGES ON atg_ai_tuvan_web.* TO 'atg_tuvan_app'@'localhost';

FLUSH PRIVILEGES;
```

Hãy thay `CHANGE_STRONG_PASSWORD` bằng mật khẩu mạnh của bạn.

## Cấu hình môi trường

Sao chép `.env.example` thành `.env`:

```bat
copy .env.example .env
```

Sau đó chỉnh `DATABASE_URL` và `SECRET_KEY` trong `.env`:

```env
SITE_URL=http://127.0.0.1:8000
DATABASE_URL=mysql+pymysql://atg_tuvan_app:CHANGE_STRONG_PASSWORD@localhost:3306/atg_ai_tuvan_web
SECRET_KEY=change_this_secret_key
```

Nếu password database có ký tự đặc biệt, hãy URL encode password trong `DATABASE_URL`. Ví dụ ký tự `@` phải viết thành `%40`.

```env
DATABASE_URL=mysql+pymysql://atg_tuvan_app:antn%40123@localhost:3306/atg_ai_tuvan_web
```

Không hardcode username/password database trong code.

## Chạy migration

Sau khi MariaDB và `.env` đã sẵn sàng:

Nếu dùng PowerShell:

```powershell
.\migrate.bat
```

Hoặc:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Nếu dùng Command Prompt:

```bat
migrate.bat
```

Hoặc:

```bat
alembic upgrade head
```

Lệnh này tạo/cập nhật các bảng:

- `users`
- `consultation_orders`
- `order_notes`
- `order_status_logs`
- `software_products`
- `software_packages`
- `software_leads`
- `software_quotes`
- `software_quote_items`
- `software_deployment_orders`
- `products`
- `review_articles`
- `ai_tasks`

Phase-6 cập nhật thêm các cột public token và thông tin xác nhận khách trên bảng `software_quotes`.
Phase-7 tạo thêm bảng `software_deployment_orders` để quản lý triển khai và license sau khi báo giá được chấp nhận.
Phase-8 tạo thêm bảng `products` để quản lý dữ liệu sản phẩm camera, mạng và máy tính.
Phase-9 tạo thêm bảng `review_articles` và `ai_tasks` để lưu bài review sản phẩm và lịch sử tác vụ AI mock.

Nếu gặp lỗi `Access denied for user 'atg_tuvan_app'@'localhost'`, hãy kiểm tra lại `.env` và đảm bảo password trong `DATABASE_URL` trùng với password đã tạo trong MariaDB. Có thể reset user bằng tài khoản quản trị MariaDB:

```sql
ALTER USER 'atg_tuvan_app'@'localhost' IDENTIFIED BY 'CHANGE_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON atg_ai_tuvan_web.* TO 'atg_tuvan_app'@'localhost';
FLUSH PRIVILEGES;
```

Sau đó cập nhật `.env`:

```env
DATABASE_URL=mysql+pymysql://atg_tuvan_app:CHANGE_STRONG_PASSWORD@localhost:3306/atg_ai_tuvan_web
```

## Chạy server

Nếu dùng PowerShell, chạy file `.bat` bằng tiền tố `.\`:

```powershell
.\run_dev.bat
```

Hoặc chạy script PowerShell:

```powershell
.\run_dev.ps1
```

Nếu PowerShell chặn chạy file `.ps1` do Execution Policy, dùng `.\run_dev.bat`.

Nếu dùng Command Prompt:

```bat
run_dev.bat
```

Hoặc chạy trực tiếp:

```bat
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Tài khoản đăng nhập mặc định

Khi app khởi động, nếu bảng `users` chưa có user nào, hệ thống tự tạo:

- Username: `admin`
- Password: `admin123`
- Full name: `Administrator`
- Role: `root`

Password được hash bằng bcrypt, không lưu plain text.

Sau lần đăng nhập đầu tiên, dashboard sẽ cảnh báo đổi mật khẩu. Hãy đổi mật khẩu mặc định ngay.

## Link kiểm tra

- http://127.0.0.1:8000
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/tuvan
- http://127.0.0.1:8000/phan-mem-ghi-hinh
- http://127.0.0.1:8000/san-pham
- http://127.0.0.1:8000/reviews
- http://127.0.0.1:8000/tuvan-phan-mem-ghi-hinh
- http://127.0.0.1:8000/login
- http://127.0.0.1:8000/admin
- http://127.0.0.1:8000/admin/consultations
- http://127.0.0.1:8000/admin/products
- http://127.0.0.1:8000/admin/reviews
- http://127.0.0.1:8000/admin/software-leads
- http://127.0.0.1:8000/admin/software-quotes
- http://127.0.0.1:8000/admin/software-deployments
- http://127.0.0.1:8000/admin/software-packages
- http://127.0.0.1:8000/api/openclaw/health
- Link public báo giá có dạng: `http://127.0.0.1:8000/q/BGPMYYYYMMDD-0001?token=...`

## Module quản lý sản phẩm

Module sản phẩm dùng để lưu dữ liệu camera, đầu ghi, switch PoE, router, modem, WiFi Access Point, NAS, máy tính, laptop và linh kiện mạng. Dữ liệu này chuẩn bị cho Phase-9, nơi hệ thống có thể dùng thông tin sản phẩm để AI viết bài review.

Danh sách sản phẩm:

```text
http://127.0.0.1:8000/admin/products
```

Root/admin có thể thêm sản phẩm tại:

```text
http://127.0.0.1:8000/admin/products/create
```

Form sản phẩm gồm tên sản phẩm, hãng, model, danh mục, mô tả ngắn, thông số kỹ thuật, giá tham khảo, URL ảnh, link nguồn, ưu điểm, nhược điểm, đối tượng phù hợp và trạng thái. Staff chỉ được xem danh sách và chi tiết, không được thêm/sửa/xóa.

Danh mục sản phẩm:

- `camera_ip`: Camera IP
- `camera_wifi`: Camera WiFi
- `dau_ghi`: Đầu ghi hình
- `switch_poe`: Switch PoE
- `router`: Router
- `modem`: Modem
- `wifi_ap`: WiFi Access Point
- `nas`: NAS / Lưu trữ
- `may_tinh`: Máy tính văn phòng
- `laptop`: Laptop
- `linh_kien_mang`: Linh kiện mạng
- `khac`: Khác

Trạng thái sản phẩm:

- `active`: Đang bán
- `inactive`: Tạm ẩn
- `discontinued`: Ngừng bán
- `draft`: Nháp

Hệ thống không xóa cứng sản phẩm. Khi bấm xóa, sản phẩm được chuyển sang `inactive`.

## Public sản phẩm và bài review

Các trang public không yêu cầu đăng nhập:

- `/san-pham`: danh sách sản phẩm public, chỉ hiển thị sản phẩm có `status=active`.
- `/san-pham/{id}`: chi tiết sản phẩm public, có thông tin kỹ thuật, giá, ảnh, nút nhận tư vấn và bài review liên quan đã đăng.
- `/reviews`: danh sách bài review đã đăng, chỉ hiển thị bài có `status=published`.
- `/reviews/{slug}`: chi tiết bài review đã đăng, có khối sản phẩm liên quan và nút xem sản phẩm nếu sản phẩm còn public.

Trang `/san-pham` hỗ trợ lọc bằng query params `q`, `category`, `brand`, ví dụ `/san-pham?q=draytek` hoặc `/san-pham?category=router`.
Route `/products` và `/products/{id}` được redirect về `/san-pham` và `/san-pham/{id}`.

## Module AI tạo bài review sản phẩm

Phase-9 tạo bài review dạng nháp từ dữ liệu sản phẩm bằng mock/template. Từ Phase-12, hệ thống có thể bật AI thật qua `.env`; nếu `AI_ENABLE=false` thì mock/template vẫn chạy offline như trước.

Tạo bài review từ trang chi tiết sản phẩm:

```text
http://127.0.0.1:8000/admin/products/{id}
```

Root/admin bấm `Tạo bài review bằng AI - Phase-12`. Hệ thống sẽ:

1. Tạo bản ghi `ai_tasks` với `task_type=generate_product_review_mock` hoặc `generate_product_review_ai`.
2. Lấy dữ liệu sản phẩm làm input.
3. Nếu `AI_ENABLE=false`, gọi mock/template để sinh title, summary, content, SEO title, SEO description và keywords. Nếu `AI_ENABLE=true`, gọi provider AI thật theo cấu hình.
4. Lưu bài mới vào `review_articles` với `status=pending_review`.
5. Cập nhật task thành `completed` hoặc `failed` nếu có lỗi.

Danh sách bài review admin:

```text
http://127.0.0.1:8000/admin/reviews
```

Admin có thể xem, sửa nội dung, duyệt, đăng, ẩn hoặc đánh dấu cần sửa. Staff chỉ được xem, không được đăng bài.
Root/admin có thể xóa bài review trong trang danh sách hoặc chi tiết bài review. Khi xóa, lịch sử AI task vẫn được giữ lại nhưng bài review bị xóa khỏi sản phẩm, nhờ đó có thể tạo lại bài review mới khi cần.

Trạng thái bài review:

- `draft`: Bản nháp
- `pending_review`: Chờ duyệt
- `approved`: Đã duyệt
- `published`: Đã đăng
- `need_edit`: Cần sửa
- `hidden`: Ẩn

Trạng thái AI task:

- `pending`: Chờ xử lý
- `running`: Đang chạy
- `completed`: Hoàn thành
- `failed`: Lỗi

Public review:

```text
http://127.0.0.1:8000/reviews
http://127.0.0.1:8000/reviews/{slug}
```

Public chỉ hiển thị bài có `status=published`. Bài chưa đăng hoặc slug không tồn tại sẽ trả 404.

## API cho OpenClaw

Phase-10 bổ sung API riêng cho OpenClaw dưới prefix:

```text
/api/openclaw
```

API này không dùng session admin. OpenClaw phải gửi API key riêng qua header:

```http
Authorization: Bearer <OPENCLAW_API_KEY>
```

Cấu hình trong `.env` hoặc `.env.example`:

```env
OPENCLAW_API_KEY=change_this_openclaw_key
OPENCLAW_ALLOW_AUTO_PUBLISH=false
OPENCLAW_MAX_PRODUCTS_PER_REQUEST=5
OPENCLAW_CLIENT_BASE_URL=http://127.0.0.1:8000
OPENCLAW_CLIENT_DAILY_LIMIT=3
OPENCLAW_CLIENT_CATEGORY=
OPENCLAW_CLIENT_BRAND=
```

Không bật `OPENCLAW_ALLOW_AUTO_PUBLISH=true` khi chưa kiểm soát kỹ luồng tạo nội dung.

Các API chính:

- `GET /api/openclaw/health`
- `GET /api/openclaw/products/pending-review`
- `GET /api/openclaw/products/{id}`
- `POST /api/openclaw/products/{id}/generate-review`
- `POST /api/openclaw/articles/create-draft`
- `POST /api/openclaw/articles/{id}/update`
- `POST /api/openclaw/articles/{id}/publish`
- `POST /api/openclaw/tasks/report`

Ví dụ kiểm tra health:

```bat
curl -H "Authorization: Bearer change_this_openclaw_key" ^
http://127.0.0.1:8000/api/openclaw/health
```

Lấy sản phẩm chưa có bài review:

```bat
curl -H "Authorization: Bearer change_this_openclaw_key" ^
"http://127.0.0.1:8000/api/openclaw/products/pending-review?limit=3"
```

Tạo bài nháp:

```bat
curl -X POST "http://127.0.0.1:8000/api/openclaw/articles/create-draft" ^
-H "Authorization: Bearer change_this_openclaw_key" ^
-H "Content-Type: application/json" ^
-d "{\"product_id\":1,\"title\":\"Review Router DrayTek Vigor2927\",\"summary\":\"Bài review tổng quan.\",\"content\":\"Nội dung bài review chi tiết.\",\"seo_title\":\"Review DrayTek Vigor2927\",\"seo_description\":\"Đánh giá router DrayTek Vigor2927.\",\"keywords\":\"DrayTek,Vigor2927,router\"}"
```

Yêu cầu web tự tạo bài review nháp từ sản phẩm:

```bat
curl -X POST "http://127.0.0.1:8000/api/openclaw/products/1/generate-review" ^
-H "Authorization: Bearer change_this_openclaw_key"
```

Gửi báo cáo task:

```bat
curl -X POST "http://127.0.0.1:8000/api/openclaw/tasks/report" ^
-H "Authorization: Bearer change_this_openclaw_key" ^
-H "Content-Type: application/json" ^
-d "{\"task_type\":\"daily_review_generation\",\"status\":\"completed\",\"message\":\"Đã tạo 1 bài review nháp\",\"input_data\":{\"limit\":1},\"output_data\":{\"created_articles\":[1]},\"error_message\":\"\"}"
```

Lưu ý bảo mật:

- Gọi thiếu hoặc sai token sẽ trả `401 Unauthorized`.
- API không cho xóa sản phẩm hoặc sửa giá sản phẩm.
- API không publish bài khi `OPENCLAW_ALLOW_AUTO_PUBLISH=false`.
- API trả JSON rõ ràng, không trả HTML cho lỗi xác thực.

## Phase-11: OpenClaw review workflow

Phase-11 bổ sung workflow mô phỏng OpenClaw tự tạo bài review nháp. Script `scripts/openclaw_review_client.py` đóng vai OpenClaw client: tự gọi API, lấy sản phẩm chưa có review, yêu cầu web tạo bài nháp qua endpoint generate-review và gửi báo cáo task.

Script này chỉ mô phỏng OpenClaw, chưa phải OpenClaw thật. Script không dùng tài khoản admin, không xóa/sửa sản phẩm, không sửa giá và không tự publish bài.

Khi `AI_ENABLE=false`, nội dung review được sinh qua builder chung `app/services/review_content_builder.py`. Khi `AI_ENABLE=true`, endpoint generate-review dùng AI provider thật theo cấu hình Phase-12. Cả hai chế độ đều lưu bài ở trạng thái nháp chờ duyệt và không tự publish.

Cài dependency:

```bat
pip install -r requirements.txt
```

Cấu hình `.env`:

```env
SITE_URL=http://127.0.0.1:8000
OPENCLAW_API_KEY=change_this_openclaw_key
OPENCLAW_ALLOW_AUTO_PUBLISH=false
OPENCLAW_MAX_PRODUCTS_PER_REQUEST=5
OPENCLAW_CLIENT_BASE_URL=http://127.0.0.1:8000
OPENCLAW_CLIENT_DAILY_LIMIT=3
OPENCLAW_CLIENT_CATEGORY=
OPENCLAW_CLIENT_BRAND=
```

Chạy web:

```bat
run_dev.bat
```

Mở terminal khác và chạy client:

```bat
run_openclaw_review_client.bat
```

Sau khi chạy, admin kiểm tra bài review nháp tại:

```text
http://127.0.0.1:8000/admin/reviews
```

Xem lịch sử AI task tại:

```text
http://127.0.0.1:8000/admin/ai-tasks
```

Không bật `OPENCLAW_ALLOW_AUTO_PUBLISH=true` ở giai đoạn đầu. Admin vẫn là người duyệt và đăng bài cuối cùng.

Tài liệu workflow chi tiết nằm tại:

```text
docs/OPENCLAW_WORKFLOW.md
```

## Phase-12: Tích hợp AI thật cho bài review

Phase-12 bổ sung AI provider để tạo bài review sản phẩm chất lượng hơn. Mặc định hệ thống vẫn chạy mock/template để dùng offline, không bắt buộc có API key.

Cấu hình `.env`:

```env
AI_ENABLE=false
AI_PROVIDER=openai
AI_API_KEY=
AI_MODEL=gpt-4o-mini
AI_TIMEOUT_SECONDS=60
AI_MAX_OUTPUT_TOKENS=3000
AI_TEMPERATURE=0.4
AI_REVIEW_MIN_WORDS=800
AI_REVIEW_LANGUAGE=vi
```

Ý nghĩa cấu hình:

- `AI_ENABLE=false`: dùng mock/template local, không gọi API bên ngoài.
- `AI_ENABLE=true`: gọi AI thật qua provider được cấu hình.
- `AI_PROVIDER=openai`: Phase-12 hỗ trợ OpenAI trước.
- `AI_API_KEY`: API key thật, không hardcode vào code và không hiển thị trong admin.
- `AI_MODEL`: model dùng để viết bài.
- `AI_TEMPERATURE`: nên để khoảng `0.3` đến `0.5` để nội dung ổn định.
- `AI_REVIEW_MIN_WORDS`: độ dài mong muốn của bài review nếu dữ liệu sản phẩm đủ.

Khi bật AI thật, cần cài dependency:

```bat
pip install -r requirements.txt
```

Luồng tạo bài review:

1. Admin vào `/admin/products/{id}` và bấm `Tạo bài review bằng AI - Phase-12`.
2. Nếu `AI_ENABLE=false`, hệ thống tạo bài bằng mock/template.
3. Nếu `AI_ENABLE=true`, hệ thống gọi provider AI thật và yêu cầu output JSON gồm `title`, `summary`, `content`, `seo_title`, `seo_description`, `keywords`.
4. Nếu AI trả JSON không hợp lệ, hệ thống không crash; nội dung raw AI được lưu làm `content` để admin kiểm duyệt.
5. Bài luôn được lưu với `status=pending_review`, không tự publish.

Nếu `AI_ENABLE=true` nhưng thiếu `AI_API_KEY`, web không crash. Trang sản phẩm sẽ báo cần cấu hình `AI_API_KEY`, đồng thời `ai_tasks` được ghi `status=failed` để admin xem chi tiết tại:

```text
http://127.0.0.1:8000/admin/ai-tasks
```

Admin dashboard hiển thị trạng thái AI Review:

- `AI mode`: `Mock` hoặc `Real API`.
- `Provider`: ví dụ `openai`.
- `Model`: model đang cấu hình.

OpenClaw có thể yêu cầu web tự tạo review nháp từ product id:

```powershell
$headers = @{ Authorization = "Bearer change_this_openclaw_key" }
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/openclaw/products/PRODUCT_ID/generate-review" -Method POST -Headers $headers
```

Endpoint mới:

```text
POST /api/openclaw/products/{id}/generate-review
```

Response mẫu:

```json
{
  "success": true,
  "message": "Review generated",
  "article": {
    "id": 12,
    "title": "Review ...",
    "slug": "review-...",
    "status": "pending_review",
    "admin_url": "/admin/reviews/12"
  }
}
```

Lưu ý:

- AI API có thể phát sinh chi phí theo provider/model.
- Không bật AI thật khi chưa kiểm soát API key và ngân sách.
- Không tự publish bài review; admin vẫn duyệt và đăng bài thủ công.
- Không log API key trong `ai_tasks`.
- Prompt yêu cầu AI không bịa thông số, không tạo review giả và phải ghi rõ khi thiếu dữ liệu kỹ thuật.

## Module đơn tư vấn

Khách hàng gửi yêu cầu tại:

```text
http://127.0.0.1:8000/tuvan
```

Hệ thống tự tạo mã đơn dạng:

```text
TVYYYYMMDD-0001
```

Admin xem danh sách và xử lý tại:

```text
http://127.0.0.1:8000/admin/consultations
```

Trạng thái đơn tư vấn:

- `new`: Mới tạo
- `contacted`: Đã liên hệ
- `consulting`: Đang tư vấn
- `waiting_customer`: Chờ khách bổ sung
- `quoted`: Đã gửi báo giá
- `closed`: Đã chốt
- `not_potential`: Không tiềm năng
- `cancelled`: Hủy

Mức độ ưu tiên:

- `low`: Thấp
- `normal`: Bình thường
- `high`: Cao
- `urgent`: Gấp

## Module tư vấn phần mềm ghi hình

Khách hàng xem giới thiệu ATG Smart Recorder tại:

```text
http://127.0.0.1:8000/phan-mem-ghi-hinh
```

Form nhận nhu cầu phần mềm:

```text
http://127.0.0.1:8000/tuvan-phan-mem-ghi-hinh
```

Khi gửi form, hệ thống lưu bản ghi `software_leads`, tạo thêm một `consultation_orders` với `source=software_form`, và liên kết hai bản ghi qua `consultation_order_id`.

Quy tắc đề xuất gói:

- Tối đa 4 camera/scanner: `Starter`
- Tối đa 16 camera/scanner: `Standard`
- Tối đa 32 camera/scanner: `Pro`
- Trên 32 camera hoặc scanner: `Enterprise`
- Nếu cần web index, remote access, MariaDB hoặc multi-user, hệ thống nâng lên một gói.

Admin xử lý lead phần mềm tại:

```text
http://127.0.0.1:8000/admin/software-leads
```

Root/admin quản lý gói phần mềm tại:

```text
http://127.0.0.1:8000/admin/software-packages
```

## Module báo giá phần mềm

Root/admin tạo báo giá từ trang chi tiết lead phần mềm:

```text
http://127.0.0.1:8000/admin/software-leads/{id}
```

Nút `Tạo báo giá` mở form:

```text
http://127.0.0.1:8000/admin/software-leads/{id}/create-quote
```

Danh sách báo giá phần mềm:

```text
http://127.0.0.1:8000/admin/software-quotes
```

Mã báo giá được sinh tự động theo dạng:

```text
BGPMYYYYMMDD-0001
```

Tổng tiền báo giá:

```text
total_amount = software_price + setup_fee + customization_fee + maintenance_fee - discount
```

Nếu kết quả nhỏ hơn `0`, hệ thống đặt tổng tiền bằng `0`.

Trạng thái báo giá:

- `draft`: Bản nháp
- `sent`: Đã gửi
- `accepted`: Khách đồng ý
- `rejected`: Khách từ chối
- `expired`: Hết hạn
- `cancelled`: Hủy

Khi báo giá chuyển sang `sent`, lead phần mềm được cập nhật sang `quoted`.
Khi báo giá chuyển sang `accepted`, lead phần mềm được cập nhật sang `waiting_payment`.

## Link báo giá public gửi khách

Cấu hình domain gốc trong `.env` bằng biến:

```env
SITE_URL=http://127.0.0.1:8000
```

Khi tạo báo giá mới, hệ thống tự sinh `public_token` bằng token ngẫu nhiên dài. Link public có dạng:

```text
{SITE_URL}/q/{quote_code}?token={public_token}
```

Trong trang chi tiết báo giá admin:

```text
http://127.0.0.1:8000/admin/software-quotes/{id}
```

Admin dùng khối `Link gửi khách` để:

- Copy link public.
- Mở link public ở tab mới.
- Tạo lại token nếu cần thu hồi link cũ.

Lưu ý bảo mật:

- Không gửi link báo giá lên nơi công khai.
- Ai có đúng link và token đều có thể xem báo giá.
- Token sai hoặc thiếu token sẽ không xem được báo giá.
- Khách không thể sửa nội dung báo giá từ link public.

Quy trình gửi link:

1. Admin tạo báo giá.
2. Admin kiểm tra nội dung báo giá.
3. Admin copy link public.
4. Gửi link cho khách qua Zalo/email/tin nhắn.
5. Khách mở link và xem báo giá.
6. Khách bấm `Tôi đồng ý báo giá`.
7. Báo giá chuyển `accepted`.
8. Lead phần mềm chuyển `waiting_payment`.
9. Admin tạo đơn triển khai từ báo giá đã accepted.

Khi khách xác nhận, hệ thống lưu thời gian xác nhận, IP và user-agent vào `software_quotes`.

## Module triển khai phần mềm và license

Root/admin tạo đơn triển khai từ trang chi tiết báo giá khi báo giá ở trạng thái `accepted`:

```text
http://127.0.0.1:8000/admin/software-quotes/{id}
```

Danh sách đơn triển khai:

```text
http://127.0.0.1:8000/admin/software-deployments
```

Chi tiết đơn triển khai:

```text
http://127.0.0.1:8000/admin/software-deployments/{id}
```

Quy tắc chính:

- Chỉ tạo đơn triển khai từ báo giá đã được khách chấp nhận.
- Mỗi báo giá chỉ có một đơn triển khai; nếu đã tồn tại, hệ thống mở lại đơn cũ.
- Khi tạo đơn triển khai, hệ thống copy thông tin khách, lead, báo giá, gói, camera/scanner và số ngày license.
- License key không được cấp tự động; root/admin nhập thủ công sau khi có thanh toán và machine ID.
- Staff chỉ xem đơn được gán, được cập nhật trạng thái triển khai và ghi chú, không sửa license key.

Trạng thái thanh toán:

- `unpaid`: Chưa thanh toán
- `deposit_paid`: Đã đặt cọc
- `paid`: Đã thanh toán
- `refunded`: Đã hoàn tiền

Trạng thái triển khai:

- `waiting_payment`: Chờ thanh toán
- `waiting_machine_id`: Chờ machine ID
- `waiting_install`: Chờ cài đặt
- `installing`: Đang cài đặt
- `deployed`: Đã triển khai
- `supporting`: Đang hỗ trợ
- `cancelled`: Hủy

Khi `payment_status` chuyển sang `paid`, lead phần mềm chuyển `closed`.
Khi `deployment_status` chuyển sang `deployed`, lead phần mềm chuyển `deployed` và đơn tư vấn liên kết chuyển `closed`.

Dashboard admin có thêm thống kê đơn triển khai chờ thanh toán, chờ cài đặt, đang cài đặt, đã triển khai và license sắp hết hạn trong 30 ngày.

## Ghi chú phase tiếp theo

Phase tiếp theo có thể bổ sung worker/cron để OpenClaw chạy tự động theo lịch, nhắc gia hạn license hoặc báo cáo doanh thu triển khai.
