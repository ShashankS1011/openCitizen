#pragma once

#include "CoreMinimal.h"

class ASpaceGameMode;
class ASpaceCharacter;
class ASpaceSite;
class ASpaceNpc;

// A take may place only its start. Key issue, room pressure tests, each
// stair, the plate handoff and the refund are regular game actions.
struct FSpaceTernTake
{
	static bool IsScenario(int32 Id) { return Id >= 200 && Id <= 207; }
	bool Begin(ASpaceGameMode& Game, int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceGameMode& Game, ASpaceCharacter& Walker, const FString& Directory, double Dt);
	bool Finish(ASpaceGameMode& Game, ASpaceCharacter& Walker, FString& Note) const;
	bool Finished() const { return !Error.IsEmpty() || (!Path.IsEmpty() && Leg == Path.Num()); }

private:
	enum class EAct
	{
		Walk, Check, Lease, Find, Return, East, Settle, Lock, Pass, Escape,
		Chart, Almanac, Telescope, Recover, Expose, Print, Wash, Rest, Pack, Folio
	};
	struct FMark
	{
		FVector At;
		FVector Face;
		FString Photo;
		double Hold;
		EAct Act;
		int32 Room;
	};
	TArray<FMark> Path;
	TWeakObjectPtr<ASpaceSite> Station;
	TWeakObjectPtr<ASpaceNpc> Clerk;
	FString Error;
	FVector Up = FVector::ZeroVector;
	FVector Last = FVector::ZeroVector;
	double Expected = 0.;
	double Travel = 0.;
	double Height = 0.;
	double WorstFloor = 0.;
	double WorstJump = 0.;
	double TreadError = 0.;
	double HighestPitch = 0.;
	double LowestPitch = 0.;
	double LongestIdle = 0.;
	double IdleTime = 0.;
	int32 TreadFrames = 0;
	double Clock = 0.;
	double Dwell = 0.;
	double Approach = 0.;
	double Pressure = 0.;
	int32 WorstLeg = 0;
	int32 Id = INDEX_NONE;
	int32 Leg = 0;
	int32 LastPhoto = -1;
	int32 Choice = 0;
	int32 Paid = 0;
	int32 Refunded = 0;
	int32 Read = 0;
	int32 Checked = 0;
	int32 Passed = 0;
	int32 Restored = 0;
	int32 Talk = 0;
	int64 Initial = 0;
	int32 SpareCount = 0;
	int32 Transfers = 0;
	int32 BeforeMarks = 0;
	bool bKept = false;
	bool bDirections = false;
	bool bMarked = false;
	bool bInspected = false;
	bool bAnswered = false;
	uint32 BeforeRest = 0;
	uint32 BeforeWash = 0;
	double BreakTime = 0.;
	bool bTapSeen = false;
	bool bConfirmed = false;
	bool bArrived = false;
	bool bUse = false;
	bool bFallback = false;
	void Next();
	void Photo(const FString& Directory, const FString& Label, bool bUI = false);
	void Visit(ASpaceGameMode& Game, const FString& Directory, double Dt);
	void Room(ASpaceGameMode& Game, const FString& Directory, double Dt);
};

