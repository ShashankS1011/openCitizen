#pragma once

#include "SpaceBodyStride.h"
#include "SpaceFightFeet.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace SpaceBody
{
	/** What lies in a folder, by name. Asked for once: each of the dozen sets listed its folder anew, 13 to 19 ms in the frame it was first wanted. */
	inline const TArray<FAssetData>& Listed(const TCHAR* Folder)
	{
		static TMap<FName, TArray<FAssetData>> Known;
		TArray<FAssetData>& Found = Known.FindOrAdd(Folder);
		if (Found.IsEmpty())
		{
			const double Then = FPlatformTime::Seconds();
			FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get().GetAssetsByPath(Folder, Found);
			Found.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });
			UE_LOG(LogTemp, Display, TEXT("[steps] %d clips listed in %s: %.1f ms, frame %llu"), Found.Num(), Folder, 1000.*(FPlatformTime::Seconds()-Then), static_cast<uint64>(GFrameCounter));
		}
		return Found;
	}
	/** While the first person is still being made, nobody sees it. */
	inline void ListAll()
	{
		static bool bDone = false;
		if (bDone) { return; }
		bDone = true;
		if (FParse::Param(FCommandLine::Get(), TEXT("PriorTakeList"))) { return; }
		for (const TCHAR* Folder : {TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk"), TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog"), TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"), TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/CQC")}) { Listed(Folder); }
	}

	/** The takes of one folder, read once: found by name, loaded in the background, and measured one a frame. */
	struct FTakes
	{
		using FKindOf = EStride (*)(const FString& Name);

		const TCHAR* Folder = nullptr;
		FKindOf KindOf = nullptr;
		bool bSwings = false;   // when the feet are in the air is asked for as well
		void (*Trim)(FStrideTake& Take) = nullptr; // what of it may be used, where that is another part than usual
		std::vector<FStrideTake> All;
		TArray<SpaceFight::FSwings> Swings; // one for each clip
		TArray<TStrongObjectPtr<UAnimSequence>> Clips;
		TArray<FSoftObjectPath> Paths;
		TArray<EStride> Kinds;
		TSharedPtr<FStreamableHandle> Coming;
		int32 Next = 0;
		uint64 Frame = 0;
		bool bAsked = false;

		FTakes(const TCHAR* InFolder, FKindOf InKindOf, bool bInSwings = false) : Folder(InFolder), KindOf(InKindOf), bSwings(bInSwings) {}

		bool Ready()
		{
			if (!bAsked)
			{
				bAsked = true;
				for (const FAssetData& Each : Listed(Folder))
				{
					if (const EStride Kind = KindOf(Each.AssetName.ToString()); Kind != EStride::None) { Paths.Add(Each.ToSoftObjectPath()); Kinds.Add(Kind); }
				}
				if (Paths.Num()) { Coming = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths); }
			}
			if (Next >= Paths.Num()) { return !All.empty(); }
			if (!Coming.IsValid() || !Coming->HasLoadCompleted() || Frame == GFrameCounter) { return false; }
			Frame = GFrameCounter;
			Measure(Next++);
			return false;
		}

		void Measure(int32 Which)
		{
			UAnimSequence* Clip = Cast<UAnimSequence>(Paths[Which].ResolveObject());
			const USkeleton* Skeleton = Clip ? Clip->GetSkeleton() : nullptr;
			if (!Skeleton) { return; }
			const FReferenceSkeleton& Rig = Skeleton->GetReferenceSkeleton();
			const auto Where = [&](const TCHAR* Bone, double At)
			{
				FTransform X = FTransform::Identity;
				for (int32 I = Rig.FindBoneIndex(Bone); I != INDEX_NONE; I = Rig.GetParentIndex(I))
				{
					FTransform Own = Rig.GetRefBonePose()[I];
					Clip->GetBoneTransform(Own, FSkeletonPoseBoneIndex(I), FAnimExtractContext(At, false), false);
					X = X*Own;
				}
				return X;
			};
			FStrideTake Take;
			Take.Kind = Kinds[Which];
			const double Length = Clip->GetPlayLength();
			for (int32 F = 0; F/FStrideTake::Rate <= Length; ++F)
			{
				const double At = F/FStrideTake::Rate;
				const FTransform Root = Where(TEXT("root"), At), Feet[2] = {Where(TEXT("foot_l"), At), Where(TEXT("foot_r"), At)};
				const FSpot Spot{Root.GetLocation().X, Root.GetLocation().Y, FMath::DegreesToRadians(Root.Rotator().Yaw)};
				FStance Stance;
				for (int32 S = 0; S < 2; ++S)
				{
					const FSpot At2 = Seen(Spot, {Feet[S].GetLocation().X, Feet[S].GetLocation().Y, 0.});
					Stance.Foot[S][0] = At2.X; Stance.Foot[S][1] = At2.Y;
				}
				Take.Root.push_back(Spot); Take.Feet.push_back(Stance);
			}
			Take.Measure();
			if (Take.Kind == EStride::None) { return; }
			if (Trim) { Trim(Take); }
			Take.Clip = Clips.Num();
			Clips.Emplace(Clip);
			Swings.Add(bSwings ? SpaceFight::FSwings::Of(Take) : SpaceFight::FSwings{});
			All.push_back(MoveTemp(Take));
		}
	};
}
