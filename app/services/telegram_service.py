import logging

from app.core.config import get_settings
from app.models.consultation import ConsultationOrder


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

