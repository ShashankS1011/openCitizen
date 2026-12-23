#include "SpaceBodyClips.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBodyRig.h"

namespace
{
	/** Every clip we have for people, whole, as a tape like the game's own (SpaceBodyTape.cpp): one "person" for each. What joints do in captured
	 * motion is learned from it (Tools/qa/body/joints.py), and a clip that came wrong from its source is found in it. */
	void WriteWhole()
	{
		TArray<FAssetData> Found;
		FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get().GetAssetsByPath(TEXT("/Game/Animation/MetaHuman/Retargeted"), Found, true);
		Found.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });
		TUniquePtr<FArchive> File(IFileManager::Get().CreateFileWriter(*(FPaths::ProjectSavedDir()/TEXT("AutoQA/bodyclips.bin"))));
		if (!File) { return; }
		TArray<uint8> Bytes;
		const auto Add = [&Bytes](const auto& V) { Bytes.Append(reinterpret_cast<const uint8*>(&V), sizeof(V)); };
		uint16 Words = 0;
		const auto Word = [&](const FString& Text)
		{
			const auto Plain = StringCast<ANSICHAR>(*Text.Left(250));
			Add(uint8('W')); Add(Words); Add(uint8(Plain.Length())); Bytes.Append(reinterpret_cast<const uint8*>(Plain.Get()), Plain.Length());
			return Words++;
		};
		Add(uint32(0x50544231)); Add(uint32(SpaceBody::Count)); Add(uint32(sizeof(SpaceBody::FInput))); Add(int32(1));
		const uint16 Dress = Word(TEXT("SKM_Orbital_crew_averagemale"));
		constexpr double Rate = 15.;
		uint32 Frame = 0, Who = 0;
		for (const FAssetData& Each : Found)
		{
			const UAnimSequence* Clip = Cast<UAnimSequence>(Each.GetAsset());
			const USkeleton* Skeleton = Clip ? Clip->GetSkeleton() : nullptr;
			if (!Skeleton || Clip->IsValidAdditive()) { continue; }
			const FReferenceSkeleton& Rig = Skeleton->GetReferenceSkeleton();
			int32 Bones[SpaceBody::Count]; bool bAll = true;
			for (int32 B = 0; B < SpaceBody::Count; ++B) { Bones[B] = Rig.FindBoneIndex(SpaceBody::BoneName(B)); bAll &= Bones[B] != INDEX_NONE; }
			if (!bAll) { continue; }
			++Who;
			const uint16 Name = Word(FString::Printf(TEXT("-|0|%s|None|None|"), *Each.AssetName.ToString()));
			const double Length = Clip->GetPlayLength();
			TArray<FTransform> Whole; TArray<bool> Known;
			for (int32 F = 0; F <= FMath::FloorToInt(FMath::Min(Length, 20.)*Rate); ++F)
			{
				const FAnimExtractContext At(FMath::Min(F/Rate, Length), false);
				Whole.SetNum(Rig.GetNum()); Known.Init(false, Rig.GetNum());
				Whole[0] = FTransform::Identity; Known[0] = true;
				SpaceBody::FInput In;
				In.Dt = 1.f/Rate;
				In.Speed = static_cast<float>(Clip->ExtractRootMotionFromRange(FMath::Max(0., F/Rate-.5/Rate), FMath::Min(Length, F/Rate+.5/Rate), FAnimExtractContext(0., true)).GetLocation().Size2D()*Rate);
				Add(uint8('P')); Add(++Frame); Add(float(F/Rate)); Add(Who); Add(Dress); Add(Name); Add(In);
				TArray<uint8, TInlineAllocator<2000>> Pose;
				for (const int32 Bone : Bones)
				{
					TArray<int32, TInlineAllocator<16>> Chain;
					for (int32 I = Bone; !Known[I]; I = Rig.GetParentIndex(I)) { Chain.Add(I); }
					while (Chain.Num())
					{
						const int32 I = Chain.Pop();
						FTransform Own = Rig.GetRefBonePose()[I];
						Clip->GetBoneTransform(Own, FSkeletonPoseBoneIndex(I), At, false);
						Whole[I] = Own*Whole[Rig.GetParentIndex(I)]; Known[I] = true;
					}
					const FVector P = Whole[Bone].GetLocation(); const FQuat R = Whole[Bone].GetRotation().GetNormalized();
					const float V[3] = {float(P.X), float(P.Y), float(P.Z)}; const double Sign = R.W < 0. ? -32767. : 32767.;
					const int16 Q[4] = {int16(R.X*Sign), int16(R.Y*Sign), int16(R.Z*Sign), int16(R.W*Sign)};
					Pose.Append(reinterpret_cast<const uint8*>(V), sizeof(V)); Pose.Append(reinterpret_cast<const uint8*>(Q), sizeof(Q));
				}
				Bytes.Append(Pose); Bytes.Append(Pose);
			}
			if (Bytes.Num() > (4<<20)) { File->Serialize(Bytes.GetData(), Bytes.Num()); Bytes.Reset(); }
		}
		File->Serialize(Bytes.GetData(), Bytes.Num()); File->Close();
		UE_LOG(LogTemp, Display, TEXT("body clips: %u whole ones, %u poses"), Who, Frame);
	}
}

void SpaceBodyClips::Write()
{
	static bool bDone = false;
	if (bDone) { return; }
	bDone = true;
	if (FParse::Param(FCommandLine::Get(), TEXT("ClipTape"))) { WriteWhole(); }
	TArray<FAssetData> Found;
	const IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	Registry.GetAssetsByPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk"), Found);
	Registry.GetAssetsByPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"), Found);
	Found.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });
	static const TCHAR* const Bones[] = {TEXT("root"), TEXT("pelvis"), TEXT("foot_l"), TEXT("ball_l"), TEXT("foot_r"), TEXT("ball_r")};
	FString Out;
	int32 Clips = 0;
	for (const FAssetData& Each : Found)
	{
		const FString Name = Each.AssetName.ToString();
		const auto Has = [&Name](const TCHAR* Part) { return Name.Contains(Part); };
		const bool bRifle = Name.StartsWith(TEXT("MH_MM_Rifle_")) && (Has(TEXT("Jog_")) || Has(TEXT("Walk_")) || Has(TEXT("Turn"))) && !Has(TEXT("Lean")) && !Has(TEXT("RAW")) && !Has(TEXT("Spawn"));
		if (!bRifle && !Name.StartsWith(TEXT("MH_M_Relaxed_")) && !Name.StartsWith(TEXT("MH_M_Neutral_"))) { continue; }
		if (Name.Contains(TEXT("Crouch")) || Name.Contains(TEXT("Idle_Break"))) { continue; }
		const UAnimSequence* Clip = Cast<UAnimSequence>(Each.GetAsset());
		const USkeleton* Skeleton = Clip ? Clip->GetSkeleton() : nullptr;
		if (!Skeleton) { continue; }
		const FReferenceSkeleton& Rig = Skeleton->GetReferenceSkeleton();
		const double Length = Clip->GetPlayLength();
		const FTransform Moves = Clip->ExtractRootMotionFromRange(0., Length, FAnimExtractContext(0., true));
		Out += FString::Printf(TEXT("clip %s %.4f %d %d %d %.2f %.2f %.2f\n"), *Name, Length, Clip->HasRootMotion() ? 1 : 0, Clip->bForceRootLock ? 1 : 0, Clip->bLoop ? 1 : 0,
			Moves.GetLocation().X, Moves.GetLocation().Y, Moves.Rotator().Yaw);
		for (int32 F = 0; F <= FMath::FloorToInt(Length*30.); ++F)
		{
			const FAnimExtractContext At(FMath::Min(F/30., Length), false);
			FString Line = TEXT("f");
			for (const TCHAR* const Bone : Bones)
			{
				FTransform X = FTransform::Identity;
				for (int32 I = Rig.FindBoneIndex(Bone); I != INDEX_NONE; I = Rig.GetParentIndex(I))
				{
					FTransform Own = Rig.GetRefBonePose()[I];
					Clip->GetBoneTransform(Own, FSkeletonPoseBoneIndex(I), At, false);
					X = X*Own;
				}
				Line += FString::Printf(TEXT(" %.2f %.2f %.2f"), X.GetLocation().X, X.GetLocation().Y, Bone == Bones[0] ? X.Rotator().Yaw : X.GetLocation().Z);
			}
			Out += Line+TEXT("\n");
		}
		++Clips;
	}
	const FString Path = FPaths::ProjectSavedDir()/TEXT("AutoQA/body_clips.txt");
	FFileHelper::SaveStringToFile(Out, *Path);
	UE_LOG(LogTemp, Display, TEXT("body clips: %d written to %s"), Clips, *Path);
}
