#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SpaceWeatherEditorTools.generated.h"

class UVolumeTexture;

/** Author the periodic cloud volumes offline, without including a noise generator in a shader. */
UCLASS()
class SPACEGAME_API USpaceWeatherEditorTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Names are Pressure, Billow and Erosion. The caller saves the returned asset. */
	UFUNCTION(BlueprintCallable, Category="SpaceGame|WeatherEditor")
	static UVolumeTexture* BuildCloudVolume(const FString& Layer);
};
