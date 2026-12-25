#pragma once

#include "CoreMinimal.h"

class ASpaceShip;

/**
 * Displays, lamps and light lines of the ships are set for the brightness of a day. After dark the camera opens by ten stops for the land,
 * and a dash, or a hold seen up its ramp, burnt out white. As in any aircraft they are turned down with what the eye is used to: by the
 * exposure the camera has really settled on, so that a page or a room looks the same at noon and at night, and one still sees out past it.
 * (It cannot run away: with the lamps down the eye goes by the land, and that has its own least brightness. By day, and in space, nothing
 * is taken off: a dark cabin beside a bright window needs all of it.)
 * -PriorSeatLevel: as before. -SeatRef=, -CabinRef=: the exposures by day, in stops, at which everything has its full strength.
 */
struct FSpaceSeatLevel
{
	/** The least brightness the eye is set to for the land under the sun of this hour (EV100), once a frame. */
	static void Outside(double LeastEV);
	/** Every ship, once a frame. bSeat: the picture is that of the pilot at her stick. */
	static void Tick(ASpaceShip& Ship, double Dt, bool bSeat);
	/** What is left of a display's or a lamp's strength. */
	static float Share();
	/** The same for what one is meant to see from afar: engines, running lights, the lamps on the ramp. */
	static float Afar();
	/** The fire of the engines. The eye opens eleven stops from noon to a clear night, and with half of that taken off it burnt out to white balls:
	 * by night it now looks about six times as bright as by day, so that only the heart of it is white. (-PriorJets: as Afar.) */
	static float Fire();
	/** In tenths of a stop, for those who only write when something changes. */
	static int32 Step();
};
