#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class UHierarchicalInstancedStaticMeshComponent;

// Entirely optional, additive fitout. Existing building, transit, resident
// and walk manifests keep their indices and locations.
namespace SpaceMeridianShops
{
	void Apply(const FString& Name, const FString& Directory, const TSharedPtr<FJsonObject>& Report);
	void ConfigureFitting(const FString& LowerCasePath, UHierarchicalInstancedStaticMeshComponent& Shapes);
}
