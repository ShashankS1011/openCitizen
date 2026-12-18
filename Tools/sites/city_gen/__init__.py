"""SpaceGame Reusable Procedural City Generation Engine (`Tools/sites/city_gen/`).

Planet-agnostic, config-driven procedural pipelines for generating complete walkable sci-fi
metropolises across SpaceGame (Port Meridian V7 is Example City #1):
  - `interior_variant_multiplier` : 18 enterable archetypes × 10 deterministic variants = 180 prefabs
                                    + `InteriorVariantPicker` + `EnterableInteriorPlacer`
  - `alley_and_block_generator`   : Universal `48 m` walkable block subdivider, `3.8–6.0 m` procedural
                                    back-alleys, continuous alley corridors, coastal promenades,
                                    automatic stepped hillside stairs/ramps & Tier-1 micro-kit dresser
  - `transit_network_generator`   : Universal connected sci-fi Maglev + Street Tram + Underground Metro
                                    generator + 3-car bullet-nose trainsets + BFS network validator
  - `neighborhood_patch_generator`: Universal cohesive paved mini-neighborhood patches with uniform
                                    enterable interiors, internal alleys, hillside stairs & 0 singletons!
  - `vertical_layers_generator`   : Universal 3D multi-level urban verticality (elevated pedestrian
                                    skybridges, mezzanine walkways, escalator/turbolift cascades,
                                    hillside stair streets, sunken 3-tier plazas, viaduct underpasses,
                                    walkable rooftop sky-gardens & 3D walk-graph connectivity)!
"""

from .alley_and_block_generator import (
    ALLEY_PROP_THEMES,
    DISTRICT_STYLE_PROFILES,
    MICRO_KIT_URBAN_STREETSCAPE_PARTS,
    URBAN_SIGNAGE_REMAP_RULES,
    AlleyAndBlockGenerator,
    AlleyBlockStats,
)
from .interior_variant_multiplier import (
    ARCHETYPE_CONFIGS,
    DEFAULT_OUT as INTERIOR_VARIANTS_CATALOG_PATH,
    THEME_SPECS,
    EnterableInteriorPlacer,
    InteriorVariantPicker,
    generate_catalog,
    save_catalog,
    transform_local_to_world,
)
from .neighborhood_patch_generator import (
    NeighborhoodPatchGenerator,
    PatchSpec,
    patch_active_cells,
    patch_tile_pitch,
    patch_world_bounds,
)
from .transit_network_generator import (
    MaglevSpanSpec,
    StreetTramStopSpec,
    TransitHubSpec,
    TransitNetworkGenerator,
)
from .vertical_layers_generator import (
    RooftopGardenSpec,
    SkybridgeSpanSpec,
    VerticalLayersGenerator,
    VerticalLayerStats,
)

__all__ = [
    "ALLEY_PROP_THEMES",
    "ARCHETYPE_CONFIGS",
    "DISTRICT_STYLE_PROFILES",
    "INTERIOR_VARIANTS_CATALOG_PATH",
    "MICRO_KIT_URBAN_STREETSCAPE_PARTS",
    "THEME_SPECS",
    "URBAN_SIGNAGE_REMAP_RULES",
    "AlleyAndBlockGenerator",
    "AlleyBlockStats",
    "EnterableInteriorPlacer",
    "InteriorVariantPicker",
    "MaglevSpanSpec",
    "NeighborhoodPatchGenerator",
    "PatchSpec",
    "RooftopGardenSpec",
    "SkybridgeSpanSpec",
    "StreetTramStopSpec",
    "TransitHubSpec",
    "TransitNetworkGenerator",
    "VerticalLayerStats",
    "VerticalLayersGenerator",
    "generate_catalog",
    "patch_active_cells",
    "patch_tile_pitch",
    "patch_world_bounds",
    "save_catalog",
    "transform_local_to_world",
]
