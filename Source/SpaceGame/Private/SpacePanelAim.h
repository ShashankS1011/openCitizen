#pragma once

// Use a generous cone when a switch fills the view. Farther away the
// player must be looking towards the door or call button. A doorway
// behind a player in the next room must never steal the interact key.
namespace SpacePanelAim
{
	// pp01 Wellhouse. Measurements in the shaft frame, in centimetres.
	// At hand height the carved pilaster projects to 158.05. The call
	// plate sits in a slim surround between the door pocket and wall.
	struct FWellhouseLanding
	{
		static constexpr double Across=130.8, Out=160.2, Height=138.;
		static constexpr double Width=28.4, Tall=41.;
		static constexpr double Border=1., Depth=10., Lip=.25;
	};

	// Shared landing controls also dispatch a waiting car. Resolve this
	// once for both the printed destination and the physical command.
	// Single-purpose plates instead go inactive while a car is present.
	constexpr int CallTarget(int Stops, int Here, int Current, bool Moving, bool Dedicated)
	{
		if (Stops<=0) { return -1; }
		if (Here<0 || Here>=Stops) { return Dedicated ? -1 : 0; }
		if (Dedicated && (Moving || Current==Here)) { return -1; }
		return !Moving && Current==Here && Stops>=2 ? (Here+1)%Stops : Here;
	}

	constexpr bool Facing(double DistanceCm, double ForwardCm)
	{
		if (DistanceCm <= 12.) { return true; }
		const double Cone = DistanceCm <= 65. ? .22
			: DistanceCm >= 155. ? .866 : .22 + (DistanceCm-65.)*(.646/90.);
		return ForwardCm >= DistanceCm * Cone;
	}
}
