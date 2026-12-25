// Included in SpaceMetaHuman.cpp next to the helpers that pick the first card LOD.
// On cooked builds package completion still leaves the guides and binding roots on
// disk. UE 5.8 otherwise reads these buffers synchronously during visibility setup.
class FResidentHair
{
	struct FRead
	{
		explicit FRead(UObject* Asset) : Owner(Asset) {}
		// A site can disappear while the dispatcher is filling the asset's bulk
		// buffers. Destroy the request before releasing the last strong reference.
		TStrongObjectPtr<UObject> Owner;
		FBulkDataBatchRequest Request;
		double Started = FPlatformTime::Seconds();
	};

	// A ready request can sit just outside the promotion radius for minutes.
	// Cache the result on its handle so we stop walking its material/mesh list.
	struct FPreparation : TStreamableHandleContextData<FPreparation>
	{
		static TStreamableHandleContextDataTypeIDStorage& TypeIdCrossModuleStorage()
		{
			static TStreamableHandleContextDataTypeIDStorage Id;
			return Id;
		}
		bool bReady = false;
	};

	// Game thread only. A null entry means this asset has already been prepared
	// or handed to a component. Never write into a live render resource. Object
	// keys distinguish a reloaded cut from a previous occupant of the same path.
	TMap<FObjectKey, TUniquePtr<FRead>> Seen;
	bool bPolling = false;

	static bool Profile()
	{
		static const bool bProfile = FParse::Param(FCommandLine::Get(), TEXT("ResidentSpawnStats"));
		return bProfile;
	}

	bool Poll(float)
	{
		check(IsInGameThread());
		bPolling = false;
		for (auto It = Seen.CreateIterator(); It; ++It)
		{
			auto& Read = It.Value();
			if (!Read)
			{
				if (!It.Key().ResolveObjectPtr()) { It.RemoveCurrent(); }
				continue;
			}
			if (Read->Request.IsPending()) { bPolling = true; continue; }
			// On error allow UE's existing demand load to retry any missing buffers.
			if (Profile())
			{
				UE_LOG(LogSpaceMetaHuman, Display, TEXT("[resident-hair] %s %s observed=%.2fms"),
					Read->Request.IsOk() ? TEXT("ready") : TEXT("fallback"), *Read->Owner->GetName(),
					(FPlatformTime::Seconds() - Read->Started) * 1000.);
			}
			Read.Reset();
		}
		return bPolling;
	}

	FResidentHair()
	{
		FCoreDelegates::OnEnginePreExit.AddLambda([this] { Seen.Reset(); });
	}

	static FResidentHair& Queue()
	{
		check(IsInGameThread());
		static FResidentHair Instance;
		return Instance;
	}

	static bool Enabled()
	{
		static const bool bEnabled = !WITH_EDITORONLY_DATA && FApp::CanEverRender() &&
			!FParse::Param(FCommandLine::Get(), TEXT("LazyResidentHair")) &&
			!FParse::Param(FCommandLine::Get(), TEXT("SyncResidentRigs"));
		return bEnabled;
	}

	bool Prepare(UObject* Asset)
	{
		if (!IsValid(Asset) || (!Asset->IsA<UGroomAsset>() && !Asset->IsA<UGroomBindingAsset>())) { return true; }
		if (const auto* Existing = Seen.Find(Asset)) { return !*Existing || !(*Existing)->Request.IsPending(); }
		TRACE_CPUPROFILER_EVENT_SCOPE(SpaceRequestResidentHair);
		auto& Read = Seen.Add(Asset);
		auto* Binding = Cast<UGroomBindingAsset>(Asset);
		auto* Groom = Binding ? Binding->GetGroom() : Cast<UGroomAsset>(Asset);
		// Only what is worn as cards. Leave strand streaming and its partial
		// requests entirely under the control of HairStrandsCore. (The crowd's own
		// styles have single hairs too, but everybody starts with their cards.)
		if (!IsValid(Groom) || (Binding && !Binding->IsValid())
			|| (GroomAssetHasUsableStrands(Groom) && !Groom->GetPathName().Contains(TEXT("/MHC_crown/")))) { return true; }
		const int32 Lod = FirstValidCardsLodIndex(Groom);
		if (Lod == INDEX_NONE) { return true; }

		auto Batch = FBulkDataBatchRequest::NewBatch();
		int32 Buffers = 0;
		int32 Skipped = 0;
		int64 Bytes = 0;
		const auto Add = [&](FHairBulkContainer& Container)
		{
			auto& Data = Container.Data;
			if (Container.IsBulkDataEmptyOrLoaded()) { return; }
			if (Container.ChunkRequest || !Data.IsUnlocked()
				|| !Data.IsUsingIODispatcher() || !Data.CanLoadFromDisk() || Data.IsInlined()
				|| Data.IsSingleUse() || Data.IsOptional() || Data.IsStoredCompressedOnDisk())
			{
				++Skipped;
				return;
			}
			// This overload fills the original FByteBulkData. No temporary chunk
			// pointers or changes to HairStrandsCore's render-thread LoadedSize.
			Batch.Read(Data, AIOP_Normal);
			++Buffers;
			Bytes += Data.GetBulkDataSize();
		};
		const auto Guides = [&](FHairStrandsBulkData& Bulk)
		{
			auto& D = Bulk.Data;
			Add(D.Positions); Add(D.TranscodedPositions); Add(D.CurveAttributes); Add(D.PointAttributes);
			Add(D.PointToCurve); Add(D.Curves); Add(D.CurveMapping); Add(D.PointMapping);
		};
		const auto Roots = [&](TArray<FHairStrandsRootBulkData>& MeshLods)
		{
			for (auto& Root : MeshLods)
			{
				auto& D = Root.Data;
				Add(D.RootBarycentricBuffer); Add(D.RootToUniqueTriangleIndexBuffer);
				Add(D.UniqueTriangleIndexBuffer); Add(D.RestUniqueTrianglePositionBuffer);
				Add(D.MeshInterpolationWeightsBuffer); Add(D.MeshSampleIndicesAndSectionsBuffer);
				Add(D.RestSamplePositionsBuffer);
			}
		};
		auto& Groups = Groom->GetHairGroupsPlatformData();
		for (int32 Index = 0; Index < Groups.Num(); ++Index)
		{
			auto& Group = Groups[Index];
			if (!Group.Cards.IsValid(Lod) || Group.Cards.LODs[Lod].bIsCookedOut) { continue; }
			const bool bSimGuides = Groom->IsSimulationEnable(Index, Lod) || Groom->IsDeformationEnable(Index)
				|| Groom->IsGlobalInterpolationEnable(Index, Lod) || Groom->GetEnableSimulationCache();
			if (Binding)
			{
				auto& Bindings = Binding->GetHairGroupsPlatformData();
				if (!Bindings.IsValidIndex(Index)) { continue; }
				auto& B = Bindings[Index];
				if (B.CardsRootBulkDatas.IsValidIndex(Lod)) { Roots(B.CardsRootBulkDatas[Lod]); }
				if (bSimGuides) { Roots(B.SimRootBulkDatas); }
			}
			else
			{
				auto& Cards = Group.Cards.LODs[Lod];
				Guides(Cards.GuideBulkData);
				Add(Cards.GuideInterpolationBulkData.Data.CurveInterpolation);
				Add(Cards.GuideInterpolationBulkData.Data.PointInterpolation);
				if (bSimGuides) { Guides(Group.Guides.BulkData); }
			}
		}
		if (Skipped && Profile())
		{
			UE_LOG(LogSpaceMetaHuman, Display, TEXT("[resident-hair] skipped %s buffers=%d"), *Asset->GetName(), Skipped);
		}
		if (Batch.IsEmpty()) { return true; }
		Read = MakeUnique<FRead>(Asset);
		Batch.Issue(Read->Request);
		if (Profile())
		{
			UE_LOG(LogSpaceMetaHuman, Display, TEXT("[resident-hair] request %s lod=%d buffers=%d bytes=%lld"),
				*Asset->GetName(), Lod, Buffers, static_cast<long long>(Bytes));
		}
		if (!bPolling)
		{
			bPolling = true;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this, &FResidentHair::Poll));
		}
		return !Read->Request.IsPending();
	}

public:
	// A loaded package shared by two incoming residents can still have deferred
	// buffers in flight. Both appearance requests must observe the same read.
	static bool NeedsPreparation(UObject* Asset)
	{
		if (!Enabled()) { return false; }
		const auto* Existing = Queue().Seen.Find(Asset);
		return !Existing || (*Existing && (*Existing)->Request.IsPending());
	}

	static bool Ready(FStreamableHandle& Handle)
	{
		if (!Enabled()) { return true; }
		auto& Preparation = Handle.FindOrAddContextData<FPreparation>();
		if (Preparation.bReady) { return true; }
		auto& Jobs = Queue();
		bool bReady = true;
		// Submit all the independent reads together, even if the first is pending.
		Handle.ForEachLoadedAsset([&](UObject* Asset) { bReady &= Jobs.Prepare(Asset); });
		Preparation.bReady = bReady;
		return bReady;
	}

	static void BeforeAttachment(UObject* Asset)
	{
		if (!Asset || !Enabled()) { return; }
		const auto& Read = Queue().Seen.FindOrAdd(Asset);
		if (Read && Read->Request.IsPending())
		{
			// Only a direct synchronous spawn (e.g. pilot) racing a pending
			// resident request can get here. Never let the renderer race a write.
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceJoinResidentHair);
			const double Start = FPlatformTime::Seconds();
			Read->Request.UpdatePriority(AIOP_High);
			Read->Request.Wait();
			if (Profile())
			{
				UE_LOG(LogSpaceMetaHuman, Display, TEXT("[resident-hair] join %s waited=%.2fms"),
					*Asset->GetName(), (FPlatformTime::Seconds() - Start) * 1000.);
			}
		}
	}
};
