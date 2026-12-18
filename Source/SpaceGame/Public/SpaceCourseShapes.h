#pragma once

#include "SpaceFlightCourse.h"
#include <vector>

namespace spaceflight::course
{
	// Two transient meshes, independent of the physical hull, traffic and
	// collision. Ship vertices are in metres along its own axes. Markers
	// share the circuit axes but have the current timing gate as origin.
	struct ProjectionVertex
	{
		Vec3d PositionM;
		double Light, Alpha;
		double Phase, Pulse;
	};

	struct ProjectionMesh
	{
		std::vector<ProjectionVertex> Vertices;
		std::vector<int> Faces;
	};

	ProjectionMesh DrawPaceShip();
	ProjectionMesh DrawBeacons(const Track& Route, int Next);
}
