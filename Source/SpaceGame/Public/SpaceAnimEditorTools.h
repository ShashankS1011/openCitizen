#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SpaceAnimEditorTools.generated.h"

class UAnimSequence;
class UChaosClothAssetBase;
class UPoseSearchDatabase;
class UPoseSearchSchema;
class USkeletalMesh;
class USkeleton;

/**
 * Editor-only Blueprint/Python bridge exposing UE 5.8 PoseSearch database & schema authoring APIs
 * (`UPoseSearchDatabase::AddAnimationAsset`, `UPoseSearchSchema::AddSkeleton`/`AddChannel`,
 * and `UPoseSearchDatabase::GetSearchIndex`) that are C++-only or `#if WITH_EDITOR` and not
 * directly reflected to Unreal Python.
 */
UCLASS()
class SPACEGAME_API USpaceAnimEditorTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Populates a UPoseSearchDatabase with deduplicated UAnimSequence entries.
	 * When bClearExisting is true, clears existing entries first for idempotent rebuilds.
	 * Returns the number of sequences added (0 outside editor builds).
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 PopulatePoseSearchDatabase(
		UPoseSearchDatabase* Database,
		const TArray<UAnimSequence*>& Sequences,
		bool bClearExisting = false);

	/** Returns the current number of animation assets stored in Database (0 outside editor builds). */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 GetPoseSearchDatabaseAssetCount(const UPoseSearchDatabase* Database);

	/**
	 * Configures a UPoseSearchSchema for MetaHuman Motion Matching:
	 * binds metahuman_base_skel, sets SampleRate = 30, and populates Trajectory (6 samples:
	 * -0.4..+0.6 s) + Pose (8 MetaHuman bones) feature channels when empty or bResetChannels is true.
	 * Returns Schema->GetChannels().Num() (0 outside editor builds).
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 ConfigurePoseSearchSchemaForMetaHuman(
		UPoseSearchSchema* Schema,
		USkeleton* Skeleton,
		bool bResetChannels = false);

	/** Returns the number of indexed poses in Database->GetSearchIndex() (0 if null or unindexed). */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 GetPoseSearchDatabaseIndexedPoseCount(const UPoseSearchDatabase* Database);

	/**
	 * Ensures Database->Schema points to Schema, triggers editor schema sync & asset compilation
	 * settle, marks package dirty, and returns Database->GetSearchIndex().GetNumPoses().
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 EnsureDatabaseSchemaAndIndex(
		UPoseSearchDatabase* Database,
		UPoseSearchSchema* Schema);

	/**
	 * Exports a UE 5.8 UChaosClothAssetBase to a transient USkeletalMesh (with skeleton & skin weights)
	 * via `UChaosClothAssetBase::ExportToSkeletalMesh`, ready for FBX export from Python.
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static USkeletalMesh* ExportChaosClothAssetToSkeletalMesh(
		UChaosClothAssetBase* ClothAsset,
		const FString& AssetName = TEXT("SKM_TempClothExport"));

	/**
	 * Dumps LOD0 render-mesh geometry (positions in Blender-aligned meters `(X/100, -Y/100, Z/100)`,
	 * UVs, normals, triangles, and per-section groups) of a UChaosClothAssetBase directly to an OBJ file.
	 * Returns triangle count written (0 on failure).
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|AnimationEditor")
	static int32 ExportChaosClothAssetToObj(
		UChaosClothAssetBase* ClothAsset,
		const FString& OutObjPath);
};
