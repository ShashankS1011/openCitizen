#pragma once

#include "CoreMinimal.h"

class ASpaceSite;
class UPointLightComponent;

// Light for the lamps that so far only glowed: street lamps, bollards, wall and shop lamps. One rule for each kind of lamp
// comes with the city (Places/meridian_lamps_<layout>.json), and a few real lights wait near the viewer. By day they are off.
class FSpaceQuarterLamps
{
public:
	static TSharedPtr<FSpaceQuarterLamps> Read();
	static double SunHeight(const ASpaceSite& Site); // degrees over the horizon; 90 if there is no sun
	void Tick(ASpaceSite& Site, float DeltaSeconds, const FVector& Eye, const FVector& Facing);
	void Stop();

private:
	struct FKind { bool bRound = false; float Lumens = 0.f; float Reach = 0.f; FLinearColor Colour; float Seen = 0.f; float Tilt = 0.f; int32 Set = 0; };
	struct FLamp { FVector Point; FRotator Aim; int32 Kind = 0; };
	struct FSlot { TWeakObjectPtr<UPointLightComponent> Light; int32 Lamp = INDEX_NONE; int32 Set = 0; bool bRound = false; float Now = 0.f; float Target = 0.f; };

	TArray<FKind> Kinds;
	TArray<FLamp> Lamps;
	TArray<FSlot> Slots;
	TMap<FIntPoint, TArray<int32>> Grid;
	int32 Most[2] = { 16, 16 };
	float Gain = 1.f;
	float Night = 0.f;
	float Wait = 0.f;
	bool bSaid = false;

	static float NightAt(const ASpaceSite& Site);
	void Choose(ASpaceSite& Site, const FVector& Eye, const FVector& Facing);
};
