#pragma once

#include "SpaceGuestStay.h"

// The album borrows the existing directions display while it is unused.
// The destination remains a real desk worker. If a walk, introduction,
// call or errand replaces those directions, the album has no claim on
// the new display, even if it points at the same worker.
struct FSpaceGuestRoute
{
	int Suite = 0;
	double Seconds = 0.;

	static constexpr bool Offered(bool bCurrentDirections, bool bContact, bool bWalking,
		bool bMeeting, bool bErrand)
	{
		return !(bCurrentDirections || bContact || bWalking || bMeeting || bErrand);
	}
	bool Begin(int Room, double DirectM)
	{
		if (!FSpaceGuestStay::Offered(Room) || !(DirectM > 0. && DirectM < 2400.)) { return false; }
		Suite = Room;
		// Include a few minutes for check-out and a change of level.
		Seconds = 180. + DirectM;
		return true;
	}
	bool Active() const { return Suite != 0; }
	bool Owns(bool bSameClerk, double Remaining) const
	{
		return Active() && bSameClerk && Seconds == Remaining;
	}
	void Tick(float DeltaSeconds)
	{
		// Use the same float and subtraction as TickDialogue. A change in
		// the guide timer transfers its ownership back to the caller.
		Seconds = Seconds > DeltaSeconds ? Seconds - DeltaSeconds : 0.;
	}
};
