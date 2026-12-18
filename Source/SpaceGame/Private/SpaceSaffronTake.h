#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceNpc;
class ASpaceSite;

// Routes under player movement, looking and interaction. Only the first
// mark is placed. The tea race uses the same departure and pickup as play.
struct FSpaceSaffronTake
{
	static bool IsScenario(int32 Id) { return (Id >= 162 && Id <= 169) || (Id >= 174 && Id <= 176); }
	static bool Conversation(int32 Id) { return Id == 162 || Id == 163 || Id == 164 || Id == 167 || Id == 168 || Id == 174 || Id == 175 || Id == 177 || (Id >= 178 && Id <= 181); }
	static const TCHAR* Story(int32 Id);
	static const TCHAR* Service(int32 Id);

	bool Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;
	const ASpaceNpc* Serving() const;
	bool Finished() const { return !Path.IsEmpty() && Leg == Path.Num(); }

private:
	enum class EAction { Foot, Fare, Card, Plate, Tea, Balcony };
	struct FMark
	{
		FVector At = FVector::ZeroVector;
		FVector Face = FVector::ZeroVector;
		FString Photo;
		double Hold = 0.;
		EAction Action = EAction::Foot;
	};
	struct FVisitor
	{
		TWeakObjectPtr<ASpaceNpc> Local;
		FVector First;
		double MaxTravelCm = 0.;
	};
	TArray<FVisitor> Strollers;
	TArray<FMark> Path;
	TWeakObjectPtr<ASpaceSite> Station;
	TWeakObjectPtr<ASpaceNpc> Clerk;
	FVector Up = FVector::ZeroVector;
	FVector Last = FVector::ZeroVector;
	FVector Post = FVector::ZeroVector;
	int32 Id = INDEX_NONE;
	int32 Leg = 0;
	int32 PhotoLeg = INDEX_NONE;
	int32 Gates = 0;
	int64 Balance = 0;
	double Dwell = 0.;
	double Travel = 0.;
	double WorstFloor = 0.;
	int32 WorstLeg = INDEX_NONE;
	double GateError = -1.;
	double UntilNextSample = 0.;
	bool bArrived = false;
	bool bTicket = false;
	bool bStarted = false;
	bool bOrdered = false;
	bool bBalcony = false;
	bool bFinishDrink = false;
	bool bDrinkReset = false;
};
