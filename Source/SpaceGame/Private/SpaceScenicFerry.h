#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceSite;
class FJsonObject;
class FJsonValue;
class USceneComponent;
class UStaticMeshComponent;
class UTextRenderComponent;

/**
 * Physical two-stop launch at Crown Quay. Routes stay relative to the site
 * so origin shifts and the rotating planet move both vessel and harbour.
 * The passenger keeps control of their own feet, body and camera.
 */
struct FSpaceScenicFerry
{
	static TSharedPtr<FSpaceScenicFerry> Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& HighLine);
	void Shutdown();
	void Tick(ASpaceSite& Site, float DeltaSeconds);
	FString Prompt(const ASpaceCharacter& By) const;
	bool Request(const ASpaceCharacter& By);

	// Read-only frames for the boarding and camera-continuity checks.
	bool OpenAt(int32 Stop) const;
	bool UnderWay() const;
	FTransform LandingFrame(int32 Stop) const;
	FTransform CabinFrame() const;
	double SailingTime(int32 Stop) const;
	double DoorOpening() const { return Aperture; }
	double SailingClock() const { return Clock; }
	int32 AtStop() const { return Dock; }

private:
	enum class EPhase : uint8 { Boarding, Closing, Locked, Sailing, Arriving, Opening };
	struct FSample
	{
		FVector PositionM = FVector::ZeroVector;
		double YawDeg = 0.;
		bool Read(const TSharedPtr<FJsonValue>& Value);
		FTransform Transform() const;
	};
	bool Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Service);
	bool Read(const TSharedPtr<FJsonObject>& Service);
	void UpdateGates();
	void UpdateDisplays();
	void Sail(const ASpaceSite& Site, TArrayView<ASpaceCharacter*> OnBoard);
	void Enter(EPhase Next);
	int32 Panel(const ASpaceCharacter& By) const;
	FTransform Hull(double Time) const;
	FTransform DeckFrame(const USceneComponent* Parent) const;

	TArray<FSample> Tracks[2];
	FSample Origin;
	TArray<FSample> Seats;
	TArray<TWeakObjectPtr<USceneComponent>> Parts;
	TWeakObjectPtr<UStaticMeshComponent> Piers[2];
	TWeakObjectPtr<UStaticMeshComponent> Launch;
	TWeakObjectPtr<UStaticMeshComponent> Gates[3][2];
	TWeakObjectPtr<UTextRenderComponent> Boards[3];
	FString Last[3];

	double Interval = 0.;
	double Freeboard = 0.;
	double ClosedX = 0.;
	double OpenX = 0.;
	double GateY = 0.;
	double DoorY = 0.;
	double Aperture = 1.;
	double Clock = 0.;
	double Poll = 0.;
	double DepartIn = -1.;
	int32 Dock = 0;
	EPhase Phase = EPhase::Boarding;
	bool bWasInside = false;
	bool bCalled = false;
	bool bThreshold = false;
};
