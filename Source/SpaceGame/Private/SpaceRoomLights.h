#pragma once

#include <algorithm>
#include <cmath>

// Distances are centimetres from the actual light, including the offset
// of a reading lamp or a fitting mounted below the nominal ceiling.
namespace SpaceRoomLights
{
	// The five levels of the curtain wall bastions have continuous
	// masonry between them. From inside a lift, keep both landings lit
	// around every crossing. A camera outside still sees every window.
	// Keep one metre of overlap for the streaming camera's update step.
	inline bool BehindSlab(bool InThisBuilding,double EyeZ,double Bottom,double Top)
	{
		if (!InThisBuilding || !std::isfinite(EyeZ) || !std::isfinite(Bottom)
			|| !std::isfinite(Top) || Top<=Bottom) { return false; }
		constexpr double MarginM=1.19;
		return EyeZ<Bottom-MarginM || EyeZ>Top+MarginM;
	}

	struct FRange
	{
		double End;
		double Fade;
	};

	inline FRange ForRoom(double FarthestCorner, double Radius, bool Shadowed, FRange Original, double Quality)
	{
		if (!(Quality>0.) || !(Original.End>0.) || !std::isfinite(FarthestCorner)) { return Original; }
		// Let someone stand just outside the room and still see the
		// entire pool at its original brightness. Keep an unshadowed lamp
		// at full strength throughout its potential spill, too.
		const double Full = std::max({625.,FarthestCorner+275.,Radius*(Shadowed ? .73 : 1.)});
		const double Fade = std::max(255.,.285*Full);
		// UE scales both the end and the fade range at low settings.
		// Never extend the previous draw limit at any quality level.
		const double Scale = std::min(Quality,1.);
		const double End = (Full+Fade)/Scale;
		return End>=Original.End ? Original : FRange{End,Fade/Scale};
	}
}
