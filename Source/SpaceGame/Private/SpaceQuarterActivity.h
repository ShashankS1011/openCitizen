#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class FJsonValue;

// Site metres throughout. The same stable venue/slot address can be used for
// a reservation even after origin rebasing. Walk and node indices belong to
// this build only. No people, routes or furniture are spawned by this index.
struct FSpaceQuarterActivity
{
	enum class EUse : uint8 { Seat, Stand, Customer, Queue, Staff };

	struct FSlot
	{
		EUse Use = EUse::Stand;
		FVector Point = FVector::ZeroVector;
		FVector Approach = FVector::ZeroVector;
		FVector Facing = FVector::ForwardVector;
		double SeatHeight = 0.;
		// Only set for an actual graph node at this slot's own approach.
		// A service counter can separate it from the public meeting point.
		int32 ApproachNode = INDEX_NONE;
	};
	struct FPlace
	{
		FString Id, Kind, District, Trade;
		int32 Block = INDEX_NONE, Walk = INDEX_NONE, MeetingNode = INDEX_NONE;
		double Wealth = 0., Seediness = 0., Day = 0., Night = 0.;
		TArray<FSlot> Slots;
	};

	bool Read(const TSharedPtr<FJsonObject>& Plan, const TArray<TSharedPtr<FJsonValue>>& Walks,
		const TArray<FVector>& Points);
	// Place indices nearest first. Tests the actual slot coordinates in 3D,
	// including on a cell boundary or when a balcony is above another shop.
	void Nearby(const FVector& AtM, double RadiusM, TArray<int32>& Out) const;
	const TArray<FPlace>& Places() const { return Venues; }
	int32 SlotCount() const { return Count; }
	const FPlace* Find(const FString& Id) const;

private:
	TArray<FPlace> Venues;
	TMap<FString,int32> ByName;
	TMap<FIntPoint,TArray<int32>> Cells;
	int32 Count = 0;
};
