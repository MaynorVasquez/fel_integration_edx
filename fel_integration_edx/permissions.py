import frappe


def has_app_permission():
    """Muestra la integración FEL solo a quien puede leer su configuración."""
    if not frappe.session.user or frappe.session.user == "Guest":
        return False
    return bool(frappe.has_permission("FEL Integration", "read"))
