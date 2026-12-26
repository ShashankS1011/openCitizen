#include "SpaceFarCity.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceMeridianEdge.h"
#include "SpaceQuarterStamp.h"
#include "SpaceSite.h"

namespace SpaceFarCity
{
	bool Raise(AActor& Site)
	{
		// Accepted on 25 December: films from 20 km to 4 km, by day and by night. The way back is -PriorFarCity.
		// A layout on trial is not the one the tiles were made from.
		FString Trial;
		if (FParse::Param(FCommandLine::Get(), TEXT("PriorFarCity"))
			|| FParse::Value(FCommandLine::Get(), TEXT("QuarterTrial="), Trial)) { return false; }
		const FString Layout = SpaceQuarterStamp::Layout;
		// With the new edge the outer houses are lower, near and far.
		FString File = FPaths::ProjectContentDir() / FString::Printf(TEXT("Places/meridian_far_%s%s.json"), *Layout.Left(8), SpaceMeridianEdge::Stands() ? TEXT("_edge") : TEXT(""));
		if (SpaceMeridianEdge::Stands() && !FPaths::FileExists(File))
		{
			UE_LOG(LogTemp, Warning, TEXT("[far-city] missing %s, the far city shows the old edge"), *File);
			File = FPaths::ProjectContentDir() / FString::Printf(TEXT("Places/meridian_far_%s.json"), *Layout.Left(8));
		}
		FString Text;
		TSharedPtr<FJsonObject> Doc;
		if (!FFileHelper::LoadFileToString(Text, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Doc) || !Doc)
		{
			UE_LOG(LogTemp, Warning, TEXT("[far-city] missing %s, the city ends at 18 km as before"), *File);
			return false;
		}
		const FString For = Doc->GetStringField(TEXT("layout"));
		if (For != Layout)
		{
			UE_LOG(LogTemp, Error, TEXT("[far-city] REFUSED: made for layout %s, the city is %s"), *For, *Layout);
			return false;
		}
		double Take = Doc->GetNumberField(TEXT("take_over_m")) * 100.;
		FParse::Value(FCommandLine::Get(), TEXT("FarCityFrom="), Take);
		// Over this stretch the far city fades in by dither. The buildings stay until it is complete.
		const double Fade = Doc->GetNumberField(TEXT("fade_m")) * 100.;
		const double Full = Take + Fade;
		// Distances are measured to the middle of a tile, up to half a diagonal from its corner.
		const double Corner = Doc->GetNumberField(TEXT("tile_m")) * 50. * UE_SQRT_2 * 1.05;

		// Load everything first: half a far city is worse than none.
		TArray<TPair<UStaticMesh*, FVector>> Tiles;
		for (const TSharedPtr<FJsonValue>& Value : Doc->GetArrayField(TEXT("tiles")))
		{
			const TSharedPtr<FJsonObject> Tile = Value->AsObject();
			const FString Path = Tile->GetStringField(TEXT("path"));
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path);
			const TArray<TSharedPtr<FJsonValue>>& At = Tile->GetArrayField(TEXT("origin"));
			if (!Mesh || At.Num() != 3)
			{
				UE_LOG(LogTemp, Warning, TEXT("[far-city] missing %s, the city ends at 18 km as before"), *Path);
				return false;
			}
			// The place's own frame has its second axis turned round, as for every other part.
			Tiles.Emplace(Mesh, ASpaceSite::SiteLocalCm(FVector(At[0]->AsNumber(), At[1]->AsNumber(), At[2]->AsNumber()), true));
		}
		FActorSpawnParameters How;
		How.Owner = &Site;
		AActor* Far = Site.GetWorld()->SpawnActor<AActor>(How);
		if (!Far) { return false; }
		USceneComponent* Root = NewObject<USceneComponent>(Far);
		Root->SetMobility(EComponentMobility::Movable);
		Far->SetRootComponent(Root);
		Root->RegisterComponent();
		Far->AttachToActor(&Site, FAttachmentTransformRules::SnapToTargetIncludingScale);
		Far->SetActorEnableCollision(false);
		for (const auto& [Mesh, Origin] : Tiles)
		{
			// Nanite keeps a least distance only for instances, so each tile is one instance.
			UInstancedStaticMeshComponent* Part = NewObject<UInstancedStaticMeshComponent>(Far);
			Part->SetupAttachment(Root);
			Part->SetMobility(EComponentMobility::Movable);
			Part->SetStaticMesh(Mesh);
			Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part->SetCanEverAffectNavigation(false);
			Part->bAffectDistanceFieldLighting = false;
			Part->InstanceMinDrawDistance = FMath::Max(1, FMath::RoundToInt32(Take - Corner));
			Part->SetCullDistances(MAX_int32 / 2, MAX_int32 / 2);
			// Beyond the fade there is nothing left to dither, and the tile is drawn as a plain solid.
			Part->NanitePixelProgrammableDistance = float(Full + Corner);
			Part->SetCustomPrimitiveDataFloat(0, float(Take));
			Part->SetCustomPrimitiveDataFloat(1, float(FMath::Max(1., Fade)));
			Part->RegisterComponent();
			Part->AddInstance(FTransform(Origin));
		}

		// From there on the buildings themselves are not drawn. What already ends sooner stays as it is.
		TInlineComponentArray<UInstancedStaticMeshComponent*> Parts;
		Site.GetComponents(Parts);
		int32 Shortened = 0;
		for (UInstancedStaticMeshComponent* Part : Parts)
		{
			int32 Near = 0, End = 0;
			Part->GetCullDistances(Near, End);
			const int32 Last = FMath::RoundToInt32(Full + Corner);
			if (End > 0 && End <= Last) { continue; }
			Part->SetCullDistances(FMath::RoundToInt32(Full), Last);
			++Shortened;
		}
		UE_LOG(LogTemp, Display, TEXT("[far-city] tiles=%d from=%.0f m to=%.0f m shortened=%d of %d"),
			Tiles.Num(), Take / 100., Full / 100., Shortened, Parts.Num());
		return true;
	}
}
