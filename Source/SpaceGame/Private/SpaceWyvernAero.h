#pragma once

#include "CoreMinimal.h"
#include "SpaceDriveVane.h"
#include "SpaceWyvernPressure.h"
#include "SpaceWyvernWorkLight.h"

class ASpaceShip;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;
class UStaticMeshComponent;

// The player Wyvern's fixed airframe, two opposed pairs of exhaust vanes
// and the pointers driven by their linkages. The ship owns the components.
struct FSpaceWyvernAero
{
	static TSharedPtr<FSpaceWyvernAero> Build(UStaticMeshComponent& Hull, USceneComponent& Console, TFunctionRef<UStaticMesh*(const TCHAR*)> Load,
		bool bWithInstruments);
	void Remove();
	void Tick(const ASpaceShip& Ship, const spaceflight::vane::Command& Pilot, double Dt);

	UStaticMeshComponent* Foils() const { return Shell.Get(); }
	UStaticMeshComponent* PressureSkin() const { return Skinning.Get(); }
	UStaticMeshComponent* Radiator(int32 Side) const { return Panels[Side].Get(); }
	UStaticMeshComponent* Gate(int32 Bottom) const { return Gates[Bottom].Get(); }
	UStaticMeshComponent* Rotor(int32 Index) const { return Impellers[Index].Get(); }
	int32 RotorUpdates() const { return RotationChanges; }
	double SweepErrorCm(const spaceflight::induction::Circuit& Loop) const;
	int32 CoolingUpdates() const { return CoolingChanges; }
	bool HasCondensation() const { return Veil.IsValid() && Mist.IsValid(); }
	bool Condensing() const { return bCloud; }
	int32 VapourUpdates() const { return Submissions; }
	UStaticMeshComponent* Dash() const { return Bridge.Get(); }
	UStaticMeshComponent* Vane(int32 Side, int32 Lower) const { return Petals[Side][Lower].Get(); }
	UStaticMeshComponent* Cursor(int32 Side) const { return Pointers[Side].Get(); }
	const spaceflight::vane::Banks& Drives() const { return Motion; }
	bool Aligned() const;
	int32 LinkageUpdates() const { return Traverses; }
	float Glow(int32 Side) const { return Spill[Side].Output(); }
	float ReadingLight(int32 Side) const { return Pocket[Side].Output(); }
	float InletLight(int32 Side) const { return Inlet[Side].Output(); }
	double MeanMs() const { return Count>0 ? TotalMs/Count : 0.; }
	double PeakMs() const { return SlowestMs; }

private:
	enum EChannel { Scale, Tips, Cabin, Defog, Coolant, Channels };
	TWeakObjectPtr<UStaticMeshComponent> Shell;
	TWeakObjectPtr<UStaticMeshComponent> Skinning;
	TWeakObjectPtr<UStaticMeshComponent> Panels[2];
	TWeakObjectPtr<UStaticMeshComponent> Gates[2];
	TWeakObjectPtr<UStaticMeshComponent> Impellers[4];
	int32 RotationChanges = 0;
	double LastGate = -1.;
	double LastPanelRad[2] = {-1.,-1.};
	int32 LastCoil = INDEX_NONE;
	int32 CoolingChanges = 0;
	TWeakObjectPtr<UProceduralMeshComponent> Veil;
	TWeakObjectPtr<UMaterialInstanceDynamic> Mist;
	bool bCloud = false;
	int32 Submissions = 0;
	FLinearColor PriorPressure = FLinearColor::Black;
	FLinearColor PriorAngles = FLinearColor::Black;
	TWeakObjectPtr<UStaticMeshComponent> Bridge;
	TWeakObjectPtr<UStaticMeshComponent> Petals[2][2];
	TWeakObjectPtr<UStaticMeshComponent> Pointers[2];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lamps[Channels];
	FSpaceWyvernWorkLight Spill[2];
	FSpaceWyvernWorkLight Pocket[2];
	FSpaceWyvernWorkLight Inlet[2];
	spaceflight::vane::Banks Motion;
	double Sent[2] = {-1.,-1.};
	int32 Traverses = 0;
	int32 LastPanel = INDEX_NONE;
	bool bMeasure = false;
	int32 Count = 0;
	double TotalMs = 0.;
	double SlowestMs = 0.;
	bool Bind(UStaticMeshComponent* Source, EChannel Circuit, FName Name);
	void Illuminate(const ASpaceShip& Ship);
	void MoveCooling(const spaceflight::induction::Circuit& Loop);
	void BuildVeil(UStaticMeshComponent& Hull);
	void Condense(const ASpaceShip& Ship);
	void Move();
};

