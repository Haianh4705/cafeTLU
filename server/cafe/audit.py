from .models import AuditLog


def log_action(actor, action, object_type="", object_id="", description=""):
    AuditLog.objects.create(
        actor=actor,
        action=action,
        object_type=object_type,
        object_id=object_id,
        description=description,
    )
