import logging

from app.core.config import get_settings
from app.models.consultation import ConsultationOrder
from app.models.software import SoftwareQuote


logger = logging.getLogger(__name__)
settings = get_settings()


def notify_new_consultation_order(order: ConsultationOrder) -> bool:
    if not settings.telegram_enable:
        return False

    message = (
        "Có đơn tư vấn mới:\n"
        f"Mã đơn: {order.order_code}\n"
        f"Khách hàng: {order.customer_name}\n"
        f"SĐT: {order.phone}\n"
        f"Chủ đề: {order.topic or 'Chưa chọn'}"
    )
    logger.info("Telegram hook prepared but not implemented yet: %s", message)
    return False


def notify_public_quote_accepted(quote: SoftwareQuote) -> bool:
    if not settings.telegram_enable:
        return False

    message = (
        "Khách đã đồng ý báo giá:\n"
        f"Mã báo giá: {quote.quote_code}\n"
        f"Khách hàng: {quote.customer_name}\n"
        f"SĐT: {quote.phone}\n"
        f"Tổng tiền: {quote.total_amount:,.0f}đ\n"
        "Trạng thái lead: Chờ thanh toán"
    )
    logger.info("Telegram quote accepted hook prepared but not implemented yet: %s", message)
    return False
