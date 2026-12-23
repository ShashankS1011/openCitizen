#include "SpaceFoundPlaces.h"

#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetSizes.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const TSharedPtr<FJsonObject>& Table()
	{
		static const TSharedPtr<FJsonObject> Kept = []
		{
			TSharedPtr<FJsonObject> Read;
			FString Text;
			if (!FParse::Param(FCommandLine::Get(), TEXT("PriorPlaceSearch"))
				&& FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/World/found_places.json"))))
			{
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
				if (!FJsonSerializer::Deserialize(Reader, Read)) { Read.Reset(); }
			}
			UE_LOG(LogTemp, Display, TEXT("[found-places] %d kept"), Read.IsValid() ? Read->Values.Num() : 0);
			return Read;
		}();
		return Kept;
	}

	bool Vector(const TArray<TSharedPtr<FJsonValue>>& From, const int32 First, planet::Vec3d& Out)
	{
		if (From.Num() < First + 3) { return false; }
		Out = planet::normalized(planet::Vec3d(From[First]->AsNumber(), From[First + 1]->AsNumber(), From[First + 2]->AsNumber()));
		return true;
	}
}

bool SpaceFoundPlaces::Find(const FString& Key, const planet::TerrainModel& Terrain, planet::Vec3d& OutDir, planet::Vec3d* OutNorth)
{
	const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
	planet::Vec3d Dir;
	if (!Table().IsValid() || !Table()->TryGetArrayField(Key, Row) || !Vector(*Row, 0, Dir)) { return false; }
	planet::Vec3d North;
	if (OutNorth && !Vector(*Row, 3, North)) { return false; }
#if SPACE_FULL_SIZE_WORLDS
	// The table was made on the smaller worlds. Places near each other keep their distances in metres.
	const planet::Vec3d Was = Dir;
	Dir = Terrain.carried(Was);
	if (OutNorth) { North = planet::normalized(North - Dir * planet::dot(North, Dir)); }
#endif
	OutDir = Dir;
	if (OutNorth) { *OutNorth = North; }
	return true;
}

void SpaceFoundPlaces::Note(const FString& Key, const planet::TerrainModel& Terrain, const planet::Vec3d& Dir, const planet::Vec3d* North)
{
	FString Line = FString::Printf(TEXT("\"%s\": [%.12f, %.12f, %.12f"), *Key, Dir.x, Dir.y, Dir.z);
	if (North) { Line += FString::Printf(TEXT(", %.12f, %.12f, %.12f"), North->x, North->y, North->z); }
	UE_LOG(LogTemp, Display, TEXT("[found-places] %s]  height %.3f m of radius %.0f m"), *Line, Terrain.heightAt(Dir), Terrain.radiusM());
}
