#pragma once

#include "PlanetActor.h"
#include "SpaceFlightModel.h"

namespace spaceflight
{
	// Same datum as APlanetActor::GroundUnder, for callers already working
	// with directions in planet space. Dry basins can be well below zero.
	inline double SurfaceHeightM(const APlanetActor& Body, const planet::Vec3d& Direction)
	{
		const double HeightM = Body.Terrain().heightAt(Direction);
		return Body.Visual().bHasWater && !Body.IsBare() ? FMath::Max(HeightM, 0.) : HeightM;
	}

	inline double AirAtDatum(const FPlanetVisualConfig& WorldVisual)
	{
		if (!WorldVisual.Atmo.bHasAtmosphere)
		{
			return 0.0;
		}
		// Keep handling independent of rendering scalability, clouds or time of day.
		switch (WorldVisual.Archetype)
		{
		case EPlanetArchetype::Desert: return 0.68;
		case EPlanetArchetype::Alpine: return 0.83;
		case EPlanetArchetype::Volcanic: return 0.43;
		case EPlanetArchetype::Ocean: return 1.16;
		case EPlanetArchetype::Toxic: return 1.36;
		default: return 1.0;
		}
	}

	inline double AirDensity(const APlanetActor& Body, const double HeightM)
	{
		const FPlanetVisualConfig& Visual = Body.Visual();
		return RelativeDensity(AirAtDatum(Visual), HeightM, Visual.Atmo.AtmoHeightKm * 1000.0);
	}
}
