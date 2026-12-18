#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;

// QA only. Replay these garment joints on the actual source cloth in
// Tools/qa/garment_shell.py. Does not make the cooked meshes CPU-readable.
struct FSpaceArmReview
{
	static bool Enabled();
	void Measure(int32 Id,double Time,double Dt,const USkeletalMeshComponent* Body);
	void Save(int32 Id,const FString& Folder);

private:
	FString Csv;
	int32 Stage = INDEX_NONE;
	int32 Samples = 0;
	double MinSpan = 1.e6;
	double MaxSpan = 0.;
	double MaxDrift = 0.;
};
