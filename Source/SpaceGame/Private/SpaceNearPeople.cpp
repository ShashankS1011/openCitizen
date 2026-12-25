#include "SpaceNearPeople.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GroomAsset.h"
#include "GroomComponent.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "DynamicRHI.h"
#include "RenderTimer.h"
#include "SpaceSite.h"

bool SpaceNearPeople::Wanted()
{
	static const bool bWanted = FParse::Param(FCommandLine::Get(), TEXT("NearPeople"));
	return bWanted;
}

bool SpaceNearPeople::Parts()
{
	static const bool bParts = FParse::Param(FCommandLine::Get(), TEXT("PeopleParts"));
	return bParts;
}

void SpaceNearPeople::Weigh(const TArray<ASpaceNpc*>& Full, const double Now)
{
	enum { Whole, NoHair, NoFace, NoClothes, NoneAtAll, Ways };
	static const TCHAR* const Names[Ways] = {TEXT("whole"), TEXT("without hair"), TEXT("without faces"), TEXT("without clothes"), TEXT("without any")};
	static double Sum[Ways][3] = {}, Heads[Ways] = {}, Told = 0.;
	static int32 Count[Ways] = {};
	const int32 Way = static_cast<int32>(FMath::Fmod(Now, static_cast<double>(Ways)));
	for (const ASpaceNpc* Who : Full)
	{
		TInlineComponentArray<UPrimitiveComponent*> All(Who);
		for (UPrimitiveComponent* Part : All)
		{
			if (Part == Who->BodyMesh()) { continue; }
			const USkinnedMeshComponent* Skin = Cast<USkinnedMeshComponent>(Part);
			const bool bHair = Part->IsA<UGroomComponent>(), bFace = Skin && Skin->ComponentHasTag(TEXT("SpaceMetaHumanHead"));
			Part->SetHiddenInGame(Way == NoneAtAll || (Way == NoHair && bHair) || (Way == NoFace && bFace) || (Way == NoClothes && Skin && !bFace), false);
		}
	}
	// (The first part of each second still carries what the one before it left on the way.)
	if (FMath::Frac(Now) > .4)
	{
		Sum[Way][0] += FPlatformTime::ToMilliseconds(GGameThreadTime); Sum[Way][1] += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		Sum[Way][2] += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); Heads[Way] += Full.Num(); ++Count[Way];
	}
	if (FMath::Abs(Now-Told) < 12.) { return; }
	Told = Now;
	for (int32 I = 0; I < Ways; ++I)
	{
		if (Count[I]) { const double By = 1./Count[I]; UE_LOG(LogTemp, Display, TEXT("[people-parts] %s: game %.2f render %.2f gpu %.2f ms, %.1f in full, %d frames"), Names[I], Sum[I][0]*By, Sum[I][1]*By, Sum[I][2]*By, Heads[I]*By, Count[I]); }
	}
}

void SpaceNearPeople::Log(const ASpaceNpc& Who, const double DistanceCm, const int32 Rank, const bool bInPicture, const double FovDeg)
{
	FString Body = TEXT("none"), Hair = TEXT("none");
	int32 BodyLevel = -1;
	TInlineComponentArray<USkeletalMeshComponent*> Meshes(&Who);
	for (const USkeletalMeshComponent* Mesh : Meshes)
	{
		if (!Mesh->IsVisible() || !Mesh->GetSkeletalMeshAsset()) { continue; }
		const FString Name = Mesh->GetSkeletalMeshAsset()->GetName();
		const bool bPainted = Name.StartsWith(TEXT("SK_StreetWear_"));
		if (Body == TEXT("none") || bPainted || Name.StartsWith(TEXT("SKM_Orbital_"))) { Body = Name; BodyLevel = Mesh->GetPredictedLODLevel(); }
		float Cut = 0.f;
		if (bPainted && Mesh->GetMaterial(0) && Mesh->GetMaterial(0)->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Cut")), Cut)) { Hair = FString::Printf(TEXT("painted, cut %.0f"), Cut); }
	}
	TInlineComponentArray<UGroomComponent*> Grooms(&Who);
	for (const UGroomComponent* Groom : Grooms)
	{
		if (!Groom->GroomAsset || !Groom->IsVisible() || !Groom->GroomAsset->GetName().Contains(TEXT("Hair"))) { continue; }
		Hair = FString::Printf(TEXT("%s, %s, level %d"), *Groom->GroomAsset->GetName(), Groom->bUseCards ? TEXT("cards") : TEXT("single hairs"), Groom->GetForcedLOD());
	}
	// (A head is 23 cm high; a picture 1920 wide.)
	const double Pixels = 23./FMath::Max(DistanceCm, 30.)*960./FMath::Tan(FMath::DegreesToRadians(FovDeg*.5));
	UE_LOG(LogTemp, Display, TEXT("[near-people] %s %s %.1f m rank %d %s head %.0f px | %s body %s level %d | hair %s"), *Who.GetName(), *Who.Trade(), DistanceCm*.01, Rank,
		bInPicture ? TEXT("seen") : TEXT("unseen"), Pixels, Who.HasDistantBody() ? TEXT("simple") : TEXT("full"), *Body, BodyLevel, *Hair);
}
