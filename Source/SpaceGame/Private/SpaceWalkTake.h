#pragma once

#include "CoreMinimal.h"

class ASpaceGameMode;
class ASpaceSite;
class ASpaceCharacter;
class ASpaceNpc;

/** Follow an ordinary local, deliberately hang back at the first turn,
 * then meet the destination and check the guide gets back to work. */
struct FSpaceWalkTake
{
	static bool IsScenario(int32 Id) { return (Id >= 186 && Id <= 189) || Id == 192; }
	bool Begin(ASpaceGameMode& Realm, ASpaceSite& Site, FVector& At, FVector& Forward, bool bMakeCall);
	void Visit(ASpaceGameMode& Realm, ASpaceCharacter& Guest, const FString& Folder, int32 Id, double Dt);
	bool Done() const { return Step == EStep::Home || !Error.IsEmpty(); }
	bool Report(FString& Note) const;
private:
	enum class EStep : uint8 { Meet, Ask, Choose, Invite, Wait, Follow, Hello, Listen, Return,
		Book, Connect, Check, Find, Request, Await, ComeIn, Reunion, Farewell, Home };
	EStep Step = EStep::Meet;
	TWeakObjectPtr<ASpaceNpc> Guide;
	TWeakObjectPtr<ASpaceNpc> Contact;
	FVector Prior = FVector::ZeroVector;
	FVector Start = FVector::ZeroVector;
	FVector Stop = FVector::ZeroVector;
	FVector LastPlayer = FVector::ZeroVector;
	FString Error;
	double Time = 0., Wait = 0., RoundTrip = 0., MaxStep = 0., PlayerStep = 0.;
	double EndGap = 0., Turn = 0., PeakJaw = 0., Drift = 0., PlayerTravel = 0.;
	bool bLastExchange = false, bPickedUp = false, bFirstMeeting = false;
	bool bCall = false, bExchanged = false, bRemembered = false, bAnswered = false, bRoute = false;
	bool bArrived = false, bGreeted = false, bSignal = false;
	double VisitTravel = 0., VisitGap = 0.;
	bool bResumed = false, bVoice = false, bHere = false, bWelcomed = false, bSaved = false;
};
