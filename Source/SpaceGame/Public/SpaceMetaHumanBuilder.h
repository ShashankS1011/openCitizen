#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SpaceMetaHumanBuilder.generated.h"

/**
 * Editor-only Blueprint/Python bridge for official UE 5.8 MetaHuman Character local preset application,
 * local OPTIMIZED/MEDIUM assembly (using UE 5.8's local texture synthesizer, grooms, and DefaultGarment
 * without requiring cloud auto-rigging), and Blueprint component inspection for cast.json.
 */
UCLASS()
class SPACEGAME_API USpaceMetaHumanBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Applies a bundled MetaHuman preset (face/body state, skin/eye settings, grooms, DefaultGarment) onto TargetCharacter. */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|MetaHuman")
	static bool ApplyPreset(UObject* TargetCharacter, UObject* PresetCharacter);

	/**
	 * Assembles and unpacks a MetaHumanCharacter into standalone assets + Actor Blueprint under AbsoluteBuildPath/NameOverride
	 * using UE 5.8's official legacy Optimized pipeline (Low/Medium/High/Cinematic).
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|MetaHuman")
	static bool AssembleLocalMetaHuman(
		UObject* CharacterObj,
		const FString& AbsoluteBuildPath,
		const FString& NameOverride,
		const FString& CommonFolderPath,
		const FString& Quality = TEXT("Medium"));

	/**
	 * Inspects an assembled MetaHuman Actor Blueprint (both SimpleConstructionScript nodes and CDO components)
	 * and returns a JSON string listing body, face, grooms, outfits, hair, and garments for cast.json.
	 */
	UFUNCTION(BlueprintCallable, Category = "SpaceGame|MetaHuman")
	static FString DescribeBlueprintPartsJson(const FString& BlueprintPath);
};
