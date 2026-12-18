#include "PlanetCubeSphere.h"

namespace planet {

namespace {

struct CubeFaceBasis {
    Vec3d n;
    Vec3d u;
    Vec3d v;
};

constexpr CubeFaceBasis kCubeFaces[kFaceCount] = {
    {Vec3d(1.0, 0.0, 0.0), Vec3d(0.0, 1.0, 0.0), Vec3d(0.0, 0.0, 1.0)},
    {Vec3d(-1.0, 0.0, 0.0), Vec3d(0.0, 0.0, 1.0), Vec3d(0.0, 1.0, 0.0)},
    {Vec3d(0.0, 1.0, 0.0), Vec3d(0.0, 0.0, 1.0), Vec3d(1.0, 0.0, 0.0)},
    {Vec3d(0.0, -1.0, 0.0), Vec3d(1.0, 0.0, 0.0), Vec3d(0.0, 0.0, 1.0)},
    {Vec3d(0.0, 0.0, 1.0), Vec3d(1.0, 0.0, 0.0), Vec3d(0.0, 1.0, 0.0)},
    {Vec3d(0.0, 0.0, -1.0), Vec3d(0.0, 1.0, 0.0), Vec3d(1.0, 0.0, 0.0)},
};

// tan(pi/4) is not exactly 1 in floating point. Face edges must land on exactly +-1 so the
// two faces sharing an edge produce bit-identical positions along it.
double warpCubeCoord(double t) {
    if (t == 1.0) {
        return 1.0;
    }
    if (t == -1.0) {
        return -1.0;
    }
    return std::tan(t * (kPi / 4.0));
}

double unwarpCubeCoord(double t) {
    return std::atan(t) * (4.0 / kPi);
}

} // namespace

void faceAxes(int face, Vec3d& outN, Vec3d& outU, Vec3d& outV) {
    const CubeFaceBasis& b = kCubeFaces[face];
    outN = b.n;
    outU = b.u;
    outV = b.v;
}

Vec3d faceUvToDirection(int face, double u, double v) {
    const CubeFaceBasis& b = kCubeFaces[face];
    const double wu = warpCubeCoord(u);
    const double wv = warpCubeCoord(v);
    return normalized(b.n + b.u * wu + b.v * wv);
}

FaceUv directionToFaceUv(const Vec3d& unitDir) {
    const double ax = std::fabs(unitDir.x);
    const double ay = std::fabs(unitDir.y);
    const double az = std::fabs(unitDir.z);

    FaceUv result;
    if (ax >= ay && ax >= az) {
        result.face = unitDir.x >= 0.0 ? 0 : 1;
    } else if (ay >= az) {
        result.face = unitDir.y >= 0.0 ? 2 : 3;
    } else {
        result.face = unitDir.z >= 0.0 ? 4 : 5;
    }

    const CubeFaceBasis& b = kCubeFaces[result.face];
    const double dn = dot(unitDir, b.n);
    result.u = unwarpCubeCoord(dot(unitDir, b.u) / dn);
    result.v = unwarpCubeCoord(dot(unitDir, b.v) / dn);
    return result;
}

} // namespace planet
