#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;
struct FSpaceFreightExchange;

struct FSpaceFreightTake
{
	static bool IsScenario(int32 Number) { return Number == 150 || Number == 151; }
	bool Begin(int32 Number, ASpaceSite& Site, FVector& Floor, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Folder, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;

private:
	struct FStep
	{
		FVector Destination;
		int32 Panel;
		bool bWrong;
		bool bRepeat;
	};
	const FSpaceFreightExchange* Service() const;
	TWeakObjectPtr<ASpaceSite> Port;
	TArray<FStep> Journey;
	FVector FinalView = FVector::ForwardVector;
	TArray<FVector> Moored;
	double Displacement[3] = {};
	double MinDeck = 1.;
	double MaxDrop = .0;
	double MaxHeight = .0;
	double Time = .0;
	double Dwell = .0;
	double SincePress = -1.;
	int32 Leg = 0;
	int32 Stage = 0;
	int32 StartingCredits = 0;
	int32 StartingReceipts = 0;
	int32 Seals = 0;
	int32 BadFeet = 0;
	bool bClocked = false;
	bool bRejected = false;
	bool bConfirmed = false;
	bool bDuplicateBlocked = false;
	bool bFailed = false;
};
