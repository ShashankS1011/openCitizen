#include "SpaceMeridianStone.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceQuarterStamp.h"

namespace SpaceMeridianStone
{
	void FTable::Load()
	{
		FString File, Text;
		if (!FParse::Value(FCommandLine::Get(), TEXT("MeridianFinishes="), File))
		{
			// A city brings its own table, named after its layout. -NoMeridianFinishes shows the shared materials.
			File = FPaths::ProjectContentDir() / FString::Printf(TEXT("Places/meridian_finishes_%s.json"), *FString(SpaceQuarterStamp::Layout).Left(8));
			if (FParse::Param(FCommandLine::Get(), TEXT("NoMeridianFinishes")) || FParse::Value(FCommandLine::Get(), TEXT("QuarterTrial="), Text)
				|| !FPaths::FileExists(File)) { return; }
		}
		TSharedPtr<FJsonObject> Root;
		const TSharedPtr<FJsonObject> *All = nullptr, *Some = nullptr;
		if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)
			|| !Root || !Root->TryGetObjectField(TEXT("finishes"), All))
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-stone] the table of finishes is MISSING or cannot be read: %s"), *File);
			return;
		}
		for (const auto& Row : (*All)->Values)
		{
			const TSharedPtr<FJsonObject> From = Row.Value->AsObject();
			const TArray<TSharedPtr<FJsonValue>>* Tint = nullptr;
			if (!From || !From->TryGetArrayField(TEXT("tint"), Tint) || Tint->Num() != 3) { ++Faults; continue; }
			FFinish& To = Finishes.Add(FName(*FString(Row.Key)));
			To.Tint = FLinearColor(float((*Tint)[0]->AsNumber()), float((*Tint)[1]->AsNumber()), float((*Tint)[2]->AsNumber()));
			From->TryGetNumberField(TEXT("light"), To.Light);
			From->TryGetNumberField(TEXT("metal"), To.Metal);
			From->TryGetNumberField(TEXT("rough_low"), To.RoughLow);
			From->TryGetNumberField(TEXT("rough_high"), To.RoughHigh);
			From->TryGetNumberField(TEXT("relief"), To.Relief);
			From->TryGetNumberField(TEXT("size"), To.Size);
			From->TryGetStringField(TEXT("scan"), To.Scan);
			From->TryGetStringField(TEXT("material"), To.Material);
			From->TryGetNumberField(TEXT("seed"), To.Seed);
		}
		if (Root->TryGetObjectField(TEXT("everywhere"), Some))
		{
			for (const auto& Row : (*Some)->Values) { Everywhere.Add(FName(*FString(Row.Key)), FName(*Row.Value->AsString())); }
		}
		if (Root->TryGetObjectField(TEXT("parts"), Some))
		{
			for (const auto& Row : (*Some)->Values)
			{
				const TSharedPtr<FJsonObject> Part = Row.Value->AsObject();
				if (!Part) { continue; }
				auto& Own = Parts.Add(FName(*FString(Row.Key)));
				for (const auto& Pair : Part->Values)
				{
					auto& Names = Own.Add(FName(*FString(Pair.Key)));
					const TArray<TSharedPtr<FJsonValue>>* Several = nullptr;
					if (!Pair.Value->TryGetArray(Several)) { Names.Add(FName(*Pair.Value->AsString())); continue; }
					for (const auto& One : *Several) { Names.Add(FName(*One->AsString())); }
				}
			}
		}
	}

	int32 CoatAt(double X, double Y, int32 Coats)
	{
		if (Coats < 2) { return 0; }
		auto Chance = [](int32 A, int32 B)
		{
			uint32 H = uint32(A) * 73856093u ^ uint32(B) * 19349663u;
			H ^= H >> 13; H *= 0x5bd1e995u; H ^= H >> 15;
			return double(H & 0xffffu) / 65536.;
		};
		const double Own = Chance(FMath::FloorToInt32(10. * X + .5), FMath::FloorToInt32(10. * Y + .5));
		const double Near = Chance(FMath::FloorToInt32(X / 640.), FMath::FloorToInt32(Y / 640.));
		const double Middle = 1. - FMath::Min(1., FMath::Sqrt(X * X + Y * Y) / 4500.);
		return FMath::Clamp(FMath::FloorToInt32((.62 * Own + .19 * Near + .19 * Middle) * Coats), 0, Coats - 1);
	}

	int32 FTable::Coats(const FString& MeshPath) const
	{
		int32 Most = 1;
		if (const auto* Own = Parts.Find(FName(*FPaths::GetBaseFilename(MeshPath))))
		{
			for (const auto& Row : *Own) { Most = FMath::Max(Most, Row.Value.Num()); }
		}
		return FMath::Min(Most, 8);
	}

	void FTable::Fit(UHierarchicalInstancedStaticMeshComponent& Shapes, int32 Coat)
	{
		const UStaticMesh* Mesh = Shapes.GetStaticMesh();
		if (Finishes.IsEmpty() || !Mesh) { return; }
		const auto* Own = Parts.Find(Mesh->GetFName());
		for (int32 I = 0; I < Shapes.GetNumMaterials(); ++I)
		{
			UMaterialInterface* Stock = Mesh->GetMaterial(I);
			UMaterialInterface* Now = Shapes.GetMaterial(I);
			if (!Stock || !Now || Stock->IsA<UMaterialInstanceDynamic>()) { continue; }
			const TArray<FName>* Choice = Own ? Own->Find(Stock->GetFName()) : nullptr;
			const FName* Wanted = Choice && !Choice->IsEmpty() ? &(*Choice)[Coat % Choice->Num()] : nullptr;
			if (!Wanted) { Wanted = Everywhere.Find(Stock->GetFName()); }
			const FFinish* Finish = Wanted ? Finishes.Find(*Wanted) : nullptr;
			if (!Finish) { Faults += Wanted != nullptr; continue; }
			// The wear of the quarter (its own copy of the material) stays: that copy is the key and its values are taken over.
			auto& Copy = Made.FindOrAdd({ Now, *Wanted });
			if (!Copy.IsValid())
			{
				UMaterialInterface* Base = Finish->Material.IsEmpty() ? nullptr
					: LoadObject<UMaterialInterface>(nullptr, *Finish->Material, nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (!Finish->Material.IsEmpty() && !Base)
				{
					// The stock material still gets the paint of the finish.
					++Faults;
					UE_LOG(LogTemp, Error, TEXT("[meridian-stone] missing material %s"), *Finish->Material);
				}
				auto* Fresh = UMaterialInstanceDynamic::Create(Base ? Base : Stock, Shapes.GetOwner());
				if (!Fresh) { ++Faults; continue; }
				if (Now->IsA<UMaterialInstanceDynamic>()) { Fresh->K2_CopyMaterialInstanceParameters(Now, true); }
				if (!Finish->Scan.IsEmpty())
				{
					static const TCHAR* Maps[][2] = { { TEXT("ColTex"), TEXT("Col") }, { TEXT("NorTex"), TEXT("Nor") },
						{ TEXT("RoughTex"), TEXT("Rough") }, { TEXT("AOTex"), TEXT("AO") }, { TEXT("DispTex"), TEXT("Disp") } };
					for (const auto& Map : Maps)
					{
						const FString Name = TEXT("T_PBR_") + Finish->Scan + TEXT("_") + Map[1];
						if (UTexture* Scan = LoadObject<UTexture>(nullptr, *(TEXT("/Game/Materials/PBR/Textures/") + Name + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet))
						{
							Fresh->SetTextureParameterValue(FName(Map[0]), Scan);
						}
						else if (Map[1][0] != TEXT('D')) { ++Faults; }
					}
				}
				Fresh->SetVectorParameterValue(TEXT("PrimaryTint"), Finish->Tint);
				Fresh->SetScalarParameterValue(TEXT("AlbedoCalibration"), Finish->Light);
				Fresh->SetScalarParameterValue(TEXT("MetallicOverride"), Finish->Metal);
				Fresh->SetScalarParameterValue(TEXT("RoughBias"), 0.f);
				Fresh->SetScalarParameterValue(TEXT("RoughMin"), Finish->RoughLow);
				Fresh->SetScalarParameterValue(TEXT("RoughMax"), Finish->RoughHigh);
				if (Finish->Relief >= 0.f) { Fresh->SetScalarParameterValue(TEXT("NormalStrength"), Finish->Relief); }
				if (Finish->Size > 0.f) { Fresh->SetScalarParameterValue(TEXT("PhysicalSizeM"), Finish->Size); }
				if (Finish->Seed >= 0.f) { Fresh->SetScalarParameterValue(TEXT("Seed"), Finish->Seed); }
				Copy.Reset(Fresh);
			}
			Shapes.SetMaterial(I, Copy.Get());
			++Slots;
		}
	}

	void FTable::Report() const
	{
		if (Finishes.IsEmpty()) { return; }
		UE_LOG(LogTemp, Display, TEXT("[meridian-stone] finishes=%d parts=%d slots=%d materials=%d faults=%d"),
			Finishes.Num(), Parts.Num(), Slots, Made.Num(), Faults);
	}
}
