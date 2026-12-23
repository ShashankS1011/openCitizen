#include "SpaceWalks.h"
#include "Animation/AnimSequence.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	const SpaceWalks::FKind Kinds[SpaceWalks::Count] = {
		// About half walk as people do; the others are spread over the rest. A hand at the ear is only for somebody who is in a call.
		{nullptr, 21, 128., 148., false, false, false, nullptr},
		{nullptr, 14, 142., 160., true, false, false, nullptr},
		{TEXT("MH_Walk_Plain_Loop_F"), 17, 106., 130., false, false, false, TEXT("MH_Stand_Plain_Loop")},
		{TEXT("MH_Walk_Proud_Loop_F"), 16, 124., 146., false, false, false, TEXT("MH_Stand_Proud_Loop")},
		{TEXT("MH_Walk_Tired_Loop_F"), 4, 92., 102., false, false, false, TEXT("MH_Stand_Tired_Loop")},
		{TEXT("MH_Walk_Pockets_Loop_F"), 15, 108., 128., false, true, true, TEXT("MH_Stand_Pockets_Loop")},
		{TEXT("MH_Walk_Folded_Loop_F"), 3, 100., 114., false, true, true, TEXT("MH_Stand_Folded_Loop")},
		{TEXT("MH_Walk_BehindBack_Loop_F"), 10, 95., 112., false, true, true, TEXT("MH_Stand_BehindBack_Loop")},
		{TEXT("MH_Walk_CallLeft_Loop_F"), 0, 104., 122., false, true, false, nullptr},
		{TEXT("MH_Walk_CallRight_Loop_F"), 0, 104., 122., false, true, false, nullptr}};

	uint32 Mixed(const uint32 Seed)
	{
		const uint32 Key = Seed*0x85ebca6bu;
		return (Key^(Key>>15))*0xc2b2ae35u;
	}
	int32 Drawn(const uint32 Seed)
	{
		int32 Left = static_cast<int32>((Mixed(Seed)>>8)%100u);
		for (int32 I = 0; I < SpaceWalks::Count; ++I) { if ((Left -= Kinds[I].Share) < 0) { return I; } }
		return SpaceWalks::Relaxed;
	}
}

const SpaceWalks::FKind& SpaceWalks::Kind(const int32 I) { return Kinds[I]; }

bool SpaceWalks::On()
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("Walks")) && !FParse::Param(FCommandLine::Get(), TEXT("PriorWalks"));
	return bOn;
}

int32 SpaceWalks::Of(const uint32 Seed) { return On() ? Drawn(Seed) : INDEX_NONE; }

namespace
{
	struct FSeen { int32 Kind; FVector At; double When; };
	TMap<uint32, FSeen> Walking;
}

int32 SpaceWalks::Choose(const uint32 Id, const uint32 Seed, const FVector& AtCm, const double Now)
{
	check(IsInGameThread());
	int32 Mine = Of(Seed);
	if (Mine == INDEX_NONE) { return Mine; }
	for (auto It = Walking.CreateIterator(); It; ++It)
	{
		// (Another world's clock may be ahead of this one's.)
		if (FMath::Abs(Now-It.Value().When) > 1.) { It.RemoveCurrent(); continue; }
		if (Kinds[Mine].Clip && It.Key() != Id && It.Value().Kind == Mine && FVector::Dist(It.Value().At, AtCm) < 550.) { Mine = Kinds[Mine].To > 125. ? Relaxed : Plain; }
	}
	Walking.Add(Id, {Mine, AtCm, Now});
	return Mine;
}

void SpaceWalks::Here(const uint32 Id, const FVector& AtCm, const double Now)
{
	if (FSeen* Mine = Walking.Find(Id)) { Mine->At = AtCm; Mine->When = Now; }
}

uint32 SpaceWalks::SeedOf(const int32 Want, const uint32 From)
{
	uint32 Seed = From;
	for (int32 I = 0; Want >= 0 && I < 4000 && Drawn(Seed) != Want; ++I) { ++Seed; }
	return Seed;
}

namespace
{
	/** All of them at once, for everybody: small clips, and nobody waits for a file when a stranger comes round the corner. */
	const UAnimSequence* Kept(const int32 I, const bool bStand)
	{
		check(IsInGameThread());
		static TStrongObjectPtr<UAnimSequence> Clips[2][SpaceWalks::Count];
		static bool bTried = false;
		if (!bTried)
		{
			bTried = true;
			for (int32 K = 0; K < 2*SpaceWalks::Count; ++K)
			{
				const SpaceWalks::FKind& Each = Kinds[K/2];
				if (const TCHAR* Name = K%2 ? Each.Stand : Each.Clip)
				{
					Clips[K%2][K/2].Reset(LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Manners/%s.%s"), Name, Name)));
					if (!Clips[K%2][K/2]) { UE_LOG(LogTemp, Warning, TEXT("[walks] %s is missing: the ordinary clip in its place"), Name); }
				}
			}
		}
		return Clips[bStand][I].Get();
	}
}

const UAnimSequence* SpaceWalks::Clip(const int32 I) { return On() && I >= 0 && I < Count ? Kept(I, false) : nullptr; }

const UAnimSequence* SpaceWalks::StandClip(const int32 I)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStands"));
	return On() && !bPrior && I >= 0 && I < Count ? Kept(I, true) : nullptr;
}

double SpaceWalks::Pace(const uint32 Seed, const double Speed, const double Tall, const bool bLaden, const bool bCalmAndAlone, const double Urge)
{
	// (What a place asks of them still counts: told to stroll, they stroll at their own pace. 128: what almost everybody was told, and did.)
	if (!On() || Speed < 80. || Speed > 170. || !bCalmAndAlone) { return 1.; }
	const FKind& Mine = Kinds[Drawn(Seed)];
	const double Own = FMath::Lerp(Mine.From, Mine.To, ((Mixed(Seed^0x5bd1e995u)>>7)&1023u)/1023.);
	return FMath::Clamp(Own*FMath::Sqrt(FMath::Clamp(Tall, .8, 1.2))*(bLaden ? .92 : 1.)*Urge, 90., 162.)/128.;
}
