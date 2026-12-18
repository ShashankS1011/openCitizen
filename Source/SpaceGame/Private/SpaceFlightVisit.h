#pragma once

#include "CoreMinimal.h"

class ASpaceGameMode;
class ASpaceSite;
class ASpaceNpc;
class ASpaceCharacter;
class ASpaceShip;
class ACameraActor;

// A real menu invitation, escorted boarding, pilot view and return.
// The fixture starts with a saved contact. #192 exercises getting the number.
struct FSpaceFlightVisit
{
	static bool IsCase(int32 Id) { return Id == 216 || Id == 217 || Id == 218 || Id == 284 || Id == 285; }
	void Begin(ASpaceShip& Craft);
	void Step(ASpaceGameMode& Game, ASpaceSite& Place, ASpaceCharacter& Host,
		ASpaceShip& Craft, ACameraActor& Camera, bool& bObserve, int32 Id, const FString& Folder, double Dt);
	// Use the event clock for walks of variable duration. Before the trigger
	// give the recorder a time safely outside its requested window.
	double ClipTime(double NormalTime) const;
	bool Done() const { return Phase == EPhase::Complete || !Failure.IsEmpty(); }
	bool Result(FString& Note,int32 Id) const;
private:
	enum class EPhase : uint8 { Look, Ring, Offer, Wait, Answer, Ramp, Chair, Taxi, Up, Brake, Land, Leave, Back, Complete, ShowPrint };
	EPhase Phase = EPhase::Look;
	TWeakObjectPtr<ASpaceNpc> Friend;
	FString Failure;
	FVector Last = FVector::ZeroVector, Start = FVector::ZeroVector;
	double Time = 0., Total = 0., Travel = 0., Jump = 0., Lift = 0., Alone = 0.;
	double Glance = 0., Wave = -1000., Jaw = 0., HipError = 0., ReturnGap = 0., FacePeriod = 0.;
	double PrintTime = -1.;
	int32 PrintBytes = 0;
	bool bAskedPrint = false, bExposed = false, bAlbum = false;
	double RampTime = -1., SeatTime = -1., BestTapCm = 1.e6, TapDepthCm = 0., PeakReach = 0., Meet = 0.;
	int32 LogMarks = 0, TouchFrames = 0;
	int32 HipFrames = 0, JumpPhase = 0;
	FVector HipVectorCm = FVector::ZeroVector;
	double HipFitCm = 0., JumpUpCm = 0., JumpPlanarCm = 0., JumpMs = 0.;
	double ArmToHandleCm = 1.e6;
	bool bAnswered = false, bAccepted = false, bSpoke = false, bSat = false, bLetGo = false;
	bool bInAisle = false, bLifted = false, bSaved = false, bRaised = false, bLogged = false;
	bool bCaught = false, bEntered = false, bAsked = false, bEyeline = false, bLanding = false;
	int32 OldRegard = 0, OldDay = INDEX_NONE;
};

