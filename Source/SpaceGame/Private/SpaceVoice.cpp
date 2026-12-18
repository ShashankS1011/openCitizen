#include "SpaceVoice.h"
#include "SpaceCallVoice.h"

#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWaveProcedural.h"

namespace SpaceVoice
{
	namespace
	{
		constexpr uint32 Rate = 24000;
		constexpr uint32 Step = Rate / 60;
		constexpr uint32 MaxSamples = Rate * 22;

		uint32 LineKey(const FString& Words)
		{
			FTCHARToUTF8 Utf8(*Words);
			uint32 Hash = 2166136261u;
			for (int32 I = 0; I < Utf8.Length(); ++I)
			{
				Hash = (Hash ^ static_cast<uint8>(Utf8.Get()[I])) * 16777619u;
			}
			return Hash;
		}

		bool ReadTake(const int32 CastIndex, const uint32 Key, TArray<FVector3f>& Shapes,
			TArray<SpaceSpeech::FViseme>& Detail, TArray<uint8>& PCM)
		{
			const FString Path = FPaths::ProjectContentDir() / TEXT("Data/Dialogue") / FString::Printf(TEXT("local_%d.svo"), CastIndex);
			TUniquePtr<FArchive> File(IFileManager::Get().CreateFileReader(*Path, FILEREAD_Silent));
			if (!File || File->TotalSize() < 8) { return false; }
			uint32 Magic = 0, Count = 0;
			*File << Magic << Count;
			const uint32 Stride = SpaceSpeech::PoseSize(Magic);
			if (!Stride || Count < 1 || Count > 4096 || 8 + Count * 12 > File->TotalSize()) { return false; }

			// Read the small lookup table in one pass. The bulk audio is never
			// read for another take even with the optional data inside a pak.
			TArray<uint32> Catalog;
			Catalog.SetNumUninitialized(Count * 3);
			File->Serialize(Catalog.GetData(), Count * 12);
			if (File->IsError()) { return false; }
			for (uint32 Entry = 0; Entry < Count; ++Entry)
			{
				const uint32* Info = Catalog.GetData() + Entry * 3;
				if (Info[0] != Key) { continue; }
				const uint32 Offset = Info[1], Size = Info[2];
				if (Offset < 8 + Count * 12 || Size < 8 || int64(Offset) + Size > File->TotalSize()) { return false; }
				File->Seek(Offset);
				uint32 Samples = 0, Frames = 0;
				*File << Samples << Frames;
				if (Samples < Rate / 5 || Samples > MaxSamples || Samples % Step || Frames != Samples / Step + 1
					|| Size != 8 + Samples * 2 + Frames * Stride || File->IsError()) { return false; }

				TArray<uint8> Keys;
				Keys.SetNumUninitialized(Frames * Stride);
				PCM.SetNumUninitialized(Samples * 2);
				File->Serialize(Keys.GetData(), Keys.Num());
				File->Serialize(PCM.GetData(), PCM.Num());
				if (File->IsError()) { return false; }
				for (uint32 Channel = 0; Channel < Stride; ++Channel)
				{
					if (Keys[Channel] || Keys[(Frames-1)*Stride + Channel]) { return false; }
				}
				Shapes.Reset(Frames);
				Detail.Reset(Stride == 8 ? Frames : 0);
				for (uint32 I = 0; I < Frames * Stride; I += Stride)
				{
					if (Stride == 8) { Detail.Add(SpaceSpeech::FViseme::Read(Keys.GetData() + I)); }
					Shapes.Add(FVector3f(Keys[I], Keys[I + 1], Keys[I + 2]) / 255.f);
				}
				Shapes[0] = Shapes.Last() = FVector3f::ZeroVector;
				return true;
			}
			return false;
		}
	}

	void Silence(TWeakObjectPtr<UAudioComponent>& Playing)
	{
		if (UAudioComponent* Sound = Playing.Get()) { Sound->FadeOut(0.055f, 0.f); }
		Playing.Reset();
	}

	bool Receive(UObject* Context, const FString& Words, const uint32 Seed, const bool bHigherRegister,
		TArray<float>& OutLevel, float& OutDuration, TWeakObjectPtr<UAudioComponent>& OutPlaying)
	{
		Silence(OutPlaying);
		OutLevel.Reset();
		OutDuration = 0.f;
		static const bool bVoicesOff = FParse::Param(FCommandLine::Get(), TEXT("NoVoices"));
		if (bVoicesOff || !IsValid(Context) || Words.IsEmpty()) { return false; }
		const SpaceCallVoice::FVoice Voice(Seed,bHigherRegister);
		TArray<uint8> Samples;
		TArray<FVector3f> Keys;
		TArray<SpaceSpeech::FViseme> Detail;
		const uint32 Key = LineKey(Words);
		if (!ReadTake(Voice.Cast,Key,Keys,Detail,Samples)) { return false; }
		OutLevel.Reserve(Samples.Num()/480 + 1);
		SpaceCallVoice::Filter(Samples.GetData(), Samples.Num(), [&OutLevel](float V) { OutLevel.Add(V); });
		const float Duration = float(Samples.Num()) / (2.f * Rate);
		OutDuration = Duration / Voice.Pitch;
		if (UWorld* World = Context->GetWorld(); World && World->AllowAudioPlayback())
		{
			USoundWaveProcedural* Sound = NewObject<USoundWaveProcedural>(GetTransientPackage());
			Sound->SetSampleRate(Rate);
			Sound->NumChannels = 1;
			Sound->Duration = Duration;
			Sound->bLooping = false;
			Sound->SoundGroup = SOUNDGROUP_Voice;
			Sound->Priority = 5.f;
			Sound->QueueAudio(Samples.GetData(),Samples.Num());
			OutPlaying = UGameplayStatics::SpawnSound2D(Context, Sound, .94f, Voice.Pitch);
			if (auto* Playing = OutPlaying.Get()) { Playing->StopDelayed(OutDuration + .08f); }
		}
		UE_LOG(LogTemp,Display,TEXT("[receiver] voice=%d line=%08x duration=%.2fs audio=%d windows=%d pitch=%.6f"),
			Voice.Cast,Key,OutDuration,OutPlaying.IsValid() ? 1 : 0,OutLevel.Num(),Voice.Pitch);
		return true;
	}

	bool Speak(USceneComponent* Anchor, const FString& Words, const uint32 Seed, const bool bHigherRegister,
		TArray<FVector3f>& OutShapes, TArray<SpaceSpeech::FViseme>& OutDetail, float& OutDuration, TWeakObjectPtr<UAudioComponent>& OutPlaying, const bool bIncidental)
	{
		Silence(OutPlaying);
		OutDetail.Reset();
		static const bool bVoicesOff = FParse::Param(FCommandLine::Get(), TEXT("NoVoices"));
		if (bVoicesOff || !IsValid(Anchor) || Words.IsEmpty()) { return false; }
		const SpaceCallVoice::FVoice Voice(Seed, bHigherRegister);
		const int32 CastIndex = Voice.Cast;
		TArray<uint8> Samples;
		const uint32 Key = LineKey(Words);
		if (!ReadTake(CastIndex, Key, OutShapes, OutDetail, Samples)) { return false; }

		// Pitch and articulation share one clock. Small per-person differences
		// remain constant across shift changes, streaming and save reloads.
		const float Pitch = Voice.Pitch;
		const float Duration = float(Samples.Num()) / (2.f * Rate);
		OutDuration = Duration / Pitch;
		if (UWorld* World = Anchor->GetWorld(); World && World->AllowAudioPlayback())
		{
			USoundWaveProcedural* Sound = NewObject<USoundWaveProcedural>(GetTransientPackage());
			Sound->SetSampleRate(Rate);
			Sound->NumChannels = 1;
			Sound->Duration = Duration;
			Sound->bLooping = false;
			Sound->SoundGroup = SOUNDGROUP_Voice;
			Sound->Priority = bIncidental ? 1.5f : 5.f;
			Sound->QueueAudio(Samples.GetData(), Samples.Num());
			USoundAttenuation* Attenuation = NewObject<USoundAttenuation>(GetTransientPackage());
			Attenuation->Attenuation.bAttenuate = true;
			Attenuation->Attenuation.bSpatialize = true;
			Attenuation->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
			Attenuation->Attenuation.AttenuationShapeExtents = FVector(bIncidental ? 138.f : 250.f, 0.f, 0.f);
			Attenuation->Attenuation.FalloffDistance = 690.f;
			OutPlaying = UGameplayStatics::SpawnSoundAttached(Sound, Anchor, NAME_None, FVector(0, 0, 64),
				FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true, bIncidental ? .77f : 1.f, Pitch, 0.f, Attenuation);
			// Procedural generators can otherwise keep producing silence forever.
			if (UAudioComponent* Component = OutPlaying.Get()) { Component->StopDelayed(OutDuration + .08f); }
		}
		UE_LOG(LogTemp, Display, TEXT("[SpaceVoice] voice=%d line=%08x duration=%.2fs poses=%d audio=%d detail=%d pitch=%.6f"),
			CastIndex, Key, OutDuration, OutShapes.Num(), OutPlaying.IsValid() ? 1 : 0, OutDetail.Num(),Pitch);
		return true;
	}
}
