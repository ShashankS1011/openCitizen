#pragma once

#include "CoreMinimal.h"
#include "SpaceNavigatorChair.h"
#include "SpaceNavigatorDuty.h"
#include "SpaceSeatedLife.h"
#include "SpaceWyvernWorkLight.h"

class ASpaceShip;
class UMaterialInstanceDynamic;
class USpaceDiegeticScreenComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FSpacePaint;

// One station assembled from the existing P02 claim, the same cushion
// and swivel as the pilot's, and a separate folding chart reader.
struct FSpaceWyvernNavigator
{
	static TSharedPtr<FSpaceWyvernNavigator> Build(ASpaceShip& Ship,UStaticMeshComponent& Hull,
		UStaticMeshComponent& Pilot,TFunctionRef<UStaticMesh*(const TCHAR*)> Load,bool bLive);
	void Remove();
	void Tick(double Dt,const FVector& EyeCm);
	bool HasReader() const { return Reader.IsValid(); }
	USpaceDiegeticScreenComponent* Screen() const { return Reader.Get(); }
	UStaticMeshComponent* Chair() const { return Cushion.Get(); }
	UStaticMeshComponent* Desk() const { return Mount.Get(); }
	UStaticMeshComponent* Tablet() const { return Panel.Get(); }
	bool Claimed() const;
	bool InRegister() const;
	int32 ClaimId() const { return Handle; }
	int32 SlotId() const { return Slot; }
	wyvern::navigator::Pose Pose() const { return Runner.Read(); }
	wyvern::navigator::Phase Step() const { return Runner.State(); }
	wyvern::navigator::Task Duty() const { return Log.Read(); }
	FVector LogTabCm() const;
	bool HasIndicator() const { return Indicator.IsValid() && ReadingLens.IsValid(); }
	float ReadingLumens() const { return Lamp.Output(); }
	float ReaderSpillLumens() const { return ReaderSpill.Output(); }
	float ReaderFillLumens() const { return ReaderFill.Output(); }
	float RimLumens() const { return Rim.Output(); }

private:
	friend class ASpaceShip;
	wyvern::navigator::Chair Runner;
	wyvern::navigator::Duty Log;
	SpaceSeatedLife::FLife Life;
	SpaceSeatedLife::FPose Manner; // where their eyes are and how they sit, between keys
	TWeakObjectPtr<ASpaceShip> Craft;
	TWeakObjectPtr<UStaticMeshComponent> Mount;
	TWeakObjectPtr<UStaticMeshComponent> Cushion;
	TWeakObjectPtr<UStaticMeshComponent> Panel;
	TWeakObjectPtr<USpaceDiegeticScreenComponent> Reader;
	TWeakObjectPtr<UMaterialInstanceDynamic> Indicator;
	TWeakObjectPtr<UMaterialInstanceDynamic> ReadingLens;
	FSpaceWyvernWorkLight Lamp;
	FSpaceWyvernWorkLight ReaderSpill;
	FSpaceWyvernWorkLight ReaderFill;
	FSpaceWyvernWorkLight Rim;
	bool bLitReader = false;
	int32 LastIndication = INDEX_NONE;
	int32 Handle = INDEX_NONE;
	int32 Slot = INDEX_NONE;
	bool bLocal = false;
	bool bCrew = false; // one of the ship's company, who holds the seat by their watch and not by a guest's ticket
	FString Guest;
	double LastYaw = -1.;
	double LastY = -1.;
	double LastPanel = -1.;
	double YieldSec = 0.;
	bool bLit = false;
	bool bAwake = false;

	void Move();
	void Signal(bool bBus,bool bRed);
	void ClearReservation();
	void Draw(const FSpacePaint& Pen) const;
};

