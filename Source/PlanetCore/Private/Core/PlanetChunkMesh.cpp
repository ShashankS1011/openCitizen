#include "PlanetChunkMesh.h"

#include "PlanetCubeSphere.h"
#include "PlanetPreview.h"

namespace planet {

namespace {

constexpr double kSkirtCells = 3.0; // how far skirts hang, in cells of their own chunk
// A skirt is in two parts. First an apron: out from the border and sloping safely beneath the
// neighbouring terrain (sampled at both midpoint and outer edge), so that where a neighbour's
// ground stands a step lower the step shows as a smooth slope and the apron never pokes above
// the surface on downhill slopes, craters, or cliffs. Then the curtain, straight down from the
// apron's edge, which closes any remaining gap.
constexpr double kApronOutCells = 1.6;
constexpr double kApronDownCells = 0.9;

// Face-independent tangent-frame surface normal at unitDir, evaluated at a consistent physical
// ground step and wavelength. Adjacent chunks across cube-face edges and LOD borders evaluate
// the exact same tangent basis, eliminating lighting crease seams.
Vec3d surfaceNormalAt(const TerrainModel& terrain, const Vec3d& unitDir, double stepM, double minWavelength) {
    const double radius = terrain.radiusM();
    const Vec3d helper = std::fabs(unitDir.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
    const Vec3d t1 = normalized(cross(helper, unitDir));
    const Vec3d t2 = cross(unitDir, t1);
    const double angle = stepM / radius;
    const Vec3d d1p = normalized(unitDir + t1 * angle);
    const Vec3d d1m = normalized(unitDir - t1 * angle);
    const Vec3d d2p = normalized(unitDir + t2 * angle);
    const Vec3d d2m = normalized(unitDir - t2 * angle);
    const Vec3d p1p = d1p * (radius + terrain.heightAt(d1p, minWavelength));
    const Vec3d p1m = d1m * (radius + terrain.heightAt(d1m, minWavelength));
    const Vec3d p2p = d2p * (radius + terrain.heightAt(d2p, minWavelength));
    const Vec3d p2m = d2m * (radius + terrain.heightAt(d2m, minWavelength));
    return normalized(cross(p1p - p1m, p2p - p2m));
}

// Appends the slope-blended outer apron strip from a chunk border. Each apron vertex steps outM
// outward along the sphere and sits safely below the lowest of the border, midpoint, and outer
// terrain heights so it never pokes above downhill slopes, crater rims, or canyons.
void appendApronStrip(const TerrainModel& terrain, const std::vector<uint32_t>& edge, std::vector<Vec3d>& radialDirs,
                      bool split, double outM, double cellSizeM, double minWavelength, double recessM,
                      ChunkMesh& mesh,
                      std::vector<uint32_t>& outLower) {
    const double radius = terrain.radiusM();
    const double apronDown = cellSizeM * kApronDownCells + recessM;
    const double coarseWave = minWavelength * 2.0;
    const uint32_t firstSkirt = static_cast<uint32_t>(mesh.positions.size());
    outLower.clear();
    for (size_t i = 0; i < edge.size(); i += split ? 2u : 1u) {
        const uint32_t top = edge[i];
        const Vec3d at = toDouble(mesh.positions[top]);
        const Vec3d up = radialDirs[top];
        Vec3d out = at - up * dot(at, up);
        const double far = length(out);
        out = far > 1.0e-6 ? out * (1.0 / far) : Vec3d{0.0, 0.0, 0.0};
        const Vec3d worldTop = mesh.origin + at;
        const Vec3d midDir = normalized(worldTop + out * (outM * 0.5));
        const Vec3d outDir = normalized(worldTop + out * outM);
        const double borderH = static_cast<double>(mesh.heights[top]);
        const double midH = terrain.heightAt(midDir, coarseWave);
        const double neighbourH = terrain.heightAt(outDir, coarseWave);
        const double floorH = std::min(borderH, std::min(midH, neighbourH));
        const double apronH = floorH - apronDown;
        const Vec3d lowered = outDir * (radius + apronH) - mesh.origin;
        const Vec3d outNormal = surfaceNormalAt(terrain, outDir, cellSizeM * 2.0, coarseWave);
        const Vec3d blendedNormal = normalized(toDouble(mesh.normals[top]) * 0.55 + outNormal * 0.45);
        if (split && i > 0) {
            // Split the original apron on its chord as well. This avoids
            // six additional terrain probes for each inserted edge point.
            outLower.push_back(static_cast<uint32_t>(mesh.positions.size()));
            mesh.positions.push_back(toFloat((toDouble(mesh.positions.back()) + lowered) * .5));
            mesh.normals.push_back(toFloat(normalized(toDouble(mesh.normals.back()) + blendedNormal)));
            mesh.heights.push_back(.5f * (mesh.heights.back() + static_cast<float>(apronH)));
            mesh.waters.push_back(mesh.waters[edge[i-1]]);
            mesh.masks.push_back(mesh.masks[edge[i-1]]);
            radialDirs.push_back(normalized(radialDirs.back() + outDir));
        }
        outLower.push_back(static_cast<uint32_t>(mesh.positions.size()));
        mesh.positions.push_back(toFloat(lowered));
        mesh.normals.push_back(toFloat(blendedNormal));
        mesh.heights.push_back(static_cast<float>(apronH));
        mesh.waters.push_back(mesh.waters[top]);
        mesh.masks.push_back(mesh.masks[top]);
        radialDirs.push_back(outDir);
    }
    for (uint32_t k = 0; k + 1 < static_cast<uint32_t>(edge.size()); ++k) {
        const uint32_t t0 = edge[k];
        const uint32_t t1 = edge[k + 1];
        const uint32_t b0 = firstSkirt + k;
        const uint32_t b1 = firstSkirt + k + 1;
        mesh.indices.push_back(t0);
        mesh.indices.push_back(b0);
        mesh.indices.push_back(b1);
        mesh.indices.push_back(t0);
        mesh.indices.push_back(b1);
        mesh.indices.push_back(t1);
    }
}

// Appends one skirt strip. edge lists the vertex indices it hangs from in counter-clockwise order
// around the chunk, which makes the strip face away from the chunk interior. Each new vertex is
// its top moved outM out from the chunk's middle (along the ground) and depthM down. The new
// vertices' indices are put in outLower (in the order of edge), and their "up" added to radialDirs.
void appendSkirtStrip(const std::vector<uint32_t>& edge, std::vector<Vec3d>& radialDirs, double outM, double depthM,
                      ChunkMesh& mesh, std::vector<uint32_t>& outLower) {
    const uint32_t firstSkirt = static_cast<uint32_t>(mesh.positions.size());
    outLower.clear();
    for (const uint32_t top : edge) {
        // (Positions are kept relative to the chunk's middle, so a position is also the way out from it.)
        const Vec3d at = toDouble(mesh.positions[top]);
        const Vec3d up = radialDirs[top];
        Vec3d out = at - up * dot(at, up);
        const double far = length(out);
        out = far > 1.0e-6 ? out * (1.0 / far) : Vec3d{0.0, 0.0, 0.0};
        const Vec3d lowered = at + out * outM - up * depthM;
        outLower.push_back(static_cast<uint32_t>(mesh.positions.size()));
        mesh.positions.push_back(toFloat(lowered));
        mesh.normals.push_back(mesh.normals[top]);
        mesh.heights.push_back(mesh.heights[top]);
        mesh.waters.push_back(mesh.waters[top]);
        mesh.masks.push_back(mesh.masks[top]);
        radialDirs.push_back(up);
    }
    for (uint32_t k = 0; k + 1 < static_cast<uint32_t>(edge.size()); ++k) {
        const uint32_t t0 = edge[k];
        const uint32_t t1 = edge[k + 1];
        const uint32_t b0 = firstSkirt + k;
        const uint32_t b1 = firstSkirt + k + 1;
        mesh.indices.push_back(t0);
        mesh.indices.push_back(b0);
        mesh.indices.push_back(b1);
        mesh.indices.push_back(t0);
        mesh.indices.push_back(b1);
        mesh.indices.push_back(t1);
    }
}

} // namespace

double chunkMinWavelengthM(const NodeId& node, double radiusM, int resolution) {
    // Two cells per wavelength is the finest a grid can carry.
    return 2.0 * nodeEdgeLengthM(node, radiusM) / static_cast<double>(resolution);
}

int landscapeResolution(const TerrainModel& terrain, const NodeId& node) {
    const int base = ChunkMeshParams{}.resolution;
    const double width = nodeEdgeLengthM(node, terrain.radiusM());
    // Keep the collision grid close to the pilot and avoid spending
    // geometry on spherical curvature at orbital scales.
    if (width < 2250. || width > 52000. || !terrain.params().living) return base;
    const NodeBounds bounds = nodeBounds(node);
    const double wave = 2. * width / base;
    double lo = 1.e10, hi = -1.e10, ridges = 0.;
    unsigned dry = 0;
    for (int y = 0; y < 3; ++y) {
        for (int x = 0; x < 3; ++x) {
            const Vec3d at = faceUvToDirection(node.face, bounds.u0 + (.1 + .4*x)*bounds.size,
                                               bounds.v0 + (.1 + .4*y)*bounds.size);
            const TerrainSample sample = terrain.sampleAt(at, wave);
            if (sample.underWater()) continue;
            ++dry;
            lo = std::min(lo, sample.heightM);
            hi = std::max(hi, sample.heightM);
            ridges = std::max(ridges, sample.mountain);
        }
    }
    if (dry < 2) return base;
    const double span = hi - lo;
    const double needed = std::min(1740., width * .196);
    return (span > needed || (ridges > .56 && span > needed * .56)) ? 2*base : base;
}

ChunkMeshParams strataLandscape(const TerrainModel& terrain, const NodeId& node) {
    ChunkMeshParams plan{landscapeResolution(terrain, node), true};
    const auto kind = terrain.params().terrainKind;
    const bool desert = kind == EPlanetTerrainKind::Desert;
    if ((!desert && kind != EPlanetTerrainKind::Earthlike) || !terrain.hasActiveStamps()) return plan;
    const double width = nodeEdgeLengthM(node, terrain.radiusM());
    // Keep the walking and collision grids, far shells and orbital mesh unchanged.
    if (width < 70. || width > 8200.) return plan;

    // At most 16 probes per node, always at the same planet addresses. Slope
    // across a quarter of the tile identifies a sustained wall or a high spur.
    // The shorter scarps in the sedimentary basin have gentler mean slopes.
    constexpr int count = 4;
    const NodeBounds bounds = nodeBounds(node);
    double heights[count * count]{};
    double rise = 0.;
    int dry = 0;
    for (int j = 0; j < count; ++j) {
        for (int i = 0; i < count; ++i) {
            const Vec3d at = faceUvToDirection(node.face, bounds.u0 + (i + .5) * bounds.size / count,
                                               bounds.v0 + (j + .5) * bounds.size / count);
            const TerrainSample sample = terrain.sampleAt(at, width / 32.);
            if (sample.heightM > 100. && !sample.underWater() && sample.stampWeight > .3f) ++dry;
            const int k = i + j * count;
            heights[k] = sample.heightM;
            if (i) rise = std::max(rise, std::abs(heights[k] - heights[k - 1]));
            if (j) rise = std::max(rise, std::abs(heights[k] - heights[k - count]));
        }
    }
    const double grade = rise * count / width;
    if (dry < 3 || grade <= (desert ? .37 : .47)) return plan;
    // Keep the same grid on broad faces, with one less octave of prefilter.
    // Only the strongest near walls can take one more subdivision. The
    // perimeter and apron retain their original footprint in both cases.
    plan.strataEdge = plan.resolution;
    if (plan.resolution == 32 && width >= 500. && width <= 2100. && grade > (desert ? 1.04 : 1.35)) {
        plan.resolution = 64;
    }
    return plan;
}

namespace {

void initDetail(const NodeId& node, int size, bool emitErosion, ChunkDetail& outDetail) {
    outDetail.size = size;
    outDetail.up = nodeCenterDirection(node);
    const Vec3d pole = std::fabs(outDetail.up.z) < 0.999 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
    outDetail.east = normalized(cross(pole, outDetail.up));
    outDetail.north = cross(outDetail.up, outDetail.east);
    outDetail.texels.resize(static_cast<size_t>(size) * static_cast<size_t>(size) * 4);
    outDetail.erosionTexels.resize(emitErosion ? outDetail.texels.size() : 0);
}

uint8_t detailByte(double v) {
    return static_cast<uint8_t>(clampd(std::round(v), 0., 255.));
}

} // namespace

int chunkDetailResolution(const NodeId& node, double radiusM, const ChunkMeshParams& params) {
    // Refining the interior of a steep tile must not halve the resolution
    // of its erosion and normal survey. Match the original edge spacing.
    const int cells = params.strataEdge > 0 ? params.strataEdge : params.resolution;
    return nodeEdgeLengthM(node, radiusM) < 25.0 * cells ? 64 : 128;
}

void buildChunkMesh(const TerrainModel& terrain, const NodeId& node, const ChunkMeshParams& params,
                    ChunkMesh& outMesh) {
    const int n = params.resolution;
    const int samplesPerSide = n + 1;
    const double radius = terrain.radiusM();
    const NodeBounds bounds = nodeBounds(node);
    const double cellUv = bounds.size / static_cast<double>(n);
    const bool strata = params.strataEdge > 0 && (params.strataEdge == n || (n % 2 == 0 && params.strataEdge == n/2));
    const int edgeCells = strata ? params.strataEdge : n;
    const bool split = edgeCells != n;
    const double edgeStep = nodeEdgeLengthM(node, radius) / static_cast<double>(edgeCells);
    const double minWavelength = chunkMinWavelengthM(node, radius, edgeCells);

    outMesh.node = node;
    outMesh.positions.clear();
    outMesh.normals.clear();
    outMesh.heights.clear();
    outMesh.waters.clear();
    outMesh.masks.clear();
    const bool retainErosion = terrain.hasActiveStamps();
    const size_t grid = static_cast<size_t>(n + 1);
    outMesh.masks.reserve(grid * (grid + (params.skirts ? 8 : 0)));
    outMesh.indices.clear();
    outMesh.cellSizeM = nodeEdgeLengthM(node, radius) / static_cast<double>(n);

    const Vec3d centerDir = nodeCenterDirection(node);
    outMesh.origin = centerDir * (radius + terrain.heightAt(centerDir, minWavelength));

    // Border normals have their own tangent-space probes. Interior normals
    // only read neighbours inside the grid, including its outer edge.
    std::vector<Vec3d> samples(static_cast<size_t>(samplesPerSide) * static_cast<size_t>(samplesPerSide));
    std::vector<double> sampleHeights(samples.size());
    std::vector<float> sampleWaters(samples.size());
    std::vector<Vec3d> sampleDirs(samples.size());
    const auto sampleIndex = [samplesPerSide](int i, int j) {
        return static_cast<size_t>(j) * static_cast<size_t>(samplesPerSide) + static_cast<size_t>(i);
    };
    for (int j = 0; j <= n; ++j) {
        for (int i = 0; i <= n; ++i) {
            const double u = bounds.u0 + cellUv * static_cast<double>(i);
            const double v = bounds.v0 + cellUv * static_cast<double>(j);
            const Vec3d dir = faceUvToDirection(node.face, u, v);
            // The averaged height mips and the triangles both smooth
            // relief. Keep the original filter at the boundary. In the
            // interior the stamp footprint contracts to half a cell.
            double wave = minWavelength;
            if (strata) {
                const int rim = std::min(std::min(i, n-i), std::min(j, n-j));
                wave = lerpd(minWavelength, outMesh.cellSizeM, smoothstep(0., split ? 3. : 2., rim));
            }
            const TerrainSample sample = terrain.sampleAt(dir, wave);
            const double h = sample.heightM;
            const size_t idx = sampleIndex(i, j);
            sampleDirs[idx] = dir;
            sampleHeights[idx] = h;
            sampleWaters[idx] = static_cast<float>(sample.waterHeightM);
            SurfaceMasks mask;
            mask.mountain = static_cast<float>(sample.mountain);
            mask.riverDistanceM = static_cast<float>(sample.riverDistanceM);
            if (retainErosion) {
                mask.stampWeight = sample.stampWeight;
                mask.flow = detailByte(sample.flowMask*255.);
                mask.talus = detailByte(sample.talusMask*255.);
                mask.wear = detailByte(sample.wearMask*255.);
                mask.strata = detailByte(sample.strataMask*255.);
            }
            outMesh.masks.push_back(mask);
            samples[idx] = dir * (radius + h);
        }
    }

    if (split) {
        // Each odd perimeter sample lies on the original triangle edge.
        // This works independently of the adjacent terrain LOD and across
        // cube faces. Even samples use exactly the original directions.
        const auto chord = [&](size_t mid, size_t offset) {
            samples[mid] = (samples[mid - offset] + samples[mid + offset]) * .5;
            sampleHeights[mid] = .5 * (sampleHeights[mid - offset] + sampleHeights[mid + offset]);
        };
        for (int k = 1; k < n; k += 2) {
            chord(sampleIndex(k, 0), 1);
            chord(sampleIndex(k, n), 1);
            chord(sampleIndex(0, k), grid);
            chord(sampleIndex(n, k), grid);
        }
    }

    const uint32_t vertsPerSide = static_cast<uint32_t>(n + 1);
    const size_t surfaceVertices = static_cast<size_t>(vertsPerSide) * static_cast<size_t>(vertsPerSide);
    const size_t vertexCapacity = surfaceVertices + (params.skirts ? 8 * grid : 0);
    outMesh.positions.reserve(vertexCapacity);
    outMesh.normals.reserve(outMesh.positions.capacity());
    outMesh.heights.reserve(outMesh.positions.capacity());
    outMesh.waters.reserve(outMesh.positions.capacity());

    std::vector<Vec3d> radialDirs;
    radialDirs.reserve(vertexCapacity);

    double maxDistSq = 0.0;
    for (int j = 0; j <= n; ++j) {
        for (int i = 0; i <= n; ++i) {
            const size_t idx = sampleIndex(i, j);
            const Vec3d local = samples[idx] - outMesh.origin;
            const bool isBorder = (i == 0 || i == n || j == 0 || j == n);
            Vec3d normal;
            if (split && isBorder && (i+j)%2 != 0) {
                // Filled from the final original edge normals below.
                normal = sampleDirs[idx];
            } else if (isBorder) {
                // Consistent face-independent tangent-frame gradient along chunk boundaries, softly
                // blended with the coarser LOD gradient so adjacent chunks across cube-face edges
                // and LOD transitions meet without lighting crease seams.
                const Vec3d fineN = surfaceNormalAt(terrain, sampleDirs[idx], edgeStep, minWavelength);
                if (node.level > 0) {
                    const Vec3d coarseN = surfaceNormalAt(terrain, sampleDirs[idx], edgeStep * 2.0, minWavelength * 2.0);
                    normal = normalized(fineN * 0.65 + coarseN * 0.35);
                } else {
                    normal = fineN;
                }
            } else {
                const Vec3d du = samples[sampleIndex(i + 1, j)] - samples[sampleIndex(i - 1, j)];
                const Vec3d dv = samples[sampleIndex(i, j + 1)] - samples[sampleIndex(i, j - 1)];
                normal = normalized(cross(du, dv));
            }
            outMesh.positions.push_back(toFloat(local));
            outMesh.normals.push_back(toFloat(normal));
            outMesh.heights.push_back(static_cast<float>(sampleHeights[idx]));
            outMesh.waters.push_back(sampleWaters[idx]);
            radialDirs.push_back(sampleDirs[idx]);
            const double distSq = dot(local, local);
            if (distSq > maxDistSq) {
                maxDistSq = distSq;
            }
        }
    }
    if (split) {
        const auto blend = [&](size_t mid, size_t offset) {
            auto& normals = outMesh.normals;
            normals[mid] = toFloat(normalized(toDouble(normals[mid-offset]) + toDouble(normals[mid+offset])));
        };
        for (int k = 1; k < n; k += 2) {
            blend(sampleIndex(k, 0), 1);
            blend(sampleIndex(k, n), 1);
            blend(sampleIndex(0, k), grid);
            blend(sampleIndex(n, k), grid);
        }
    }
    outMesh.surfaceVertexCount = static_cast<uint32_t>(outMesh.positions.size());

    const auto vertexIndex = [vertsPerSide](int i, int j) {
        return static_cast<uint32_t>(j) * vertsPerSide + static_cast<uint32_t>(i);
    };
    outMesh.indices.reserve(static_cast<size_t>(n) * static_cast<size_t>(n) * 6 +
                            (params.skirts ? static_cast<size_t>(n) * 48 : 0));
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i) {
            const uint32_t v00 = vertexIndex(i, j);
            const uint32_t v10 = vertexIndex(i + 1, j);
            const uint32_t v01 = vertexIndex(i, j + 1);
            const uint32_t v11 = vertexIndex(i + 1, j + 1);
            outMesh.indices.push_back(v00);
            outMesh.indices.push_back(v10);
            outMesh.indices.push_back(v11);
            outMesh.indices.push_back(v00);
            outMesh.indices.push_back(v11);
            outMesh.indices.push_back(v01);
        }
    }
    outMesh.surfaceIndexCount = static_cast<uint32_t>(outMesh.indices.size());

    if (params.skirts) {
        // The curtain is deep enough to close the gap to a neighbour drawn one level coarser, whose
        // ground can differ by the gullies it is too coarse to show: a few cells' height on a mountainside.
        const double apronOut = edgeStep * kApronOutCells;
        // Recess the lip, not the end of the curtain. The steeper
        // interior can otherwise expose an apron over the next slope.
        const double recessM = strata ? edgeStep * .6 : 0.;
        const double skirtDepth = edgeStep * kSkirtCells + 0.05 - recessM;
        std::vector<uint32_t> edges[4];
        for (std::vector<uint32_t>& edge : edges) {
            edge.reserve(vertsPerSide);
        }
        for (int i = 0; i <= n; ++i) { // bottom, left to right
            edges[0].push_back(vertexIndex(i, 0));
        }
        for (int j = 0; j <= n; ++j) { // right, bottom to top
            edges[1].push_back(vertexIndex(n, j));
        }
        for (int i = n; i >= 0; --i) { // top, right to left
            edges[2].push_back(vertexIndex(i, n));
        }
        for (int j = n; j >= 0; --j) { // left, top to bottom
            edges[3].push_back(vertexIndex(0, j));
        }
        // The four aprons first, then the four curtains hung from them: eight strips of one border's
        // length each, in the same order both times (the game tells a skirt vertex's place by that).
        std::vector<uint32_t> aprons[4];
        std::vector<uint32_t> unused;
        unused.reserve(vertsPerSide);
        for (int side = 0; side < 4; ++side) {
            aprons[side].reserve(vertsPerSide);
            appendApronStrip(terrain, edges[side], radialDirs, split, apronOut, edgeStep, minWavelength,
                             recessM, outMesh, aprons[side]);
        }
        for (int side = 0; side < 4; ++side) {
            appendSkirtStrip(aprons[side], radialDirs, 0.0, skirtDepth, outMesh, unused);
        }
    }

    outMesh.boundingRadiusM = std::sqrt(maxDistSq) +
                              (params.skirts ? edgeStep * (kSkirtCells + kApronOutCells + kApronDownCells) + 0.1 : 0.0);
}

void buildChunkDetail(const TerrainModel& terrain, const NodeId& node, int size, ChunkDetail& outDetail) {
    const double radius = terrain.radiusM();
    const NodeBounds bounds = nodeBounds(node);
    const double texelUv = bounds.size / static_cast<double>(size - 1);
    const double texelM = nodeEdgeLengthM(node, radius) / static_cast<double>(size - 1);
    // A little finer than the texels can strictly carry: this picture is only ever shaded
    // from, and a mountainside with its smaller gullies slightly soft looks better than one
    // without them. (A mesh cannot take the same liberty: there it shows as saw teeth.)
    const double minWavelength = 1.2 * texelM;

    const bool emitErosion = terrain.hasActiveStamps();
    initDetail(node, size, emitErosion, outDetail);

    // Stream the full survey through a three-row central-difference
    // stencil. Keep the one-sample border on every edge, but never hold
    // a whole second copy of the tile in each worker's scratch buffers.
    const size_t side = static_cast<size_t>(size + 2);
    std::vector<Vec3d> points(3 * side);
    std::vector<TerrainSample> samples(points.size());
    std::vector<Vec3d> dirs(points.size());
    const auto row = [side](int y) { return static_cast<size_t>((y + 1) % 3) * side; };
    const auto sampleRow = [&](int y) {
        const size_t base = row(y);
        for (int x = -1; x <= size; ++x) {
            const auto dir = faceUvToDirection(node.face, bounds.u0 + texelUv * x, bounds.v0 + texelUv * y);
            const size_t index = base + static_cast<size_t>(x + 1);
            dirs[index] = dir;
            samples[index] = terrain.sampleAt(dir, minWavelength);
            points[index] = dir * (radius + samples[index].heightM);
        }
    };
    sampleRow(-1);
    sampleRow(0);
    // On cube-face borders use the canonical tangent frame to match across faces.
    const bool touchesFaceEdge = (bounds.u0 <= -1.0 + 1e-9 || bounds.u0 + bounds.size >= 1.0 - 1e-9 ||
                                  bounds.v0 <= -1.0 + 1e-9 || bounds.v0 + bounds.size >= 1.0 - 1e-9);
    for (int y = 0; y < size; ++y) {
        sampleRow(y + 1);
        const size_t before = row(y - 1), current = row(y), after = row(y + 1);
        for (int x = 0; x < size; ++x) {
            const size_t column = static_cast<size_t>(x + 1);
            const size_t index = current + column;
            Vec3d normal;
            if (touchesFaceEdge && (x == 0 || x == size - 1 || y == 0 || y == size - 1)) {
                normal = surfaceNormalAt(terrain, dirs[index], texelM, minWavelength);
            } else {
                const Vec3d du = points[index + 1] - points[index - 1];
                const Vec3d dv = points[after + column] - points[before + column];
                normal = normalized(cross(du, dv));
            }
            const double slopeDeg = std::acos(clampd(dot(normal, dirs[index]), -1.0, 1.0)) * (180.0 / kPi);
            const auto mix = groundDetailAt(terrain, dirs[index], samples[index], slopeDeg);
            // Store rock as what lies under the snow, rather than the uncovered fraction.
            const double rock = mix.snow < 0.999 ? mix.rock / (1.0 - mix.snow) : 1.0;
            uint8_t* texel = &outDetail.texels[(static_cast<size_t>(y) * static_cast<size_t>(size) + static_cast<size_t>(x)) * 4];
            texel[0] = detailByte(128.0 + 127.0 * dot(normal, outDetail.east));
            texel[1] = detailByte(128.0 + 127.0 * dot(normal, outDetail.north));
            texel[2] = detailByte(255.0 * rock);
            // (A bare world has no snow: there the last number says how dark the ground is, in its broad sheets
            // of old lava. It is kept here, texel by texel, and not on the mesh's corners, which far off are
            // hundreds of metres apart and would draw a sheet's edge as a row of teeth.)
            texel[3] = detailByte(255.0 * (terrain.params().living ? mix.snow : mix.dryness));
            if (emitErosion) {
                const TerrainSample& smp = samples[index];
                uint8_t* et = &outDetail.erosionTexels[(static_cast<size_t>(y) * static_cast<size_t>(size) + static_cast<size_t>(x)) * 4];
                et[0] = detailByte(255.0 * static_cast<double>(smp.flowMask));
                et[1] = detailByte(255.0 * static_cast<double>(smp.talusMask));
                et[2] = detailByte(255.0 * static_cast<double>(smp.wearMask));
                et[3] = detailByte(255.0 * static_cast<double>(smp.strataMask));
            }
        }
    }
}

} // namespace planet
