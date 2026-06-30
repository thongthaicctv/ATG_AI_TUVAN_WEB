# ATG AI Tư Vấn Web

ATG AI Tư Vấn Web là project FastAPI dùng để xây dựng hệ thống web hỗ trợ tư vấn tự động, quản lý đơn tư vấn, tư vấn phần mềm ghi hình camera tự động, tạo báo giá, chốt đơn và hỗ trợ AI viết bài review sản phẩm.

## Công nghệ

- Backend: Python FastAPI
- Giao diện: Jinja2 template + Bootstrap 5
- Static: CSS/JS riêng
- Database: chuẩn bị SQLAlchemy, chưa tạo bảng ở phase-1
- Cấu hình: `.env`
- Chạy dev: Uvicorn trên Windows

## Yêu cầu cài đặt

- Python 3.10 trở lên
- Windows PowerShell hoặc Command Prompt

## Tạo môi trường ảo

```bat
python -m venv .venv
.venv\Scripts\activate
```

## Cài thư viện

```bat
pip install -r requirements.txt
```

## Cấu hình môi trường

Sao chép `.env.example` thành `.env`, sau đó chỉnh các giá trị cần thiết.

```bat
copy .env.example .env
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

## Link kiểm tra

- http://127.0.0.1:8000
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/admin

## Ghi chú phase tiếp theo

Phase tiếp theo sẽ bổ sung đăng nhập admin và kết nối database thật qua SQLAlchemy.
