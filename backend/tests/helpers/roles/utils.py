from uuid import UUID


def build_expected_roles(roles: dict) -> dict:
    """
    Build the expected roles of an API response, where repo roles are sorted
    by repo_id (roles and readable entities are expected to be given sorted).
    """
    return {
        **roles,
        "repo_roles": sorted(
            roles["repo_roles"], key=lambda repo_roles: UUID(repo_roles["repo_id"])
        ),
    }
