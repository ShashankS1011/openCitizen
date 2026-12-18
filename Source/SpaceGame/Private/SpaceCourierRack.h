#pragma once

#include "CoreMinimal.h"

class ASpaceCharacter;
class ASpaceShip;
class ASpaceCrate;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

struct FSpaceCourierRack
{
	using FModel = TFunctionRef<UStaticMeshComponent*(UStaticMesh*,const FVector&)>;
	bool Install(ASpaceShip& Owner,TFunctionRef<UStaticMesh*(const TCHAR*)> Load,FModel Model);
	void Tick(bool bNear,bool bPowered);
	void Remove();

	bool Valid() const;
	bool Aimed(const ASpaceCharacter& By) const;
	bool Retrieve(ASpaceCharacter& By);
	bool Secure(ASpaceCrate& Box);
	void Release();
	void SetSlide(double Out);
	FTransform Socket() const;
	ASpaceCrate* Load() const;
	double Position() const { return Travel; }
	const UStaticMeshComponent* TrayMesh() const;
private:
	TWeakObjectPtr<ASpaceShip> Ship;
	TWeakObjectPtr<UStaticMeshComponent> Tray;
	TWeakObjectPtr<ASpaceCrate> Stowed;
	TWeakObjectPtr<UMaterialInstanceDynamic> Lamp;
	double Travel = 0.;
	int32 Light = INDEX_NONE;
};
