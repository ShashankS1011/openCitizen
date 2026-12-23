#pragma once

#include "CoreMinimal.h"
#include "SpaceCrewCalls.h"

class ASpaceNpc;
class ASpaceShip;

/**
 * The ship's company over the intercom while she is in a fight (SpaceCrewCalls.h decides, SpaceCrewCallLines.h has
 * the words). What they say goes out by ASpaceGameMode::CrewCalls, with everything else that is called aboard.
 */
struct FSpaceCrewCallouts
{
	/** Each frame that nobody else is speaking. True when somebody has something to say: From and Words. */
	bool Step(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Company, double Dt);
	static FString Phrase(const SpaceCrewCalls::FCall& Call);
	FString From, Words;

private:
	SpaceCrewCalls::FCrew Crew;
};
