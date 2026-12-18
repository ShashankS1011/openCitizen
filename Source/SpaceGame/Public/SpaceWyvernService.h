#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <cmath>

// All dimensions in ship-local metres (+Y starboard). The meshes are authored
// with port +Y in build_wyvern_refit.py, so their transverse axes are mirrored.
namespace wyvern
{
	enum class Target { None, Cover, Avionics, Cooler };

	inline planet::Vec3d CoverTravel(const double Fraction)
	{
		const auto Smooth = [](double U)
		{
			U = std::clamp(U, 0., 1.);
			return U * U * (3. - 2. * U);
		};
		// Break the seal, slide clear under the panel, then draw back into
		// the catches. This never swings the door at the player's head.
		return {0., -.024 * Smooth(Fraction / .23), -.743 * Smooth((Fraction - .13) / .87)};
	}

	inline Target ServiceTarget(const planet::Vec3d& Eye, const planet::Vec3d& Aim, const double Fraction)
	{
		const planet::Vec3d Dir = planet::normalized(Aim);
		if (Eye.y > -2.845 || Dir.y < .25)
		{
			return Target::None;
		}
		const auto AtPlane = [&](const double PlaneY)
		{
			return Eye + Dir * std::max(0., (PlaneY - Eye.y) / Dir.y);
		};
		const planet::Vec3d Travel = CoverTravel(Fraction);
		const planet::Vec3d Door = AtPlane(-2.93 + Travel.y);
		if (std::abs(Door.x - 3.25) <= .805 && std::abs(Door.z - .15 - Travel.z) <= .39 &&
			planet::length(Door - Eye) <= 2.30)
		{
			return Target::Cover;
		}
		const planet::Vec3d Hit = AtPlane(-2.79);
		if (std::abs(Hit.x - 3.25) > .90 || std::abs(Hit.z - .15) > .45 || planet::length(Hit - Eye) > 2.30)
		{
			return Target::None;
		}
		if (Fraction < 1. || std::abs(Hit.x - 3.25) > .72 || std::abs(Hit.z - .15) > .34)
		{
			return Target::Cover;
		}
		return Hit.x > 3.25 ? Target::Avionics : Target::Cooler;
	}
}

