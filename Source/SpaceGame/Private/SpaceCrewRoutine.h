#pragma once

#include "SpaceCrewCallouts.h"
#include "SpaceCrewTalk.h"
#include "SpaceSite.h"

class ASpaceShip;

/** A quiet watch aboard: whose turn it is to go round the machinery, and where they have got to. */
struct FSpaceCrewWatch
{
	/** Gives rounds to those with nothing but their station to mind. Anything else they have been given stands. */
	void Plan(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Standing, const ASpaceNpc* Helmsman,
		TMap<ASpaceNpc*, ASpaceNpc::FDuty>& Given, bool bQuiet);
	FSpaceCrewTalk Talk;
	FSpaceCrewCallouts Calls;
	/** Whether she has a seat within reach of that point, for someone who has been told to sit there. */
	static bool RealSeat(const struct FSpaceShipClass& Kind, const FVector& SeatM);

private:
	struct FRound
	{
		ASpaceNpc::FDuty Duty;
		ASpaceNpc::FDuty Home;       // where they keep their watch between rounds
		bool bSettled = false;
		double Next = 0., Until = 0.;
		int32 Bay = INDEX_NONE;
		bool bOut = false;
	};
	bool Settle(const ASpaceShip& Ship, const ASpaceNpc& Who, const TArray<ASpaceNpc*>& Standing, FRound& Round) const;
	TMap<FString, FRound> Rounds;
};
