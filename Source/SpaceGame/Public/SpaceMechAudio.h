#pragma once

#include "CoreMinimal.h"

class UWorld;

/**
 * Shared Track A1 zero-asset procedural mechanical audio cues.
 *
 * Synthesizes crisp 44.1 kHz 16-bit mono PCM waveforms once on first use (total <= 250 KB RAM)
 * with automatic optional `/Game/Audio/Mech/SFX_<Cue>` override and 100% headless / `-nosound`
 * safety for CI and automation test worlds.
 */
enum class ESpaceMechSound : uint8
{
	ElevatorChimeUp = 0,
	ElevatorChimeDown,
	ElevatorLatch,
	ElevatorHumPulse,
	DoorSlideOpen,
	DoorSlideClose,
	DoorBlastHeavy,
	DoorDenied,
	ShipHydraulicActuate,
	ShipGearLock,
	TurretBreechFire,
	PowerBootChime,
	PowerShutdown,
	Count,
};

namespace SpaceMechAudio
{
	constexpr int32 SampleRateHz = 44100;
	constexpr int32 MaxMemoryBudgetBytes = 250 * 1024;

	/** Ensures all procedural 44.1 kHz PCM cue buffers are synthesized and cached (idempotent). */
	SPACEGAME_API void EnsureInitialized();

	/** Returns the immutable cached 16-bit little-endian mono PCM buffer for Cue. */
	SPACEGAME_API const TArray<uint8>& CachedPcmBuffer(ESpaceMechSound Cue);

	/** Total RAM consumed by all cached PCM buffers in bytes (guaranteed <= 250 KB). */
	SPACEGAME_API int32 TotalCachedPcmBytes();

	/** Duration of Cue in seconds. */
	SPACEGAME_API float CueDurationSec(ESpaceMechSound Cue);

	/** Plays Cue spatially at WorldLocationCm (no-op on audio hardware when headless, always records telemetry). */
	SPACEGAME_API void PlayOneShot(
		UWorld* World,
		ESpaceMechSound Cue,
		const FVector& WorldLocationCm,
		float VolumeMultiplier = 1.f,
		float PitchMultiplier = 1.f);

	/** Telemetry counters for deterministic automation test verification. */
	SPACEGAME_API int32 PlayedCueCount(ESpaceMechSound Cue);
	SPACEGAME_API void ResetTelemetryCounters();
}
