#pragma once

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

// Width and full displacement range in metres, then the fractional height at
// the undisturbed surface. The data is measured before BC5/BC3 compression.
namespace PlanetSurfaceScans
{
	struct FScan
	{
		FString Prefix;
		FLinearColor Profile = FLinearColor(1.f,0.f,.5f);
	};

	inline const TMap<FName,FScan>& Scales()
	{
		static const TMap<FName,FScan> Records=[]()
		{
			TMap<FName,FScan> Result;
			FString Raw;
			TSharedPtr<FJsonObject> Table;
			if (!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Data/Planets/surface_scales.json")))
				|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw),Table) || !Table)
			{
				// A project installed with just the Poly Haven bank has no calibrated scans.
				return Result;
			}
			for (const auto& Row : Table->Values)
			{
				const TSharedPtr<FJsonObject>* Entry=nullptr;
				FString Prefix;
				double Width=0., Range=0., Datum=0.;
				if (!Row.Value->TryGetObject(Entry) || !Entry || !Entry->IsValid()
					|| !(*Entry)->TryGetStringField(TEXT("path"),Prefix)
					|| !Prefix.StartsWith(TEXT("/Game/Materials/Megascans/Surfaces/"))
					|| !(*Entry)->TryGetNumberField(TEXT("width"),Width) || !(Width>=.05 && Width<=40.)
					|| !(*Entry)->TryGetNumberField(TEXT("range"),Range) || !(Range>=0. && Range<2.)
					|| !(*Entry)->TryGetNumberField(TEXT("datum"),Datum) || !(Datum>=0. && Datum<=1.))
				{
					continue;
				}
				Result.Add(FName(*Row.Key),FScan{Prefix,FLinearColor(float(Width),float(Range),float(Datum))});
			}
			UE_LOG(LogTemp,Display,TEXT("[scans] %d calibrated surface profiles"),Result.Num());
			return Result;
		}();
		return Records;
	}
}
