#pragma once

#include "CoreMinimal.h"

class ACameraActor;
class ASpaceCharacter;
class ASpaceSite;
class USpaceDiegeticScreenComponent;

struct FSpacePanelTake
{
	static bool IsScenario(int32 Id) { return Id==286 || Id==287; }
	bool Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& At, FVector& Heading);
	void Step(ASpaceCharacter& Walker, ACameraActor& Camera, bool& External, const FString& Folder, double Dt, bool Record);
	bool Done() const { return Finished || !Failure.IsEmpty(); }
	bool Report(FString& Note) const;

private:
	TWeakObjectPtr<USpaceDiegeticScreenComponent> Screen;
	FVector2D Aim = FVector2D::ZeroVector, Hit = FVector2D::ZeroVector;
	double Time=0., ClickedAt=-1., Closest=1000., Deepest=0., PeakReach=0., PeakSpeed=0.;
	int32 Stage=0, Frames=0;
	bool Active=false, Captured=false, Right=false, Finished=false;
	FVector Last = FVector::ZeroVector;
	FString Failure;
};
