from django.contrib.auth.models import Permission, User


def add_permission_to_user_by_name(perm_name: str, user: User) -> User:
    """Add permission to given user

    Args:
    - perm: Permission name as 'app_label.codename'
    - user: user object

    Returns:
    - updated user object
    """
    perm = _get_permission_by_name(perm_name)
    user.user_permissions.add(perm)
    user = User.objects.get(pk=user.pk)  # reload permission cache
    return user


def _get_permission_by_name(perm: str) -> Permission:
    """returns permission specified by qualified name

    perm: Permission name as 'app_label.codename'

    Returns: Permission object or throws exception if not found
    """
    perm_parts = perm.split(".")
    if len(perm_parts) != 2:
        raise ValueError("Invalid format for permission name")

    return Permission.objects.get(
        content_type__app_label=perm_parts[0], codename=perm_parts[1]
    )
