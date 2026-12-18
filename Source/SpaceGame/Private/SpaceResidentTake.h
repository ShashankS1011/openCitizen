#pragma once

#include "CoreMinimal.h"
#include "SpaceStreetRhythm.h"

class ASpaceCharacter;
class ASpaceNpc;
class ASpaceSite;
class ACameraActor;
class APlanetActor;

/** Staged walks and dialogue on live walkable surfaces. The cast are
 * transient actors. No resident, schedule or saved story is repositioned. */
struct FSpaceResidentTake
{
	static bool IsScenario(int32 Id) { return (Id>=308 && Id<=313) || Id==320 || Id==321; }
	bool Begin(int32 Id, ASpaceSite* Site, APlanetActor& Planet, FVector& Observer, FVector& Heading);
	void Step(ASpaceCharacter& Walker, ACameraActor& Camera, const FString& Folder, double Dt, bool Record);
	bool Done() const { return Finished || !Failure.IsEmpty(); }
	bool Report(const FString& Folder, FString& Note) const;
	ASpaceNpc* Subject() const;
	void End();

private:
	struct FTrack
	{
		TWeakObjectPtr<ASpaceNpc> Actor;
		FString Csv;
		int32 Samples=0, BaseFrames=0, ProfileFrames=0, FloorHits=0, SightFixes=0;
		double Rise=0., Distance=0., Jaw=0., Balance=0., Turn=0., Look=0., Glance=0., Residual=0.;
		double Bank=0., Twist=0., Preview=0., Checked=0., Gap=0., Travel=0.;
		bool Arrived=false;
		bool Timed=false, Seen=false, Released=false, Eyes=false, Mouth=false, Placed=false;
	};
	FTrack Track[2];
	FTransform Base=FTransform::Identity;
	SpaceStreet::FTurn Exchange;
	FString Failure;
	double Duration=0., Ready=0., Range=0., Speed=0., Stop=-1., VoiceEnd=-1., Slope=0.;
	double Closest=1.e8;
	int32 Stage=0, Count=0;
	bool Finished=false, Stills=false, Captured=false;
	void Sample(FTrack& Result, ASpaceNpc& Resident, const ASpaceCharacter& Walker, double Dt);
	void RoundCorner(double Dt);
	void Compose(ACameraActor& Camera, ASpaceCharacter& Walker, ASpaceNpc& Resident, double Dt) const;
};
