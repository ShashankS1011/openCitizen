#pragma once

#include "CoreMinimal.h"

class ASpaceShip;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;
struct FSpaceShipCourse;

// Optional world-space counterpart to the visor. The two surfaces have
// independent collision-free bounds, no ticking components and no shadows.
struct FSpaceCourseProjector
{
	static TSharedPtr<FSpaceCourseProjector> Create(ASpaceShip& Ship);
	~FSpaceCourseProjector();
	void Tick(FSpaceShipCourse& Run);

	bool Registered() const;
	bool Aligned(const FSpaceShipCourse& Run) const;
	int32 MeshUpdates() const { return Uploaded; }
	int32 PilotFrames() const { return Active; }
	double InitMs() const { return SpawnMs; }
	double MeanMs() const { return Count>0 ? TotalMs/Count : 0.; }
	double PeakMs() const { return SlowestMs; }

private:
	struct FSurface
	{
		TWeakObjectPtr<UProceduralMeshComponent> Solid;
		TWeakObjectPtr<UMaterialInstanceDynamic> Film;
		FLinearColor Tint = FLinearColor::Transparent;
		float Level = -1.f;
		bool Show(bool bShow);
		void Place(const FTransform& Pose, FLinearColor Ink, float Opacity);
	};

	FSurface Pilot;
	FSurface Lead;
	int32 Index = INDEX_NONE;
	int32 Uploaded = 0;
	int32 Active = 0;
	bool bMeasure = false;
	int32 Count = 0;
	double SpawnMs = 0.;
	double TotalMs = 0.;
	double SlowestMs = 0.;
};
