# Re-export every model so Base.metadata is fully populated for
# Alembic autogenerate and tests' create_all().
from app.models.access_rule import AccessRule
from app.models.business_element import BusinessElement
from app.models.role import Role
from app.models.user import User

__all__ = ["AccessRule", "BusinessElement", "Role", "User"]
