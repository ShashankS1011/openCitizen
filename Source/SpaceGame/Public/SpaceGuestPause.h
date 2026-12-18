#pragma once

#include "SpaceGuestStay.h"

// A rest runs in ordinary game time. No time jump or saved pending benefit.
// Moving away, changing keys or entering a conversation ends it immediately.
class FSpaceGuestPause
{
public:
	enum class EAction { Idle, Wash, Rest };
	enum class EResult { None, Cancelled, Washed, Rested };
	static constexpr double WashSeconds = 4.2;
	static constexpr double RestMinutes = 15.;
	static constexpr double ClearSeconds = 9.;

	bool Begin(EAction Task, const FSpaceGuestStay& Key, int Address, double DaySeconds, bool Safe)
	{
		if (Active() || Task==EAction::Idle || !Safe || Address<=0 || Key.Host()!=Address
			|| DaySeconds<=0. || !FSpaceGuestStay::Offered(Key.Room())) { return false; }
		Kind = Task;
		Left = Task==EAction::Wash ? WashSeconds : RestMinutes*DaySeconds/1440.;
		Plot = Address;
		Suite = Key.Room();
		Serial = Key.Revision();
		return true;
	}

	EResult Advance(double Seconds, const FSpaceGuestStay& Key, bool Safe, bool AtBedOrBasin)
	{
		if (!Active()) { return EResult::None; }
		if (!Safe || !AtBedOrBasin || !Key.Owns(Plot,Suite) || Key.Revision()!=Serial)
		{
			Kind = EAction::Idle;
			Left = 0.;
			return EResult::Cancelled;
		}
		if (Seconds<=0.) { return EResult::None; }
		Left -= Seconds;
		if (Left>1e-7) { return EResult::None; }
		const bool Wash = Kind==EAction::Wash;
		Kind = EAction::Idle;
		Left = 0.;
		if (Wash) { ++Rinses; return EResult::Washed; }
		++Breaks;
		return EResult::Rested;
	}

	bool Active() const { return Kind!=EAction::Idle; }
	EAction Action() const { return Kind; }
	double Remaining() const { return Left; }
	bool TapAt(int Address, int Number) const
	{
		return Kind==EAction::Wash && Address==Plot && Number==Suite;
	}
	unsigned Rested() const { return Breaks; }
	unsigned Washed() const { return Rinses; }

private:
	unsigned Serial = 0;
	int Plot = 0;
	int Suite = 0;
	double Left = 0.;
	EAction Kind = EAction::Idle;
	unsigned Breaks = 0;
	unsigned Rinses = 0;
};

