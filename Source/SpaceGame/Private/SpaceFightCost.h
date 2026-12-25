#pragma once
#include "CoreMinimal.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RenderTimer.h"

/**
 * Where a fight's time on the game thread goes (-CoverTrace or -FightCost): each part with everything it calls, so one inside another is in both. Every ten
 * seconds a line with the mean per frame, how often a frame it was asked, and the worst single frame. Without the switch it is one comparison.
 */
class FSpaceFightCost
{
public:
	enum EPart { Fight, Acts, Cover, Plan, Shields, Sees, Floor, Step, OffWall, Vault, Present, Dress, Anim, Test, Crowd, Ways, Shape, Boots, Shots, LapHead, LapPhase, LapWay, LapOut, LapFeet, LapShoot, LapWear, Look, SetsOff, Stops, Goes, Falls, Num };
	static bool On() { static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("CoverTrace")) || FParse::Param(FCommandLine::Get(), TEXT("FightCost")); return bOn; }
	struct FScope
	{
		explicit FScope(const EPart InPart) : Part(InPart)
		{
			if (!On() || !IsInGameThread()) { return; }
			bOn = true;
			Roll();
			++Asked()[Part];
			if (Deep()[Part]++ == 0) { Began = FPlatformTime::Cycles64(); }
		}
		~FScope()
		{
			if (bOn && --Deep()[Part] == 0) { Now()[Part] += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64()-Began); }
		}
		FScope(const FScope&) = delete;
		FScope& operator=(const FScope&) = delete;
		EPart Part;
		uint64 Began = 0;
		bool bOn = false;
	};
	/** One long function in laps: each begins where the last one ends, so that nothing in it goes uncounted. */
	class FLaps
	{
	public:
		FLaps() = default;
		FLaps(const FLaps&) = delete;
		FLaps& operator=(const FLaps&) = delete;
		~FLaps() { End(); }
		void operator()(const EPart Part)
		{
			if (!On() || !IsInGameThread()) { return; }
			End();
			In = Part;
			++Asked()[Part];
			Began = FPlatformTime::Cycles64();
		}
	private:
		void End() { if (In != Num) { Now()[In] += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64()-Began); In = Num; } }
		EPart In = Num;
		uint64 Began = 0;
	};
private:
	static double* Now() { static double Ms[Num] = {}; return Ms; }
	static double* Sum() { static double Ms[Num] = {}; return Ms; }
	static double* Most() { static double Ms[Num] = {}; return Ms; }
	static int64* Asked() { static int64 N[Num] = {}; return N; }
	static int32* Deep() { static int32 N[Num] = {}; return N; }
	static void Roll()
	{
		static uint64 Frame = 0;
		static int32 Frames = 0;
		static double Game = 0.;
		if (Frame == GFrameCounter) { return; }
		for (const int32 In : TArrayView<const int32>(Deep(), Num)) { if (In > 0) { return; } } // (never in the middle of one)
		Frame = GFrameCounter;
		++Frames;
		Game += FPlatformTime::ToMilliseconds(GGameThreadTime);
		for (int32 I = 0; I < Num; ++I) { Sum()[I] += Now()[I]; Most()[I] = FMath::Max(Most()[I], Now()[I]); Now()[I] = 0.; }
		if (Frames < 300) { return; }
		static const TCHAR* const Names[Num] = {TEXT("fight"), TEXT("acts"), TEXT("cover"), TEXT("plan"), TEXT("shields"), TEXT("sees"), TEXT("floor"), TEXT("step"), TEXT("offwall"), TEXT("vault"), TEXT("present"), TEXT("dress"), TEXT("anim"), TEXT("test"), TEXT("crowd"), TEXT("ways"), TEXT("shape"), TEXT("boots"), TEXT("shots"), TEXT("lap-head"), TEXT("lap-phase"), TEXT("lap-way"), TEXT("lap-out"), TEXT("lap-feet"), TEXT("lap-shoot"), TEXT("lap-wear"), TEXT("steps-look"), TEXT("steps-off"), TEXT("steps-stop"), TEXT("steps-go"), TEXT("falls")};
		FString Line;
		for (int32 I = 0; I < Num; ++I) { Line += FString::Printf(TEXT(" %s %.2f (%.1fx, most %.1f)"), Names[I], Sum()[I]/Frames, static_cast<double>(Asked()[I])/Frames, Most()[I]); Sum()[I] = Most()[I] = 0.; Asked()[I] = 0; }
		UE_LOG(LogTemp, Display, TEXT("[fight cost] %d frames, game thread %.1f ms:%s"), Frames, Game/Frames, *Line);
		Frames = 0; Game = 0.;
	}
};
