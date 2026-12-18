#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FieldNaniteAudit.generated.h"

class UStaticMesh;

/** Read the immutable CPU-side Nanite build product. This never requests streaming pages. */
UCLASS()
class SPACEGAME_API UFieldNaniteAudit : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Intended for editor Python. Non-editor builds return retained counts only. */
	UFUNCTION(BlueprintCallable, Category="SpaceGame|Diagnostics")
	static FString Measure(UStaticMesh* Mesh);
};

