from __future__ import annotations

import re
from decimal import Decimal
from typing import Any


MISSING_INFO_SENTENCE = (
    "Thông số này cần kiểm tra thêm từ tài liệu hãng hoặc nhà cung cấp trước khi chốt cấu hình."
)
CTA_TEXT = (
    "Để được tư vấn cấu hình phù hợp với số lượng camera, thiết bị mạng, nhu cầu lưu trữ "
    "và ngân sách thực tế, quý khách có thể để lại số điện thoại hoặc liên hệ kỹ thuật ATG."
)

CATEGORY_CONTEXTS: dict[str, dict[str, object]] = {
    "camera_ip": {
        "label": "Camera IP",
        "need": "hệ thống camera IP",
        "fit": "gia đình, cửa hàng, văn phòng nhỏ, kho hàng hoặc khu vực cần quan sát ổn định qua mạng nội bộ",
        "safe_advantages": [
            "Dễ đưa vào hệ thống camera IP nếu thông số mạng, nguồn cấp và đầu ghi/NVR tương thích.",
            "Phù hợp để chuẩn hóa điểm quan sát khi đã xác định rõ vị trí lắp, góc nhìn và nhu cầu lưu trữ.",
            "Có thể mở rộng theo từng khu vực nếu hạ tầng mạng và thiết bị ghi hình được thiết kế đủ tải.",
        ],
        "checks": [
            "Độ phân giải, góc nhìn, chuẩn nén và khả năng ghi hình ban đêm phải đối chiếu trong datasheet.",
            "Cần kiểm tra camera dùng nguồn PoE hay adapter riêng để chọn switch/nguồn phù hợp.",
            "Nếu lắp ngoài trời, cần xác minh chuẩn chống bụi nước và điều kiện nhiệt độ làm việc.",
            "Dung lượng lưu trữ phụ thuộc số camera, độ phân giải, khung hình và số ngày cần xem lại.",
        ],
        "deployment": [
            "Khảo sát vị trí lắp để tránh ngược sáng, điểm mù và khu vực có chuyển động gây nhiễu.",
            "Tính trước số ngày lưu trữ để chọn NVR, ổ cứng hoặc nền tảng lưu trữ phù hợp.",
            "Kiểm tra khoảng cách dây mạng, tủ mạng và thiết bị chống sét nếu triển khai nhiều điểm.",
        ],
        "upgrade": "nên cân nhắc dòng cao hơn khi cần nhận diện chi tiết xa, môi trường ánh sáng khó hoặc yêu cầu tính năng AI chuyên biệt.",
        "keywords": ["camera IP", "hệ thống camera", "tư vấn lắp camera"],
    },
    "camera_wifi": {
        "label": "Camera WiFi",
        "need": "nhu cầu quan sát trong nhà hoặc khu vực khó kéo dây",
        "fit": "gia đình, cửa hàng nhỏ, văn phòng nhỏ hoặc điểm quan sát cần triển khai nhanh",
        "safe_advantages": [
            "Linh hoạt khi vị trí lắp không thuận tiện kéo dây mạng, miễn là WiFi tại khu vực đó ổn định.",
            "Phù hợp các điểm quan sát quy mô nhỏ, cần xem nhanh qua ứng dụng hoặc hệ thống có sẵn.",
            "Giúp giảm khối lượng thi công dây mạng nếu điều kiện sóng và nguồn điện đáp ứng.",
        ],
        "checks": [
            "Cần đo chất lượng WiFi tại vị trí lắp, đặc biệt khi có tường dày hoặc nhiễu sóng.",
            "Không nên mặc định camera có thẻ nhớ, hồng ngoại, chống nước hoặc AI nếu specs không ghi rõ.",
            "Cần kiểm tra phương án cấp nguồn và phương án lưu trữ khi mất mạng.",
        ],
        "deployment": [
            "Ưu tiên đặt gần vùng phủ WiFi ổn định, tránh vị trí xa router hoặc bị che bởi kim loại.",
            "Nếu cần nhiều camera, nên cân nhắc hệ thống camera có dây để ổn định hơn.",
            "Tách mạng WiFi cho camera nếu hệ thống có nhiều người dùng hoặc nhiều thiết bị IoT.",
        ],
        "upgrade": "nên chuyển sang camera IP có dây hoặc dòng cao hơn khi cần độ ổn định 24/7, nhiều camera hoặc lưu trữ dài ngày.",
        "keywords": ["camera WiFi", "camera trong nhà", "tư vấn lắp camera"],
    },
    "switch_poe": {
        "label": "Switch PoE",
        "need": "hệ thống camera IP hoặc WiFi AP dùng PoE",
        "fit": "hệ thống camera IP, WiFi AP, văn phòng, cửa hàng, kho hàng hoặc tủ mạng nhỏ",
        "safe_advantages": [
            "Giúp gom kết nối mạng và cấp nguồn PoE về một điểm quản lý nếu công suất đáp ứng.",
            "Thuận tiện cho hệ thống camera IP hoặc WiFi AP cần đi dây gọn trong tủ mạng.",
            "Có thể chừa port dự phòng để mở rộng thêm camera hoặc AP sau này.",
        ],
        "checks": [
            "Số port và tổng công suất PoE phải được đối chiếu với số lượng thiết bị thực tế.",
            "Cần kiểm tra công suất từng camera/AP, chuẩn PoE hỗ trợ và khoảng cách dây mạng.",
            "Nên tính port uplink, port dự phòng và không dùng hết 100% công suất danh định.",
        ],
        "deployment": [
            "Lập danh sách camera/AP dự kiến, công suất từng thiết bị và số port cần dùng.",
            "Chừa tối thiểu một phần port dự phòng nếu hệ thống có khả năng mở rộng.",
            "Đặt switch trong tủ mạng thoáng, có điện ổn định và dây mạng bấm đúng chuẩn.",
        ],
        "upgrade": "nên chọn switch công suất cao hơn khi tổng tải PoE gần ngưỡng, cần nhiều port hơn hoặc có uplink tốc độ cao.",
        "keywords": ["switch PoE", "PoE camera", "tủ mạng camera"],
    },
    "router": {
        "label": "Router",
        "need": "mạng văn phòng, cửa hàng hoặc hệ thống cần quản trị truy cập",
        "fit": "văn phòng, nhà hàng, khách sạn, cửa hàng hoặc hệ thống cần quản trị internet ổn định",
        "safe_advantages": [
            "Là điểm trung tâm để tổ chức kết nối internet, phân tách mạng và kiểm soát truy cập.",
            "Phù hợp khi cần quản lý nhiều nhóm thiết bị như máy tính, camera, WiFi khách và thiết bị bán hàng.",
            "Có thể hỗ trợ vận hành ổn định hơn nếu cấu hình đúng với số người dùng và băng thông thực tế.",
        ],
        "checks": [
            "Số WAN, VPN, VLAN, firewall và số user chịu tải chỉ nên kết luận khi specs có ghi rõ.",
            "Cần đối chiếu băng thông internet, số thiết bị đồng thời và nhu cầu truy cập từ xa.",
            "Không nên chọn router chỉ theo giá nếu hệ thống có camera, WiFi khách hoặc nhiều chi nhánh.",
        ],
        "deployment": [
            "Tách mạng camera, mạng nội bộ và WiFi khách nếu hệ thống cần bảo mật tốt hơn.",
            "Kiểm tra nhu cầu VPN, cân bằng tải, backup đường truyền và quản trị từ xa trước khi chọn.",
            "Ghi lại cấu hình, tài khoản quản trị và chính sách firewall để dễ bảo trì.",
        ],
        "upgrade": "nên lên dòng cao hơn khi số user lớn, cần VPN ổn định, nhiều VLAN hoặc cân bằng tải nhiều đường truyền.",
        "keywords": ["router doanh nghiệp", "router VPN", "tư vấn mạng"],
    },
    "wifi_ap": {
        "label": "WiFi Access Point",
        "need": "mở rộng vùng phủ WiFi cho văn phòng hoặc cửa hàng",
        "fit": "văn phòng, nhà hàng, khách sạn, cửa hàng, nhà xưởng nhỏ hoặc khu vực cần phủ sóng ổn định",
        "safe_advantages": [
            "Giúp mở rộng vùng phủ WiFi tốt hơn so với chỉ dùng router đặt một điểm.",
            "Phù hợp triển khai nhiều điểm phát nếu có thiết kế vùng phủ và mật độ người dùng rõ ràng.",
            "Có thể quản lý trải nghiệm người dùng tốt hơn khi kết hợp controller hoặc hệ thống quản trị phù hợp.",
        ],
        "checks": [
            "Vùng phủ, số user, roaming và controller phải kiểm tra theo specs hoặc tài liệu hãng.",
            "Cần khảo sát vật cản, mật độ người dùng và nguồn nhiễu WiFi tại từng khu vực.",
            "Không nên kết luận tốc độ thực tế nếu chưa biết băng thông internet, chuẩn WiFi và thiết bị đầu cuối.",
        ],
        "deployment": [
            "Bố trí AP theo mặt bằng thực tế, tránh đặt quá gần nhau gây nhiễu hoặc quá xa gây rớt sóng.",
            "Ưu tiên kéo dây mạng về switch PoE nếu AP hỗ trợ PoE và hệ thống cần ổn định.",
            "Tách SSID nội bộ và khách nếu cần bảo mật hoặc giới hạn băng thông.",
        ],
        "upgrade": "nên chọn dòng cao hơn khi mật độ người dùng lớn, cần roaming mượt hoặc quản trị tập trung nhiều AP.",
        "keywords": ["WiFi AP", "phủ sóng WiFi", "tư vấn WiFi"],
    },
    "nas": {
        "label": "NAS / Lưu trữ",
        "need": "lưu trữ dữ liệu văn phòng hoặc dữ liệu camera",
        "fit": "văn phòng, cửa hàng, đội nhóm cần chia sẻ dữ liệu hoặc hệ thống cần lưu trữ tập trung",
        "safe_advantages": [
            "Giúp gom dữ liệu về một nơi để quản lý, phân quyền và sao lưu dễ hơn.",
            "Phù hợp khi doanh nghiệp cần lưu file dùng chung hoặc kết hợp lưu trữ camera theo nhu cầu.",
            "Có thể xây dựng chính sách backup rõ ràng hơn so với lưu rải rác trên từng máy.",
        ],
        "checks": [
            "Số khay ổ cứng, RAID, dung lượng tối đa và ứng dụng hỗ trợ phải đối chiếu theo tài liệu hãng.",
            "Cần tính dung lượng theo tốc độ tăng dữ liệu, số người dùng và thời gian lưu trữ mong muốn.",
            "NAS không thay thế hoàn toàn backup ngoài site nếu dữ liệu quan trọng.",
        ],
        "deployment": [
            "Xác định số ổ, RAID, tài khoản người dùng và thư mục dùng chung trước khi triển khai.",
            "Áp dụng nguyên tắc backup 3-2-1 cho dữ liệu quan trọng nếu ngân sách cho phép.",
            "Nên dùng UPS và phân quyền truy cập để giảm rủi ro mất dữ liệu hoặc truy cập nhầm.",
        ],
        "upgrade": "nên chọn dòng nhiều khay hơn hoặc cấu hình mạnh hơn khi cần nhiều user, nhiều camera hoặc ứng dụng NAS nâng cao.",
        "keywords": ["NAS", "lưu trữ dữ liệu", "backup văn phòng"],
    },
    "may_tinh": {
        "label": "Máy tính văn phòng",
        "need": "làm việc văn phòng, bán hàng hoặc xem camera",
        "fit": "nhân sự văn phòng, kế toán, bán hàng, lễ tân hoặc máy trạm xem camera cơ bản",
        "safe_advantages": [
            "Phù hợp nếu cấu hình CPU, RAM, SSD và màn hình đáp ứng phần mềm sử dụng hằng ngày.",
            "Có thể tối ưu chi phí khi xác định rõ nhu cầu: văn phòng, kế toán, bán hàng hay xem camera.",
            "Dễ lên phương án nâng cấp nếu mainboard, RAM, SSD và nguồn còn dư địa.",
        ],
        "checks": [
            "CPU, RAM, SSD, card mạng và khả năng nâng cấp phải kiểm tra theo cấu hình thực tế.",
            "Cần đối chiếu phần mềm kế toán, bán hàng, camera hoặc ứng dụng chuyên môn sẽ chạy trên máy.",
            "Không nên chọn cấu hình quá sát nhu cầu nếu máy phải dùng nhiều năm.",
        ],
        "deployment": [
            "Xác định nhóm người dùng và phần mềm chính trước khi chọn CPU/RAM/SSD.",
            "Ưu tiên SSD cho máy văn phòng để cải thiện phản hồi hệ thống.",
            "Chuẩn bị phương án backup dữ liệu người dùng và bảo hành linh kiện.",
        ],
        "upgrade": "nên chọn cấu hình cao hơn khi chạy nhiều phần mềm cùng lúc, xem nhiều camera hoặc cần dùng lâu dài.",
        "keywords": ["máy tính văn phòng", "PC văn phòng", "tư vấn máy tính"],
    },
    "laptop": {
        "label": "Laptop",
        "need": "làm việc di động, văn phòng hoặc bán hàng",
        "fit": "nhân sự cần di chuyển, làm việc văn phòng, kế toán, bán hàng hoặc quản lý hệ thống từ xa",
        "safe_advantages": [
            "Linh hoạt hơn máy bàn khi người dùng cần di chuyển hoặc làm việc ở nhiều vị trí.",
            "Phù hợp nếu cấu hình, màn hình, bàn phím, pin và cổng kết nối đáp ứng công việc thực tế.",
            "Có thể giảm không gian lắp đặt so với máy bàn trong văn phòng nhỏ.",
        ],
        "checks": [
            "CPU, RAM, SSD, kích thước màn hình, pin và khả năng nâng cấp cần kiểm tra theo model cụ thể.",
            "Cần xác minh cổng HDMI/LAN/USB nếu dùng cho trình chiếu, máy in, camera hoặc thiết bị bán hàng.",
            "Không nên xem pin hoặc độ bền là mặc định nếu chưa có thông số và chính sách bảo hành.",
        ],
        "deployment": [
            "Chọn cấu hình theo phần mềm chính và số năm dự kiến sử dụng.",
            "Chuẩn bị túi chống sốc, backup dữ liệu và chính sách bảo mật khi mang máy ra ngoài.",
            "Nếu dùng cố định nhiều giờ, nên có màn hình rời, bàn phím và tản nhiệt phù hợp.",
        ],
        "upgrade": "nên lên dòng cao hơn khi cần màn hình tốt, pin lâu, chạy nhiều ứng dụng hoặc dùng phần mềm nặng.",
        "keywords": ["laptop văn phòng", "tư vấn laptop", "máy tính xách tay"],
    },
}

FALLBACK_CONTEXT = {
    "label": "Sản phẩm công nghệ",
    "need": "nhu cầu công nghệ trong văn phòng hoặc hệ thống kinh doanh",
    "fit": "khách hàng cần thiết bị phù hợp với hiện trạng hạ tầng, ngân sách và mục tiêu sử dụng",
    "safe_advantages": [
        "Có thể phù hợp khi thông số, ngân sách và điều kiện triển khai được đối chiếu đầy đủ.",
        "Giúp chuẩn hóa một phần hạ tầng nếu được chọn đúng theo nhu cầu thực tế.",
        "Dễ đánh giá hơn khi có đủ model, thông số, hình ảnh và nguồn hàng rõ ràng.",
    ],
    "checks": [
        "Cần kiểm tra thông số chính, tương thích hệ thống đang có và điều kiện bảo hành.",
        "Cần xác minh nguồn hàng, phụ kiện đi kèm và chi phí triển khai thực tế.",
        "Không nên chốt cấu hình nếu dữ liệu kỹ thuật còn thiếu hoặc chưa rõ nhu cầu sử dụng.",
    ],
    "deployment": [
        "Bắt đầu từ nhu cầu sử dụng, hiện trạng hệ thống và ngân sách dự kiến.",
        "Đối chiếu thông số với thiết bị đang có trước khi đặt hàng hoặc lắp đặt.",
        "Ghi lại các giả định kỹ thuật để đội triển khai kiểm tra lại tại hiện trường.",
    ],
    "upgrade": "nên chọn dòng cao hơn khi nhu cầu mở rộng, độ ổn định hoặc khả năng quản trị vượt quá cấu hình hiện tại.",
    "keywords": ["review sản phẩm", "tư vấn lắp đặt", "thiết bị công nghệ"],
}


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def has_text(value: Any) -> bool:
    return bool(clean_text(value))


def get_category_context(category: str | None) -> dict[str, object]:
    key = clean_text(category).lower()
    if key in {"dau_ghi", "modem", "linh_kien_mang", "khac"}:
        return FALLBACK_CONTEXT
    return CATEGORY_CONTEXTS.get(key, FALLBACK_CONTEXT)


def product_to_dict(product: Any) -> dict[str, Any]:
    if isinstance(product, dict):
        return dict(product)
    return {
        "id": getattr(product, "id", None),
        "name": getattr(product, "name", None),
        "brand": getattr(product, "brand", None),
        "model": getattr(product, "model", None),
        "category": getattr(product, "category", None),
        "short_description": getattr(product, "short_description", None),
        "specs": getattr(product, "specs", None),
        "advantages": getattr(product, "advantages", None),
        "disadvantages": getattr(product, "disadvantages", None),
        "target_user": getattr(product, "target_user", None),
        "price": getattr(product, "price", None),
        "source_url": getattr(product, "source_url", None),
    }


def product_name(data: dict[str, Any]) -> str:
    return clean_text(data.get("name")) or "Sản phẩm cần cập nhật tên"


def price_text(value: Any) -> str:
    try:
        price = Decimal(str(value or "0"))
    except Exception:
        price = Decimal("0")
    if price <= 0:
        return "Giá bán cần liên hệ để xác nhận theo thời điểm, số lượng và chính sách triển khai."
    return (
        f"{price:,.0f}".replace(",", ".")
        + " VNĐ. Đây chỉ là giá tham khảo trong hệ thống, không phải báo giá chính thức."
    )


def text_items(value: Any, *, max_items: int = 8) -> list[str]:
    text = str(value or "").strip()
    if not text:
        return []
    raw_items = re.split(r"[\r\n;•]+", text)
    items = [clean_text(item.strip(" -\t")) for item in raw_items]
    items = [item for item in items if item]
    if len(items) <= 1 and len(text) > 180:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        items = [clean_text(item) for item in sentences if clean_text(item)]
    return items[:max_items]


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def summarized_specs(specs: Any) -> str:
    items = text_items(specs, max_items=8)
    if not items:
        return (
            "Hiện dữ liệu thông số kỹ thuật trong hệ thống còn thiếu. Khi tư vấn hoặc đăng public, "
            "admin nên bổ sung các thông số chính từ datasheet, tem sản phẩm hoặc nhà cung cấp. "
            f"{MISSING_INFO_SENTENCE}"
        )
    intro = (
        "Các thông tin kỹ thuật đang có trong hệ thống nên được xem như dữ liệu đầu vào để sàng lọc cấu hình:"
    )
    tail = (
        "\n\nNếu specs trong hệ thống được copy từ nguồn rút gọn, admin vẫn nên đối chiếu lại datasheet "
        "để tránh thiếu các thông số quan trọng trước khi chốt cấu hình."
    )
    return f"{intro}\n{bullets(items)}{tail}"


def paragraph_from_field(value: Any, fallback_items: list[str], intro: str) -> str:
    items = text_items(value, max_items=6)
    if items:
        return f"{intro}\n{bullets(items)}"
    return (
        f"{intro}\n{bullets(fallback_items)}\n"
        "Các nhận định trên là gợi ý tư vấn theo nhóm sản phẩm, không thay thế thông số chính thức của hãng."
    )


def build_keywords(data: dict[str, Any], context: dict[str, object]) -> str:
    keyword_items = [
        product_name(data),
        clean_text(data.get("model")),
        clean_text(data.get("brand")),
        str(context["label"]),
        "review",
        "tư vấn lắp đặt",
    ]
    keyword_items.extend(str(item) for item in context.get("keywords", []))
    deduped: list[str] = []
    for item in keyword_items:
        clean_item = clean_text(item)
        if clean_item and clean_item.lower() not in {existing.lower() for existing in deduped}:
            deduped.append(clean_item)
    return ", ".join(deduped)


def seo_description(summary: str) -> str:
    clean_summary = clean_text(summary)
    if len(clean_summary) <= 160:
        return clean_summary
    cut = clean_summary[:157].rsplit(" ", 1)[0]
    return f"{cut}..."


def build_review_payload(product: Any, *, include_product_id: bool = True) -> dict[str, Any]:
    data = product_to_dict(product)
    context = get_category_context(data.get("category"))
    name = product_name(data)
    brand = clean_text(data.get("brand")) or "thương hiệu cần cập nhật"
    model_value = clean_text(data.get("model"))
    model = model_value or "model cần cập nhật"
    title_name = name
    if model_value and model_value.lower() not in name.lower():
        title_name = f"{name} {model_value}"
    category_label = str(context["label"])
    need = str(context["need"])
    fit = str(context["fit"])
    short_description = clean_text(data.get("short_description"))
    target_user = clean_text(data.get("target_user"))
    source_url = clean_text(data.get("source_url"))

    title = f"Review {title_name}: Có phù hợp cho {need} không?"
    summary = (
        f"{name} là {category_label.lower()} phù hợp cho {fit}. "
        "Bài viết này phân tích thông số đáng chú ý, ưu điểm, hạn chế và các điểm cần kiểm tra "
        "trước khi chọn mua hoặc lắp đặt."
    )

    overview_extra = (
        short_description
        if short_description
        else (
            "Mô tả ngắn của sản phẩm trong hệ thống chưa đầy đủ, vì vậy bài viết tập trung vào cách đánh giá, "
            "các câu hỏi cần kiểm tra và bối cảnh triển khai thực tế."
        )
    )
    target_text = (
        target_user
        if target_user
        else (
            f"Theo nhóm sản phẩm, {name} thường nên được cân nhắc cho {fit}. "
            "Tuy nhiên, mức độ phù hợp cuối cùng phụ thuộc vào quy mô hệ thống, thiết bị đang có và ngân sách."
        )
    )
    advantages_text = paragraph_from_field(
        data.get("advantages"),
        list(context["safe_advantages"]),
        "Các điểm mạnh nên được nhìn theo góc độ triển khai thực tế:",
    )
    limitations_items = text_items(data.get("disadvantages"), max_items=5)
    check_items = list(context["checks"])
    if limitations_items:
        limitation_block = (
            "Các hạn chế/ghi chú đang có trong dữ liệu sản phẩm:\n"
            f"{bullets(limitations_items)}\n\n"
            "Ngoài ra, trước khi mua hoặc lắp đặt cần kiểm tra thêm:\n"
            f"{bullets(check_items)}"
        )
    else:
        limitation_block = (
            "Hệ thống chưa ghi nhận nhược điểm cụ thể cho sản phẩm này. Thay vì kết luận sản phẩm không có hạn chế, "
            "nên kiểm tra các điểm sau trước khi tư vấn hoặc đặt hàng:\n"
            f"{bullets(check_items)}"
        )

    deployment_block = bullets(list(context["deployment"]))
    upgrade_note = str(context["upgrade"])
    source_note = f"\n\nNguồn tham khảo sản phẩm: {source_url}" if source_url else ""

    content = "\n\n".join(
        [
            (
                "## 1. Tổng quan sản phẩm\n\n"
                f"{name} là sản phẩm thuộc nhóm {category_label}. Thông tin đang có cho thấy sản phẩm gắn với "
                f"thương hiệu {brand}, model {model}. {overview_extra}\n\n"
                "Ở góc độ tư vấn, không nên chỉ nhìn vào tên sản phẩm hoặc giá tham khảo. Điều quan trọng là đối chiếu "
                "sản phẩm với hiện trạng hệ thống, số lượng thiết bị cần dùng, môi trường lắp đặt và khả năng mở rộng "
                "trong tương lai."
            ),
            (
                "## 2. Sản phẩm này phù hợp với nhu cầu nào?\n\n"
                f"{target_text}\n\n"
                f"Với nhóm {category_label}, khách hàng nên mô tả rõ nhu cầu chính: dùng cho gia đình, cửa hàng, "
                "văn phòng, kho hàng hay hệ thống nhiều điểm. Càng làm rõ bối cảnh sử dụng thì việc chọn model, phụ kiện "
                "và phương án triển khai càng ít rủi ro.\n\n"
                "Một cách đánh giá thực tế là đặt sản phẩm vào sơ đồ sử dụng cụ thể: có bao nhiêu thiết bị liên quan, "
                "ai là người vận hành, hệ thống cần chạy liên tục hay chỉ dùng theo giờ hành chính, và sau này có cần "
                "mở rộng thêm không. Những câu hỏi này giúp bài review không chỉ mô tả sản phẩm mà còn hỗ trợ khách hàng "
                "ra quyết định theo nhu cầu thật."
            ),
            (
                "## 3. Thông số kỹ thuật đáng chú ý\n\n"
                f"{summarized_specs(data.get('specs'))}\n\n"
                f"Giá tham khảo: {price_text(data.get('price'))}\n\n"
                "Khi đọc thông số, nên phân biệt giữa thông số bắt buộc phải có và thông số chỉ là điểm cộng. "
                "Thông số bắt buộc thường liên quan trực tiếp đến tương thích, tải hệ thống, môi trường lắp đặt và khả năng "
                "bảo trì. Các thông số còn lại có thể dùng để so sánh thêm giữa các model cùng phân khúc."
            ),
            (
                "## 4. Ưu điểm khi triển khai thực tế\n\n"
                f"{advantages_text}\n\n"
                "Ưu điểm chỉ thật sự có ý nghĩa khi khớp với nhu cầu triển khai. Ví dụ cùng một thiết bị có thể rất hợp "
                "cho hệ thống nhỏ nhưng chưa chắc phù hợp cho môi trường nhiều người dùng, nhiều camera hoặc yêu cầu lưu trữ dài ngày."
            ),
            (
                "## 5. Hạn chế và điểm cần kiểm tra trước khi mua\n\n"
                f"{limitation_block}\n\n"
                "Các điểm này giúp tránh chọn thiếu công suất, thiếu port, thiếu vùng phủ hoặc thiếu dung lượng lưu trữ. "
                "Nếu có điều kiện, nên kiểm tra lại với kỹ thuật ATG hoặc nhà cung cấp trước khi lên báo giá chính thức."
            ),
            (
                "## 6. Gợi ý cấu hình/lắp đặt\n\n"
                f"{deployment_block}\n\n"
                "Khi triển khai thực tế, nên ghi lại sơ đồ kết nối, vị trí lắp, thiết bị liên quan và giả định kỹ thuật. "
                "Cách làm này giúp quá trình bảo trì, mở rộng hoặc xử lý sự cố sau này rõ ràng hơn."
            ),
            (
                "## 7. Có nên chọn sản phẩm này không?\n\n"
                f"Nên chọn {name} khi thông số chính thức, ngân sách và điều kiện triển khai khớp với {need}. "
                "Sản phẩm cũng đáng cân nhắc nếu khách hàng cần một phương án có thể kiểm tra, lắp đặt và bảo trì rõ ràng.\n\n"
                "Không nên chọn vội nếu specs còn thiếu, chưa rõ hệ thống đang có, chưa biết số lượng thiết bị cần kết nối "
                "hoặc chưa xác định yêu cầu lưu trữ/quản trị. Trong các trường hợp đó, cần khảo sát kỹ hơn trước khi chốt cấu hình.\n\n"
                f"Khi nào cần nâng cấp lên dòng cao hơn: {upgrade_note}"
            ),
            (
                "## 8. Kết luận và tư vấn\n\n"
                f"Tổng thể, {name} có thể là lựa chọn phù hợp nếu được đặt đúng trong bối cảnh sử dụng, đúng quy mô hệ thống "
                "và đúng ngân sách. Bài review này là nội dung tham khảo/tư vấn ban đầu, không phải báo giá chính thức và "
                "không thay thế bước kiểm tra datasheet, nguồn hàng, bảo hành hoặc khảo sát thực tế.\n\n"
                f"{CTA_TEXT}{source_note}"
            ),
        ]
    )

    payload: dict[str, Any] = {
        "title": title,
        "summary": summary,
        "content": content,
        "seo_title": title[:255],
        "seo_description": seo_description(summary),
        "keywords": build_keywords(data, context),
        "status": "pending_review",
    }
    if include_product_id and data.get("id") is not None:
        payload["product_id"] = data["id"]
    return payload
