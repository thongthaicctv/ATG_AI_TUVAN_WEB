from app.models.product import Product
from app.services.product_service import PRODUCT_CATEGORY_LABELS


MISSING_INFO_TEXT = "Cần kiểm tra thêm từ nhà cung cấp."
CTA_TEXT = "Để được tư vấn cấu hình phù hợp, quý khách có thể để lại số điện thoại hoặc liên hệ kỹ thuật ATG."


def _value_or_missing(value: object | None) -> str:
    clean_value = str(value or "").strip()
    return clean_value or MISSING_INFO_TEXT


def _product_label(product: Product) -> str:
    parts = [product.name]
    if product.brand:
        parts.append(product.brand)
    if product.model:
        parts.append(product.model)
    return " ".join(parts)


def generate_product_review(product: Product) -> dict[str, str]:
    product_label = _product_label(product)
    category_label = PRODUCT_CATEGORY_LABELS.get(product.category or "", "sản phẩm công nghệ")
    brand = _value_or_missing(product.brand)
    model = _value_or_missing(product.model)
    specs = _value_or_missing(product.specs)
    advantages = _value_or_missing(product.advantages)
    disadvantages = _value_or_missing(product.disadvantages)
    target_user = _value_or_missing(product.target_user)
    short_description = _value_or_missing(product.short_description)
    price_text = f"{product.price:,.0f} VNĐ".replace(",", ".") if product.price else MISSING_INFO_TEXT

    title = f"Review {product_label}: có phù hợp để triển khai thực tế?"
    summary = (
        f"Bài review nháp về {product.name}, thuộc nhóm {category_label}. "
        "Nội dung được tạo từ dữ liệu sản phẩm hiện có và cần được admin kiểm tra trước khi đăng."
    )
    content = "\n\n".join(
        [
            f"## 1. Giới thiệu sản phẩm\n{product.name} là sản phẩm thuộc nhóm {category_label}. "
            f"Hãng: {brand}. Model: {model}. Mô tả hiện có: {short_description}",
            f"## 2. Thông số kỹ thuật chính\n{specs}\n\nGiá tham khảo: {price_text}. "
            "Nếu thông số chưa đầy đủ, admin nên đối chiếu lại tài liệu hãng trước khi xuất bản.",
            f"## 3. Ưu điểm\n{advantages}",
            f"## 4. Hạn chế\n{disadvantages}",
            f"## 5. Phù hợp với ai\n{target_user}",
            "## 6. Gợi ý sử dụng/lắp đặt thực tế\n"
            "Nên chọn cấu hình theo quy mô thực tế, vị trí lắp đặt, hạ tầng mạng hiện có và nhu cầu mở rộng. "
            "Với hệ thống camera hoặc mạng doanh nghiệp, cần kiểm tra nguồn cấp, băng thông, lưu trữ và điều kiện bảo hành.",
            "## 7. So sánh định hướng nếu cần\n"
            "Có thể so sánh sản phẩm này với các lựa chọn cùng phân khúc về thông số, khả năng mở rộng, độ ổn định, "
            "chi phí triển khai và mức độ phù hợp với môi trường sử dụng. Không nên kết luận vượt trội nếu chưa có dữ liệu đối chứng.",
            "## 8. Kết luận\n"
            f"{product.name} có thể là lựa chọn đáng cân nhắc nếu thông số và mức giá phù hợp với nhu cầu triển khai. "
            "Bài viết này là bản nháp AI, cần admin rà soát lại dữ liệu kỹ thuật, hình ảnh và link nguồn trước khi đăng public.",
            f"## 9. Lời kêu gọi tư vấn\n{CTA_TEXT}",
        ]
    )

    seo_title = title[:255]
    seo_description = summary
    keywords = ", ".join(
        item
        for item in [product.name, product.brand, product.model, category_label, "review sản phẩm"]
        if item
    )
    return {
        "title": title,
        "summary": summary,
        "content": content,
        "seo_title": seo_title,
        "seo_description": seo_description,
        "keywords": keywords,
    }
