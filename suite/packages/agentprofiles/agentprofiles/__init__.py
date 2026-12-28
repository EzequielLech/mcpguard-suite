"""AgentProfiles: one-command local profile switching for coding agents."""

from .store import Profile, ProfileStore, default_store_root
from .switcher import apply_profile, build_activation_script

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Profile",
    "ProfileStore",
    "default_store_root",
    "apply_profile",
    "build_activation_script",
]
