#include "SpaceCoverMind.h"
#include "Components/SkeletalMeshComponent.h"

#include "Engine/World.h"
#include "SpaceSite.h"

void FSpaceCoverMind::Know(const uint32 Seed, const int32 Skill)
{
	FRandomStream Dice(static_cast<int32>(HashCombineFast(Seed, 0x51ed27u)));
	const double Trained = FMath::Clamp(Skill/5., 0., 1.);
	Bold = FMath::Clamp(Dice.FRand()*.8+Trained*.25, .05, 1.);
	Nerve = FMath::Clamp(.34+Dice.FRand()*.34+Trained*.28, .3, .95);
	Patience = Dice.FRand();
	// Some put a shoulder to it, some their back.
	const double Way = Dice.FRand();
	BackTurn = Way < .4 ? FMath::Lerp(1.0, 1.22, Way/.4) : FMath::Lerp(.06, .5, (Way-.4)/.6);
	Hand = Dice.FRand() < .6f ? 1 : -1;
	Wait = .3+Dice.FRand()*1.2;
	PlanIn = 3.5+Dice.FRand()*5.;
	bKnown = true;
}

namespace
{
	struct FShown { TWeakObjectPtr<const ASpaceNpc> Who; TWeakObjectPtr<const AActor> At; int32 Side; double Until; };
	struct FRun { TWeakObjectPtr<const ASpaceNpc> Who; double Until; };
	TArray<FShown> Shown;
	TMap<int32, FRun> Runs;
}

bool SpaceCoverSquad::Ask(const ASpaceNpc* Who, const AActor* Target, const int32 Side, const int32 Friends, const bool bForMover)
{
	const double Now = Who->GetWorld()->GetTimeSeconds();
	Shown.RemoveAll([&](const FShown& Each) { return !Each.Who.IsValid() || Each.Who->IsDead() || Each.Until < Now || Each.Until > Now+30. || Each.Who.Get() == Who; });
	int32 Out = 0;
	for (const FShown& Each : Shown) { Out += Each.Side == Side && Each.At.Get() == Target; }
	const int32 Most = FMath::Clamp(FMath::DivideAndRoundUp(Friends*2, 5), 1, 4)+(bForMover ? 1 : 0);
	if (Out >= Most) { return false; }
	Shown.Add({Who, Target, Side, Now+4.5});
	return true;
}

void SpaceCoverSquad::Done(const ASpaceNpc* Who) { Shown.RemoveAll([&](const FShown& Each) { return Each.Who.Get() == Who; }); }

const ASpaceNpc* SpaceCoverSquad::Mover(const int32 Side, const double Now)
{
	const FRun* Run = Runs.Find(Side);
	return Run && Run->Who.IsValid() && !Run->Who->IsDead() && Run->Until > Now && Run->Until < Now+30. ? Run->Who.Get() : nullptr;
}

bool SpaceCoverSquad::AskMove(const ASpaceNpc* Who, const int32 Side, const double Now)
{
	const ASpaceNpc* Other = Mover(Side, Now);
	if (Other && Other != Who) { return false; }
	Runs.Add(Side, {Who, Now+5.});
	return true;
}

void SpaceCoverSquad::MoveDone(const ASpaceNpc* Who)
{
	for (auto It = Runs.CreateIterator(); It; ++It) { if (It->Value.Who.Get() == Who) { It.RemoveCurrent(); } }
}

void FSpaceCoverMind::Back(const USkeletalMeshComponent* Body, const double Dt)
{
	if (!Body || BackFrame == GFrameCounter) { return; }
	const FVector Line = Body->GetSocketTransform(TEXT("clavicle_l"), RTS_Component).GetLocation()-Body->GetSocketTransform(TEXT("clavicle_r"), RTS_Component).GetLocation();
	const bool bKnown = GFrameCounter-BackFrame < 3 && Dt > 1.e-3 && Line.SizeSquared2D() > 4.; // (lying on a side they point up, and say nothing)
	const double Now = FMath::Atan2(Line.Y, Line.X);
	BackRate = bKnown ? FMath::Clamp(FMath::FindDeltaAngleRadians(BackWas, Now)/Dt, -14., 14.) : 0.;
	BackWas = Now;
	BackFrame = GFrameCounter;
}
