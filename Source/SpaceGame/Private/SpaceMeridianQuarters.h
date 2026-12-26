#pragma once

#include "CoreMinimal.h"

class UHierarchicalInstancedStaticMeshComponent;
class FJsonObject;
class FSpaceQuarterLights;
struct FSpaceQuarterWalks;

// Appended after occupied addresses have been assigned. No existing address,
// interior host, equipment, conversation or transit index may be renumbered.
namespace SpaceMeridianQuarters
{
	bool Requested();
	bool FullDistricts();
	/** Whether the plan and the layout in this package are the ones this build was made for. */
	bool Matches();
	// The installed layout, or the one named by -QuarterTrial= in a test.
	FString LayoutFile();
	TSharedPtr<FSpaceQuarterLights> Apply(const FString& Name, const FString& Directory, const FString& Base,
		const TSharedPtr<FJsonObject>& Report, TSharedPtr<FSpaceQuarterWalks>& Streets);
	void Configure(const FString& MeshPath, UHierarchicalInstancedStaticMeshComponent& Shapes);
}
