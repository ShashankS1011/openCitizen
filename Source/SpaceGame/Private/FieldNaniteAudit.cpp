#include "FieldNaniteAudit.h"

#include "Engine/StaticMesh.h"
#include "Rendering/NaniteResources.h"
#include "StaticMeshResources.h"

#if WITH_EDITOR
#include "Misc/Base64.h"
#include "StaticMeshCompiler.h"
#endif

FString UFieldNaniteAudit::Measure(UStaticMesh* Mesh)
{
	if (!IsInGameThread() || !Mesh) { return TEXT("ERROR expected a loaded mesh on the game thread"); }
#if WITH_EDITOR
	if (Mesh->IsCompiling())
	{
		UStaticMesh* Pending[] = {Mesh};
		FStaticMeshCompilingManager::Get().FinishCompilation(Pending);
	}
#endif
	const FStaticMeshRenderData* RenderData = Mesh->GetRenderData();
	const Nanite::FResources* Data = RenderData && RenderData->NaniteResourcesPtr.IsValid()
		? RenderData->NaniteResourcesPtr.Get() : nullptr;
	if (!Data || !Data->NumClusters || !Data->NumRootPages) { return TEXT("ERROR no Nanite build product"); }

	// In a packaged Game, NaniteStreamingManager releases RootData and HierarchyNodes
	// on the render thread after upload. Never touch those arrays there, even to ask Num().
	FString Result = FString::Printf(TEXT("N 1 %d %u %u %u %d %u %u\n"), int32(WITH_EDITOR),
		Data->NumInputTriangles, Data->NumInputVertices, Data->NumClusters, Data->PageStreamingStates.Num(),
		Data->NumRootPages, uint32(Data->VoxelMaterialsMask & 0xffffffffull));
#if WITH_EDITOR
	// One-way wire format for the 5.8 parser. Reject changed layouts and oversized assets.
	if (sizeof(Nanite::FPackedCluster) != 128 || NANITE_MAX_BVH_NODE_FANOUT != 4 ||
		NANITE_GPU_PAGE_HEADER_SIZE != 16 || Data->RootData.Num() > 2 * 1024 * 1024 ||
		Data->HierarchyNodes.Num() > 65536 || Data->NumRootPages > uint32(Data->PageStreamingStates.Num()))
	{
		return TEXT("ERROR expected a small UE 5.8 field mesh");
	}
	for (int32 Index = 0; Index < Data->HierarchyNodes.Num(); ++Index)
	{
		const Nanite::FPackedHierarchyNode& Node = Data->HierarchyNodes[Index];
		for (uint32 Lane = 0; Lane < NANITE_MAX_BVH_NODE_FANOUT; ++Lane)
		{
			// Do not read Misc1.ChildStartReference, which is resolved on the render thread.
			const uint32 PartSize = (Node.Misc2[Lane].GroupPartSize_AssemblyPartIndex >>
				NANITE_HIERARCHY_ASSEMBLY_TRANSFORM_INDEX_BITS) & NANITE_MAX_CLUSTERS_PER_GROUP_MASK;
			if (!PartSize) { continue; }
			Result.Appendf(TEXT("H %u %u %u %u\n"), uint32(Index) * 4u + Lane,
				Node.Misc2[Lane].ResourcePageRangeKey, PartSize, Node.Misc0[Lane].MinLODError_MaxParentLODError);
		}
	}
	for (uint32 Page = 0; Page < Data->NumRootPages; ++Page)
	{
		const Nanite::FPageStreamingState& State = Data->PageStreamingStates[int32(Page)];
		if (State.BulkSize <= State.PageSize || State.PageSize < 20u ||
			uint64(State.BulkOffset) + State.BulkSize > uint64(Data->RootData.Num()))
		{
			return TEXT("ERROR invalid Nanite root page range");
		}
		const FString Bytes = FBase64::Encode(Data->RootData.GetData() + State.BulkOffset, State.BulkSize);
		Result.Appendf(TEXT("R %u %u %s\n"), Page, State.PageSize, *Bytes);
	}
#endif
	return Result;
}

