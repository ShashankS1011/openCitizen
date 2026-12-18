#include "SpaceMetaHumanBuilder.h"

#include "ChaosClothAsset/ClothAssetBase.h"
#include "ChaosClothAsset/ClothComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

#if WITH_EDITOR
#include "MetaHumanCharacter.h"
#include "MetaHumanCharacterEditorSubsystem.h"
#include "MetaHumanCharacterPaletteProjectSettings.h"
#include "MetaHumanCollectionPipeline.h"
#include "Subsystem/MetaHumanCharacterBuild.h"
#endif

namespace
{
	FString NormalizeBlueprintClassPath(const FString& RawPath)
	{
		if (RawPath.IsEmpty())
		{
			return FString();
		}
		FString Path = RawPath;
		if (!Path.Contains(TEXT(".")))
		{
			Path += TEXT(".") + FPaths::GetBaseFilename(Path);
		}
		if (!Path.EndsWith(TEXT("_C")))
		{
			Path += TEXT("_C");
		}
		return Path;
	}
}

bool USpaceMetaHumanBuilder::ApplyPreset(UObject* TargetCharacter, UObject* PresetCharacter)
{
#if WITH_EDITOR
	UMetaHumanCharacter* Target = Cast<UMetaHumanCharacter>(TargetCharacter);
	const UMetaHumanCharacter* Preset = Cast<UMetaHumanCharacter>(PresetCharacter);
	if (!IsValid(Target) || !IsValid(Preset))
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] ApplyPreset: invalid Target or Preset"));
		return false;
	}
	UMetaHumanCharacterEditorSubsystem* Sub = UMetaHumanCharacterEditorSubsystem::Get();
	if (!Sub || !Sub->IsObjectAddedForEditing(Target))
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] ApplyPreset: Target must be added for editing first"));
		return false;
	}
	Sub->InitializeFromPreset(Target, Preset);
	return true;
#else
	(void)TargetCharacter;
	(void)PresetCharacter;
	return false;
#endif
}

bool USpaceMetaHumanBuilder::AssembleLocalMetaHuman(
	UObject* CharacterObj,
	const FString& AbsoluteBuildPath,
	const FString& NameOverride,
	const FString& CommonFolderPath,
	const FString& Quality)
{
#if WITH_EDITOR
	UMetaHumanCharacter* Character = Cast<UMetaHumanCharacter>(CharacterObj);
	if (!IsValid(Character))
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] AssembleLocalMetaHuman: invalid Character"));
		return false;
	}

	EMetaHumanQualityLevel QualityEnum = EMetaHumanQualityLevel::Medium;
	if (Quality.Equals(TEXT("Low"), ESearchCase::IgnoreCase))
	{
		QualityEnum = EMetaHumanQualityLevel::Low;
	}
	else if (Quality.Equals(TEXT("High"), ESearchCase::IgnoreCase))
	{
		QualityEnum = EMetaHumanQualityLevel::High;
	}
	else if (Quality.Equals(TEXT("Cinematic"), ESearchCase::IgnoreCase))
	{
		QualityEnum = EMetaHumanQualityLevel::Cinematic;
	}

	const UMetaHumanCharacterPaletteProjectSettings* PaletteSettings = GetDefault<UMetaHumanCharacterPaletteProjectSettings>();
	if (!PaletteSettings)
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] PaletteProjectSettings unavailable"));
		return false;
	}

	const TSoftClassPtr<UMetaHumanCollectionPipeline>* FoundPipeline = PaletteSettings->DefaultCharacterLegacyPipelines.Find(QualityEnum);
	if (!FoundPipeline || FoundPipeline->IsNull())
	{
		FoundPipeline = PaletteSettings->DefaultCharacterLegacyPipelines.Find(EMetaHumanQualityLevel::Medium);
	}
	if (!FoundPipeline || FoundPipeline->IsNull())
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] No DefaultCharacterLegacyPipelines entry found for quality %s"), *Quality);
		return false;
	}

	UClass* PipelineClass = FoundPipeline->LoadSynchronous();
	if (!PipelineClass)
	{
		UE_LOG(LogTemp, Error, TEXT("[SpaceMetaHumanBuilder] Failed to load pipeline class %s"), *FoundPipeline->ToString());
		return false;
	}

	FMetaHumanCharacterEditorBuildParameters Params;
	Params.PipelineType = (QualityEnum == EMetaHumanQualityLevel::Cinematic)
		? EMetaHumanDefaultPipelineType::Cinematic
		: EMetaHumanDefaultPipelineType::Optimized;
	Params.PipelineQuality = QualityEnum;
	Params.AbsoluteBuildPath = AbsoluteBuildPath;
	Params.NameOverride = NameOverride;
	Params.CommonFolderPath = CommonFolderPath;
	Params.bEnableWardrobeItemValidation = false;
	Params.PipelineOverride = NewObject<UMetaHumanCollectionPipeline>(Character, PipelineClass);

	UE_LOG(LogTemp, Display, TEXT("[SpaceMetaHumanBuilder] Building %s -> %s/%s (quality=%s, pipeline=%s)"),
		*Character->GetName(), *AbsoluteBuildPath, *NameOverride, *Quality, *PipelineClass->GetName());

	FMetaHumanCharacterEditorBuild::BuildMetaHumanCharacter(Character, Params);
	return true;
#else
	(void)CharacterObj;
	(void)AbsoluteBuildPath;
	(void)NameOverride;
	(void)CommonFolderPath;
	(void)Quality;
	return false;
#endif
}

FString USpaceMetaHumanBuilder::DescribeBlueprintPartsJson(const FString& BlueprintPath)
{
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	FString BodyPath;
	FString FacePath;
	TArray<TSharedPtr<FJsonValue>> BodyMaterials;
	TArray<TSharedPtr<FJsonValue>> FaceMaterials;
	TArray<TSharedPtr<FJsonValue>> GroomsArr;
	TArray<TSharedPtr<FJsonValue>> OutfitsArr;
	TArray<TSharedPtr<FJsonValue>> HairArr;
	TArray<TSharedPtr<FJsonValue>> GarmentsArr;

	const FString ClassPath = NormalizeBlueprintClassPath(BlueprintPath);
	const FString PackagePath = FPackageName::ObjectPathToPackageName(ClassPath);
	UClass* BpClass = (!PackagePath.IsEmpty() && FPackageName::DoesPackageExist(PackagePath))
		? StaticLoadClass(AActor::StaticClass(), nullptr, *ClassPath)
		: nullptr;

	TArray<UActorComponent*> Components;
	if (const AActor* CDO = BpClass ? BpClass->GetDefaultObject<AActor>() : nullptr)
	{
		CDO->GetComponents<UActorComponent>(Components);
	}
	if (const UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BpClass))
	{
		if (BPGC->SimpleConstructionScript)
		{
			for (const USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
			{
				if (Node && Node->ComponentTemplate)
				{
					Components.AddUnique(Node->ComponentTemplate);
				}
			}
		}
	}

	auto CollectMaterials = [](const UMeshComponent* MeshComp, TArray<TSharedPtr<FJsonValue>>& OutArr)
	{
		if (!MeshComp)
		{
			return;
		}
		for (int32 i = 0; i < MeshComp->OverrideMaterials.Num(); ++i)
		{
			const UMaterialInterface* Mat = MeshComp->OverrideMaterials[i];
			OutArr.Add(MakeShared<FJsonValueString>(Mat ? Mat->GetPathName() : FString()));
		}
	};

	for (UActorComponent* Comp : Components)
	{
		if (!Comp)
		{
			continue;
		}
		const FString CompName = Comp->GetName();
		const FString LowerComp = CompName.ToLower();

		if (const USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(Comp))
		{
			const USkeletalMesh* Mesh = SkelComp->GetSkeletalMeshAsset();
			if (!Mesh)
			{
				continue;
			}
			const FString MeshPath = Mesh->GetPathName();
			const FString LowerAll = (CompName + TEXT("_") + Mesh->GetName()).ToLower();
			if (LowerComp.Contains(TEXT("face")) || LowerAll.Contains(TEXT("face")))
			{
				if (FacePath.IsEmpty() || LowerComp.StartsWith(TEXT("face")))
				{
					FacePath = MeshPath;
					FaceMaterials.Reset();
					CollectMaterials(SkelComp, FaceMaterials);
				}
			}
			else if (LowerComp.Contains(TEXT("body")) || LowerAll.Contains(TEXT("body")))
			{
				if (BodyPath.IsEmpty() || LowerComp.StartsWith(TEXT("body")))
				{
					BodyPath = MeshPath;
					BodyMaterials.Reset();
					CollectMaterials(SkelComp, BodyMaterials);
				}
			}
			else if (LowerAll.Contains(TEXT("hair")) || LowerAll.Contains(TEXT("brow")) || LowerAll.Contains(TEXT("beard"))
				|| LowerAll.Contains(TEXT("lash")) || LowerAll.Contains(TEXT("mustache")) || LowerAll.Contains(TEXT("fuzz")))
			{
				HairArr.Add(MakeShared<FJsonValueString>(MeshPath));
			}
			else
			{
				GarmentsArr.Add(MakeShared<FJsonValueString>(MeshPath));
			}
		}
		else if (const UGroomComponent* GroomComp = Cast<UGroomComponent>(Comp))
		{
			if (!GroomComp->GroomAsset)
			{
				continue;
			}
			TSharedRef<FJsonObject> GObj = MakeShared<FJsonObject>();
			GObj->SetStringField(TEXT("name"), CompName);
			GObj->SetStringField(TEXT("groom"), GroomComp->GroomAsset->GetPathName());
			GObj->SetStringField(TEXT("binding"), GroomComp->BindingAsset ? GroomComp->BindingAsset->GetPathName() : FString());
			GObj->SetBoolField(TEXT("use_cards"), GroomComp->bUseCards);
			TArray<TSharedPtr<FJsonValue>> Mats;
			CollectMaterials(GroomComp, Mats);
			GObj->SetArrayField(TEXT("materials"), Mats);
			GroomsArr.Add(MakeShared<FJsonValueObject>(GObj));
		}
		else if (const UChaosClothComponent* ClothComp = Cast<UChaosClothComponent>(Comp))
		{
			const UChaosClothAssetBase* ClothAsset = ClothComp->GetAsset();
			if (!ClothAsset)
			{
				continue;
			}
			TSharedRef<FJsonObject> CObj = MakeShared<FJsonObject>();
			CObj->SetStringField(TEXT("name"), CompName);
			CObj->SetStringField(TEXT("asset"), ClothAsset->GetPathName());
			TArray<TSharedPtr<FJsonValue>> Mats;
			CollectMaterials(ClothComp, Mats);
			CObj->SetArrayField(TEXT("materials"), Mats);
			OutfitsArr.Add(MakeShared<FJsonValueObject>(CObj));
		}
	}

	Root->SetStringField(TEXT("body"), BodyPath);
	Root->SetStringField(TEXT("face"), FacePath);
	Root->SetArrayField(TEXT("body_materials"), BodyMaterials);
	Root->SetArrayField(TEXT("face_materials"), FaceMaterials);
	Root->SetArrayField(TEXT("grooms"), GroomsArr);
	Root->SetArrayField(TEXT("outfits"), OutfitsArr);
	Root->SetArrayField(TEXT("hair"), HairArr);
	Root->SetArrayField(TEXT("garments"), GarmentsArr);

	FString OutputStr;
	TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&OutputStr);
	FJsonSerializer::Serialize(Root, Writer);
	return OutputStr;
}
