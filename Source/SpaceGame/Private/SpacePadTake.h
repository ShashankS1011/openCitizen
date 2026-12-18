#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class ASpaceSite;

// Raw virtual thumbstick and button samples only. There are no scripted
// row selections, transactions, teleports during the take or speech calls.
struct FSpacePadTake
{
	static bool IsScenario(int32 Id) { return Id == 322 || Id == 323; }
	bool Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& Stand, FVector& Facing);
	void Step(ASpaceGameMode& Game, ASpaceCharacter& Walker, double Dt, const FString& Folder);
	bool Done() const;
	bool Report(FString& Note) const;

private:
	enum class EVisit : uint8
	{
		Approach, Greet, Accent, Replay, Follow, Read, Older, Newer, Return,
		Goodbye, Release, Again, Welcome, Service, Market, Jobs, Complete
	};

	TWeakObjectPtr<ASpaceNpc> Resident;
	EVisit Visit = EVisit::Approach;
	int32 Stage = 0, Steps = 0, Exchanges = 0;
	double Since = 0., NextPress = 0., Travel = 0., PriorVoice = 0.;
	FVector Start = FVector::ZeroVector;
	FString Greeting, Story, FollowUp, Reason;
	bool bMoved = false, bReplayed = false, bRead = false, bLeft = false, bTabs = false;
	bool bCaptured = false;
};
