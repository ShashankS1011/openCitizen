#pragma once

#include "CoreMinimal.h"
#include "SpaceCanopyWeather.h"

class APlanetActor;
class ASpaceShip;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

struct FSpaceWyvernGlass
{
	static UMaterialInterface* Coating();

	spaceflight::canopy::Pane Pane;
	spaceflight::canopy::Conditions Air;
	spaceflight::canopy::SunFilter Filter;
	bool Install(const UMaterialInstanceDynamic& Lens, TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Mount);
	void Remove();
	bool HasFrame() const { return Fittings[Frame].IsValid(); }
	double Moisture() const { return Air.Covered ? 0. : FMath::Clamp(.54+.37*Cloud+.26*Air.Shower,0.,1.); }
	UStaticMeshComponent* Brow() const { return Fittings[Frame].Get(); }
	UStaticMeshComponent* Pointer(bool bRight) const { return Fittings[bRight ? Temperature : Density].Get(); }
	UStaticMeshComponent* Cap(bool bRight) const { return Fittings[bRight ? Heater : Dial].Get(); }
	UMaterialInstanceDynamic* Indicator(bool bRight) const { return Lamps[bRight ? Heater : Dial].Get(); }
	void Tick(const ASpaceShip& Ship, UMaterialInstanceDynamic& Lens, double Dt, bool bInside);

private:
	void Sample(const ASpaceShip& Ship, const FVector& Place, const FVector& Up, double Dt);
	void Gauges(const ASpaceShip& Ship);

	enum EPart { Frame, Density, Temperature, Dial, Heater, Count };
	TWeakObjectPtr<UStaticMeshComponent> Fittings[Count];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lamps[Count];
	int32 Lighting = INDEX_NONE;
	TWeakObjectPtr<APlanetActor> LastBody;
	FVector SampleAt = FVector::ZeroVector;
	FVector Wind = FVector::ZeroVector;
	double SampleTime = 0.;
	double Cloud = 0.;
	FVector Cached[13]{};
	uint32 Sent = 0;
};
