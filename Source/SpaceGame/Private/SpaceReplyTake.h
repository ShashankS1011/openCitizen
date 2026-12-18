#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class ASpaceSite;

/** In-world conversations through the regular story choices and repeat control.
 * Screen coordinates come from posed bones and the live first-person lens. */
struct FSpaceReplyTake
{
	static bool Hands(int32 Id) { return Id>=314 && Id<=319; }
	static bool IsScenario(int32 Id) { return (Id>=280 && Id<=283) || Hands(Id); }
	bool Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& At, FVector& Facing, ASpaceNpc* Bench=nullptr);
	void Greet(ASpaceCharacter& Walker, double Dt);
	void Step(ASpaceGameMode& Game, ASpaceCharacter& Walker, double Dt, const FString& Folder);
	bool Done() const { return Finished || !Reason.IsEmpty(); }
	bool Report(const FString& Folder, FString& Note) const;

private:
	void Play(ASpaceGameMode& Game, ASpaceCharacter& Walker, double Dt, const FString& Folder);
	bool UsedLeft=false, AtBench=false;
	int32 Reveals=0, Completed=0, LastRound=0, TheirShape=0, MyShape=0;
	int32 OldGames=0, OldRegard=0, Expected=0;
	double BothSec=0., Closest=1.e9, CountLead=0.;
	bool Stopped=false;
	TWeakObjectPtr<ASpaceNpc> Resident;
	int32 Stage=0, Turn=0, Samples=0, Raised=0, Visible=0;
	double Time=0., Since=0., Waiting=0., Listening=0., VisibleSec=0., PeakJaw=0., PeakBrow=0.;
	double Aiming=0., UsedAt=-1., Settled=0.;
	double Highest=1., EyeY=0., Travel=0., PeakJump=0.;
	FVector Wrist[2]{};
	FString Csv, Reason;
	bool SawSpeech=false, Timed=false, Direct=false, Gesture=false;
	bool FirstSide=false, Boundary=false, Choice=false, Captured=false, Finished=false;
};
