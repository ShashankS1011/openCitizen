#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class FJsonValue;

/**
 * Flush exterior-to-interior street portal for a matched city building unit.
 * All coordinates are in site-local meters (matching city sidecar manifests).
 */
struct SPACEGAME_API FSpaceCityInteriorDoorway
{
	FVector LocalPosM = FVector::ZeroVector;
	FVector WorldPosM = FVector::ZeroVector;
	FVector OutwardNormal = FVector::ForwardVector;
	double FlushErrorM = 0.0;
	FString PortalKind;
};

/**
 * Canonical Track M4 / Track E1 building elevator reference parsed from city interior manifests.
 * StopsZM lists elevator floor heights in site-local meters, ordered lowest-to-highest.
 */
struct SPACEGAME_API FSpaceCityInteriorElevatorRef
{
	FString ShaftId;
	FString Domain;
	FString Style;
	FVector CabPosM = FVector::ZeroVector;
	double CabYawDeg = 0.;
	TArray<FString> StopLabels;
	double SpeedMps = 3.5;
	TArray<double> StopsZM;
	FString CabStaticMeshPath;
};

/**
 * Interior room volume belonging to a Tier-2 full-shell city building interior.
 * LocalBoundsM is expressed in building-local meters.
 */
struct SPACEGAME_API FSpaceCityInteriorRoom
{
	FString RoomId;
	FString Role;
	int32 FloorIndex = 0;
	bool bIsSubterranean = false;
	FBox LocalBoundsM = FBox(ForceInit);
	FString StaticMeshPath;
	FString MaterialPalette;
	FString FloorMaterial;

	// Per-room photometric lighting palette parsed from room.lighting{}.
	bool bHasLighting = false;
	double LightKelvin = 3200.0;
	FLinearColor LightColorRgb = FLinearColor(1.0f, 0.90f, 0.78f, 1.0f);
	FLinearColor LightAccentRgb = FLinearColor(1.0f, 0.80f, 0.60f, 1.0f);
	double LightLumens = 6500.0;
	bool bHasTaskLighting = false;
	double LightTaskKelvin = 2600.0;
	FLinearColor LightTaskRgb = FLinearColor(1.0f, 0.64f, 0.24f, 1.0f);
	double LightTaskLumens = 0.0;
};

/** Facade-aligned exterior window bay shared by interior room cutouts and exterior building shells. */
struct SPACEGAME_API FSpaceCityEnvelopeWindowBay
{
	FString WallSide; // "south", "north", "west", "east"
	int32 FloorIndex = 0;
	FVector CenterLocalM = FVector::ZeroVector;
	double WidthM = 1.6;
	double SillZM = 0.92;
	double HeadZM = 3.20;
};

/** Verified ground-level street doorway anchor flush on an open exterior street-facing facade. */
struct SPACEGAME_API FSpaceCityEnvelopeStreetDoor
{
	FString WallSide;
	FVector LocalPosM = FVector::ZeroVector;
	FVector LocalNormal = FVector(0.0, -1.0, 0.0);
	FVector WorldPosM = FVector::ZeroVector;
	FVector WorldNormal = FVector(0.0, -1.0, 0.0);
	double WidthM = 2.6;
	double HeightM = 2.6;
	bool bVerifiedOpen = false;
};

/** Continuous vertical elevator shaft column aligned cleanly across all floors to RoofZM. */
struct SPACEGAME_API FSpaceCityEnvelopeElevatorShaft
{
	bool bPresent = false;
	FVector2D CenterXYM = FVector2D::ZeroVector;
	double HalfWidthM = 0.0;
	double HalfDepthM = 0.0;
	double BottomZM = 0.0;
	double RoofZM = 0.0;
	FVector WorldCenterM = FVector::ZeroVector;
};

/**
 * Canonical Unified Building Envelope Contract (Interior <-> Exterior Alignment).
 * Binds exterior shell footprint, 20 cm Lumen slab thickness, roof deck height,
 * rooftop landing pad anchor, continuous elevator shaft column, verified open street doors,
 * and verified facade-aligned window bays into ONE geometric source of truth.
 */
struct SPACEGAME_API FSpaceCityBuildingEnvelope
{
	bool bValid = false;
	FString Schema;
	FVector2D FootprintMinXYM = FVector2D::ZeroVector;
	FVector2D FootprintMaxXYM = FVector2D::ZeroVector;
	double SlabThicknessM = 0.20;
	double RoofClearanceM = 0.30;
	double RoofZM = 0.0;
	double MaxInteriorCeilingZM = 0.0;
	TArray<double> StoryZLevelsM;

	// Future rooftop landing pad & elevator penthouse bulkhead anchor.
	bool bHasRooftopPadAnchor = false;
	FVector RooftopPadCenterM = FVector::ZeroVector;
	FVector RooftopPadWorldPosM = FVector::ZeroVector;
	double RooftopPadRadiusM = 0.0;

	FSpaceCityEnvelopeElevatorShaft ElevatorShaftXY;
	TArray<FString> OpenFacadeSides;
	TArray<FString> PartyWallSides;
	TArray<FSpaceCityEnvelopeStreetDoor> StreetDoors;
	TArray<FSpaceCityEnvelopeWindowBay> WindowBays;
};

/** Opening pierced inside a host architectural interior wall (span coordinates along wall axis). */
struct SPACEGAME_API FSpaceCityInteriorWallDoorway
{
	FString DoorId;
	double CenterM = 0.0;
	double WidthM = 1.2;
	double HeightM = 2.3;
	FString FrameStyle;
	FString LeafState;
	double SwingSign = 1.0;
};

/** Architectural interior partition wall pierced with 0..N framed doorways (Track Q2 floor-plan grammar). */
struct SPACEGAME_API FSpaceCityInteriorWall
{
	FString WallId;
	int32 FloorIndex = 0;
	FString Axis; // "X" or "Y"
	double FixedCoordM = 0.0;
	double SpanMinM = 0.0;
	double SpanMaxM = 0.0;
	double Z0M = 0.0;
	double Z1M = 3.2;
	double ThicknessM = 0.18;
	FString WallType;
	FString FrameStyle;
	FVector WorldStartM = FVector::ZeroVector;
	FVector WorldEndM = FVector::ZeroVector;
	TArray<FSpaceCityInteriorWallDoorway> Doorways;
};

/** Framed interior doorway connecting two partitioned rooms within a building floor. */
struct SPACEGAME_API FSpaceCityInteriorDoor
{
	FString DoorId;
	FString WallId;
	int32 FloorIndex = 0;
	FVector LocalPosM = FVector::ZeroVector;
	FVector WorldPosM = FVector::ZeroVector;
	FVector WorldNormal = FVector::ForwardVector;
	double WidthM = 1.2;
	double HeightM = 2.3;
	FString FrameStyle;
	FString LeafState;
	double SwingSign = 1.0;
	bool bIsOpenArch = false;
};

/** CSP-placed interior furniture/fixture prop belonging to a specific functional room. */
struct SPACEGAME_API FSpaceCityInteriorProp
{
	FString PropId;
	FString RoomId;
	FString RoomRole;
	int32 FloorIndex = 0;
	FString PartId;
	FString Category;
	FString GlbRel;
	FString Theme;
	double Scale = 1.0;
	FVector LocalPosM = FVector::ZeroVector;
	FBox LocalBoundsM = FBox(ForceInit);
	FVector WorldPosM = FVector::ZeroVector;
	double YawDeg = 0.0;
};

/**
 * Architectural finish / lived-in structural detail inside a Tier-2 city building interior
 * (ceiling cedar/walnut beams, ducts, conduit pipes, hanging brass lanterns & warm pendants,
 * kilim & wool floor rugs, tile inlays, structural columns/piers, wall shelves, framed art,
 * tapestries, monitors, neon signs, baseboards, wainscoting, and tabletop clutter).
 */
struct SPACEGAME_API FSpaceCityInteriorArchDetail
{
	FString DetailId;
	FString Kind;
	FString MaterialKey;
	FString RoomId;
	int32 FloorIndex = 0;
	FVector LocalCenterM = FVector::ZeroVector;
	FVector WorldCenterM = FVector::ZeroVector;
	bool bHasWorldCenter = false;
	FVector SizeM = FVector::ZeroVector;
	FBox LocalBoundsM = FBox(ForceInit);
	double LocalYawDeg = 0.0;
	double YawDeg = 0.0;
	bool bEmissive = false;
};

/**
 * Matched city building interior unit (Tier-1 streaming seed or Tier-2 full shell).
 * All spatial positions and dimensions are in site-local meters.
 */
struct SPACEGAME_API FSpaceCityBuildingInterior
{
	FString BuildingId;
	FString ShellPartId;
	FString District;
	FString Neighborhood;
	FString Archetype;
	FString PlanetTheme;
	FVector WorldCenterM = FVector::ZeroVector;
	/** Building-local frame origin in site meters (origin of Rooms[].LocalBoundsM, InteriorWalls, InteriorDoors, Props). */
	FVector LocalOriginM = FVector::ZeroVector;
	bool bHasLocalOrigin = false;
	double YawDeg = 0.0;
	double Wealth = 0.5;
	double Seediness = 0.2;
	int32 FloorCount = 1;
	bool bFullShell = false;
	bool bSkybridgeLinked = false;
	FSpaceCityInteriorDoorway StreetDoorway;
	TArray<FSpaceCityInteriorRoom> Rooms;
	TArray<FSpaceCityInteriorWall> InteriorWalls;
	TArray<FSpaceCityInteriorDoor> InteriorDoors;
	TArray<FSpaceCityInteriorProp> Props;
	TArray<FSpaceCityInteriorArchDetail> ArchDetails;
	TArray<FSpaceCityInteriorElevatorRef> Elevators;
	FSpaceCityBuildingEnvelope Envelope;

	// Supplemental sidecar metadata preserved for streaming & planet-theme parity audits.
	FString ShellId;
	FString Theme;
	FString MaterialPalette;
	uint32 StreamingSeed = 0;
	bool bHasCellar = false;
	bool bHasElevator = false;
	FString ElevatorStyle;
	FString ElevatorCabMeshPath;
	FVector FootprintM = FVector::ZeroVector;

	/** Transforms a building-local coordinate (meters) into site-local meters using LocalOriginM (with exact StreetDoorway fallback). */
	FVector BuildingLocalToSiteM(const FVector& InLocalM) const;
};

/**
 * Spatial manifest for a planet city's procedural building interiors
 * (e.g. Port Meridian V10, Mos Karran V3, Frostveil Spire V1, Obsidian Forge V1).
 *
 * Automatically indexes all matched buildings into a 64 m 2D spatial grid hash on load
 * for O(1)-cell radius queries and exact street doorway proximity snapping.
 */
struct SPACEGAME_API FSpaceCityInteriorManifest
{
	static constexpr double SpatialGridCellSizeM = 64.0;

	FString CityId;
	FString CityName;
	FString CityTitle;
	FString PlanetTheme;
	int32 TotalShells = 0;
	int32 TotalUnits = 0;
	int32 FullShellCount = 0;
	int32 ElevatorCount = 0;
	int32 SkybridgeLinkedCount = 0;
	int32 TotalInteriorWalls = 0;
	int32 TotalInteriorDoors = 0;
	int32 TotalFurnitureProps = 0;
	int32 TotalArchDetails = 0;
	int32 ProtrusionCount = 0;
	int32 RoomOverlapCount = 0;
	double MaxProtrusionM = 0.0;
	double MaxFlushDoorwayErrM = 0.0;
	double BfsWalkabilityPct = 0.0;
	bool bValidationPassed = false;

	TArray<FSpaceCityBuildingInterior> Buildings;
	TArray<FSpaceCityInteriorElevatorRef> CanonicalElevators;

	/** Loads a city interior sidecar manifest JSON file from disk and builds its 64 m spatial grid. */
	bool LoadFromFile(const FString& InFilePath, FString* OutError = nullptr,
		const TArray<TSharedPtr<FJsonValue>>* FittedTowers = nullptr);

	/** Parses an already-deserialized sidecar manifest JSON object and builds its 64 m spatial grid. */
	bool LoadFromJsonObject(const TSharedPtr<FJsonObject>& InRoot, FString* OutError = nullptr);

	/**
	 * Resolves a city interior sidecar manifest path on disk across Content/Places/ and SourceAssets/generated/.
	 * Supports canonical slugs ("meridian_v10", "mos_karran_v3", "frostveil_v1", "obsidian_v1") and common aliases.
	 */
	static FString ResolveSidecarPath(const FString& InCitySlug);

	/** Rebuilds the internal 64 m 2D spatial grid hashes from Buildings. */
	void BuildSpatialGrid();

	/** Clears all loaded manifest data and spatial grid structures. */
	void Reset();

	/**
	 * Queries all buildings whose 2D horizontal distance from InSitePosM to WorldCenterM is <= InRadiusM.
	 * Results are sorted strictly nearest-first (with deterministic building-index tie breaking).
	 * If InMaxResults > 0, truncates OutBuildingIndices to at most InMaxResults entries.
	 */
	void QueryRadius(const FVector& InSitePosM, double InRadiusM, TArray<int32>& OutBuildingIndices, int32 InMaxResults = 0) const;

	/**
	 * Finds the nearest flush street doorway within 3D distance InMaxDistM of InSitePosM.
	 * Returns nullptr if no doorway lies within InMaxDistM.
	 */
	const FSpaceCityBuildingInterior* FindNearestDoorway(const FVector& InSitePosM, double InMaxDistM, double* OutDistM = nullptr) const;

	/** Looks up a building interior by its unique BuildingId (unit_id), or nullptr if absent. */
	const FSpaceCityBuildingInterior* FindBuildingById(const FString& InBuildingId) const;

	/** Number of occupied 64 m spatial grid cells. */
	int32 GridCellCount() const { return GridCells.Num(); }

private:
	static FIntPoint ToGridCell(const FVector& InPosM);

	TMap<FIntPoint, TArray<int32>> GridCells;
	TMap<FIntPoint, TArray<int32>> DoorwayGridCells;
	TMap<FString, int32> BuildingIdToIndex;
};

/**
 * Spatial hysteresis streaming controller for city building interiors.
 *
 * Uses a 30 m default hysteresis band (LoadRadiusM = 85 m, UnloadRadiusM = 115 m) and
 * an active building budget (MaxActiveBuildings = 12) so walking across streets or hovering
 * near district boundaries never thrashes spawn/despawn operations.
 */
struct SPACEGAME_API FSpaceCityInteriorStreamer
{
	struct FStreamDelta
	{
		TArray<int32> LoadIndices;
		TArray<int32> UnloadIndices;
	};

	double LoadRadiusM = 85.0;
	double UnloadRadiusM = 115.0;
	int32 MaxActiveBuildings = 12;

	/**
	 * Updates active streamed building interiors for the player's current site-local position (meters).
	 * Returns exact newly-entered indices to spawn (LoadIndices) and exited indices to despawn (UnloadIndices).
	 */
	FStreamDelta UpdatePlayerPosition(const FSpaceCityInteriorManifest& InManifest, const FVector& InPlayerSiteM);

	/** Sorted list of currently active building indices in the manifest. */
	const TArray<int32>& ActiveIndices() const { return ActiveList; }

	/** Set of currently active building indices for O(1) membership checks. */
	const TSet<int32>& ActiveIndexSet() const { return ActiveSet; }

	/** Whether a specific building index is currently streamed active. */
	bool IsActive(int32 InBuildingIndex) const { return ActiveSet.Contains(InBuildingIndex); }

	/** Clears all active streamed buildings. */
	void Reset();

private:
	TSet<int32> ActiveSet;
	TArray<int32> ActiveList;
};
