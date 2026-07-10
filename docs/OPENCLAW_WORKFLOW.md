# OpenClaw Workflow - Tạo Bài Review Nháp

## 1. Mục đích

OpenClaw đóng vai nhân viên AI Content cho ATG. Workflow này giúp OpenClaw tự lấy sản phẩm chưa có bài review, viết bài review nháp bằng tiếng Việt và gửi về web để admin duyệt.

Ở Phase-11, `scripts/openclaw_review_client.py` chỉ là client mô phỏng OpenClaw thật. Script dùng API OpenClaw đã có trong web, không đăng nhập admin, không tự publish bài và không sửa/xóa sản phẩm.

Nội dung review được tạo bằng builder chung `app/services/review_content_builder.py`, dùng cho cả AI mock trong admin và OpenClaw client. Builder này tạo bài theo 8 mục, phân tích theo category, không bịa thông số chưa có trong dữ liệu và kết bài bằng CTA tư vấn kỹ thuật ATG.

## 2. Luồng xử lý

OpenClaw nhận lệnh
→ Gọi API kiểm tra health
→ Lấy sản phẩm chưa có bài review
→ Lấy chi tiết từng sản phẩm
→ Viết bài review
→ Gửi bài nháp về web
→ Gửi báo cáo task
→ Admin vào `/admin/reviews` duyệt và đăng bài

## 3. API sử dụng

- `GET /api/openclaw/health`
- `GET /api/openclaw/products/pending-review`
- `GET /api/openclaw/products/{id}`
- `POST /api/openclaw/articles/create-draft`
- `POST /api/openclaw/tasks/report`

Tất cả request phải gửi header:

```http
Authorization: Bearer <OPENCLAW_API_KEY>
```

## 4. Lệnh mẫu giao cho OpenClaw

Kiểm tra website ATG xem có sản phẩm nào chưa có bài review. Mỗi lần chỉ xử lý tối đa 3 sản phẩm.

Với mỗi sản phẩm, viết bài review tiếng Việt dễ hiểu, không phóng đại, không tạo đánh giá giả, không cam kết tính năng nếu dữ liệu sản phẩm không có. Chỉ tạo bài nháp ở trạng thái `pending_review`, không tự đăng.

Sau khi xong, gửi báo cáo task về API.

## 5. Checklist bảo mật

1. Không dùng tài khoản admin cho OpenClaw.
2. Chỉ dùng `OPENCLAW_API_KEY`.
3. Không bật `OPENCLAW_ALLOW_AUTO_PUBLISH=true` ở giai đoạn đầu.
4. Không cho OpenClaw xóa sản phẩm.
5. Không cho OpenClaw sửa giá.
6. Không cho OpenClaw tự publish.
7. Đổi API key nếu nghi ngờ bị lộ.
8. Giới hạn số sản phẩm xử lý mỗi lần.

## 6. Cách chạy thử bằng script

1. Cài dependency:

```bat
pip install -r requirements.txt
```

2. Chạy web:

```bat
run_dev.bat
```

3. Mở terminal khác và chạy client:

```bat
run_openclaw_review_client.bat
```

4. Kiểm tra kết quả:

- Bài review nháp: `/admin/reviews`
- Lịch sử task: `/admin/ai-tasks`

Khi không có sản phẩm pending, script vẫn gửi báo cáo task và in:

```text
[INFO] Không có sản phẩm nào cần tạo bài review.
[OK] Đã gửi báo cáo task.
```
