#include "SpaceFrontierMargins.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceSite.h"
#include "UObject/StrongObjectPtr.h"

namespace SpaceFrontierMargins
{
	using FRows = TArray<TSharedPtr<FJsonValue>>;
	using FDoc = TSharedPtr<FJsonObject>;

	struct FModule
	{
		TStrongObjectPtr<UStaticMesh> Mesh;
		TArray<FTransform> Poses;
		bool bSolid = false;
	};

	struct FPanel
	{
		FVector PositionM, Normal, Across, Tint;
		double WidthM, HeightM, Lumens, ReachM;
	};

	static bool VectorField(const FDoc& Part, const TCHAR* Field, FVector& Out)
	{
		const FRows* Row = nullptr;
		return Part->TryGetArrayField(Field, Row) && Row && Row->Num() == 3
			&& (*Row)[0]->TryGetNumber(Out.X) && (*Row)[1]->TryGetNumber(Out.Y)
			&& (*Row)[2]->TryGetNumber(Out.Z) && !Out.ContainsNaN();
	}

	static bool ReadPanel(const FDoc& Part, const FDoc& Modules, FPanel& Panel)
	{
		FString Host;
		return Part && Part->TryGetStringField(TEXT("module"), Host) && Modules->HasField(Host)
			&& VectorField(Part, TEXT("point"), Panel.PositionM) && VectorField(Part, TEXT("aim"), Panel.Normal)
			&& VectorField(Part, TEXT("axis"), Panel.Across) && VectorField(Part, TEXT("colour"), Panel.Tint)
			&& FMath::Abs(Panel.Normal.SizeSquared() - 1.) < 1.e-5
			&& FMath::Abs(Panel.Across.SizeSquared() - 1.) < 1.e-5
			&& FMath::Abs(FVector::DotProduct(Panel.Normal, Panel.Across)) < 1.e-5
			&& Part->TryGetNumberField(TEXT("width_m"), Panel.WidthM) && Panel.WidthM > .1 && Panel.WidthM < 4.
			&& Part->TryGetNumberField(TEXT("height_m"), Panel.HeightM) && Panel.HeightM > .05 && Panel.HeightM < .4
			&& Part->TryGetNumberField(TEXT("lumens"), Panel.Lumens) && Panel.Lumens > 0. && Panel.Lumens <= 110000.
			&& Part->TryGetNumberField(TEXT("reach_m"), Panel.ReachM) && Panel.ReachM >= 1. && Panel.ReachM < 9.;
	}

	static bool HasFinishes(UStaticMesh& Mesh, const FRows& Names)
	{
		if (Names.IsEmpty() || Mesh.GetStaticMaterials().Num() != Names.Num()) { return false; }
		TSet<FString> Wanted;
		for (const auto& Slot : Names)
		{
			FString Key;
			if (!Slot->TryGetString(Key) || !Key.StartsWith(TEXT("MI_"))) { return false; }
			Wanted.Add(TEXT("/Game/Materials/PBR/Instances/") + Key + TEXT(".") + Key);
		}
		for (int32 Index = 0; Index < Names.Num(); ++Index)
		{
			const UMaterialInterface* Material = Mesh.GetMaterial(Index);
			if (!Material || !Wanted.Remove(Material->GetPathName())) { return false; }
		}
		return Wanted.IsEmpty();
	}

	static bool Read(const FString& SiteName, TArray<FModule>& Modules, TArray<FPanel>& Lamps)
	{
		const FString File = FPaths::ProjectContentDir() / TEXT("Places/frontier_margins_v1.json");
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *File) || Bytes.IsEmpty()) { return false; }
		FSHAHash Digest;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Digest.Hash);
		if (!Digest.ToString().Equals(TEXT("228775be8a62a0628ba65ab50f0d60846c314df8"), ESearchCase::IgnoreCase))
		{ return false; }

		FString Text, Schema, Parent;
		FFileHelper::BufferToString(Text, Bytes.GetData(), Bytes.Num());
		FDoc Root;
		const FDoc *Sites = nullptr, *Here = nullptr, *Parts = nullptr, *Slots = nullptr;
		const FRows *Solid = nullptr, *Lights = nullptr;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root
			|| !Root->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("frontier_margins_v1")
			|| !Root->TryGetStringField(TEXT("frontier_sha1"), Parent)
			|| Parent != TEXT("03ec7f2f10c1de9d02d97d35f6bab2cb1170a61f")
			|| !Root->TryGetObjectField(TEXT("sites"), Sites) || !Sites || !*Sites
			|| !(*Sites)->TryGetObjectField(SiteName, Here) || !Here || !*Here
			|| !(*Here)->TryGetObjectField(TEXT("parts"), Parts) || !Parts || !*Parts || (*Parts)->Values.IsEmpty()
			|| !(*Here)->TryGetObjectField(TEXT("materials"), Slots) || !Slots || !*Slots
			|| !(*Here)->TryGetArrayField(TEXT("solid"), Solid) || !Solid
			|| !(*Here)->TryGetArrayField(TEXT("lights"), Lights) || !Lights || Lights->IsEmpty()) { return false; }
		TSet<FString> Bodies;
		for (const auto& Value : *Solid) { Bodies.Add(Value->AsString()); }
		for (const auto& Item : *Lights)
		{
			if (!Item || Item->Type != EJson::Object || !ReadPanel(Item->AsObject(), *Parts, Lamps.AddDefaulted_GetRef()))
			{ return false; }
		}
		// Load and verify the complete group before installing ground or lights.
		Modules.Reserve((*Parts)->Values.Num());
		for (const auto& Item : (*Parts)->Values)
		{
			const FString Key(Item.Key);
			const FRows *Rows = nullptr, *Finishes = nullptr;
			if (!Key.StartsWith(TEXT("fm01_")) || !Item.Value->TryGetArray(Rows) || !Rows || Rows->IsEmpty()
				|| !(*Slots)->TryGetArrayField(Key, Finishes) || !Finishes) { return false; }
			const FString Package = TEXT("/Game/Art/Modular/FrontierMargins/SM_") + Key;
			const FString Object = Package + TEXT(".SM_") + Key;
			FModule& Piece = Modules.AddDefaulted_GetRef();
			Piece.bSolid = Bodies.Contains(Key);
			Piece.Mesh.Reset(LoadObject<UStaticMesh>(nullptr, *Object));
			if (!Piece.Mesh.IsValid() || !HasFinishes(*Piece.Mesh.Get(), *Finishes)
				|| (Piece.bSolid && (!FPackageName::DoesPackageExist(Package + TEXT("_c"))
					|| !Piece.Mesh->GetBodySetup()
					|| Piece.Mesh->GetBodySetup()->CollisionTraceFlag != CTF_UseComplexAsSimple)))
			{
				UE_LOG(LogTemp, Warning, TEXT("[frontier-margins] Missing mesh, finish or body %s"), *Package);
				return false;
			}
			for (const auto& Value : *Rows)
			{
				const FRows* Row = nullptr;
				double X, Y, Z, Yaw;
				if (!Value->TryGetArray(Row) || !Row || Row->Num() != 4
					|| !(*Row)[0]->TryGetNumber(X) || !(*Row)[1]->TryGetNumber(Y)
					|| !(*Row)[2]->TryGetNumber(Z) || !(*Row)[3]->TryGetNumber(Yaw)) { return false; }
				Piece.Poses.Add(ASpaceSite::InstanceLocalTransform(FVector(X, Y, Z), Yaw, 0., 0., 1., false));
			}
		}
		return true;
	}

	static void Aim(URectLightComponent& Light, const FPanel& Panel)
	{
		Light.SetRelativeLocation(ASpaceSite::SiteLocalCm(Panel.PositionM, false));
		Light.SetRelativeRotation(FRotationMatrix::MakeFromXY(
			ASpaceSite::SiteLocalDirection(Panel.Normal, false),
			ASpaceSite::SiteLocalDirection(Panel.Across, false)).Rotator());
		Light.SetIntensityUnits(ELightUnits::Lumens);
		Light.SetIntensity(static_cast<float>(Panel.Lumens));
		Light.SetLightColor(FLinearColor(Panel.Tint));
		Light.SetSourceWidth(static_cast<float>(Panel.WidthM * 100.));
		Light.SetSourceHeight(static_cast<float>(Panel.HeightM * 100.));
		Light.SetAttenuationRadius(static_cast<float>(Panel.ReachM * 100.));
		Light.SetBarnDoorAngle(76.f);
		Light.SetBarnDoorLength(8.f);
		Light.SetSpecularScale(.52f);
		Light.SetVolumetricScatteringIntensity(0.f);
		Light.SetCastShadows(false);
		Light.bAffectTranslucentLighting = false;
		Light.MaxDrawDistance = Panel.ReachM < 4. ? 4000.f : 6400.f;
		Light.MaxDistanceFadeRange = 1450.f;
	}

	static void Discard(ASpaceSite& Site, USceneComponent& Part)
	{
		Site.RemoveInstanceComponent(&Part);
		Part.DestroyComponent();
	}

	void Release(ASpaceSite& Site)
	{
		const FName Mark(TEXT("FrontierMarginsV1"));
		if (!Site.ActorHasTag(Mark)) { return; }
		TInlineComponentArray<USceneComponent*> Existing;
		Site.GetComponents(Existing);
		for (auto* Part : Existing)
		{
			if (Part && Part->ComponentHasTag(Mark)) { Discard(Site, *Part); }
		}
		Site.Tags.Remove(Mark);
	}

	void Fit(ASpaceSite& Site, const FString& SiteName)
	{
		if (!FParse::Param(FCommandLine::Get(), TEXT("FrontierMargins"))
			|| !Site.ActorHasTag(FName(TEXT("FrontierWorksV1"))) || !Site.GetRootComponent()) { return; }

		TArray<FModule> Modules;
		TArray<FPanel> Lamps;
		if (!Read(SiteName, Modules, Lamps))
		{
			UE_LOG(LogTemp, Warning, TEXT("[frontier-margins] %s active=0 stale or incomplete, retaining Frontier Works"), *SiteName);
			return;
		}

		const FName Mark(TEXT("FrontierMarginsV1"));
		TArray<USceneComponent*> Added;
		auto Own = [&](USceneComponent* Part)
		{
			Site.AddInstanceComponent(Part);
			Added.Add(Part);
			Part->ComponentTags.Add(Mark);
			Part->SetupAttachment(Site.GetRootComponent());
			Part->SetMobility(EComponentMobility::Movable);
		};
		auto RollBack = [&]()
		{
			for (auto* Part : Added) { Discard(Site, *Part); }
			UE_LOG(LogTemp, Warning, TEXT("[frontier-margins] %s active=0 registration failed"), *SiteName);
		};

		int32 Placements = 0, Solids = 0;
		for (const FModule& Piece : Modules)
		{
			auto* Batch = NewObject<UInstancedStaticMeshComponent>(&Site);
			Own(Batch);
			Batch->SetStaticMesh(Piece.Mesh.Get());
			Batch->SetCanEverAffectNavigation(false);
			Batch->SetGenerateOverlapEvents(false);
			Batch->SetCollisionProfileName(Piece.bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
			Batch->AddInstances(Piece.Poses, false, false, false);
			Batch->RegisterComponent();
			if (!Batch->IsRegistered() || Batch->GetInstanceCount() != Piece.Poses.Num())
			{ RollBack(); return; }
			Placements += Piece.Poses.Num();
			Solids += Piece.bSolid ? Piece.Poses.Num() : 0;
		}
		for (const FPanel& Panel : Lamps)
		{
			auto* Bar = NewObject<URectLightComponent>(&Site);
			Own(Bar);
			Aim(*Bar, Panel);
			Bar->RegisterComponent();
			if (!Bar->IsRegistered()
				|| FVector::Dist(Bar->GetComponentLocation(), Site.ToWorld(Panel.PositionM)) > .5
				|| FVector::DotProduct(Bar->GetForwardVector(), Site.ToWorldDirection(Panel.Normal)) < .99999
				|| FVector::DotProduct(Bar->GetRightVector(), Site.ToWorldDirection(Panel.Across)) < .99999)
			{ RollBack(); return; }
		}
		Site.Tags.AddUnique(Mark);
		UE_LOG(LogTemp, Display, TEXT("[frontier-margins] %s active=1 groups=%d placements=%d solids=%d lamps=%d"),
			*SiteName, Modules.Num(), Placements, Solids, Lamps.Num());
	}
}
