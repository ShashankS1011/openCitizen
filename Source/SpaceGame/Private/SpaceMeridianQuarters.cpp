#include "SpaceMeridianQuarters.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceMeridianWindward.h"
#include "SpaceMeridianRenewal.h"
#include "SpacePlaceLayer.h"
#include "SpaceQuarterStamp.h"
#include "SpaceQuarterLights.h"

namespace SpaceMeridianQuarters
{
	using namespace SpacePlaceLayer;

	static bool Pinned(const FString& Source, const TCHAR* Expected)
	{
		const FTCHARToUTF8 Bytes(*Source);
		FSHAHash Hash;
		FSHA1::HashBuffer(Bytes.Get(), Bytes.Length(), Hash.Hash);
		return Hash.ToString().Equals(Expected, ESearchCase::IgnoreCase);
	}

	// Register an existing concourse on its terrace after the original city
	// layers have resolved their addresses. The low portal's stairs belong to
	// tier 3, so earlier comparison levels retain the whole old assembly.
	static bool ConcourseFloors(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Instances)
	{
		if (Level < 3 || !Plan->HasField(TEXT("concourse_floors"))) { return true; }
		const FRows* Changes = nullptr;
		if (!Plan->TryGetArrayField(TEXT("concourse_floors"), Changes) || Changes->IsEmpty()) { return false; }
		int32 Prev = INDEX_NONE;
		for (const auto& Value : *Changes)
		{
			const FRows *Change = nullptr, *Old = nullptr;
			int32 I = INDEX_NONE, Kind = INDEX_NONE;
			if (!Value->TryGetArray(Change) || !Numbers(Change,6) ||
				!SpaceMeridianRenewal::Index((*Change)[0],I) || I <= Prev || !Instances.IsValidIndex(I) ||
				!Instances[I]->TryGetArray(Old) || !Numbers(Old,6) ||
				!SpaceMeridianRenewal::Index((*Old)[0],Kind) || !Ids.IsValidIndex(Kind) ||
				Ids[Kind]->AsString() != TEXT("urb_transit_hub_plaza_48m")) { return false; }
			for (int32 J=1; J<=4; ++J)
			{
				if ((*Old)[J+1]->AsNumber() != (*Change)[J]->AsNumber()) { return false; }
			}
			if (FMath::Abs((*Change)[5]->AsNumber()-(*Old)[4]->AsNumber()) > 4.) { return false; }
			FRows Fitted = *Old;
			Fitted[4] = (*Change)[5];
			Instances[I] = MakeShared<FJsonValueArray>(MoveTemp(Fitted));
			Prev = I;
		}
		return true;
	}

	static bool Assemble(const FString& Directory, const FString& Base, const FDoc& Report, int32 Level,
		TSharedPtr<FSpaceQuarterLights>& Lights)
	{
		FString Text;
		FDoc Plan;
		FString Schema, Parent;
		// Match the cook to both immutable files. This also catches old loose
		// reports and half-installed updates before any cells are appended.
		if (!Report || !Pinned(Base, SpaceQuarterStamp::Parent) ||
			!FFileHelper::LoadFileToString(Text, *(Directory / TEXT("meridian_next_quarters_v1.json"))) ||
			!Pinned(Text, SpaceQuarterStamp::Layout) ||
			!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan ||
			!Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_quarters_v1") ||
			!Plan->TryGetStringField(TEXT("site"), Parent) || Parent != TEXT("meridian_next_v2"))
		{
			return false;
		}
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances")})
		{
			const FRows *Existing = nullptr, *Layer = nullptr;
			if (!Report->TryGetArrayField(Key, Existing) || !Plan->TryGetArrayField(Key, Layer)
				|| Existing->IsEmpty() || Layer->IsEmpty()) { return false; }
		}
		const FRows* Bounds = nullptr;
		int32 Required = 0;
		if (!Plan->TryGetNumberField(TEXT("package_count"), Required) || Required < 1 ||
			!Plan->TryGetArrayField(TEXT("cuts"), Bounds) || !Numbers(Bounds, 3))
		{
			return false;
		}
		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, Required, Blocks, Ids, Extra)) { return false; }
		int32 Prior = 0;
		int32 Count = 0;
		for (int32 I = 0; I < Bounds->Num(); ++I)
		{
			int32 Limit = 0;
			if (!(*Bounds)[I]->TryGetNumber(Limit) || Limit < Prior || Limit > Extra.Num()) { return false; }
			if (I < Level) { Count = Limit; }
			Prior = Limit;
		}
		if (Prior != Extra.Num() || Count <= 0) { return false; }
		FRows Current = Report->GetArrayField(TEXT("instances"));
		if (!SpaceMeridianRenewal::Stage(Plan, Level, Ids, Current) ||
			!ConcourseFloors(Plan, Level, Ids, Current)) { return false; }
		// Retain the signed local field for the existing streets as well as
		// these additions. Only the site build uses the contours.
		for (const TCHAR* Name : { TEXT("wards"), TEXT("paving_profiles") })
		{
			const FRows* Values=nullptr;
			if (Plan->TryGetArrayField(Name,Values)) { Report->SetArrayField(Name,*Values); }
		}
		Lights = FSpaceQuarterLights::Read(Plan, Count);
		Extra.SetNum(Count, EAllowShrinking::No);
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Current.Append(MoveTemp(Extra));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Current));
		UE_LOG(LogTemp, Display, TEXT("[quarters] level=%d added=%d plots=%d markets=%d passages=%d crossings=%d"),
			Level, Count, Plan->GetIntegerField(TEXT("plots")), Plan->GetIntegerField(TEXT("markets")),
			Plan->GetIntegerField(TEXT("passages")), Plan->GetIntegerField(TEXT("crossings")));
		return true;
	}

	TSharedPtr<FSpaceQuarterLights> Apply(const FString& Name, const FString& Directory, const FString& Base, const FDoc& Report)
	{
		if (Name != TEXT("meridian_next_v2") || !FParse::Param(FCommandLine::Get(), TEXT("MeridianQuarters"))) { return {}; }
		TSharedPtr<FSpaceQuarterLights> Lights;
		int32 Level = 3;
		FParse::Value(FCommandLine::Get(), TEXT("MeridianQuarterLevel="), Level);
		if (Level > 0 && !Assemble(Directory, Base, Report, FMath::Min(Level, 3), Lights))
		{
			UE_LOG(LogTemp, Warning, TEXT("[quarters] Base, kit or layout mismatch. Keeping existing blocks."));
		}
		return Lights;
	}

	void Configure(const FString& MeshPath, UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianMerchants/SM_mk47_")))
		{
			// Stock sits inside the host shop's worktop or above the clear headroom.
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			Shapes.bAffectDistanceFieldLighting = false;
			if (MeshPath.EndsWith(TEXT("_vapor_broth")))
			{
				Shapes.SetCastShadow(false);
				if (FParse::Param(FCommandLine::Get(), TEXT("NoMerchantSteam")))
				{
					Shapes.SetVisibility(false);
				}
			}
			return;
		}
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_loft_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_sorting_")))
		{
			// The host building still provides collision. Its cladding casts shadows.
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			return;
		}
		const bool bWorksOverlay = MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_")) &&
			(MeshPath.EndsWith(TEXT("_grade")) || MeshPath.EndsWith(TEXT("_intake")) || MeshPath.EndsWith(TEXT("_diffuser")));
		if (bWorksOverlay || MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianPaving/SM_")) ||
			(MeshPath.StartsWith(TEXT("/Game/Art/Modular/Exchange44/SM_ex44_")) && MeshPath.EndsWith(TEXT("_glass"))))
		{
			// Inlaid finishes ride above the original terrace. The exchange
			// glass is backed by the exact hull collision of its host.
			Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shapes.SetCanEverAffectNavigation(false);
			Shapes.SetCastShadow(false);
			Shapes.bAffectDistanceFieldLighting = false;
			return;
		}
		if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/CourtCity/SM_cc41_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianFrontage/SM_fr46_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianCorners/SM_cr48_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/StairCourt/SM_sc42_")) ||
			MeshPath.StartsWith(TEXT("/Game/Art/Modular/MeridianBeacons/SM_mb43_")))
		{
			// Only the window material is shared. These are real inhabited shells
			// with a walkable pavement, shops, roof and an explicit collision mesh.
			SpaceMeridianWindward::FitBays(Shapes);
		}
		else if (MeshPath.StartsWith(TEXT("/Game/Art/Modular/NightLane/SM_nl41_")))
		{
			if (MeshPath.EndsWith(TEXT("_galley")) || MeshPath.EndsWith(TEXT("_silk")) ||
				MeshPath.EndsWith(TEXT("_arcade")) || MeshPath.EndsWith(TEXT("_balcony")))
			{
				SpaceMeridianWindward::FitBays(Shapes);
			}
			const bool bLetters = MeshPath.Contains(TEXT("/SM_nl41_word_"));
			const bool bFabric = MeshPath.Contains(TEXT("/SM_nl41_cape"));
			if (bLetters || bFabric || MeshPath.EndsWith(TEXT("_glass")))
			{
				Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Shapes.SetCanEverAffectNavigation(false);
				Shapes.bAffectDistanceFieldLighting = false;
				if (!bFabric) { Shapes.SetCastShadow(false); }
			}
		}
	}
}
