#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

// Hats, caps and wraps for people in frontier clothes (Tools/blender/build_headwear.py). One mesh per head, hung on the
// head bone, the same one on the portrait and on the figure in the distance. -NoHeadwear, -Hat=wrap puts one on everybody.
namespace SpaceHeadwear
{
	inline FString Package(const FString& Hat) { return TEXT("/Game/Characters/People/Headwear/SM_Head_") + Hat; }

	inline uint32 Mix(uint32 Value)
	{
		Value = (Value^(Value>>16))*2246822519u;
		Value = (Value^(Value>>13))*3266489917u;
		return Value^(Value>>16);
	}

	/** What this person has on their head, or nothing. Cut is the outfit ("hand_averagemale"). */
	inline FString Pick(const FString& Cut, const FString& Role, const FString& Region, const int32 Seed)
	{
		static const bool bNone = FParse::Param(FCommandLine::Get(), TEXT("NoHeadwear"));
		static const FString Everybody = []() { FString Line; FParse::Value(FCommandLine::Get(), TEXT("Hat="), Line); return Line; }();
		if (bNone || Seed == 0) { return FString(); }
		FString Line, Form;
		if (!Cut.Split(TEXT("_"), &Line, &Form)) { return FString(); }
		// Shares in percent. Whoever serves or cooks goes bareheaded.
		struct FShare { const TCHAR* Line; int32 Wrap, Cap, Knit, Brim; };
		static const FShare Shares[] = {{TEXT("rigger"), 0, 17, 17, 0}, {TEXT("drifter"), 28, 0, 0, 10}, {TEXT("broker"), 9, 0, 0, 0}, {TEXT("hand"), 6, 20, 12, 7},
			{TEXT("fitter"), 0, 18, 14, 0}, {TEXT("tunic"), 8, 0, 6, 6}, {TEXT("tabard"), 0, 0, 0, 9}};
		const FShare* Share = nullptr;
		for (const FShare& One : Shares) { if (Line == One.Line) { Share = &One; } }
		if (!Share) { return FString(); }
		static const TCHAR* Bare = TEXT(" bartender barkeep barista cook server scientist senate_aide dock_master ");
		FString Style = Everybody;
		if (Style.IsEmpty())
		{
			if (FString(Bare).Contains(TEXT(" ") + Role.ToLower() + TEXT(" "))) { return FString(); }
			const bool bShip = Region == TEXT("ship"), bSand = Region == TEXT("mos_karran");
			const int32 Wrap = bShip ? 0 : Share->Wrap*(bSand ? 2 : 1), Brim = bShip ? 0 : Share->Brim;
			int32 Roll = static_cast<int32>(Mix(static_cast<uint32>(Seed)*2654435761u^GetTypeHash(Form))%100u);
			if (Roll < Wrap) { Style = TEXT("wrap"); }
			else if ((Roll -= Wrap) < Share->Cap) { Style = TEXT("cap"); }
			else if ((Roll -= Share->Cap) < Share->Knit) { Style = TEXT("knit"); }
			else if (Roll-Share->Knit < Brim) { Style = TEXT("brim"); }
			else { return FString(); }
		}
		const FString Hat = Style + TEXT("_") + Form;
		return FPackageName::DoesPackageExist(Package(Hat)) ? Hat : FString();
	}

	struct FDye { FColor Cloth, Second; };
	/** The colour of it, for the figure in the distance too (SpaceFarCrowd.cpp). */
	inline const FDye& DyeOf(const int32 Seed)
	{
		// (None in a hue and lightness that skin has: a close cap in such a dye looks like a bare skull.)
		static const FDye Dyes[] = {
			{FColor(141, 128, 104), FColor(162, 147, 122)}, {FColor(92, 40, 38), FColor(118, 62, 56)}, {FColor(77, 90, 102), FColor(102, 117, 127)},
			{FColor(95, 97, 72), FColor(122, 122, 92)}, {FColor(112, 100, 56), FColor(138, 126, 80)}, {FColor(62, 41, 60), FColor(88, 64, 84)},
			{FColor(176, 166, 146), FColor(196, 187, 168)}, {FColor(66, 69, 73), FColor(90, 93, 97)}, {FColor(62, 92, 90), FColor(92, 120, 116)}};
		return Dyes[Mix(static_cast<uint32>(Seed)^0x5EA7u)%UE_ARRAY_COUNT(Dyes)];
	}

	inline UStaticMeshComponent* PutOn(USkeletalMeshComponent* On, AActor* Owner, const FString& Hat, const int32 Seed, const double Grow = 1.)
	{
		static const FName Bone(TEXT("head"));
		const USkeletalMesh* Shape = On ? On->GetSkeletalMeshAsset() : nullptr;
		if (!Shape || !Owner || Hat.IsEmpty()) { return nullptr; }
		const FReferenceSkeleton& Rig = Shape->GetRefSkeleton();
		int32 Index = Rig.FindBoneIndex(Bone);
		UStaticMesh* Mesh = Index == INDEX_NONE ? nullptr : LoadObject<UStaticMesh>(nullptr, *(Package(Hat) + TEXT(".SM_Head_") + Hat));
		if (!Mesh) { return nullptr; }
		// The hat is cut in the axes of the standing body about the head bone, so only the bone's own turn has to come off.
		FTransform Rest = FTransform::Identity;
		for (; Index != INDEX_NONE; Index = Rig.GetParentIndex(Index)) { Rest = Rest*Rig.GetRefBonePose()[Index]; }
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(Owner);
		Part->SetupAttachment(On, Bone);
		// The figure for a distance has its hair modelled on, thicker than a hat leaves room for: there the hat grows about the skull.
		const FQuat Turn = Rest.GetRotation().Inverse();
		Part->SetRelativeTransform(FTransform(Turn, Turn.RotateVector(FVector(0., 2.8, 7.6)*(1.-Grow)), Rest.GetScale3D().Reciprocal()*Grow));
		Part->SetStaticMesh(Mesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Part->ComponentTags.Add(TEXT("Headwear"));
		Part->SetCastShadow(On->CastShadow);
		Part->SetCullDistance(On->LDMaxDrawDistance);
		if (UMaterialInstanceDynamic* Cloth = Part->CreateDynamicMaterialInstance(0))
		{
			const FDye& Dye = DyeOf(Seed);
			const FLinearColor Main(Dye.Cloth);
			Cloth->SetVectorParameterValue(TEXT("FabricDrill"), Main);
			Cloth->SetVectorParameterValue(TEXT("FabricSecond"), FLinearColor(Dye.Second));
			Cloth->SetVectorParameterValue(TEXT("FabricShell"), FLinearColor(Main.R*.62f, Main.G*.62f, Main.B*.62f, 1.f));
		}
		return Part;
	}
}
