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
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace SpaceMeridianStone
{
	void FTable::Load()
	{
		FString File, Text;
		if (!FParse::Value(FCommandLine::Get(), TEXT("MeridianFinishes="), File)) { return; }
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
		}
		auto Pairs = [](const TSharedPtr<FJsonObject>& From, TMap<FName, FName>& To)
		{
			for (const auto& Row : From->Values) { To.Add(FName(*FString(Row.Key)), FName(*Row.Value->AsString())); }
		};
		if (Root->TryGetObjectField(TEXT("everywhere"), Some)) { Pairs(*Some, Everywhere); }
		if (Root->TryGetObjectField(TEXT("parts"), Some))
		{
			for (const auto& Row : (*Some)->Values)
			{
				if (const TSharedPtr<FJsonObject> Part = Row.Value->AsObject()) { Pairs(Part, Parts.Add(FName(*FString(Row.Key)))); }
			}
		}
	}

	void FTable::Fit(UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		const UStaticMesh* Mesh = Shapes.GetStaticMesh();
		if (Finishes.IsEmpty() || !Mesh) { return; }
		const TMap<FName, FName>* Own = Parts.Find(Mesh->GetFName());
		for (int32 I = 0; I < Shapes.GetNumMaterials(); ++I)
		{
			UMaterialInterface* Stock = Mesh->GetMaterial(I);
			UMaterialInterface* Now = Shapes.GetMaterial(I);
			if (!Stock || !Now || Stock->IsA<UMaterialInstanceDynamic>()) { continue; }
			const FName* Wanted = Own ? Own->Find(Stock->GetFName()) : nullptr;
			if (!Wanted) { Wanted = Everywhere.Find(Stock->GetFName()); }
			const FFinish* Finish = Wanted ? Finishes.Find(*Wanted) : nullptr;
			if (!Finish) { Faults += Wanted != nullptr; continue; }
			// The wear of the quarter (its own copy of the material) stays: that copy is the key and its values are taken over.
			auto& Copy = Made.FindOrAdd({ Now, *Wanted });
			if (!Copy.IsValid())
			{
				auto* Fresh = UMaterialInstanceDynamic::Create(Stock, Shapes.GetOwner());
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
