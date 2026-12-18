#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;
class ASpaceGameMode;
class ASpaceNpc;
class ACameraActor;

struct FSpaceFieldTake
{
	static bool IsScenario(int32 Id) { return (Id >= 152 && Id <= 155) || (Id >= 276 && Id <= 279); }
	void Begin(ASpaceGameMode& Realm, ASpaceCharacter& Walker, int32 Id);
	void Tick(ASpaceGameMode& Realm, ASpaceCharacter& Walker, ASpaceSite& Site, ACameraActor& Camera,
		bool& External, const FString& Folder, double Dt);
	bool Done() const { return bFinished || !Failure.IsEmpty(); }
	bool Report(FString& Note) const;

private:
	void MeasureGrip(const ASpaceCharacter& Walker);
	void CheckScanner(ASpaceCharacter& Walker, ACameraActor& Camera, bool& External, const FString& Folder, double Dt);
	double WorstWrist = 0.;
	double WorstThumb = 0.;
	int32 Visible = 0, KeyFrames = 0, DialFrames = 0;
	bool High = false, Low = false, Lowering = false, Holstered = false, Reopened = false;
	TWeakObjectPtr<ASpaceNpc> Clerk;
	int32 Case = 0;
	int32 Step = 0;
	int32 Before = 0;
	int32 Logged = 0;
	int32 Credit = 0;
	int32 Due = 0;
	double Clock = 0.;
	double WorstGrip = 0.;
	double WorstView = 0.;
	int32 Samples = 0;
	bool bFinished = false;
	bool bSaved = false;
	bool bChecked = false;
	bool bTaken = false;
	FString Failure;
	FString Subject;
};
