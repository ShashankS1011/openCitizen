#include "SpaceMeridianWear.h"

#include "SpaceMeridianDistricts.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameters.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ScopeExit.h"

namespace SpaceMeridianWear
{
	FDeposits Deposits(float Wealth, float Wear, float Industry, float Retention, float WetLimit)
	{
		// The signed survey blends nearby trades. Keep those differences
		// continuous through the instance channels. Moderate use leaves
		// tracks before severe neglect starts to break up the finish.
		const float Age = .4f * (1.f - Wealth) + .6f * Wear;
		const float Use = FMath::SmoothStep(.17f, .61f, Age);
		const float Neglect = FMath::SmoothStep(.37f, .85f, Age);
		const float Load = FMath::SmoothStep(.11f, .8f, Industry) * (.2f + .55f * Use + .25f * Neglect);
		const float Damp = FMath::SmoothStep(.71f, 1.16f, Retention);
		// Kilns keep powder and chipped finishes. Wet quays get fewer
		// chalky deposits but more runoff. Keep busy shop thresholds worn
		// even where the lane itself is well drained.
		const float Water = .09f + .12f * Age + .055f * Use + Damp * (.34f + .28f * Use + .085f * Neglect);
		return {
			.065f + .2f * (Age + Use + Neglect + Load) + .065f * Damp * Neglect,
			.015f + .075f * Age + .15f * Neglect + .125f * Use + .365f * Load * (1.f - .63f * Damp),
			.015f + .05f * Age + .135f * Use + .1f * Neglect + .54f * Load + .12f * Damp * Use,
			FMath::Min(Water, FMath::Clamp(WetLimit, 0.f, .93f)),
			.065f + .235f * Age + .36f * Use + .07f * Neglect + .14f * Load
		};
	}

	static bool SharedSurface(const FString& Path)
	{
		if (Path.StartsWith(TEXT("/Game/Art/Modular/NightLane/SM_nl41_")))
		{
			// Occupied bays only. Keep lettering, glass, neon, awnings,
			// ducts, market trikes and other movable accessories together.
			static const TSet<FName> Tenants = {
				TEXT("SM_nl41_dye"), TEXT("SM_nl41_splice"), TEXT("SM_nl41_broth"), TEXT("SM_nl41_optic"),
				TEXT("SM_nl41_garden"), TEXT("SM_nl41_overhaul"), TEXT("SM_nl41_dispatch"), TEXT("SM_nl41_lung"),
				TEXT("SM_nl41_tap"), TEXT("SM_nl41_ice"), TEXT("SM_nl41_iris"), TEXT("SM_nl41_valve"),
				TEXT("SM_nl41_hatch"), TEXT("SM_nl41_drop")
			};
			FString Object;
			return Path.Split(TEXT("."), nullptr, &Object) && Tenants.Contains(FName(*Object));
		}
		if (Path.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_")))
		{
			// Prefer the large shop machinery and public furniture.
			// The roadside kit already has separate finishes by address.
			return Path.Contains(TEXT("/SM_ub49_extractor."))
				|| Path.Contains(TEXT("/SM_ub49_interchanger."))
				|| Path.Contains(TEXT("/SM_ub49_streetgoods_"))
				|| Path.Contains(TEXT("/SM_ub49_maison_"))
				|| Path.Contains(TEXT("/SM_ub49_courtgarden_"))
				|| Path.Contains(TEXT("/SM_ub49_kitchen_"))
				|| (Path.Contains(TEXT("/SM_ub49_streetlife_"))
					&& !Path.Contains(TEXT("/SM_ub49_streetlife_roadside_")));
		}
		return Path.StartsWith(TEXT("/Game/Art/Modular/MeridianTenants/SM_tn50_"))
			|| Path.StartsWith(TEXT("/Game/Art/Modular/MeridianFrontage/SM_fr46_"))
			|| Path.StartsWith(TEXT("/Game/Art/Modular/CourtCity/SM_cc41_"));
	}

	void FCollection::Prepare(const FRow& Paths, int32 ExtraKinds, const FSpaceMeridianDistricts& Wards,
		bool bUseStreetFinish)
	{
		// Original kind = 1000 * block + palette, including virtual topiary
		// blocks. Only a shared storefront needs additional HISM groups.
		if (Wards.IsEmpty() || ExtraKinds < 0 || Paths.Num() + int64(ExtraKinds) > MAX_int32 / 32000) { return; }
		Districts = &Wards;
		Stone.Load();
		bStreetFinish = bUseStreetFinish;
		bCleanMetals = !FParse::Param(FCommandLine::Get(), TEXT("PriorMeridianMetals"));
		Stride = (Paths.Num() + ExtraKinds) * 1000;
		Rules.SetNum(Paths.Num());
		for (int32 I = 0; I < Paths.Num(); ++I)
		{
			if (!Paths[I]) { continue; }
			const FString Path = Paths[I]->AsString();
			auto& Rule = Rules[I];
			const int32 Coats = Stone.Coats(Path);
			ON_SCOPE_EXIT { Rule.Coats = Coats; };
			if (const auto* Lot = Wards.Surface(Path))
			{
				// Paving groups have one signed representative. The pivot
				// may be in another neighbourhood or entirely over water.
				Rule = { EScope::Paving, Condition(Lot->Wealth, Lot->Wear) };
			}
			else if (Path.StartsWith(TEXT("/Game/Art/Modular/MeridianWorks/SM_ub49_lot")))
			{
				Rule.Scope = EScope::Building;
			}
			else if (SharedSurface(Path)) { Rule.Scope = EScope::Shared; }
		}
	}

	FGroup FCollection::Group(int32 Kind, int32 Block, const FRow& Instance) const
	{
		FGroup Out = Ward(Kind, Block, Instance);
		if (Rules.IsValidIndex(Block) && Rules[Block].Coats > 1 && Instance.Num() >= 5 && Kind >= 0 && Kind < Stride)
		{
			Out.Coat = SpaceMeridianStone::CoatAt(Instance[2]->AsNumber(), Instance[3]->AsNumber(), Rules[Block].Coats);
			Out.Key += Stride * 4 * Out.Coat;
		}
		return Out;
	}

	FGroup FCollection::Ward(int32 Kind, int32 Block, const FRow& Instance) const
	{
		if (!Rules.IsValidIndex(Block) || Instance.Num() < 5 || Kind < 0 || Kind >= Stride) { return { Kind }; }
		const FRule& Rule = Rules[Block];
		if (Rule.Scope == EScope::None) { return { Kind }; }
		if (Rule.Scope == EScope::Paving) { return { Kind, Rule.Fixed }; }
		const auto* Lot = Districts->At(FVector(Instance[2]->AsNumber(), Instance[3]->AsNumber(),
			Instance[4]->AsNumber()));
		if (!Lot) { return { Kind }; }
		const ECondition State = Condition(Lot->Wealth, Lot->Wear);
		if (Rule.Scope == EScope::Building) { return { Kind, State }; }
		return { Kind + Stride * static_cast<int32>(State), State };
	}

	static bool Read(const UMaterialInterface& Material, FPair& Pair)
	{
		return Material.GetScalarParameterValue(FName(TEXT("Wealth")), Pair.Wealth)
			&& Material.GetScalarParameterValue(FName(TEXT("Wear")), Pair.Wear)
			&& Pair.Wealth >= 0.f && Pair.Wealth <= 1.f && Pair.Wear >= 0.f && Pair.Wear <= 1.f;
	}

	static bool Supported(const UMaterialInterface& Material)
	{
		if (Material.IsA<UMaterialInstanceDynamic>() || Material.GetBlendMode() != BLEND_Opaque
			|| Material.GetNaniteOverride()) { return false; }
		const UMaterial* Parent = Material.GetMaterial();
		if (!Parent || Parent->GetPathName() != TEXT("/Game/Materials/PBR/M_SpaceGame_TieredMaster.M_SpaceGame_TieredMaster")) { return false; }
		const FString Name = Material.GetName();
		return Name.StartsWith(TEXT("MI_PBR_")) && !Name.Contains(TEXT("Foliage"))
			&& !Name.Contains(TEXT("Glass")) && !Name.Contains(TEXT("Leaf")) && !Name.Contains(TEXT("Bark"));
	}

	// Affect only the existing noise masks, never the source paint or its
	// normal map. Read the parent values once per pooled material. This
	// keeps bespoke pigment differences and skips missing parameters.
	static void Residue(UMaterialInstanceDynamic& Material)
	{
		auto Tone = [&Material](FName Name, const FLinearColor& Scale)
		{
			FLinearColor Source;
			if (Material.GetVectorParameterValue(Name, Source))
			{
				Material.SetVectorParameterValue(Name, Source * Scale);
			}
		};
		Tone(TEXT("GrimeColor"), FLinearColor(.40f, .49f, .60f));
		Tone(TEXT("DustColor"), FLinearColor(.64f, .76f, .94f));
		Tone(TEXT("RustColor"), FLinearColor(1.24f, 1.04f, .90f));
	}

	// Two of the stock metals are photographs of dirty metal: a mossy tread
	// plate stands in for cast iron, and every red paint has the same black
	// drips. On walls and doors they read as camouflage and stains. Put a plain
	// fine-grained base under the same colour. The master then places the
	// dirt itself: at the foot of a wall, below eaves, on edges and floors.
	struct FMetal { FLinearColor Mean; float Rough; bool bNeutral; };
	static const FMetal* DirtyScan(const UMaterialInterface& Material)
	{
		static const FMetal Tread = { FLinearColor(.049f, .034f, .012f), .59f, true };
		static const FMetal Drips = { FLinearColor(.181f, .049f, .027f), .82f, false };
		UTexture* Colour = nullptr;
		if (!Material.GetTextureParameterValue(FName(TEXT("ColTex")), Colour) || !Colour) { return nullptr; }
		const FName Scan = Colour->GetFName();
		return Scan == TEXT("T_PBR_DarkMetal_Col") ? &Tread : Scan == TEXT("T_PBR_PaintedSteel_Col") ? &Drips : nullptr;
	}

	static bool Refinish(UMaterialInstanceDynamic& Material)
	{
		const FMetal* Old = DirtyScan(Material);
		if (!Old) { return false; }
		static const TCHAR* Maps[][2] = { { TEXT("ColTex"), TEXT("Col") }, { TEXT("NorTex"), TEXT("Nor") },
			{ TEXT("RoughTex"), TEXT("Rough") }, { TEXT("AOTex"), TEXT("AO") }, { TEXT("DispTex"), TEXT("Disp") } };
		UTexture* Plain[UE_ARRAY_COUNT(Maps)]{};
		for (int32 I = 0; I < UE_ARRAY_COUNT(Maps); ++I)
		{
			// The plaster is evenly matt, which turns paint into plastic. The scuffs
			// and scratches of the titanium scan give a slight change of shine. On
			// dark iron they become hard-edged patches, so that stays even.
			const FString Name = FString(I == 2 && !Old->bNeutral ? TEXT("T_PBR_BrushedTitanium_") : TEXT("T_PBR_InteriorPlaster_")) + Maps[I][1];
			Plain[I] = LoadObject<UTexture>(nullptr, *(TEXT("/Game/Materials/PBR/Textures/") + Name + TEXT(".") + Name));
			if (!Plain[I]) { return false; }
		}
		FLinearColor Tint;
		float Bias = 0.f, Metal = -1.f, Relief = 0.f;
		if (!Material.GetVectorParameterValue(FName(TEXT("PrimaryTint")), Tint)
			|| !Material.GetScalarParameterValue(FName(TEXT("RoughBias")), Bias)
			|| !Material.GetScalarParameterValue(FName(TEXT("MetallicOverride")), Metal)
			|| !Material.GetScalarParameterValue(FName(TEXT("NormalStrength")), Relief)) { return false; }
		// The new base has another brightness. Keep the average of the old one.
		const FLinearColor Base(.407f, .366f, .350f);
		FLinearColor Look(Tint.R * Old->Mean.R, Tint.G * Old->Mean.G, Tint.B * Old->Mean.B, Tint.A);
		if (Old->bNeutral)
		{
			const float Light = 1.35f * Look.GetLuminance();
			Look = FLinearColor(.94f * Light, Light, 1.09f * Light, Tint.A);
		}
		for (int32 I = 0; I < UE_ARRAY_COUNT(Maps); ++I) { Material.SetTextureParameterValue(FName(Maps[I][0]), Plain[I]); }
		// The tread is in the metal map as well, and that map is also the
		// default of the master. Use an even map and one value for both controls.
		const float Gloss = Old->bNeutral ? .35f : Metal;
		Material.SetTextureParameterValue(FName(TEXT("MetalTex")), Plain[3]);
		if (Gloss >= 0.f)
		{
			Material.SetScalarParameterValue(FName(TEXT("MetallicOverride")), Gloss);
			Material.SetScalarParameterValue(FName(TEXT("MetallicScale")), Gloss);
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("TraceMeridianWear")))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-wear] plain metal from %s: metal %.2f->%.2f shine %.2f relief %.2f"),
				*Material.Parent->GetName(), Metal, Gloss, Old->Rough + Bias, Relief);
		}
		Material.SetVectorParameterValue(FName(TEXT("PrimaryTint")),
			FLinearColor(Look.R / Base.R, Look.G / Base.G, Look.B / Base.B, Tint.A));
		const float Shine = FMath::Clamp(Old->Rough + Bias, .3f, .9f);
		Material.SetScalarParameterValue(FName(TEXT("RoughBias")), Shine - (Old->bNeutral ? .921f : .66f));
		// On dark metal the shine is most of what one sees: less change there.
		Material.SetScalarParameterValue(FName(TEXT("RoughMin")), Shine - (Old->bNeutral ? .05f : .13f));
		Material.SetScalarParameterValue(FName(TEXT("RoughMax")), Shine + (Old->bNeutral ? .04f : .1f));
		Material.SetScalarParameterValue(FName(TEXT("NormalStrength")), .6f * Relief);
		return true;
	}

	void FCollection::Apply(UHierarchicalInstancedStaticMeshComponent& Shapes, FGroup Batch)
	{
		// Last of all, whatever the wear has set: the finish of this building, where a table names one.
		ON_SCOPE_EXIT { Stone.Fit(Shapes, Batch.Coat); };
		const bool bPlaced = Batch.State != ECondition::Original;
		if (!Districts || (!bPlaced && !bCleanMetals) || !Shapes.GetStaticMesh()) { return; }
		const int32 Band = bPlaced ? static_cast<int32>(Batch.State) - 1 : 3;
		if (bPlaced) { ++Groups[Band]; }
		const int32 Count = Shapes.GetNumMaterials();
		for (int32 I = 0; I < Count; ++I)
		{
			UMaterialInterface* Source = Shapes.GetStaticMesh()->GetMaterial(I);
			// Preserve explicit component overrides and separate Nanite looks.
			if (!Source || Shapes.GetMaterial(I) != Source || Shapes.GetNaniteAuditMaterial(I) != Source) { continue; }
			auto* Record = Stock.Find(Source);
			if (!Record)
			{
				Record = &Stock.Add(Source);
				Record->bEligible = Supported(*Source) && Read(*Source, Record->Authored);
				Record->bRefinish = bCleanMetals && Record->bEligible && DirtyScan(*Source);
			}
			if (!Record->bEligible || (!bPlaced && !Record->bRefinish)) { continue; }
			auto& Variant = Record->Variants[Band];
			const bool bCreate = !Variant.IsValid();
			if (bCreate)
			{
				auto* Surface = UMaterialInstanceDynamic::Create(Source, Shapes.GetOwner());
				if (!Surface) { ++Fallbacks; continue; }
				const FPair Target = Adjust(Record->Authored, Batch.State, bStreetFinish);
				Surface->SetScalarParameterValue(TEXT("Wealth"), Target.Wealth);
				Surface->SetScalarParameterValue(TEXT("Wear"), Target.Wear);
				if (bStreetFinish && Batch.State == ECondition::Weathered) { Residue(*Surface); }
				if (Record->bRefinish && Refinish(*Surface)) { ++Refinished; }
				FPair Actual{};
				if (!Read(*Surface, Actual) || !FMath::IsNearlyEqual(Target.Wealth, Actual.Wealth)
					|| !FMath::IsNearlyEqual(Target.Wear, Actual.Wear) || Surface->GetNaniteOverride())
				{
					++Fallbacks;
					continue;
				}
				Variant.Reset(Surface);
				++Instances;
			}
			Shapes.SetMaterial(I, Variant.Get());
			if (Shapes.GetMaterial(I) != Variant.Get() || Shapes.GetNaniteAuditMaterial(I) != Variant.Get())
			{
				Shapes.SetMaterial(I, nullptr);
				++Fallbacks;
				continue;
			}
			if (bCreate && Source->GetFName() == TEXT("MI_PBR_SCInt_StructuralRib")
				&& FParse::Param(FCommandLine::Get(), TEXT("TraceMeridianWear")))
			{
				FPair Shown{};
				Read(*Variant.Get(), Shown);
				UE_LOG(LogTemp, Display, TEXT("[meridian-wear] %s band=%d wealth=%.3f->%.3f wear=%.3f->%.3f"),
					*Source->GetName(), Band, Record->Authored.Wealth, Shown.Wealth, Record->Authored.Wear, Shown.Wear);
			}
			++Slots;
		}
	}

	void FCollection::Report() const
	{
		if (!Districts) { return; }
		Stone.Report();
		UE_LOG(LogTemp, Display, TEXT("[meridian-wear] maintained=%d working=%d weathered=%d slots=%d shared_materials=%d fallback=%d street_finish=%d clean_metals=%d"),
			Groups[0], Groups[1], Groups[2], Slots, Instances, Fallbacks, int32(bStreetFinish), Refinished);
	}
}
