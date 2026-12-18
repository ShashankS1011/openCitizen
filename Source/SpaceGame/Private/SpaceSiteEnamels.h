#pragma once

#include "CoreMinimal.h"
#include "Materials/MaterialInterface.h"
#include "UObject/StrongObjectPtr.h"

class FJsonObject;
class UStaticMeshComponent;

/** Regional artwork for the two older shared plate UV layouts. */
struct FSpaceSiteEnamels
{
	static TSharedPtr<FSpaceSiteEnamels> Select(const FString& Name, const TSharedPtr<FJsonObject>& Report);
	void Fit(UStaticMeshComponent& Part);
	void Describe(const FString& Name) const;

private:
	struct FPair
	{
		TStrongObjectPtr<UMaterialInterface> Field;
		TStrongObjectPtr<UMaterialInterface> Urban;
		bool Load(const FString& Region);
	};
	FPair Local;
	FPair Service;
	FString Collection;
	int32 LocalCount = 0;
	int32 ServiceCount = 0;
};
