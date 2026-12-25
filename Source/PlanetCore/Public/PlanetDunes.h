#pragma once

#include "PlanetTypes.h"

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

// Dunes from a simulation of blown sand (Tools/sky/dunes; the slab model of Werner 1995): four fields of 4 km that wrap round,
// wind towards +x. They are laid over a globe as hex-tiling lays a texture (Mikkelsen 2022): every stretch of some
// kilometres takes its own piece, turned to the wind of that place, and gives way to its neighbours along a border.
namespace planet {

enum class DuneKind : uint8_t { Barchan, Linear, Transverse, Star, Count };

class PLANET_API DuneTiles {
public:
    // The fields in this file, read once however many ask; null if it is missing or broken.
    static std::shared_ptr<const DuneTiles> load(const std::string& path);

    // Height above the hard floor in metres; coarser copies for coarser meshes. x downwind, y across.
    double heightAt(DuneKind kind, double xM, double yM, double minWavelengthM) const;
    double meanM(DuneKind kind) const { return Mean[static_cast<int>(kind)]; }
    double topM(DuneKind kind) const { return Top[static_cast<int>(kind)]; }

private:
    double level(int kind, int step, double xM, double yM, bool smooth) const;
    static constexpr int kKinds = static_cast<int>(DuneKind::Count);
    std::vector<std::vector<uint16_t>> Steps[kKinds]; // finest first
    bool Clean = false; // (PDUNES02: the coarse copies are made and read without steps along the crests)
    int Size = 0;
    double CellM = 2.0, Top[kKinds] = {}, Mean[kKinds] = {};
};

struct DuneLie {
    double sandM = 0.0;  // thickness of the dunes over the floor they stand on
    double levelM = 0.0; // their mean thickness, for the level of a filled basin
    double bare = 0.0;   // where the pale floor of a sand sea lies open between chains of dunes, 0..1
    double flats = 0.0;  // how far this sea is one that has such floors
    double thin = 0.0;   // 1 where they are single dunes on bare ground .. 0 a sea of sand
};
// What stands at a place that has this much sand (metres, on the average of the map).
PLANET_API DuneLie dunesAt(const DuneTiles& tiles, const Vec3d& unitDir, double radiusM, uint32_t seed, double sandM, double minWavelengthM, double flats = 0.0); // (flats: NatureParams)

} // namespace planet
