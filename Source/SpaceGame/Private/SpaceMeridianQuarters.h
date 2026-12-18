#pragma once

#include "CoreMinimal.h"

class UHierarchicalInstancedStaticMeshComponent;
class FJsonObject;
class FSpaceQuarterLights;

// Appended after occupied addresses have been assigned. No existing address,
// interior host, equipment, conversation or transit index may be renumbered.
namespace SpaceMeridianQuarters
{
	TSharedPtr<FSpaceQuarterLights> Apply(const FString& Name, const FString& Directory, const FString& Base, const TSharedPtr<FJsonObject>& Report);
	void Configure(const FString& MeshPath, UHierarchicalInstancedStaticMeshComponent& Shapes);
}
