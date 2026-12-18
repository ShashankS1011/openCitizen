"""Fits out the Halcyon's rooms (see halcyon_bridge, halcyon_engineering and halcyon_living)."""

from halcyon_bridge import build_bridge
from halcyon_engineering import build_engineering
from halcyon_living import build_avionics, build_cargo, build_gunnery, build_hall, build_quarters


def build_fitout(shell):
    build_bridge(shell)
    build_avionics()
    build_quarters()
    build_hall()
    build_engineering()
    build_gunnery()
    build_cargo()
