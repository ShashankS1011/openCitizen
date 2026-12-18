#pragma once

#include "CoreMinimal.h"
#include "SpaceAttitudeIndicator.h"

class ASpaceShip;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

struct FSpaceWyvernAttitude
{
	static TSharedPtr<FSpaceWyvernAttitude> Build(UStaticMeshComponent& Hull, TFunctionRef<UStaticMesh*(const TCHAR*)> Load);
	static void ConfigureInstrumentRaster(UStaticMeshComponent& Part);
	void Remove();
	void Tick(const ASpaceShip& Ship, const FVector& Vertical, double Dt);
	const spaceflight::instrument::Gauge& Reading() const { return Instrument; }
	const spaceflight::instrument::Windows& Strip() const { return Annunciators; }
	float BeamLumens() const { return BounceLumens; }
	double GlobeErrorDeg() const;
	double BallErrorCm() const;
	UStaticMeshComponent* Housing() const { return Meshes[Case].Get(); }
	UStaticMeshComponent* Shroud() const { return Meshes[Brow].Get(); }

private:
	enum EPart { Globe, Card, Ball, Case, Brow, Parts };
	enum ELight { Sky, Earth, Reference, Stencil, Incandescent, Hold, Terrain, Gear, Heat, Lights };

	TWeakObjectPtr<UStaticMeshComponent> Meshes[Parts];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lenses[Lights];
	TWeakObjectPtr<UPointLightComponent> Panels[2];
	spaceflight::instrument::Gauge Instrument;
	spaceflight::instrument::Windows Annunciators{};
	float BounceLumens = -1.f;
	int32 Setting = INDEX_NONE;

	bool Bind(ELight Light, EPart Part, FName Slot);
	void Emit(ELight Light, const FLinearColor& Colour, float Strength);
	void Indicate(ELight Light, spaceflight::instrument::Signal Status);
	void Illuminate(const ASpaceShip& Ship);
};
