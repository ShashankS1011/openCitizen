#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;

/** Live walking tests for the quay bridges and both directions of the launch.
 *  The only placement is the first point of the take. */
struct FSpaceFerryTake
{
	static bool IsScenario(int32 Id) { return Id >= 128 && Id <= 132; }
	bool Begin(int32 Scenario, ASpaceSite& Town, FVector& Start, FVector& Facing, FString& Note);
	void Walk(ASpaceCharacter& Walker, const FString& Shots, double Dt);
	bool Finished() const { return Settled > 2.1; }
	bool Finish(ASpaceCharacter& Walker, FString& Note) const;

private:
	TWeakObjectPtr<ASpaceSite> Site;
	TArray<FVector> Way;
	FVector FinalLook = FVector::ZeroVector;
	FVector LastLook = FVector::ZeroVector;
	FVector StartFoot = FVector::ZeroVector;
	double Elapsed = 0.;
	double Settled = 0.;
	double Hold = 0.;
	double Riding = 0.;
	double WorstSlip = 0.;
	double MinFoot = 1.e6;
	double MaxFoot = -1.e6;
	double JumpHeight = 0.;
	double HeadSwing = 0.;
	double MinHorizon = 1.;
	double PrevYaw = 0.;
	double Course = 0.;
	int32 Id = 0;
	int32 Leg = 1;
	int32 From = 0;
	bool bRide = false;
	bool bUnsafe = false;
	bool bJump = false;
	bool bPrompt = false;
	bool bMoved = false;
	bool bGateShot = false;
	bool bViewShot = false;
	bool bTurnShot = false;
};
