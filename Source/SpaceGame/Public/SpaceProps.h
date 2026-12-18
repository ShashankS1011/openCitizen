#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceInteract.h"
#include "SpaceItems.h"
#include "SpaceProps.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** Shapes and surfaces for things built from code instead of modelled. */
namespace SpaceBuild
{
	/** One of the engine's unit shapes ("Cube", "Cylinder", "Sphere", "Cone"), sized in centimetres, with its own surface. */
	UStaticMeshComponent* AddShape(AActor* Owner, USceneComponent* Parent, const TCHAR* Shape, const FVector& SizeCm,
		const FVector& LocationCm, const FRotator& Rotation, const FLinearColor& Color, float Metallic, float Roughness,
		const FLinearColor& Glow = FLinearColor::Black);
}

/**
 * Something loose in the world that falls toward the planet's centre: it can be shot, pushed,
 * picked up and thrown. The world's own gravity points one way only, so each of these pulls
 * itself toward the origin, where the planet's centre is.
 */
UCLASS()
class SPACEGAME_API ASpaceCrate : public AActor, public ISpaceInteractable
{
	GENERATED_BODY()

public:
	ASpaceCrate();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UStaticMeshComponent* Body() const { return Box; }
	bool IsPortableKit() const { return Kit != nullptr; }

	/** While carried it does not fall or collide. */
	void SetCarried(bool bCarried);

	virtual FString InteractPrompt(const ASpaceCharacter& By) const override;
	virtual void Interact(ASpaceCharacter& By) override;

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Box;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Kit;

	bool bIsCarried = false;
};

/** A lamp on a post that anyone can switch on and off. */
UCLASS()
class SPACEGAME_API ASpaceBeacon : public AActor, public ISpaceInteractable
{
	GENERATED_BODY()

public:
	ASpaceBeacon();

	void Toggle();
	bool IsOn() const { return bOn; }

	virtual FString InteractPrompt(const ASpaceCharacter& By) const override;
	virtual void Interact(ASpaceCharacter& By) override;

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Lamp;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> Light;

	bool bOn = false;
};

/**
 * Something that holds things: a strongbox that stays where it stands, or a bundle of things
 * put down, which is gone once it has been emptied. Opening one puts its contents beside the
 * pack's, to pass to and fro.
 */
UCLASS()
class SPACEGAME_API ASpaceStore : public AActor, public ISpaceInteractable
{
	GENERATED_BODY()

public:
	ASpaceStore();
	virtual void Tick(float DeltaSeconds) override;

	/** Builds it: a strongbox with a band of its owners' colour, or (bBundle) a small pack on the ground. */
	void Fit(bool bBundle, const FString& Title, const FLinearColor& Band);
	FSpaceInventory& Things() { return Held; }
	bool IsBundle() const { return bIsBundle; }

	virtual FString InteractPrompt(const ASpaceCharacter& By) const override;
	virtual void Interact(ASpaceCharacter& By) override;

private:
	FSpaceInventory Held;
	bool bIsBundle = false;
	bool bFitted = false;
	double EmptyFor = 0.0;
};

/**
 * Lumenite standing out of the ground of a burnt world: a clump of crystal that glows faintly.
 * It can be cut by hand with a multi-tool, a few shards at a go, until there is none left.
 */
UCLASS()
class SPACEGAME_API ASpaceOutcrop : public AActor, public ISpaceInteractable
{
	GENERATED_BODY()

public:
	ASpaceOutcrop();

	/** Builds it: how big and how rich go by the seed, so that the same place has the same outcrop. */
	void Fit(uint32 Seed);
	int32 ShardsLeft() const { return Left; }
	/** Which piece of ground it grew on (the game keeps count, so a clump cut out stays cut out). */
	int64 Cell = 0;

	virtual FString InteractPrompt(const ASpaceCharacter& By) const override;
	virtual void Interact(ASpaceCharacter& By) override;

private:
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Spires;

	int32 Left = 0;
};
