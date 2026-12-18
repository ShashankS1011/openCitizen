#pragma once

#include "CoreMinimal.h"

class ASpaceNpc;
class ASpaceCharacter;
class ASpaceSite;
class ASpaceGameMode;

struct FSpaceStreetTake
{
	static bool IsScenario(int32 Scenario) { return Scenario == 146 || Scenario == 147; }
	bool Begin(ASpaceGameMode& Realm, ASpaceSite& Place, int32 Scenario, FVector& Floor, FVector& Heading);
	void Visit(ASpaceGameMode& Realm, ASpaceCharacter& Guest, double Dt);
	bool Done() const { return Stage == 5 || !Error.IsEmpty(); }
	bool Report(ASpaceGameMode& Realm, FString& Note) const;

private:
	TWeakObjectPtr<ASpaceNpc> Pair[2];
	int32 Topic = INDEX_NONE;
	int32 Stage = 0;
	int32 Side = 0;
	int32 Choice = 0;
	int32 Turns = 0;
	int32 SavedRegard = 0;
	int32 NewRegard = 0;
	double Time = 0.;
	double FocusTime = 0.;
	double Mutual = 0.;
	float Jaw[2] = {0.f,0.f};
	FString Error;
	int32 Voiced = 0;
	bool bWaitForEnd = false;
};
