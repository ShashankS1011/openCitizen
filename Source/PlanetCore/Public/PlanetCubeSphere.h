// Cube-to-sphere mapping.
//
// A planet is six square faces. A point on a face is (u, v) in [-1, 1]^2 and maps to a unit
// direction from the planet centre. Each face has axes (N, U, V) with U x V = N, so a triangle
// wound counter-clockwise in (u, v) faces outward in a right-handed frame.
//
// Coordinates are warped with tan() so grid cells stay close to equal-angle across a face
// instead of bunching up at the corners.
#pragma once

#include "PlanetTypes.h"

namespace planet {

constexpr int kFaceCount = 6; // 0:+X 1:-X 2:+Y 3:-Y 4:+Z 5:-Z

struct FaceUv {
    int face = 0;
    double u = 0.0;
    double v = 0.0;
};

PLANET_API void faceAxes(int face, Vec3d& outN, Vec3d& outU, Vec3d& outV);

// (u, v) may run slightly outside [-1, 1]; the result is still a valid surface direction,
// which chunk meshing relies on when it samples one cell past a face edge for normals.
PLANET_API Vec3d faceUvToDirection(int face, double u, double v);

PLANET_API FaceUv directionToFaceUv(const Vec3d& unitDir);

} // namespace planet
