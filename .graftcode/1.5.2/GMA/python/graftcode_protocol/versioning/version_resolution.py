"""Resolve a concrete PyPI version from a PEP 440 specifier or ``latest``."""

from __future__ import annotations

from collections.abc import Iterable

from packaging.version import InvalidVersion, Version

from .version_constraint import VersionConstraint


def resolve_version_from_available(
    available_versions: Iterable[str],
    version_or_range: str,
) -> str | None:
    """Return the highest available version satisfying *version_or_range*.

    ``latest`` and an empty specifier select the highest version.
    A bare version such as ``1.2.3`` must be present as published.
    Anything else is a PEP 440 specifier, evaluated by ``VersionConstraint``.
    """
    versions = list(available_versions)
    if not versions:
        return None

    specifier = version_or_range.strip()
    if not specifier or specifier.lower() == "latest":
        return _highest(VersionConstraint(""), versions, prereleases=True)

    if _is_published_version(specifier):
        return specifier if specifier in versions else None

    try:
        constraint = VersionConstraint(specifier)
    except ValueError:
        return None
    return _highest(constraint, versions)


def _is_published_version(specifier: str) -> bool:
    if any(operator in specifier for operator in (",", "<", ">", "=", "~")):
        return False
    try:
        Version(specifier)
    except InvalidVersion:
        return False
    return True


def _highest(
    constraint: VersionConstraint,
    versions: list[str],
    prereleases: bool | None = None,
) -> str | None:
    matching = list(constraint.filter(versions, prereleases=prereleases))
    if not matching:
        return None
    return max(matching, key=Version)
