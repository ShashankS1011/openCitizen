#pragma once

#include "CoreMinimal.h"
#include "SpaceQuarterActivity.h"

class ASpaceSite;
class ASpaceNpc;
class FJsonObject;
class FJsonValue;

// The signed pedestrian network refers back to the same polylines used for
// the level-three collision survey. Coordinates stay in site metres. BuildNav
// converts them on each population pass, like the existing street walks.
struct FSpaceQuarterWalks
{
	static TSharedPtr<FSpaceQuarterWalks> Read(const TSharedPtr<FJsonObject>& Plan);
	TArray<FVector> Points;
	TArray<FIntPoint> Edges;
	FSpaceQuarterActivity Activity;
	TArray<int32> Portals;
	TArray<int32> Doors;
	TArray<int32> Upper;
	int32 Connected = 0, Reached = 0, UpperReached = 0;
	bool bThrough = false;

	// Optional QA from the live berth, separate from contacts with any
	// existing street. Stored in site metres so origin shifts are harmless.
	struct FArrival
	{
		TArray<FVector> Path;
		int32 Starts = 0, Doors = 0, Portals = 0;
		double DistanceM = 0.;
	};
	static void RecordArrival(ASpaceSite& Site, const FVector& FloorCm);
	FArrival Arrival;

	// Old staff routes can use a different grade without changing the assigned
	// staff, original spawn sampler, saved spot IDs or passage classification.
	void Bind(const ASpaceSite& Site, const TSharedPtr<FJsonValue>& Path, bool bClosed,
		const TArray<FVector>& Positions, int32 Index, bool bPassage);
	const TArray<FVector>* Approach(int32 Index, bool bPassage) const;
	int32 Fitted() const { return Streets.Num() + Passages.Num(); }
	int32 Requested() const { return Grades.Num(); }
	void Open(uint32 Seed);
	void UpdateVisitors(ASpaceSite& Site);
	bool NextVisit(ASpaceNpc& Person) const;
	int32 VisitorsNear(const FVector& Eye, double RangeCm, int32& Moving, int32& Dressed) const;
	int32 ShortWalks() const { return Trips.Num(); }

private:
	bool ReadVisits(const TSharedPtr<FJsonObject>& Network);
	// Each itinerary is bidirectional. A trip identifies a sequence of
	// existing vertices, never a separate set of foot positions.
	struct FTrip
	{
		TArray<int32> Nodes;
		FVector StartM;
		int32 Leg = 0;
	};
	TArray<FTrip> Trips;
	TMap<int32,TArray<int32>> Departures;
	TMap<FIntPoint,TArray<int32>> ByCell;
	TSet<int32> Market;
	TArray<TWeakObjectPtr<ASpaceNpc>> Visitors;
	TMap<int32,FVector> PreviousFeet;
	TSet<int32> Walking;
	TSet<int32> Retired;
	TOptional<FVector> LastEye;
	uint32 StreetSeed = 0;
	bool bOpen = false;
	struct FGrade
	{
		bool bClosed = false;
		TArray<FVector> Original, Tested;
	};
	TMultiMap<FString, FGrade> Grades;
	TMap<int32, TArray<FVector>> Streets, Passages;
};
