#pragma once

#include "CoreMinimal.h"
#include "SpaceSpeech.h"

class UAudioComponent;
class USceneComponent;

// One contact at a time. Keep PCM on disk until the line is actually selected.
namespace SpaceVoice
{
	bool Speak(USceneComponent* Anchor, const FString& Words, uint32 Seed, bool bHigherRegister,
		TArray<FVector3f>& OutShapes, TArray<SpaceSpeech::FViseme>& OutDetail, float& OutDuration, TWeakObjectPtr<UAudioComponent>& OutPlaying, bool bIncidental = false);
	bool Receive(UObject* Context, const FString& Words, uint32 Seed, bool bHigherRegister,
		TArray<float>& OutLevel, float& OutDuration, TWeakObjectPtr<UAudioComponent>& OutPlaying);
	void Silence(TWeakObjectPtr<UAudioComponent>& Playing);
}
