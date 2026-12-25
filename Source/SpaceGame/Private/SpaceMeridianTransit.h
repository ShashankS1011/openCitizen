#pragma once

#include "CoreMinimal.h"

class APlanetActor;
class ASpaceCharacter;
class ASpaceSite;
class FJsonObject;
class UInstancedStaticMeshComponent;
struct FSpaceScenicFerry;
struct FSpaceStreetcar;

/** Optional rail, water and air traffic plus fare-reader journeys for Meridian NEXT.
 *  Distances within the timetable use metres, in the site's local frame. */
struct FSpaceMeridianTransit
{
	static TSharedPtr<FSpaceMeridianTransit> Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Report);
	void Shutdown();
	void Tick(ASpaceSite& Site, APlanetActor* Planet, float DeltaSeconds);
	FString Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Depart(const ASpaceSite& Site, ASpaceCharacter& By);
	bool UsesTicketKioskAt(const FVector& BaseM) const;
	bool HasTransfer(const FVector& ReaderM, const FVector& DestinationM) const;
	void CancelJourney();
	const FSpaceScenicFerry* ScenicFerry() const { return TideLine.Get(); }
	FSpaceStreetcar* Streetcars() const { return QuayLoop.Get(); }

private:
	struct FLine
	{
		TArray<FVector> TrackM;
		TArray<double> DistanceM;
		TArray<FVector> Motion;
		TArray<double> Times;
		int32 Pairs = 0;
		bool bLoop = false;
		bool ReadTrack(const FJsonObject& Source);
		bool Read(const FJsonObject& Source);
		FVector Sample(double S) const;
		double Progress(double Phase) const;
		FTransform Car(double S, double Lane, bool bReverse) const;
	};

	struct FSailing
	{
		FLine Course;
		double Speed = 0.;
		double Phase = 0.;
		int32 Count = 0;
		bool bAir = false;
		bool Read(const FJsonObject& Source);
		FTransform Vehicle(int32 Index, double Clock) const;
	};

	struct FFleet
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Vehicles;
		TArray<FSailing> Sailings;
		void Animate(double Clock) const;
	};

	struct FGate
	{
		FVector ReaderM;
		FVector ReaderNormal=FVector::ZeroVector;
		FVector DestinationM;
		FVector Heading;
		FString Label;
	};

	int32 FindGate(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	void TryGate(const ASpaceSite& Site, const APlanetActor* Planet, float DeltaSeconds);
	bool Arrive(ASpaceSite& Site, APlanetActor& Planet, ASpaceCharacter& By, const FGate& Gate);
	void Animate();

	TSharedPtr<FSpaceScenicFerry> TideLine;
	TSharedPtr<FSpaceStreetcar> QuayLoop;
	TArray<FLine> Lines;
	TArray<FFleet> Fleets;
	TArray<FGate> Gates;
	TWeakObjectPtr<UInstancedStaticMeshComponent> Cabs;
	TWeakObjectPtr<UInstancedStaticMeshComponent> Coaches;
	TWeakObjectPtr<ASpaceCharacter> Passenger;
	int32 Pending = INDEX_NONE;
	double DepartIn = 0.;
	double Elapsed = 0.;
};
