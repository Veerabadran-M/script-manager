"""
Custom exceptions for Script Manager (sm).
"""

class SmError(Exception):
    """Base exception for all sm errors."""

class RegistryCorruptedError(SmError):
    """Raised when the registry JSON is invalid and the backup also fails."""

class RegistryNotFoundError(SmError):
    """Raised when the registry file does not exist at all."""

class ScriptNotFoundError(SmError):
    """Raised when a queried script name has no match in the registry."""

class ScriptAlreadyExistsError(SmError):
    """Raised when trying to add a script that is already registered."""

class FileNotFoundSmError(SmError):
    """Raised when a referenced script or version file does not exist on disk."""

class VersionNotFoundError(SmError):
    """Raised when a requested version string is absent from version history."""

class InvalidVersionFormatError(SmError):
    """Raised when a version string does not conform to SemVer (x.y.z)."""

class VersionControlUnsupportedError(SmError):
    """Raised when a version-control command is used on a modular project."""

class InvalidInputError(SmError):
    """Raised when user-supplied input fails validation (e.g. bad index)."""