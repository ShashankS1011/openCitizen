#include "SpaceAnimEditorTools.h"

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "ChaosClothAsset/ClothAssetBase.h"
#include "Containers/Set.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "PoseSearch/PoseSearchSchema.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkeletalMeshRenderData.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "PoseSearch/PoseSearchDerivedData.h"
#include "PoseSearch/PoseSearchFeatureChannel_Pose.h"
#include "PoseSearch/PoseSearchFeatureChannel_Trajectory.h"
#include "UObject/UnrealType.h"
#endif

int32 USpaceAnimEditorTools::PopulatePoseSearchDatabase(
	UPoseSearchDatabase* Database,
	const TArray<UAnimSequence*>& Sequences,
	const bool bClearExisting)
{
#if WITH_EDITOR
	if (!IsValid(Database))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] PopulatePoseSearchDatabase: invalid Database"));
		return 0;
	}

	Database->Modify();

	if (bClearExisting)
	{
		while (Database->GetNumAnimationAssets() > 0)
		{
			Database->RemoveAnimationAssetAt(Database->GetNumAnimationAssets() - 1);
		}
	}

	TSet<const UAnimSequence*> SeenSequences;
	SeenSequences.Reserve(Sequences.Num());

	int32 AddedCount = 0;
	for (UAnimSequence* Sequence : Sequences)
	{
		if (!IsValid(Sequence) || SeenSequences.Contains(Sequence))
		{
			continue;
		}
		SeenSequences.Add(Sequence);

		FPoseSearchDatabaseAnimationAsset Entry;
		Entry.AnimAsset = Sequence;
		Database->AddAnimationAsset(Entry);
		++AddedCount;
	}

	Database->MarkPackageDirty();
	return AddedCount;
#else
	(void)Database;
	(void)Sequences;
	(void)bClearExisting;
	return 0;
#endif
}

int32 USpaceAnimEditorTools::GetPoseSearchDatabaseAssetCount(const UPoseSearchDatabase* Database)
{
	return IsValid(Database) ? Database->GetNumAnimationAssets() : 0;
}

int32 USpaceAnimEditorTools::ConfigurePoseSearchSchemaForMetaHuman(
	UPoseSearchSchema* Schema,
	USkeleton* Skeleton,
	const bool bResetChannels)
{
#if WITH_EDITOR
	if (!IsValid(Schema))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] ConfigurePoseSearchSchemaForMetaHuman: invalid Schema"));
		return 0;
	}

	Schema->Modify();

	if (IsValid(Skeleton))
	{
		const bool bNeedsSkeleton = Schema->GetRoledSkeletons().IsEmpty()
			|| Schema->GetSkeleton(UE::PoseSearch::DefaultRole) != Skeleton;
		if (bNeedsSkeleton)
		{
			Schema->AddSkeleton(Skeleton, nullptr, UE::PoseSearch::DefaultRole);
		}
	}

	Schema->SampleRate = 30;

	if (bResetChannels && !Schema->GetChannels().IsEmpty())
	{
		if (FArrayProperty* ChannelsProp = FindFProperty<FArrayProperty>(UPoseSearchSchema::StaticClass(), TEXT("Channels")))
		{
			FScriptArrayHelper ArrayHelper(ChannelsProp, ChannelsProp->ContainerPtrToValuePtr<void>(Schema));
			ArrayHelper.EmptyValues();
		}
	}

	if (bResetChannels || Schema->GetChannels().IsEmpty())
	{
		UPoseSearchFeatureChannel_Trajectory* TrajectoryChannel =
			NewObject<UPoseSearchFeatureChannel_Trajectory>(Schema, NAME_None, RF_Transactional);
		if (TrajectoryChannel)
		{
			static constexpr float TrajectoryOffsetsSec[6] = {-0.4f, -0.2f, 0.0f, 0.2f, 0.4f, 0.6f};
			TrajectoryChannel->Samples.Reset(6);
			for (const float OffsetSec : TrajectoryOffsetsSec)
			{
				FPoseSearchTrajectorySample Sample;
				Sample.Offset = OffsetSec;
				Sample.Flags = static_cast<int32>(EPoseSearchTrajectoryFlags::Position)
					| static_cast<int32>(EPoseSearchTrajectoryFlags::FacingDirection);
#if WITH_EDITORONLY_DATA
				Sample.Weight = 1.0f;
#endif
				TrajectoryChannel->Samples.Add(Sample);
			}
			Schema->AddChannel(TrajectoryChannel);
		}

		UPoseSearchFeatureChannel_Pose* PoseChannel =
			NewObject<UPoseSearchFeatureChannel_Pose>(Schema, NAME_None, RF_Transactional);
		if (PoseChannel)
		{
			static const TCHAR* MetaHumanBones[8] = {
				TEXT("foot_l"),
				TEXT("foot_r"),
				TEXT("thigh_l"),
				TEXT("thigh_r"),
				TEXT("pelvis"),
				TEXT("spine_03"),
				TEXT("hand_l"),
				TEXT("hand_r"),
			};
			PoseChannel->SampledBones.Reset(8);
			for (const TCHAR* BoneName : MetaHumanBones)
			{
				FPoseSearchBone BoneEntry;
				BoneEntry.Reference.BoneName = FName(BoneName);
				BoneEntry.Flags = static_cast<int32>(EPoseSearchBoneFlags::Position)
					| static_cast<int32>(EPoseSearchBoneFlags::Velocity);
#if WITH_EDITORONLY_DATA
				BoneEntry.Weight = 1.0f;
#endif
				PoseChannel->SampledBones.Add(BoneEntry);
			}
			Schema->AddChannel(PoseChannel);
		}
	}

	Schema->PostEditChange();
	Schema->MarkPackageDirty();

	const int32 ChannelCount = Schema->GetChannels().Num();
	UE_LOG(LogTemp, Display,
		TEXT("[SpaceAnimEditorTools] Configured schema %s (skeleton=%s, sample_rate=%d, channels=%d)"),
		*Schema->GetPathName(),
		Skeleton ? *Skeleton->GetName() : TEXT("EXISTING"),
		Schema->SampleRate,
		ChannelCount);
	return ChannelCount;
#else
	(void)Schema;
	(void)Skeleton;
	(void)bResetChannels;
	return 0;
#endif
}

int32 USpaceAnimEditorTools::GetPoseSearchDatabaseIndexedPoseCount(const UPoseSearchDatabase* Database)
{
	if (!IsValid(Database) || !IsValid(Database->Schema.Get()) || Database->GetNumAnimationAssets() <= 0)
	{
		return 0;
	}
#if WITH_EDITOR
	if (UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
			Database,
			UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest)
		!= UE::PoseSearch::EAsyncBuildIndexResult::Success)
	{
		return 0;
	}
#endif
	return Database->GetSearchIndex().GetNumPoses();
}

int32 USpaceAnimEditorTools::EnsureDatabaseSchemaAndIndex(
	UPoseSearchDatabase* Database,
	UPoseSearchSchema* Schema)
{
#if WITH_EDITOR
	if (!IsValid(Database))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] EnsureDatabaseSchemaAndIndex: invalid Database"));
		return 0;
	}

	Database->Modify();
	if (IsValid(Schema) && Database->Schema.Get() != Schema)
	{
		Database->Schema = Schema;
	}

	Database->PostEditChange();
	Database->MarkPackageDirty();

	// Synchronously build PoseSearch KD-tree derived data index for all clips in this database.
	FAssetCompilingManager::Get().FinishAllCompilation();
	if (IsValid(Database->Schema.Get()) && Database->GetNumAnimationAssets() > 0)
	{
		UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
			Database,
			UE::PoseSearch::ERequestAsyncBuildFlag::NewRequest | UE::PoseSearch::ERequestAsyncBuildFlag::WaitForCompletion);
	}

	if (!IsValid(Database->Schema.Get()))
	{
		return 0;
	}

	int32 IndexedPoses = Database->GetSearchIndex().GetNumPoses();
	if (IndexedPoses == 0 && Database->GetNumAnimationAssets() > 0)
	{
		// Second settle pass in case GetSearchIndex() enqueued a lazy DDC build.
		FAssetCompilingManager::Get().FinishAllCompilation();
		IndexedPoses = Database->GetSearchIndex().GetNumPoses();
	}

	UE_LOG(LogTemp, Display,
		TEXT("[SpaceAnimEditorTools] Database %s: schema=%s, assets=%d, indexed_poses=%d"),
		*Database->GetName(),
		*Database->Schema->GetName(),
		Database->GetNumAnimationAssets(),
		IndexedPoses);
	return IndexedPoses;
#else
	(void)Database;
	(void)Schema;
	return 0;
#endif
}

USkeletalMesh* USpaceAnimEditorTools::ExportChaosClothAssetToSkeletalMesh(
	UChaosClothAssetBase* ClothAsset,
	const FString& AssetName)
{
#if WITH_EDITOR
	if (!IsValid(ClothAsset))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] ExportChaosClothAssetToSkeletalMesh: invalid ClothAsset"));
		return nullptr;
	}
	FAssetCompilingManager::Get().FinishAllCompilation();

	const FString SafeName = AssetName.IsEmpty() ? TEXT("SKM_TempClothExport") : AssetName;
	USkeletalMesh* OutMesh = NewObject<USkeletalMesh>(
		GetTransientPackage(),
		MakeUniqueObjectName(GetTransientPackage(), USkeletalMesh::StaticClass(), FName(*SafeName)),
		RF_Public | RF_Transient);
	if (!OutMesh)
	{
		return nullptr;
	}
	if (!ClothAsset->ExportToSkeletalMesh(*OutMesh))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] ExportToSkeletalMesh returned false for %s"), *ClothAsset->GetPathName());
		return nullptr;
	}
	OutMesh->PostEditChange();
	FAssetCompilingManager::Get().FinishAllCompilation();
	UE_LOG(LogTemp, Display, TEXT("[SpaceAnimEditorTools] Exported ChaosClothAsset %s -> transient USkeletalMesh %s"),
		*ClothAsset->GetName(), *OutMesh->GetName());
	return OutMesh;
#else
	(void)ClothAsset;
	(void)AssetName;
	return nullptr;
#endif
}

int32 USpaceAnimEditorTools::ExportChaosClothAssetToObj(
	UChaosClothAssetBase* ClothAsset,
	const FString& OutObjPath)
{
#if WITH_EDITOR
	if (!IsValid(ClothAsset) || OutObjPath.IsEmpty())
	{
		return 0;
	}
	FAssetCompilingManager::Get().FinishAllCompilation();

	FSkeletalMeshRenderData* RenderData = ClothAsset->GetResourceForRendering();
	if (!RenderData || RenderData->LODRenderData.Num() == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] ExportChaosClothAssetToObj: no LODRenderData for %s"), *ClothAsset->GetPathName());
		return 0;
	}

	const FSkeletalMeshLODRenderData& LOD0 = RenderData->LODRenderData[0];
	const FPositionVertexBuffer& PosBuf = LOD0.StaticVertexBuffers.PositionVertexBuffer;
	const FStaticMeshVertexBuffer& StaticBuf = LOD0.StaticVertexBuffers.StaticMeshVertexBuffer;
	const FRawStaticIndexBuffer16or32Interface* IndexBuf = LOD0.MultiSizeIndexContainer.GetIndexBuffer();

	const uint32 NumVerts = PosBuf.GetNumVertices();
	const bool bHasUV = StaticBuf.GetNumVertices() == NumVerts && StaticBuf.GetNumTexCoords() > 0;
	if (NumVerts == 0 || !IndexBuf || IndexBuf->Num() < 3)
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] ExportChaosClothAssetToObj: empty buffers for %s (verts=%u)"), *ClothAsset->GetPathName(), NumVerts);
		return 0;
	}

	FString Out;
	Out.Reserve(static_cast<int32>(NumVerts * 48 + IndexBuf->Num() * 14));
	Out += FString::Printf(TEXT("# Exported from UE 5.8 UChaosClothAssetBase: %s\n"), *ClothAsset->GetPathName());
	Out += TEXT("# Coordinates: Blender meters (X_ue*0.01, -Y_ue*0.01, Z_ue*0.01), outward winding\n");
	Out += FString::Printf(TEXT("o %s\n"), *ClothAsset->GetName());

	for (uint32 vi = 0; vi < NumVerts; ++vi)
	{
		const FVector3f P = PosBuf.VertexPosition(vi);
		// Exact UE cm -> Blender meters (matches FBX import of SKM_MH_AverageMale_Body.fbx to 0.0001 m!)
		Out += FString::Printf(TEXT("v %.6f %.6f %.6f\n"), P.X * 0.01f, -P.Y * 0.01f, P.Z * 0.01f);
	}
	if (bHasUV)
	{
		for (uint32 vi = 0; vi < NumVerts; ++vi)
		{
			const FVector2f UV = StaticBuf.GetVertexUV(vi, 0);
			Out += FString::Printf(TEXT("vt %.6f %.6f\n"), UV.X, 1.0f - UV.Y);
		}
	}

	int32 TotalTris = 0;
	for (int32 SecIdx = 0; SecIdx < LOD0.RenderSections.Num(); ++SecIdx)
	{
		const FSkelMeshRenderSection& Sec = LOD0.RenderSections[SecIdx];
		Out += FString::Printf(TEXT("g section_%d\nusemtl section_%d\n"), SecIdx, SecIdx);
		const uint32 BaseIdx = Sec.BaseIndex;
		const uint32 NumTris = Sec.NumTriangles;
		for (uint32 ti = 0; ti < NumTris; ++ti)
		{
			const uint32 i0 = IndexBuf->Get(BaseIdx + ti * 3 + 0) + 1;
			const uint32 i1 = IndexBuf->Get(BaseIdx + ti * 3 + 1) + 1;
			const uint32 i2 = IndexBuf->Get(BaseIdx + ti * 3 + 2) + 1;
			// Negating Y flips handedness, so swap (i1, i2) to preserve strictly outward face normals!
			if (bHasUV)
			{
				Out += FString::Printf(TEXT("f %u/%u %u/%u %u/%u\n"), i0, i0, i2, i2, i1, i1);
			}
			else
			{
				Out += FString::Printf(TEXT("f %u %u %u\n"), i0, i2, i1);
			}
			++TotalTris;
		}
	}

	IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutObjPath), true);
	if (!FFileHelper::SaveStringToFile(Out, *OutObjPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SpaceAnimEditorTools] Failed writing OBJ to %s"), *OutObjPath);
		return 0;
	}
	UE_LOG(LogTemp, Display, TEXT("[SpaceAnimEditorTools] Exported ChaosClothAsset %s -> %s (%u verts, %d tris, %d sections)"),
		*ClothAsset->GetName(), *OutObjPath, NumVerts, TotalTris, LOD0.RenderSections.Num());
	return TotalTris;
#else
	(void)ClothAsset;
	(void)OutObjPath;
	return 0;
#endif
}
