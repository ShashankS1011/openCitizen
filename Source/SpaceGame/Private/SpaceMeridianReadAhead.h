#pragma once

#include "CoreMinimal.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

// Read only signed Works objects already needed by this level. The site still
// resolves and loads each mesh normally, in source order. Loading carries no
// delegate, and no callback can reach a site that has since been destroyed.
namespace SpaceMeridianReadAhead
{
	class FWindow
	{
	public:
		explicit FWindow(bool bMeridianFill, bool bMeasure)
		{
			if (!bMeridianFill) { return; }
			bTrace = bMeasure;
			int32 Requested = 0;
			if (FParse::Value(FCommandLine::Get(), TEXT("MeridianMeshReadAhead="), Requested)
				&& Requested >= 2 && IsInGameThread() && UAssetManager::GetIfInitialized())
			{
				PageSize = FMath::Min(Requested, 192) / 2;
			}
		}

		bool Enabled() const { return PageSize > 0 || bTrace; }

		void Observe(int32 Block, const FString& Path)
		{
			// Palette and wear variations share a source. Exclude aliases,
			// kit substitutions, empty catalog entries and all other sites.
			if (!Path.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_"))
				|| !Path.Contains(TEXT(".SM_ub49_")) || Order.Contains(Block)
				|| !FPackageName::IsValidObjectPath(Path)) { return; }
			Order.Add(Block, Paths.Emplace(Path));
		}

		void Prime() { Queue(0); }

		void Before(int32 Block)
		{
			if (!Enabled()) { return; }
			const int32* Index = Order.Find(Block);
			if (!Index || *Index <= Last) { return; }
			Last = *Index;
			Queue(Last);
			if (bTrace)
			{
				// Inspect readiness for telemetry only. A non-null object
				// may still be waiting for its async PostLoad.
				const UObject* Object = Paths[Last].ResolveObject();
				Ready += int32(Object && !Object->HasAnyFlags(
					RF_WillBeLoaded | RF_NeedLoad | RF_NeedPostLoad | RF_NeedPostLoadSubobjects));
				Start = FPlatformTime::Seconds();
			}
		}

		void After(bool bLoaded)
		{
			if (Start == 0.) { return; }
			MeshMs += (FPlatformTime::Seconds() - Start) * 1000.;
			Start = 0.;
			++FirstUses;
			Missing += int32(!bLoaded);
		}

		void Report() const
		{
			if (!bTrace || Paths.IsEmpty()) { return; }
			UE_LOG(LogTemp, Display, TEXT("[meridian-read-ahead] window=%d planned=%d requested=%d first_uses=%d ready=%d missing=%d submit_ms=%.2f first_load_ms=%.2f"),
				2 * PageSize, Paths.Num(), Submitted, FirstUses, Ready, Missing, SubmitMs, MeshMs);
		}

	private:
		void Queue(int32 Index)
		{
			if (PageSize == 0 || Next >= Paths.Num()) { return; }
			// Keep the current page and the next page alive. Completed
			// components already own their meshes when a page rolls over.
			const int32 Page = Index / PageSize;
			Next = FMath::Max(Next, Page * PageSize);
			while (Next < Paths.Num() && Next / PageSize <= Page + 1)
			{
				const double Begin = bTrace ? FPlatformTime::Seconds() : 0.;
				const int32 Count = FMath::Min(PageSize, Paths.Num() - Next);
				auto& Ticket = Tickets[(Next / PageSize) % 2];
				Ticket.Reset();
				TArray<FSoftObjectPath> Targets;
				Targets.Append(Paths.GetData() + Next, Count);
				Ticket = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Targets));
				// A failed request still takes the usual synchronous path.
				if (Ticket.IsValid()) { Submitted += Count; }
				Next += Count;
				if (bTrace) { SubmitMs += (FPlatformTime::Seconds() - Begin) * 1000.; }
			}
		}

		TArray<FSoftObjectPath> Paths;
		TMap<int32, int32> Order;
		TSharedPtr<FStreamableHandle> Tickets[2];
		int32 PageSize = 0, Next = 0, Last = INDEX_NONE;
		int32 Submitted = 0, FirstUses = 0, Ready = 0, Missing = 0;
		double Start = 0., MeshMs = 0., SubmitMs = 0.;
		bool bTrace = false;
	};
}
