#pragma once

#include "SpaceSite.h"
#include "SpaceGuestStay.h"

class ASpaceGameMode;
class UPointLightComponent;

// Per-site adapter for the optional Meridian guest houses. Geometry and
// schedules use the site's mirrored metric frame, not global east and north.
class FSpaceTernHouse
{
public:
	using FDoc = TSharedPtr<FJsonObject>;
	using FDoor = ASpaceSite::FSiteSlidingDoorRuntime;
	enum class ETask : int32 { None, Desk, Case, Lab, Album, TideTables, Lookout, Orrery, Room, Luggage, Basin, Folio };
	enum class EPost { Other, Clerk, Kitchen, Photographer, Librarian };
	struct FMark
	{
		int32 Address = 0;
		ETask Task = ETask::None;
	};
	struct FBranch
	{
		int32 Address = 0;
		FVector Anchor = FVector::ZeroVector;
		double Yaw = 0.;
		FString District;
		FVector InSite(FVector P) const;
		FVector FromSite(FVector P) const;
	};
	static TSharedPtr<FSpaceTernHouse> Apply(const FString& Name, const FString& Directory,
		const FDoc& Report, int32 ConcordCount);
	void Furnish(FSpaceCityInteriorManifest& City);
	void Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Building, double LampScale,
		TArray<TWeakObjectPtr<USceneComponent>>& Components);
	void Tick(ASpaceSite& Site, TArray<FDoor>& Doors);
	void Assign(FDoor& Door) const;
	FString Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Request(ASpaceSite& Site, const ASpaceCharacter& By) const;
	FMark Target(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	int32 AtDesk(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Inside(const ASpaceSite& Site, const ASpaceCharacter& By, int32 Plot, int32 Room) const;
	EPost Job(const ASpaceSite& Site, FVector PostWorldCm, int32* OutDesk = nullptr) const;
	// Public transit strips accept through journeys, but never a table
	// break or a standing conversation in the centre of a stair.
	bool Passage(const ASpaceSite& Site,FVector FootCm,bool bTreads=false) const;
	bool LeavePassage(const ASpaceSite& Site,FVector FootCm,TArray<FVector>& Path) const;
	bool AllowsPause(const ASpaceSite& Site,FVector FromCm,FVector AtCm) const;
	FVector GiveWay(const ASpaceSite& Site,FVector FootCm,FVector GapCm,FVector Direction,double Input,double Dt) const;
	int32 AddedResidents = 0;
	static bool IsInteriorMesh(const FString& Object);
	static FVector StudyAim(int32 Plot, int32 Room);
	struct FStudy
	{
		int32 Address = 0;
		int32 Room = 0;
		double Metres = 0.;
		FString Hint;
	};
	FStudy NearestStudy(int32 From, FSpaceGuestStay::EStudy Study) const;
	ASpaceNpc* DeskClerk(const ASpaceSite& Site, int32 Address) const;
	int32 DisplayedStamps(int32 Plot) const;
	static bool IsFitted(const FSpaceCityBuildingInterior& Bldg) { return Bldg.ShellPartId == TEXT("th01_house"); }
	const FBranch* Find(int32 Address) const { return Branches.Find(Address); }

private:
	TMap<int32,FBranch> Branches;
	struct FRoom { int32 Plot = 0; int32 Number = 0; };
	TMap<FString,FRoom> Owners;
	TArray<FSpaceCityBuildingInterior> Interiors;
	struct FLamp
	{
		FVector Position;
		FLinearColor Tint;
		float Lumens, Radius, Source;
	};
	TArray<FLamp> Fixtures;
	enum class EDisplay { Plate, Print, Hour, Minute, Water, Stamp, Prize };
	struct FDisplay
	{
		int32 Plot;
		int32 Room;
		EDisplay Kind;
		TWeakObjectPtr<UStaticMeshComponent> Item;
	};
	TArray<FDisplay> Displays;
	unsigned VisibleRevision = ~0u;
	int32 ClockMinute = -1;
	bool bWaterRunning = false;
	const FBranch* Near(FVector LocationM) const;
	bool Validate(const FDoc& Plan);
};

