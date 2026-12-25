#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceEffects.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;

/**
 * Everything that glows and is gone: shots in flight, the flash at a gun's mouth, a shot landing, a ship blowing up
 * and the wreckage of her, the flare of a shield struck, the flames of engines. There is one of these in a world.
 * Whoever has something to show tells it: things that last a moment (a burst, a flash, a shield's flare) once, and
 * it sees them through; things that are there for as long as their owner says (a shot, an engine's flame, a beam)
 * afresh every frame. Each kind is one plain shape drawn many times over (see build_fx in Tools/unreal/build_content.py
 * for what they are drawn with), placed about the eye so the numbers stay small anywhere in the system.
 */
UCLASS()
class SPACEGAME_API ASpaceEffects : public AActor
{
	GENERATED_BODY()

public:
	ASpaceEffects();

	virtual void Tick(float DeltaSeconds) override;

	/** The one in this world (made the first time it is asked for). Null only if there is no world. */
	static ASpaceEffects* Get(const UObject* Context);

	// --- for this frame only: said again every frame by whoever owns the thing ---

	/** A shot in flight: where it is, the way it is going as the eye sees it (its speed less the watcher's), its size (1 a ship's gun, 0.1 a rifle's), its colour. */
	void Bolt(const FVector& AtCm, const FVector& WayCm, double Scale, const FLinearColor& Colour);
	/** A shot from a weapon somebody holds, FlownCm from its muzzle: a thin streak, as long as it flies while a shutter is open. */
	void Round(const FVector& AtCm, const FVector& VelocityCm, double FlownCm, const FLinearColor& Colour);
	/** An engine's flame: from the nozzle, back along Back, RadiusCm at the mouth; Level 0 (out) to 1 (full burn). */
	void Plume(const FVector& NozzleCm, const FVector& Back, double RadiusCm, double Level, const FLinearColor& Colour);
	/** The same as a body of light with a hot core, its shock cells and a soft edge (the Wyvern's M_WyvernExhaust). Across: the wide way of the
	 * mouth, Aspect times the other. Air: 1 at sea level, 0 in space, where it spreads. Gain: 1 by day. */
	void Jet(const FVector& NozzleCm, const FVector& Back, const FVector& Across, double RadiusCm, double Aspect, double Level, double Boost, double Air, double Gain, int32 Tone = 0, double Long = 1.0);
	/** The air behind an engine shimmers: thick air more, none none. (-HotAir, off until its film has been compared.) */
	void HotAir(const FVector& NozzleCm, const FVector& Back, const FVector& Across, double RadiusCm, double Level, double Air);
	/** Whether ships that ask for one get it (-PriorJets: the plain cone instead). */
	static bool HasJets();
	/** A beam between two places (a mining laser). */
	void Beam(const FVector& FromCm, const FVector& ToCm, double WidthCm, const FLinearColor& Colour);
	/** A lamp's glow, or any soft ball of light, this frame. */
	void Glint(const FVector& AtCm, double SizeCm, const FLinearColor& Colour, double Power = 2.0);

	// --- lasting: set off once ---

	/** A blast. Size 1 is a shot landing, 2 to 3 a shot into bare hull, 8 to 14 a fighter going up, 20 and over a warship. Drift is how fast what it came from was going. */
	void Burst(const FVector& AtCm, double Size, const FVector& DriftCm = FVector::ZeroVector);
	/** A flash: a gun's mouth, the first instant of a blast. */
	/** What leaves the mouth of a hand weapon with the shot: a tongue ahead, a few to the sides, never the same twice, and a little light about them. */
	void Muzzle(const FVector& AtCm, const FVector& WayCm, const FLinearColor& Colour, const FVector& DriftCm = FVector::ZeroVector);
	void Flash(const FVector& AtCm, double SizeCm, const FLinearColor& Colour, double Seconds = 0.07, const FVector& DriftCm = FVector::ZeroVector);
	/** Sparks thrown from a place, about a direction (zero: every way). */
	void Sparks(const FVector& AtCm, const FVector& Way, int32 Count, double SpeedCm, const FVector& DriftCm, double Scale = 1.0);
	/** A shield struck: the shell round the ship (HalfCm: half her length, beam and height) flares where it was hit. It stays with her. */
	void ShieldFlare(AActor* Round, const FVector& MiddleCm, const FVector& HalfCm, const FVector& HitCm, double Strength, const FLinearColor& Colour = FLinearColor(0.25f, 0.62f, 1.f));
	/** What is left of a ship: pieces of her, still glowing, tumbling apart. */
	void Wreck(const FVector& AtCm, const FVector& DriftCm, double LengthCm, int32 Pieces);

	/** How many things it is drawing (for checks and logs). */
	int32 Count() const { return Glows.Num() + Fires.Num() + Rings.Num() + Flares.Num() + Chunks.Num(); }
	int32 BurstsSetOff = 0;

private:
	struct FGlow
	{
		FVector AtCm;
		FVector VelocityCm;
		double Age = 0.0;
		double Life = 0.1;
		double SizeFrom = 100.0;   // cm across
		double SizeTo = 100.0;
		double Stretch = 0.0;      // how long it is drawn out along its flight, cm (0: round)
		FVector Streak = FVector::ForwardVector;
		FLinearColor Colour;
		float Power = 2.f;
		float FadePower = 1.f;
	};
	struct FFire
	{
		FVector AtCm;
		FVector VelocityCm;
		FQuat Turn = FQuat::Identity;
		double Age = 0.0;
		double Life = 1.0;
		double SizeFrom = 100.0;
		double SizeTo = 300.0;
		float Seed = 0.f;
		float Bright = 60000.f;
		double Lumens = 0.0;       // the light it throws on what is near, at its start (0: none)
		double ReachCm = 12000.0;
	};
	struct FRing
	{
		FVector AtCm;
		FVector VelocityCm;
		FQuat Turn = FQuat::Identity;
		double Age = 0.0;
		double Life = 1.0;
		double Size = 1000.0;      // cm across at its widest
		FLinearColor Colour;
	};
	struct FFlare
	{
		TWeakObjectPtr<AActor> Round;
		FVector MiddleCm;          // in her own space
		FVector HalfCm;
		FVector Hit;               // unit, in the shell's own space
		double Age = 0.0;
		double Life = 0.7;
		float Strength = 1.f;
		FLinearColor Colour;
	};
	struct FChunk
	{
		FVector AtCm;
		FVector VelocityCm;
		FQuat Turn = FQuat::Identity;
		FVector SpinAxis = FVector::UpVector;
		double SpinRate = 1.0;
		FVector SizeCm = FVector(100.0);
		double Age = 0.0;
		double Life = 8.0;
	};
	UInstancedStaticMeshComponent* Shapes(const TCHAR* Name, const TCHAR* Mesh, const TCHAR* Material, int32 Numbers);
	void Draw(UInstancedStaticMeshComponent* Into, const TArray<FTransform>& Places, const TArray<float>& Numbers, int32 Each);
	double Unit();
	FVector AnyWay();

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> GlowShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> FireShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> RingShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> ShieldShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> PlumeShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> JetShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> AirShapes;
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> ChunkShapes;
	UPROPERTY()
	TArray<TObjectPtr<UPointLightComponent>> Lamps;

	TArray<FGlow> Glows;
	TArray<FFire> Fires;
	TArray<FRing> Rings;
	TArray<FFlare> Flares;
	TArray<FChunk> Chunks;
	// For this frame only (already placed about the eye as it was when they were said; said in world space and placed when drawn).
	struct FFrameGlow { FVector AtCm; FQuat Turn; FVector SizeCm; FLinearColor Colour; float Power; };
	struct FFramePlume { FVector AtCm; FQuat Turn; FVector SizeCm; FLinearColor Colour; float Level; };
	TArray<FFrameGlow> FrameGlows;
	TArray<FFramePlume> FramePlumes;
	struct FFrameJet { FVector AtCm; FQuat Turn; FVector SizeCm; float Numbers[18]; };
	TArray<FFrameJet> FrameJets;
	struct FFrameAir { FVector AtCm; FQuat Turn; FVector SizeCm; float Numbers[9]; };
	TArray<FFrameAir> FrameAirs;
	// What gives light this frame: the brightest few blasts and flashes.
	struct FLit { FVector AtCm; double Lumens; double ReachCm; FLinearColor Colour; };
	TArray<FLit> Lit;
	FVector EyeCm = FVector::ZeroVector;
	uint32 Dice = 0x9E3779B9u;
	bool bBuilt = false;
};
