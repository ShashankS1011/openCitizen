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
	// How brightly the rooms behind the glass shine, by the height of the sun in degrees: the eye opens a thousandfold from noon to night, and
	// what is a quiet lamp by day would be a white pane then. (-PriorRooms: the same all day.)
	void RoomsAt(double SunDeg);
}
