#pragma once

#include "CoreMinimal.h"
#include "SpaceHullWeather.h"
#include "SpaceWyvernCores.h"

class ASpaceShip;
class UStaticMeshComponent;

struct FSpaceWyvernFinish
{
	static TSharedPtr<FSpaceWyvernFinish> Build(ASpaceShip& Ship);
	void Remove();
	void Tick(const ASpaceShip& Ship, double Dt);

	const spaceflight::finish::Surface& Surface() const { return Skin; }
	int32 ExteriorSlots() const { return Painted; }
	int32 CockpitSlots() const { return Trim; }
	int32 UpdateCount() const { return Broadcasts; }
	bool InSync() const;

private:
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Outside;
	spaceflight::finish::Surface Skin;
	FVector4f Sent = FVector4f(-1.f);
	int32 Painted = 0;
	int32 Trim = 0;
	int32 Broadcasts = 0;
	double Cooldown = 0.;
	FWyvernCores Cores;
};

