#include "SpaceDailyStreet.h"

#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceDailyLife.h"
#include "SpaceSite.h"

using SpaceDaily::EAct;

namespace
{
	/** Half way between the two, as each of them sees it. */
	FTransform Between(const ASpaceNpc& Who, const ASpaceNpc& Other)
	{
		const FVector Up = Who.GetActorUpVector(), A = Who.FloorPoint(), B = Other.FloorPoint();
		const FVector Way = FVector::VectorPlaneProject(B-A, Up).GetSafeNormal(UE_SMALL_NUMBER, Who.GetActorForwardVector());
		return FTransform(FRotationMatrix::MakeFromXZ(Way, Up).ToQuat(), .5*(A+B)+Up*(53.*(Who.GetActorScale3D().Z+Other.GetActorScale3D().Z)));
	}
}

bool FSpaceDailyStreet::Begin(FPair& Pair, const EDeed Deed)
{
	ASpaceNpc *A = Pair.A.Get(), *B = Pair.B.Get();
	if (!A || !B || !A->Daily || !B->Daily || !A->Daily->FreeHands() || !B->Daily->FreeHands()) { return false; }
	FSpaceDailyLife &One = *A->Daily, &Two = *B->Daily;
	const FTransform Mine = Between(*A, *B), Theirs = Between(*B, *A);
	bool bBegun = false;
	switch (Deed)
	{
	case EDeed::Clasp:
	{
		// (Old friends put the other hand to the shoulder; one of them does it first.)
		const bool bOld = One.Chance() < .35;
		bBegun = One.With(bOld ? EAct::ClaspBoth : EAct::Clasp, 5., Mine, false) && Two.With(EAct::Clasp, 5., Theirs, false);
		break;
	}
	case EDeed::Give: bBegun = One.With(EAct::GiveOut, 14., Mine, true); break;
	case EDeed::Show: bBegun = One.With(EAct::ShowPad, 60., Mine, true); Pair.Long = 9.+9.*One.Chance(); break;
	case EDeed::Laugh: bBegun = Two.With(Two.Chance() < .5 ? EAct::LaughBelly : EAct::LaughBack, 6.2, Theirs, false); Pair.Long = .10+.22*One.Chance(); break; // (it takes them both at once)
	default: break;
	}
	if (!bBegun) { return false; }
	Pair.Deed = Deed; Pair.Since = Pair.Held = 0.; Pair.bSecond = Pair.bGiven = false; ++Pair.Done;
	static const TCHAR* Names[] = {TEXT("-"), TEXT("clasp"), TEXT("give"), TEXT("show a pad"), TEXT("laugh")};
	UE_LOG(LogTemp, Display, TEXT("[pair] %s and %s: %s, %.0f cm apart"), *A->GetName(), *B->GetName(), Names[static_cast<int32>(Deed)], FVector::Dist(A->FloorPoint(), B->FloorPoint()));
	return true;
}

void FSpaceDailyStreet::Deeds(FPair& Pair, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorDeeds"));
	ASpaceNpc *A = Pair.A.Get(), *B = Pair.B.Get();
	if (bPrior || !A || !B || !A->Daily || !B->Daily) { return; }
	FSpaceDailyLife &One = *A->Daily, &Two = *B->Daily;
	const FVector Way = B->FloorPoint()-A->FloorPoint();
	const double Gap = FVector::VectorPlaneProject(Way, A->GetActorUpVector()).Size(), Step = FMath::Abs(Way.Dot(A->GetActorUpVector()));
	const FVector To = Way.GetSafeNormal();
	const bool bFace = Gap > 84. && Gap < 126. && Step < 12. && To.Dot(A->GetActorForwardVector()) > .93 && To.Dot(B->GetActorForwardVector()) < -.93;
	Pair.Since += Dt;
	const auto Over = [&](const double Wait) { Pair.Deed = EDeed::None; Pair.Next = Wait; };
	switch (Pair.Deed)
	{
	case EDeed::Clasp:
		// Whoever is there first waits for the other's arm, and they let go together.
		if (One.Hands().StepIndex() == 0 && Two.Hands().StepIndex() == 0)
		{
			One.Hands().Keep(.5); Two.Hands().Keep(.5);
			if (One.Hands().Holds() && Two.Hands().Holds()) { Pair.Held += Dt; }
			if (Pair.Held > 1.25) { One.Hands().Hasten(); Two.Hands().Hasten(); One.Enough(1.2); Two.Enough(1.6); Over(5.+6.*One.Chance()); }
		}
		if (Pair.Since > 6.) { Over(6.); }
		return;
	case EDeed::Give:
		if (One.Act() != EAct::GiveOut || Pair.Since > 9.) { if (!Pair.bGiven) { One.Enough(0.); if (Two.Act() == EAct::GiveTake) { Two.Enough(0.); } } Over(8.); return; }
		if (One.Hands().StepIndex() != 0) { return; }
		One.Hands().Keep(.6);
		if (!Pair.bSecond)
		{
			// (Seen coming: the other hand is on its way before it is quite held out.)
			Pair.bSecond = Two.With(EAct::GiveTake, 40., Between(*B, *A), false);
			if (!Pair.bSecond && One.Hands().Holds()) { One.Enough(0.); Over(6.); }
			return;
		}
		Two.Hands().Keep(.6);
		if (One.Hands().Holds() && Two.Hands().Holds() && (Pair.Held += Dt) > .18)
		{
			One.GiveTo(Two);
			Pair.bGiven = true;
			One.Hands().Hasten(); Two.Hands().Hasten();
			One.Enough(4.+2.*One.Chance()); Two.Enough(15.+4.*Two.Chance());
			Over(16.+8.*One.Chance());
		}
		return;
	case EDeed::Show:
		if (!Pair.bSecond && Pair.Since > 1.5) { Pair.bSecond = Two.With(EAct::LookPad, 60., Between(*B, *A), false); }
		if (Pair.Since > Pair.Long || One.Act() != EAct::ShowPad || !bFace) { One.Enough(0.); if (Two.Act() == EAct::LookPad) { Two.Enough(.4+.8*Two.Chance()); } Over(7.+8.*One.Chance()); }
		return;
	case EDeed::Laugh:
		if (!Pair.bSecond && Pair.Since > Pair.Long) { Pair.bSecond = true; One.With(Two.Act() == EAct::LaughBelly ? EAct::LaughBack : EAct::LaughBelly, 5.8, Between(*A, *B), false); }
		if (Pair.Since > 6.6) { Over(6.+9.*One.Chance()); }
		return;
	default: break;
	}
	if (!bFace || FSpaceDailyLife::SeenCm(*A) > 4500. || One.Wet()) { return; }
	const uint32 Both = HashCombineFast(A->AppearanceSeed+B->AppearanceSeed, 0x9d3aa1u);
	if (!Pair.bMet)
	{
		Pair.bMet = true;
		Pair.Next = 3.5+5.*One.Chance();
		// Some know each other, and some have a bone to pick.
		if (Both%100 < 9) { One.bCross = Two.bCross = true; One.Enough(.5); Two.Enough(.9); return; }
		if (Both%100 < 46) { Begin(Pair, EDeed::Clasp); }
		else if (GreetsFaced() && One.Chance() < .3)
		{
			One.Once(EAct::HandOnHeart, 1.3);
			UE_LOG(LogTemp, Display, TEXT("[greets] frame %llu person %u, facing them"), GFrameCounter, A->GetUniqueID());
		}
		return;
	}
	if (One.bCross) { Two.bCross = true; return; }
	if ((Pair.Next -= Dt) > 0. || !One.FreeHands() || !Two.FreeHands()) { return; }
	const double Pick = One.Chance();
	Pair.Next = 2.+3.*One.Chance();
	Begin(Pair, Pick < .42 ? EDeed::Laugh : Pick < .74 ? EDeed::Show : EDeed::Give);
}

bool FSpaceDailyStreet::GreetsFaced() { static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("GreetFaced")); return bOn; }

void FSpaceDailyStreet::DeedsAt(ASpaceNpc& A, ASpaceNpc& B, const double Dt)
{
	static TArray<FPair> All;
	const double Now = A.GetWorld()->GetTimeSeconds();
	All.RemoveAll([Now](const FPair& P) { return !P.A.IsValid() || !P.B.IsValid() || Now > P.Seen+2. || Now < P.Seen; });
	FPair* Pair = All.FindByPredicate([&](const FPair& P) { return (P.A == &A && P.B == &B) || (P.A == &B && P.B == &A); });
	if (!Pair) { Pair = &All.AddDefaulted_GetRef(); Pair->A = &A; Pair->B = &B; }
	Pair->Seen = Now;
	if (Pair->Deed == EDeed::None && A.Daily && A.Daily->Chance() < .3*Dt) { Swap(Pair->A, Pair->B); }
	Deeds(*Pair, Dt);
}
