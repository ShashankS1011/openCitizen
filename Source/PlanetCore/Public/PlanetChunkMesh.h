// Builds the triangle mesh for one quadtree node.
//
// Vertex positions are stored as floats relative to the chunk's own origin, and the origin is
// a double in planet-local space. That keeps full precision however large the planet is: the
// renderer places each chunk at (origin - floating origin) and never sees a large number.
#pragma once

#include <cstdint>
#include <vector>

#include "PlanetQuadtree.h"
#include "PlanetTerrain.h"
#include "PlanetTypes.h"

namespace planet {

struct ChunkMeshParams {
    int resolution = 32; // grid cells along each edge
    // Skirts are strips hanging down from the chunk border. They hide the hairline gaps where
    // a chunk meets a neighbour at a different level of detail.
    bool skirts = true;
    // When nonzero, retain this original grid along the perimeter while
    // sampling the interior of a steep, stamped face at higher fidelity.
    int strataEdge = 0;
};

// Use the terrain evaluation that emitted each vertex for vegetation
// and ground classification. The finer erosion map has its own sampling grid.
struct SurfaceMasks {
    float mountain = 0;
    uint8_t flow = 0, talus = 0, wear = 0, strata = 0;
    float stampWeight = 0;
    float riverDistanceM = 1.e9f;

    // The masks already include the fade at a stamp edge, river or site.
    // Do not multiply by stampWeight again.
    void applyToGround(TerrainSample& sample) const {
        sample.mountain = mountain;
        sample.riverDistanceM = riverDistanceM;
        sample.stampWeight = stampWeight;
        sample.flowMask = flow / 255.f;
        sample.talusMask = talus / 255.f;
        sample.wearMask = wear / 255.f;
        sample.strataMask = strata / 255.f;
    }
};

struct ChunkMesh {
    NodeId node;
    Vec3d origin;                    // planet-local
    std::vector<Vec3f> positions;    // relative to origin
    std::vector<Vec3f> normals;      // unit, planet-local orientation
    std::vector<float> heights;      // terrain height above sea level, metres
    std::vector<float> waters;       // level of the sea, lake or river here, or kNoWaterM (see TerrainSample)
    std::vector<SurfaceMasks> masks; // includes copies along apron and skirt edges
    std::vector<uint32_t> indices;   // triangles, counter-clockwise seen from outside
    uint32_t surfaceVertexCount = 0; // vertices before the skirt vertices
    uint32_t surfaceIndexCount = 0;  // indices before the skirt triangles
    double boundingRadiusM = 0.0;    // around origin
    double cellSizeM = 0.0;
};

PLANET_API void buildChunkMesh(const TerrainModel& terrain, const NodeId& node, const ChunkMeshParams& params,
                               ChunkMesh& outMesh);

// A picture of one node's ground, finer than its mesh can be: which way each point faces, and
// how much of it is bare rock and snow. Drawn over the mesh, it gives distant mountains their
// ridges and gullies in light and shade, where the mesh itself has a vertex every hundred metres.
struct ChunkDetail {
    int size = 0;                // texels along each edge; the first and last lie on the node's edges
    Vec3d east;                  // the frame the facings are stored in: east, north and up at
    Vec3d north;                 // the node's centre
    Vec3d up;
    // size * size * 4 bytes, row by row (rows run with v, columns with u). Per texel: how far the
    // ground's normal leans east and north (-1..1 as 1..255, level being 128), then the share of
    // rock, then of snow lying over it (0..1 as 0..255).
    std::vector<uint8_t> texels;
    // Optional size * size * 4 bytes (row by row, RGBA = [Flow, Talus, Wear, Strata] in 0..255).
    // Populated in the same sampleAt() pass when Lidar stamps are active; empty otherwise.
    std::vector<uint8_t> erosionTexels;
};

PLANET_API void buildChunkDetail(const TerrainModel& terrain, const NodeId& node, int size, ChunkDetail& outDetail);

// In the middle distance, refine the silhouettes of high relief tiles.
// Independent of camera position so an installed tile never changes grid.
PLANET_API int landscapeResolution(const TerrainModel& terrain, const NodeId& node);

// Optional terrain-only refinement, independent of the view and neighbours.
// The nominal landscape resolution is retained for surface map selection.
PLANET_API ChunkMeshParams strataLandscape(const TerrainModel& terrain, const NodeId& node);

// One final, mip-ready survey per patch, independent of queue state.
PLANET_API int chunkDetailResolution(const NodeId& node, double radiusM, const ChunkMeshParams& params);

// Finest wavelength a chunk of this node can represent; passed to TerrainModel as
// minWavelengthM so every consumer samples the same level of detail for the node.
PLANET_API double chunkMinWavelengthM(const NodeId& node, double radiusM, int resolution);

} // namespace planet
