#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "SpaceFallComponent.generated.h"

class UPhysicalAnimationComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * Somebody shot dead goes down for real. The clip starts them falling; as soon as they are on their
 * way the body is handed to physics, with their muscles still pulling toward the clip for a moment
 * and then letting go, so they come to rest on whatever is there: a step, a crate, a slope, a wall.
 * Whatever they held falls on its own.
 */
UCLASS()
class SPACEGAME_API USpaceFallComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	USpaceFallComponent();

	/** Way is which way the shot was going, through the world; Shove how hard it hits, 0 to 1. */
	void Begin(USkeletalMeshComponent* InBody, UStaticMeshComponent* Held, const FVector& Way, double Shove, double InGravityCm);
	/** Somebody who may get up again, and goes down as somebody was filmed doing it: after After seconds their weight has them, with muscles that go on
	 * pulling toward the film while they give way, the arms last. They keep what they hold. */
	void BeginFilmed(USkeletalMeshComponent* InBody, const FVector& Way, double Shove, double InGravityCm, double After);
	/** They have come to lie, near enough. */
	bool Lies() const { return bLoose && bFilmed && LooseFor > .75 && (SlowFor > .16 || LooseFor > 2.8); }
	/** Lying, and theirs again: the pose they were drawn in, bone by bone, each from the one above it; the clip has the body from here on. */
	void Release(TArray<FTransform>& OutLocal);
	/** Killed on the way down. */
	void Dies() { bAtOnce = true; Hold = FMath::Min(Hold, .3); }
	/** How many are going down like that now. */
	static int32 Falling();
	/** Each frame after it. Up is up where they are. */
	void Step(double Dt, const FVector& Up);
	/** Their appearance is about to go: no more of this. */
	void Abandon();
	/** Once the body goes its own way: where the hips are, and that nothing else is to move it. */
	/** Down already: there is no fall to wait for. */
	void AtOnce() { bAtOnce = true; }
	bool IsLoose() const { return bLoose; }
	bool IsAtRest() const { return bAtRest; }
	FVector HipsCm() const;

	/** The game's own way with a thing let go of: it drops, bounces a little and lies down flat. */
	struct FDrop
	{
		TWeakObjectPtr<UStaticMeshComponent> Thing;
		FVector Velocity = FVector::ZeroVector;
		FVector Spin = FVector::ZeroVector; // radians a second about the world's axes
		double Age = 0.;
		int32 Bounces = 0;
		bool bDown = false;
	};
	/** One step of that for anything let go of, whoever it belonged to. */
	static void StepThing(FDrop& Drop, double Dt, const FVector& Up, double GravityCm, const AActor* Ignore);

private:
	bool NearEnough() const;
	bool GroundBelow(const FVector& Up) const;
	/** Whether both arms are down. Tips over one that stands on end. */
	bool LayArmsDown(const FVector& Up) const;
	void OpenOut(const FVector& Up) const;
	void LetGo(const FVector& Up);
	void Weaken();
	void Tape(double Dt) const;
	void StepDrop(double Dt, const FVector& Up);

	UPROPERTY()
	TObjectPtr<UPhysicalAnimationComponent> Muscles;

	TWeakObjectPtr<USkeletalMeshComponent> Body;
	FDrop Drop;
	TMap<FName, FVector> Last;
	TMap<FName, FVector> Speed;
	/** A joint that was bent further than the body allows when physics took it: what it is allowed for now, and what it is allowed otherwise. */
	struct FRoom { int32 Joint = 0; double Wide[3] = {}, Own[3] = {}; uint8 Motion[3] = {}; };
	TArray<FRoom> Rooms;
	void MakeRoom();
	void CloseRoom(double Left);
	FVector ShotWay = FVector::ZeroVector;
	double ShotShove = 0., GravityCm = 980., Clock = 0., LooseFor = 0., StillFor = 0., StirredFor = 0., StoodCm = 0., FellFromCm = 0.;
	double Hold = 1.; // how much of the muscles' pull there is to begin with
	bool bLoose = false, bAtRest = false, bNever = false, bAtOnce = false;
	bool bFilmed = false;
	double LetAt = .3, SlowFor = 0., TapeFor = 0.;
	// (What the body was like before, for when they get up.)
	FCollisionResponseContainer HadResponses;
	TEnumAsByte<ECollisionChannel> HadChannel = ECC_Pawn;
	TEnumAsByte<ECollisionEnabled::Type> HadCollision = ECollisionEnabled::NoCollision;
	bool bHadGravity = true;
	EPhysicsTransformUpdateMode::Type HadMode = EPhysicsTransformUpdateMode::SimulationUpatesComponentTransform;
	TArray<TPair<TWeakObjectPtr<USkeletalMeshComponent>, TEnumAsByte<ETickingGroup>>> HadGroups;
};
