#include "SpaceMechAudio.h"

#include "CoreGlobals.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundGroups.h"
#include "Sound/SoundWaveProcedural.h"
#include "UObject/Package.h"

namespace
{
	struct FCueBank
	{
		bool bBuilt = false;
		TArray<uint8> Buffers[static_cast<int32>(ESpaceMechSound::Count)];
		float AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::Count)] = {};
		int32 PlayCounts[static_cast<int32>(ESpaceMechSound::Count)] = {};
	};

	FCueBank& Bank()
	{
		static FCueBank Instance;
		return Instance;
	}

	const TCHAR* CueAssetSuffix(const ESpaceMechSound Cue)
	{
		switch (Cue)
		{
		case ESpaceMechSound::ElevatorChimeUp:      return TEXT("ElevatorChimeUp");
		case ESpaceMechSound::ElevatorChimeDown:    return TEXT("ElevatorChimeDown");
		case ESpaceMechSound::ElevatorLatch:        return TEXT("ElevatorLatch");
		case ESpaceMechSound::ElevatorHumPulse:     return TEXT("ElevatorHumPulse");
		case ESpaceMechSound::DoorSlideOpen:        return TEXT("DoorSlideOpen");
		case ESpaceMechSound::DoorSlideClose:       return TEXT("DoorSlideClose");
		case ESpaceMechSound::DoorBlastHeavy:       return TEXT("DoorBlastHeavy");
		case ESpaceMechSound::DoorDenied:           return TEXT("DoorDenied");
		case ESpaceMechSound::ShipHydraulicActuate: return TEXT("ShipHydraulicActuate");
		case ESpaceMechSound::ShipGearLock:         return TEXT("ShipGearLock");
		case ESpaceMechSound::TurretBreechFire:     return TEXT("TurretBreechFire");
		case ESpaceMechSound::PowerBootChime:       return TEXT("PowerBootChime");
		case ESpaceMechSound::PowerShutdown:        return TEXT("PowerShutdown");
		default:                                    return TEXT("Unknown");
		}
	}

	/** Deterministic LCG noise in [-1, 1] for pneumatic hiss and mechanical transients. */
	double NextNoise(uint32& State)
	{
		State = State * 1664525u + 1013904223u;
		return (static_cast<double>(State >> 8) / 8388608.0) - 1.0;
	}

	void WritePcm16(TArray<uint8>& OutBytes, const TArray<double>& Samples)
	{
		OutBytes.SetNumUninitialized(Samples.Num() * 2);
		for (int32 i = 0; i < Samples.Num(); ++i)
		{
			const double Clamped = FMath::Clamp(Samples[i], -0.98, 0.98);
			const int16 Sample16 = static_cast<int16>(FMath::RoundToInt32(Clamped * 32767.0));
			OutBytes[i * 2] = static_cast<uint8>(Sample16 & 0xFF);
			OutBytes[i * 2 + 1] = static_cast<uint8>((Sample16 >> 8) & 0xFF);
		}
	}

	void SynthTwoNoteChime(TArray<uint8>& OutBytes, const double FreqA, const double FreqB, const double DurSec)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		const double SplitSec = DurSec * 0.34;
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			double Val = 0.0;
			// Note 1: warm fundamental + 12% 2nd harmonic shimmer
			const double EnvA = FMath::Min(1.0, T / 0.006) * FMath::Exp(-9.5 * T);
			Val += EnvA * (0.52 * FMath::Sin(2.0 * UE_PI * FreqA * T) + 0.08 * FMath::Sin(4.0 * UE_PI * FreqA * T));
			// Note 2: delayed ascending fifth or descending minor third
			if (T >= SplitSec)
			{
				const double T2 = T - SplitSec;
				const double EnvB = FMath::Min(1.0, T2 / 0.006) * FMath::Exp(-8.0 * T2);
				Val += EnvB * (0.56 * FMath::Sin(2.0 * UE_PI * FreqB * T2) + 0.09 * FMath::Sin(4.0 * UE_PI * FreqB * T2));
			}
			Samples[i] = Val;
		}
		WritePcm16(OutBytes, Samples);
	}

	void SynthDoorSlide(TArray<uint8>& OutBytes, const double StartHz, const double EndHz, const double DurSec, const bool bHeavy)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		uint32 Rng = bHeavy ? 0x51A7BEEFu : 0x24C0FFEEu;
		double Phase = 0.0;
		double LowPass = 0.0;
		double PrevLow = 0.0;
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			const double U = T / FMath::Max(DurSec, 1.0e-4);
			const double Freq = FMath::Lerp(StartHz, EndHz, U);
			Phase += 2.0 * UE_PI * Freq / SpaceMechAudio::SampleRateHz;
			// Simple 1-pole bandpass approximation for pneumatic air hiss
			const double White = NextNoise(Rng);
			LowPass += (White - LowPass) * (bHeavy ? 0.16 : 0.34);
			const double Band = LowPass - PrevLow;
			PrevLow += (LowPass - PrevLow) * 0.08;
			const double Env = FMath::Sin(U * UE_PI);
			const double HissEnv = FMath::Exp(-14.0 * T) * 0.45 + Env * 0.18;
			double Val = Env * 0.30 * FMath::Sin(Phase) + HissEnv * Band * (bHeavy ? 0.85 : 0.65);
			if (bHeavy)
			{
				// Heavy deadbolt unlatch transient + bass hydraulic rumble
				Val += Env * 0.28 * FMath::Sin(2.0 * UE_PI * 55.0 * T);
				const double BoltT = T - DurSec * 0.18;
				if (BoltT >= 0.0 && BoltT < 0.045)
				{
					Val += FMath::Exp(-75.0 * BoltT) * 0.48 * FMath::Sin(2.0 * UE_PI * 195.0 * BoltT);
				}
			}
			Samples[i] = Val;
		}
		WritePcm16(OutBytes, Samples);
	}

	void SynthImpactLatch(TArray<uint8>& OutBytes, const double BassHz, const double ClickHz, const double DurSec)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		uint32 Rng = 0x77119933u;
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			const double Bass = FMath::Exp(-24.0 * T) * 0.62 * FMath::Sin(2.0 * UE_PI * BassHz * T);
			const double Click = FMath::Exp(-110.0 * T) * 0.34 * FMath::Sin(2.0 * UE_PI * ClickHz * T);
			const double Grit = FMath::Exp(-90.0 * T) * 0.18 * NextNoise(Rng);
			Samples[i] = Bass + Click + Grit;
		}
		WritePcm16(OutBytes, Samples);
	}

	void SynthServoSweep(TArray<uint8>& OutBytes, const double StartHz, const double EndHz, const double DurSec, const double HarmonicGain)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		double Phase = 0.0;
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			const double U = T / FMath::Max(DurSec, 1.0e-4);
			const double Freq = FMath::Lerp(StartHz, EndHz, U);
			Phase += 2.0 * UE_PI * Freq / SpaceMechAudio::SampleRateHz;
			const double Env = FMath::Min(1.0, U * 12.0) * FMath::Min(1.0, (1.0 - U) * 8.0);
			Samples[i] = Env * (0.42 * FMath::Sin(Phase) + HarmonicGain * FMath::Sin(2.0 * Phase) + 0.06 * FMath::Sin(3.0 * Phase));
		}
		WritePcm16(OutBytes, Samples);
	}

	void SynthDeniedBeep(TArray<uint8>& OutBytes, const double DurSec)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			const double U = T / FMath::Max(DurSec, 1.0e-4);
			const bool bOn = (U < 0.38) || (U > 0.54 && U < 0.94);
			if (bOn)
			{
				const double Wave = FMath::Sin(2.0 * UE_PI * 310.0 * T) + 0.35 * FMath::Sin(2.0 * UE_PI * 465.0 * T);
				Samples[i] = 0.42 * FMath::Clamp(Wave, -1.0, 1.0);
			}
		}
		WritePcm16(OutBytes, Samples);
	}

	void SynthPowerTriad(TArray<uint8>& OutBytes, const double DurSec)
	{
		const int32 N = FMath::Max(1, FMath::RoundToInt32(DurSec * SpaceMechAudio::SampleRateHz));
		TArray<double> Samples;
		Samples.SetNumZeroed(N);
		const double Freqs[3] = {220.0, 329.63, 440.0};
		for (int32 i = 0; i < N; ++i)
		{
			const double T = static_cast<double>(i) / SpaceMechAudio::SampleRateHz;
			double Val = 0.0;
			for (int32 k = 0; k < 3; ++k)
			{
				const double Onset = k * (DurSec * 0.24);
				if (T >= Onset)
				{
					const double Tk = T - Onset;
					const double Env = FMath::Min(1.0, Tk / 0.008) * FMath::Exp(-10.0 * Tk);
					Val += Env * 0.28 * FMath::Sin(2.0 * UE_PI * Freqs[k] * Tk);
				}
			}
			Samples[i] = Val;
		}
		WritePcm16(OutBytes, Samples);
	}
}

namespace SpaceMechAudio
{
	void EnsureInitialized()
	{
		FCueBank& Instance = Bank();
		if (Instance.bBuilt)
		{
			return;
		}
		Instance.bBuilt = true;

		// Total duration ~2.55 s @ 44.1 kHz 16-bit mono = ~225 KB (strictly <= 250 KB RAM budget!).
		SynthTwoNoteChime(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ElevatorChimeUp)], 659.25, 987.77, 0.30);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ElevatorChimeUp)] = 1400.f;

		SynthTwoNoteChime(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ElevatorChimeDown)], 783.99, 659.25, 0.30);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ElevatorChimeDown)] = 1400.f;

		SynthImpactLatch(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ElevatorLatch)], 90.0, 1400.0, 0.08);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ElevatorLatch)] = 1200.f;

		SynthServoSweep(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ElevatorHumPulse)], 58.0, 74.0, 0.22, 0.28);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ElevatorHumPulse)] = 1800.f;

		SynthDoorSlide(Instance.Buffers[static_cast<int32>(ESpaceMechSound::DoorSlideOpen)], 230.0, 340.0, 0.20, false);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::DoorSlideOpen)] = 1200.f;

		SynthDoorSlide(Instance.Buffers[static_cast<int32>(ESpaceMechSound::DoorSlideClose)], 310.0, 190.0, 0.20, false);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::DoorSlideClose)] = 1200.f;

		SynthDoorSlide(Instance.Buffers[static_cast<int32>(ESpaceMechSound::DoorBlastHeavy)], 110.0, 155.0, 0.28, true);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::DoorBlastHeavy)] = 2800.f;

		SynthDeniedBeep(Instance.Buffers[static_cast<int32>(ESpaceMechSound::DoorDenied)], 0.14);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::DoorDenied)] = 800.f;

		SynthServoSweep(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ShipHydraulicActuate)], 135.0, 245.0, 0.24, 0.22);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ShipHydraulicActuate)] = 4500.f;

		SynthImpactLatch(Instance.Buffers[static_cast<int32>(ESpaceMechSound::ShipGearLock)], 48.0, 820.0, 0.14);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::ShipGearLock)] = 5500.f;

		SynthImpactLatch(Instance.Buffers[static_cast<int32>(ESpaceMechSound::TurretBreechFire)], 115.0, 2100.0, 0.09);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::TurretBreechFire)] = 2400.f;

		SynthPowerTriad(Instance.Buffers[static_cast<int32>(ESpaceMechSound::PowerBootChime)], 0.20);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::PowerBootChime)] = 2200.f;

		SynthServoSweep(Instance.Buffers[static_cast<int32>(ESpaceMechSound::PowerShutdown)], 360.0, 85.0, 0.18, 0.16);
		Instance.AttenuationRadiusCm[static_cast<int32>(ESpaceMechSound::PowerShutdown)] = 2200.f;
	}

	const TArray<uint8>& CachedPcmBuffer(const ESpaceMechSound Cue)
	{
		EnsureInitialized();
		const int32 Idx = static_cast<int32>(Cue);
		static const TArray<uint8> Empty;
		return (Idx >= 0 && Idx < static_cast<int32>(ESpaceMechSound::Count)) ? Bank().Buffers[Idx] : Empty;
	}

	int32 TotalCachedPcmBytes()
	{
		EnsureInitialized();
		int32 Total = 0;
		for (int32 i = 0; i < static_cast<int32>(ESpaceMechSound::Count); ++i)
		{
			Total += Bank().Buffers[i].Num();
		}
		return Total;
	}

	float CueDurationSec(const ESpaceMechSound Cue)
	{
		const TArray<uint8>& Buf = CachedPcmBuffer(Cue);
		return static_cast<float>(Buf.Num() / 2) / static_cast<float>(SampleRateHz);
	}

	void PlayOneShot(
		UWorld* World,
		const ESpaceMechSound Cue,
		const FVector& WorldLocationCm,
		const float VolumeMultiplier,
		const float PitchMultiplier)
	{
		EnsureInitialized();
		const int32 Idx = static_cast<int32>(Cue);
		if (Idx < 0 || Idx >= static_cast<int32>(ESpaceMechSound::Count))
		{
			return;
		}
		++Bank().PlayCounts[Idx];

		// Headless-safe early exit: never touch audio hardware during commandlets, -nosound, or automation runs.
		if (!World || !FApp::CanEverRenderAudio() || IsRunningCommandlet() || GIsAutomationTesting)
		{
			return;
		}

		// Optional artist .wav override under /Game/Audio/Mech/SFX_<Name>
		const FString OverridePkg = FString::Printf(TEXT("/Game/Audio/Mech/SFX_%s"), CueAssetSuffix(Cue));
		if (FPackageName::DoesPackageExist(OverridePkg))
		{
			const FString ObjPath = FString::Printf(TEXT("%s.SFX_%s"), *OverridePkg, CueAssetSuffix(Cue));
			if (USoundBase* CustomSound = LoadObject<USoundBase>(nullptr, *ObjPath))
			{
				UGameplayStatics::PlaySoundAtLocation(World, CustomSound, WorldLocationCm, VolumeMultiplier, PitchMultiplier);
				return;
			}
		}

		const TArray<uint8>& Pcm = Bank().Buffers[Idx];
		if (Pcm.IsEmpty())
		{
			return;
		}
		USoundWaveProcedural* Wave = NewObject<USoundWaveProcedural>(GetTransientPackage());
		if (!Wave)
		{
			return;
		}
		Wave->SetSampleRate(SampleRateHz);
		Wave->NumChannels = 1;
		Wave->Duration = static_cast<float>(Pcm.Num() / 2) / static_cast<float>(SampleRateHz);
		Wave->bLooping = false;
		Wave->SoundGroup = SOUNDGROUP_Effects;
		Wave->QueueAudio(Pcm.GetData(), Pcm.Num());

		USoundAttenuation* Atten = NewObject<USoundAttenuation>(GetTransientPackage());
		if (Atten)
		{
			Atten->Attenuation.bAttenuate = true;
			Atten->Attenuation.bSpatialize = true;
			Atten->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
			Atten->Attenuation.AttenuationShapeExtents = FVector(200.f, 0.f, 0.f);
			Atten->Attenuation.FalloffDistance = FMath::Max(Bank().AttenuationRadiusCm[Idx], 600.f);
		}

		UGameplayStatics::PlaySoundAtLocation(World, Wave, WorldLocationCm, VolumeMultiplier, PitchMultiplier, 0.f, Atten);
	}

	int32 PlayedCueCount(const ESpaceMechSound Cue)
	{
		const int32 Idx = static_cast<int32>(Cue);
		return (Idx >= 0 && Idx < static_cast<int32>(ESpaceMechSound::Count)) ? Bank().PlayCounts[Idx] : 0;
	}

	void ResetTelemetryCounters()
	{
		for (int32 i = 0; i < static_cast<int32>(ESpaceMechSound::Count); ++i)
		{
			Bank().PlayCounts[i] = 0;
		}
	}
}
