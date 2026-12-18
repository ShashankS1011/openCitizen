#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class UHierarchicalInstancedStaticMeshComponent;

// The outer skin follows the final shell, including a fitted home if
// installed. Only opaque, non-enterable wall spans receive blind glazing.
namespace SpaceMeridianWindward
{
	void Apply(const FString& Name, const TSharedPtr<FJsonObject>& Report);
	void FitBays(UHierarchicalInstancedStaticMeshComponent& Shapes);
	void Configure(UHierarchicalInstancedStaticMeshComponent& Shapes);
}
