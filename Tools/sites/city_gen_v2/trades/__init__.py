"""Additional fitted trades for the ordinary streets of Port Meridian."""

from ..tenants50.catalogue import UNITS as ORIGINAL
from .catalogue import UNITS

# Read service dimensions by tenant id in both libraries. Planning the two
# original landmarks still draws exclusively from their fixed old inventory.
FITTED = ORIGINAL | UNITS
