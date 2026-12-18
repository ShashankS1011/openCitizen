#pragma once

#include "CoreMinimal.h"
#include "AudioDevice.h"
#include "AudioDeviceHandle.h"
#include "ISubmixBufferListener.h"
#include "Async/Async.h"
#include "Misc/FileHelper.h"

#include <atomic>

namespace SpaceReview
{
	// One bounded write-only buffer per take, allocated on the game thread.
	// The mixer only touches the tail. Publish complete blocks so the writer
	// can use a snapshot without waiting on an audio or render fence.
	class FReviewMix final : public ISubmixBufferListener
	{
		TArray<float> Samples;
		struct FClock { int32 End; int32 Us; };
		TArray<FClock> Clock;
		std::atomic<int32> Blocks{0};
		std::atomic<bool> bBadFormat{false};
		int32 Channels = 0;
		int32 Rate = 0;
		const FString Name = TEXT("SpaceGameReviewMix");

	public:
		const double Epoch;
		explicit FReviewMix(double Seconds) : Epoch(FPlatformTime::Seconds())
		{
			// Room for a 7.1 output at 48 kHz and a short tail during
			// an overloaded frame. Avoid allocating a 90s buffer for a 4s take.
			Samples.SetNumUninitialized(FMath::CeilToInt(Seconds + 2.) * 8 * 48000);
			Clock.SetNumUninitialized(FMath::CeilToInt(Seconds + 2.) * 2000);
		}

		virtual const FString& GetListenerName() const override { return Name; }
		virtual bool IsRenderingAudio() const override { return true; }

		virtual void OnNewSubmixBuffer(const USoundSubmix*, float* Data, int32 Count, int32 InChannels,
			const int32 SampleRate, double) override
		{
			const int32 Index = Blocks.load(std::memory_order_relaxed);
			const int32 At = Index ? Clock[Index-1].End : 0;
			if (Index >= Clock.Num() || !Data || Count <= 0 || InChannels < 1 || Count % InChannels || SampleRate <= 0 ||
				Count > Samples.Num()-At || (At && (Rate != SampleRate || Channels != InChannels)))
			{
				bBadFormat.store(true,std::memory_order_relaxed);
				return;
			}
			if (!At)
			{
				Channels = InChannels;
				Rate = SampleRate;
			}
			Clock[Index] = { At+Count, FMath::RoundToInt32((FPlatformTime::Seconds()-Epoch)*1.e6) };
			FMemory::Memcpy(Samples.GetData()+At,Data,static_cast<SIZE_T>(Count)*sizeof(float));
			Blocks.store(Index+1,std::memory_order_release);
		}

		int32 Snapshot() const { return Blocks.load(std::memory_order_acquire); }

		bool Write(const FString& Folder, int32 Captured) const
		{
			if (!Captured || bBadFormat.load(std::memory_order_relaxed)) { return false; }
			const int32 Count = Clock[Captured-1].End;
			// Sample order and callback time form two clocks. Virtual
			// playback on Linux can drift several frames in a minute.
			FString Meta = FString::Printf(TEXT("{\"channels\":%d,\"sample_rate\":%d,\"frames\":%d,\"first_us\":%d,\"blocks\":["),
				Channels,Rate,Count/Channels,Clock[0].Us);
			for (int32 I=0; I<Captured; ++I)
			{
				Meta.Appendf(TEXT("%s[%d,%d]"),I ? TEXT(",") : TEXT(""),I ? Clock[I-1].End/Channels : 0,Clock[I].Us);
			}
			Meta += TEXT("]}");
			const auto Bytes = MakeArrayView(reinterpret_cast<const uint8*>(Samples.GetData()),
				Count*static_cast<int32>(sizeof(float)));
			const bool bOK = FFileHelper::SaveArrayToFile(Bytes,*(Folder / TEXT("mix.f32le"))) &&
				FFileHelper::SaveStringToFile(Meta,*(Folder / TEXT("mix.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
			UE_LOG(LogTemp,Display,TEXT("[clip] mix %dch %dHz %.3fs first=%.1fms %s"),
				Channels, Rate, static_cast<double>(Count/Channels)/Rate, Clock[0].Us*.001, *Folder);
			return bOK;
		}
	};

	struct FMixCapture
	{
		FAudioDeviceHandle Device;
		TSharedPtr<FReviewMix,ESPMode::ThreadSafe> Listener;
		TArray<TFuture<bool>> Pending;
		void Start(FAudioDeviceHandle InDevice, double Duration)
		{
			if (!InDevice.IsValid())
			{
				UE_LOG(LogTemp,Warning,TEXT("[clip] RecordMix requested without an audio device"));
				return;
			}
			Device = MoveTemp(InDevice);
			Listener = MakeShared<FReviewMix,ESPMode::ThreadSafe>(Duration);
			Device->RegisterSubmixBufferListener(Listener.ToSharedRef(),Device->GetMainSubmixObject());
		}

		void End(const FString& Folder)
		{
			if (!Listener) { return; }
			if (Device.IsValid())
			{
				Device->UnregisterSubmixBufferListener(Listener.ToSharedRef(),Device->GetMainSubmixObject());
			}
			const int32 Captured = Listener->Snapshot();
			Pending.Add(Async(EAsyncExecution::ThreadPool,[Buffer=Listener,Captured,Folder]()
			{
				return Buffer->Write(Folder,Captured);
			}));
			Listener.Reset();
			Device = FAudioDeviceHandle();
		}

		void Wait()
		{
			for (auto& Output : Pending)
			{
				if (!Output.Get()) { UE_LOG(LogTemp,Warning,TEXT("[clip] mix missing or truncated")); }
			}
			Pending.Reset();
		}
	};
}
