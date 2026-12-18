#pragma once

#include "CoreMinimal.h"

class FJsonObject;
struct FSpaceCityBuildingInterior;

/** Static decorative layer measured on the current Mos Karris architecture. */
struct FSpaceMedinaCraft
{
	struct FFixed
	{
		FString Part;
		FVector CentreM;
		double Yaw;
		double WidthScale;
	};
	struct FBinding
	{
		int32 Index;
		FString Original;
		FString Part;
	};
	struct FRoom
	{
		FVector OriginM;
		double Yaw = 0.;
		int32 PropCount = 0;
		int32 DetailCount = 0;
		FString Shell;
		TArray<FFixed> Fixed;
		TArray<FBinding> Mounts;
		TArray<FBinding> Tables;

		const FString* Picture(int32 Index, const FString& Material) const;
		const FString* Tabletop(int32 Index, const FString& Part) const;
	};
	TMap<FString, FRoom> Rooms;

	bool bSkyline = false;
	bool bFringe = false;
	bool bLongShells = false;

	// Resolve each complete kit before mutating the site. Roof additions
	// bring their own collision. Decorative street fittings share the wall.
	static TSharedPtr<FSpaceMedinaCraft> Apply(const FString& Name, const TSharedPtr<FJsonObject>& Report);
	const FRoom* Match(const FSpaceCityBuildingInterior& Unit) const;
};
