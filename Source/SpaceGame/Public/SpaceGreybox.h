#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceShip.h"
#include "SpaceGreybox.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;

/**
 * A stand-in port for one of the galaxy's places, until it is given art of its own: a landing pad with a few blocks of
 * buildings round it and a beacon, on the ground of the body it stands on, or (a station) on the deck of a great block
 * in orbit. Its pad is known to the ship like any other, so she can be landed on it and is in port there; its dock master
 * stands by the pad and keeps the place's services (market, work, shipyard, crew), as anywhere.
 */
UCLASS()
class SPACEGAME_API ASpaceGreybox : public AActor
{
	GENERATED_BODY()

public:
	ASpaceGreybox();

	/** Builds it: the place it stands for (the world's id), its name, where the pad's middle is, which way is up and which ahead. */
	void Build(int32 InPlace, const FString& InName, const FVector& PadCm, const FVector& Up, const FVector& Ahead, bool bStation, uint32 Seed);
	const TArray<ASpaceShip::FPad>& Pads() const { return PadList; }
	int32 Place() const { return PlaceId; }
	/** Where a ship arriving by jump comes out for it, and what it faces (stations only). */
	FVector ApproachCm() const { return Approach; }
	/** Its way in on foot (beyond the end of its front ramp), and spots on the pad where its watch stands to. */
	FVector Gate() const { return GateCm; }
	const TArray<FVector>& WatchSpots() const { return Spots; }
	bool IsStation() const { return bIsStation; }
	/** The body it stands on (or goes round, a station). */
	class APlanetActor* Body() const;
	void SetBody(class APlanetActor* InBody);
	FVector UpVector() const { return UpDir; }
	/** Those standing at it (taken down with it). */
	TArray<TObjectPtr<class ASpaceNpc>> People;

	virtual void Destroyed() override;

private:
	UStaticMeshComponent* Block(const FVector& LocalCm, const FVector& SizeCm, const FLinearColor& Tint, const FRotator& Turn = FRotator::ZeroRotator);

	UPROPERTY()
	TObjectPtr<USceneComponent> Frame;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Blocks;
	UPROPERTY()
	TObjectPtr<UPointLightComponent> Beacon;
	TArray<ASpaceShip::FPad> PadList;
	int32 PlaceId = -1;
	FVector Approach = FVector::ZeroVector;
	FVector GateCm = FVector::ZeroVector;
	FVector UpDir = FVector::UpVector;
	TArray<FVector> Spots;
	bool bIsStation = false;
	TWeakObjectPtr<class APlanetActor> OnBody;
};
