# ATG AI Tư Vấn Web

ATG AI Tư Vấn Web là project FastAPI dùng để xây dựng hệ thống web hỗ trợ tư vấn tự động, quản lý đơn tư vấn, tư vấn phần mềm ghi hình camera tự động, tạo báo giá, chốt đơn và hỗ trợ AI viết bài review sản phẩm.

Phase-4 đã bổ sung module tư vấn phần mềm ghi hình tự động ATG Smart Recorder: trang giới thiệu `/phan-mem-ghi-hinh`, form `/tuvan-phan-mem-ghi-hinh`, lưu lead phần mềm, tạo đơn tư vấn liên kết và đề xuất gói theo quy tắc.

## Công nghệ

- Backend: Python FastAPI
- Giao diện: Jinja2 template + Bootstrap 5
- Database: MariaDB qua SQLAlchemy + PyMySQL
- Migration: Alembic
- Auth: SessionMiddleware
- Password hash: bcrypt
- Module đơn tư vấn: public form + admin quản lý
- Module phần mềm ghi hình: lead form + rule-based package suggestion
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
- http://127.0.0.1:8000/tuvan-phan-mem-ghi-hinh
- http://127.0.0.1:8000/login
- http://127.0.0.1:8000/admin
- http://127.0.0.1:8000/admin/consultations
- http://127.0.0.1:8000/admin/software-leads
- http://127.0.0.1:8000/admin/software-packages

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

## Ghi chú phase tiếp theo

Phase tiếp theo có thể bổ sung báo giá/chốt đơn, AI review sản phẩm hoặc API cho OpenClaw.
