#include "SpaceFrontierWorks.h"
#include "SpaceFrontierMargins.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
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

namespace SpaceFrontierWorks
{
	using FRows = TArray<TSharedPtr<FJsonValue>>;
	using FDoc = TSharedPtr<FJsonObject>;

	struct FBatch
	{
		TStrongObjectPtr<UStaticMesh> Mesh;
		TArray<FTransform> Poses;
		bool bSolid = false;
	};

	// Check the exact source and the tested placement plan before exchanging even a planter.
	static bool Matches(const FString& Path, const FString& Expected)
	{
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.IsEmpty()) { return false; }
		FSHAHash Actual;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Actual.Hash);
		return Actual.ToString().Equals(Expected, ESearchCase::IgnoreCase);
	}

	static bool Read(const FString& Name, const FDoc& Report, FRows& Kept, TArray<FBatch>& Batches)
	{
		const FString Directory = FPaths::ProjectContentDir() / TEXT("Places");
		const FString Path = Directory / TEXT("frontier_works_v1.json");
		FString Text, Schema, Parent, Expected;
		FDoc Root;
		const FDoc *Sites = nullptr, *Site = nullptr, *Parts = nullptr;
		const FRows *Remove = nullptr, *Solid = nullptr;
		int32 ExpectedCuts = 0;
		if (!Report.IsValid() || !Report->TryGetStringField(TEXT("name"), Parent) || Parent != Name
			|| !Matches(Path, TEXT("03ec7f2f10c1de9d02d97d35f6bab2cb1170a61f"))
			|| !FFileHelper::LoadFileToString(Text, *Path)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root
			|| !Root->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("frontier_works_v1")
			|| !Root->TryGetObjectField(TEXT("sites"), Sites) || !Sites || !*Sites
			|| !(*Sites)->TryGetObjectField(Name, Site) || !Site || !*Site
			|| !(*Site)->TryGetStringField(TEXT("sha1"), Expected)
			|| !Matches(Directory / (Name + TEXT(".json")), Expected)
			|| !(*Site)->TryGetNumberField(TEXT("removed_count"), ExpectedCuts)
			|| !(*Site)->TryGetArrayField(TEXT("remove"), Remove) || !Remove
			|| !(*Site)->TryGetArrayField(TEXT("solid"), Solid) || !Solid
			|| !(*Site)->TryGetObjectField(TEXT("parts"), Parts) || !Parts || !*Parts
			|| (*Parts)->Values.IsEmpty()) { return false; }

		TSet<FString> Exchange, WithBodies;
		for (const auto& Value : *Remove)
		{
			const FString Item = Value->AsString();
			if (Item != TEXT("hab_canopy") && Item != TEXT("plaza_canopy") && Item != TEXT("planter"))
			{ return false; }
			Exchange.Add(Item);
		}
		if (Name == TEXT("tycho"))
		{
			if (ExpectedCuts || !Exchange.IsEmpty() || Report->HasField(TEXT("instances"))) { return false; }
		}
		else
		{
			const FRows *Rows = nullptr, *Blocks = nullptr;
			if (!Report->TryGetArrayField(TEXT("instances"), Rows) || !Rows
				|| !Report->TryGetArrayField(TEXT("blocks"), Blocks) || !Blocks) { return false; }
			Kept.Reserve(Rows->Num());
			for (const auto& Value : *Rows)
			{
				const FRows* Row = nullptr;
				int32 Index = INDEX_NONE;
				if (!Value->TryGetArray(Row) || !Row || Row->Num() != 6
					|| !(*Row)[0]->TryGetNumber(Index) || !Blocks->IsValidIndex(Index)) { return false; }
				if (!Exchange.Contains((*Blocks)[Index]->AsString())) { Kept.Add(Value); }
			}
			if (Rows->Num() - Kept.Num() != ExpectedCuts || !ExpectedCuts) { return false; }
		}

		for (const auto& Value : *Solid) { WithBodies.Add(Value->AsString()); }
		Batches.Reserve((*Parts)->Values.Num());
		for (const auto& Pair : (*Parts)->Values)
		{
			const FRows* Rows = nullptr;
			const FString PartName(Pair.Key);
			if (!PartName.StartsWith(TEXT("fw01_")) || !Pair.Value->TryGetArray(Rows) || !Rows || Rows->IsEmpty())
			{ return false; }
			const FString Package = TEXT("/Game/Art/Modular/FrontierWorks/SM_") + PartName;
			const FString Object = Package + TEXT(".SM_") + PartName;
			FBatch& Batch = Batches.AddDefaulted_GetRef();
			Batch.bSolid = WithBodies.Contains(PartName);
			Batch.Mesh.Reset(LoadObject<UStaticMesh>(nullptr, *Object));
			if (!Batch.Mesh.IsValid() || (Batch.bSolid && (!FPackageName::DoesPackageExist(Package + TEXT("_c"))
				|| !Batch.Mesh->GetBodySetup() || Batch.Mesh->GetBodySetup()->CollisionTraceFlag != CTF_UseComplexAsSimple)))
			{
				UE_LOG(LogTemp, Warning, TEXT("[frontier-works] unavailable visual or collision %s"), *Package);
				return false;
			}
			Batch.Poses.Reserve(Rows->Num());
			for (const auto& Value : *Rows)
			{
				const FRows* Row = nullptr;
				if (!Value->TryGetArray(Row) || !Row || Row->Num() != 4) { return false; }
				double X = 0., Y = 0., Z = 0., Yaw = 0.;
				if (!(*Row)[0]->TryGetNumber(X) || !(*Row)[1]->TryGetNumber(Y)
					|| !(*Row)[2]->TryGetNumber(Z) || !(*Row)[3]->TryGetNumber(Yaw)) { return false; }
				Batch.Poses.Add(ASpaceSite::InstanceLocalTransform(FVector(X,Y,Z),Yaw,0.,0.,1.,false));
			}
		}
		return true;
	}

	void Fit(ASpaceSite& Site, const FString& Name, const FDoc& Report)
	{
		SpaceFrontierMargins::Release(Site);
		const FName Installed(TEXT("FrontierWorksV1"));
		// Build can be called again on an existing site. Release only this
		// fitter's components before choosing the replacement or fallback.
		if (Site.ActorHasTag(Installed))
		{
			TInlineComponentArray<UInstancedStaticMeshComponent*> Previous;
			Site.GetComponents(Previous);
			for (auto* Part : Previous)
			{
				if (!Part || !Part->ComponentHasTag(Installed)) { continue; }
				Site.RemoveInstanceComponent(Part);
				Part->DestroyComponent();
			}
			Site.Tags.Remove(Installed);
		}
		if (Name != TEXT("world_frosthold") && Name != TEXT("world_tidewatch") && Name != TEXT("tycho"))
		{ return; }
		if (!FParse::Param(FCommandLine::Get(), TEXT("FrontierWorks"))) { return; }
		TArray<FBatch> Batches;
		FRows Kept;
		if (!Read(Name, Report, Kept, Batches))
		{
			UE_LOG(LogTemp, Warning, TEXT("[frontier-works] %s active=0 missing or stale kit, retaining original layout"), *Name);
			return;
		}
		// Let the actor own the components, independently of its legacy palette table.
		// This keeps Tycho's Blocks array empty so its indoor walking net still uses
		// the monolithic collision shell. The new physical surfaces use world collision.
		TArray<UInstancedStaticMeshComponent*> Made;
		int32 Count = 0, Bodies = 0;
		for (const FBatch& Batch : Batches)
		{
			auto* Group = NewObject<UInstancedStaticMeshComponent>(&Site);
			Site.AddInstanceComponent(Group);
			Made.Add(Group);
			Group->ComponentTags.Add(Installed);
			Group->SetupAttachment(Site.GetRootComponent());
			Group->SetMobility(EComponentMobility::Movable);
			Group->SetStaticMesh(Batch.Mesh.Get());
			Group->SetCanEverAffectNavigation(false);
			Group->SetGenerateOverlapEvents(false);
			Group->SetCollisionProfileName(Batch.bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
			Group->AddInstances(Batch.Poses, false, false, false);
			Group->RegisterComponent();
			if (!Group->IsRegistered() || Group->GetInstanceCount() != Batch.Poses.Num())
			{
				for (auto* Part : Made)
				{
					Site.RemoveInstanceComponent(Part);
					Part->DestroyComponent();
				}
				UE_LOG(LogTemp, Warning, TEXT("[frontier-works] %s active=0 registration failed, retaining original layout"), *Name);
				return;
			}
			Count += Batch.Poses.Num();
			Bodies += Batch.bSolid ? Batch.Poses.Num() : 0;
		}
		int32 Removed = 0;
		if (!Kept.IsEmpty())
		{
			Removed = Report->GetArrayField(TEXT("instances")).Num() - Kept.Num();
			Report->SetArrayField(TEXT("instances"), MoveTemp(Kept));
		}
		Site.Tags.AddUnique(Installed);
		SpaceFrontierMargins::Fit(Site, Name);
		UE_LOG(LogTemp, Display, TEXT("[frontier-works] %s active=1 groups=%d placements=%d bodies=%d exchanged=%d"),
			*Name, Made.Num(), Count, Bodies, Removed);
	}
}
