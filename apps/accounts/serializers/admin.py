import logging

logger = logging.getLogger(__name__)

logger.info("Admin created user", extra={"admin_id": admin.id, "user_id": user.id})
logger.info("Admin updated user", extra={"admin_id": admin.id, "user_id": user.id})
logger.info("Admin deleted user", extra={"admin_id": admin.id, "user_id": user.id})
