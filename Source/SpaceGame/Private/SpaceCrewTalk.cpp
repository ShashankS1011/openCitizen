// A word between two of the ship's company.

#include "SpaceCrewTalk.h"

#include "SpaceCrewTake.h"
#include "SpaceCrewTalkLines.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceStreetTalk.h"
#include "Engine/World.h"

namespace
{
	using EDuty = ASpaceNpc::FDuty::EKind;

	/** Somewhere to stand within talking distance of a person: level deck, nothing at the elbows, and a clear view of their face. */
	bool FindSpot(const ASpaceShip& Ship, const ASpaceNpc& Comes, const ASpaceNpc& Stays, const TArray<ASpaceNpc*>& Standing, const bool bSat, FVector& OutM)
	{
		const FSpaceShipClass& Kind = Ship.Class();
		const FVector HereM = Stays.ShipPoint(), FromM = Comes.ShipPoint();
		const FVector FrontM = Ship.GetActorQuat().UnrotateVector(Stays.GetActorForwardVector());
		FCollisionQueryParams Query(TEXT("CrewWord"), true);
		for (const ASpaceNpc* Each : Standing) { Query.AddIgnoredActor(Each); }
		const UWorld* World = Ship.GetWorld();
		const auto Hits = [&](const FVector& A, const FVector& B)
		{
			return World->LineTraceTestByChannel(Ship.FromShipM(A), Ship.FromShipM(B), ECC_Visibility, Query);
		};
		double Best = -1.e6;
		for (int32 Step = 0; Step < 24; ++Step)
		{
			const double Angle = UE_TWO_PI*(Step%12)/12., Reach = Step < 12 ? 1.12 : 1.38;
			const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.);
			const FVector At = HereM + Way*Reach;
			const int32 Room = Kind.RoomOf(At);
			if (Room < 0 || Room != Kind.RoomOf(HereM)) { continue; }
			FHitResult Deck;
			if (!World->LineTraceSingleByChannel(Deck, Ship.FromShipM(At+FVector(0.,0.,.9)), Ship.FromShipM(At-FVector(0.,0.,.4)), ECC_Visibility, Query)
				|| FMath::Abs(Ship.ToShipM(Deck.ImpactPoint).Z-HereM.Z) > .07) { continue; }
			const double Face = bSat ? 1.15 : 1.55;
			if (Hits(At+FVector(0.,0.,1.55), HereM+FVector(0.,0.,Face)) || Hits(At+FVector(0.,0.,1.1), HereM+Way*.3+FVector(0.,0.,1.1))) { continue; }
			bool bTight = false;
			for (int32 Side = 0; Side < 8 && !bTight; ++Side)
			{
				const FVector Out(FMath::Cos(UE_TWO_PI*Side/8.)*.31, FMath::Sin(UE_TWO_PI*Side/8.)*.31, 0.);
				for (const double Height : {.3, .95, 1.5}) { bTight |= Hits(At+FVector(0.,0.,Height), At+Out+FVector(0.,0.,Height)); }
			}
			for (const ASpaceNpc* Each : Standing) { bTight |= Each != &Comes && Each != &Stays && FVector::Dist2D(Each->ShipPoint(), At) < .8; }
			if (bTight) { continue; }
			// In front of them if it can be, and on the near side.
			const double Score = 1.1*Way.Dot(FrontM) - .5*FVector::Dist2D(FromM, At)/FMath::Max(1., FVector::Dist2D(FromM, HereM)) - .4*(Reach-1.12);
			if (Score > Best) { Best = Score; OutM = FVector(At.X, At.Y, HereM.Z); }
		}
		return Best > -1.e5;
	}
}

bool ASpaceNpc::HearOut(ASpaceNpc* Other)
{
	if (!bCrew || !Other || Other == this || bInDialogue || !CanConverse()) { return false; }
	StreetPeer = Other;
	ReplyMood = ESpaceConversationMood::Neutral;
	ReplyLength = ReplyElapsed = ListenerResponse = 0.f;
	return true;
}

int32 FSpaceCrewTalk::Choose(const ASpaceShip& Ship, const ASpaceNpc& Comes, const ASpaceNpc& Stays) const
{
	using namespace SpaceCrewLines;
	const ASpaceGameMode* Game = Ship.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const int32 Hold = Game ? Game->Books().HoldSize() : 0, Used = Game ? Game->Books().HoldUsed() : 0;
	bool bSour = false;
	if (Game)
	{
		for (const FSpaceCrew& Each : Game->Books().Crew()) { bSour |= (Each.Name == Comes.Name() || Each.Name == Stays.Name()) && Each.Morale < 38.; }
	}
	const auto True = [&](const ENeed Need)
	{
		switch (Need)
		{
		case ENeed::Empty: return Hold > 0 && Used == 0;
		case ENeed::Laden: return Hold > 0 && Used >= .8*Hold;
		case ENeed::LowFuel: return Ship.JumpFuel() < .3;
		case ENeed::Damaged: return Ship.HullLevel() < .62;
		case ENeed::Sour: return bSour;
		default: return true;
		}
	};
	double Best = 0.;
	int32 Pick = INDEX_NONE;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FTalk& Each = Talks[Index];
		if ((Heard & (1u << Index)) || (Each.Comes != Anyone && Each.Comes != Comes.CrewTradeOf())
			|| (Each.Stays != Anyone && Each.Stays != Stays.CrewTradeOf()) || !True(Each.Need)) { continue; }
		// What is really the matter comes first, then their own work, then small talk.
		const double Worth = (Each.Need != ENeed::Any ? 4. : Each.Comes != Anyone ? 2. : 1.)*(.3 + FMath::FRand());
		if (Worth > Best) { Best = Worth; Pick = Index; }
	}
	return Pick;
}

void FSpaceCrewTalk::Plan(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Standing, TMap<ASpaceNpc*, ASpaceNpc::FDuty>& Given, const bool bQuiet)
{
	const double Now = Ship.GetWorld()->GetTimeSeconds();
	if (!bQuiet) { End(40.); return; }
	if (Next <= 0.) { Next = Now + 35. + 20.*FMath::FRand(); }
	const auto Free = [&](const ASpaceNpc* Each, const bool bComes)
	{
		const ASpaceNpc::FDuty* Duty = Given.Find(Each);
		return Each->Order() == ASpaceNpc::EOrder::Post && Each->CanConverse() && !Each->InFocus() && Duty
			&& (Duty->Kind == EDuty::Chore || (!bComes && Duty->Kind == EDuty::Post)) && (!bComes || Duty->SeatM.IsZero());
	};
	if (!Active() && (Now >= Next || FSpaceCrewTake::WantsTalk()))
	{
		Next = Now + 8.;
		double Best = 1.e6;
		for (ASpaceNpc* Comes : Standing)
		{
			if (!Free(Comes, true) || Comes->IsWalkingAboard()) { continue; }
			for (ASpaceNpc* Stays : Standing)
			{
				if (Stays == Comes || !Free(Stays, false) || Stays->IsWalkingAboard()) { continue; }
				const double Cost = FVector::Dist2D(Comes->ShipPoint(), Stays->ShipPoint()) + 5.*FMath::FRand();
				FVector Spot;
				if (Cost >= Best || Choose(Ship, *Comes, *Stays) == INDEX_NONE
					|| !FindSpot(Ship, *Comes, *Stays, Standing, !Given[Stays].SeatM.IsZero(), Spot)) { continue; }
				Best = Cost;
				Pair[0] = Comes;
				Pair[1] = Stays;
				SpotM = Spot;
				HereM = Stays->ShipPoint();
				Stay = Given[Stays];
			}
		}
		if (Best > 1.e5)
		{
			if (Heard) { Heard = 0; } // (all said: from the top another time)
			return;
		}
		Topic = Choose(Ship, *Pair[0], *Pair[1]);
		Turn = {};
		bFacing = false;
		GiveUp = Now + 14. + FVector::Dist2D(Pair[0]->ShipPoint(), SpotM)/.8;
		UE_LOG(LogTemp, Display, TEXT("[crew-talk] %s goes to %s about %d, stands at %.2f %.2f"), *Pair[0]->Name(), *Pair[1]->Name(), Topic, SpotM.X, SpotM.Y);
	}
	if (!Active()) { return; }
	ASpaceNpc* Comes = Pair[0].Get();
	ASpaceNpc* Stays = Pair[1].Get();
	if (!Comes || !Stays || !Standing.Contains(Comes) || !Standing.Contains(Stays) || Comes->InFocus() || Stays->InFocus()
		|| Comes->Order() != ASpaceNpc::EOrder::Post || Stays->Order() != ASpaceNpc::EOrder::Post || (!bFacing && Now > GiveUp))
	{
		End(25.);
		return;
	}
	const FVector Across = (HereM - SpotM).GetSafeNormal2D();
	ASpaceNpc::FDuty Duty;
	Duty.Kind = EDuty::Chore;
	Duty.AtM = SpotM;
	Duty.FaceM = Across;
	Duty.Words = FString::Printf(TEXT("a word with %s"), *Stays->Name());
	Given.Add(Comes, Duty);
	// The other goes on with what they are doing till spoken to. From a seat or a bench they only look round.
	if (bFacing && Stay.SeatM.IsZero() && Stay.Tool.IsNone())
	{
		Duty.AtM = HereM;
		Duty.FaceM = -Across;
		Duty.Words = FString::Printf(TEXT("talking with %s"), *Comes->Name());
		Given.Add(Stays, Duty);
	}
	else { Given.Add(Stays, Stay); }
}

void FSpaceCrewTalk::Step(const ASpaceShip& Ship, const double Dt)
{
	if (!Active()) { return; }
	ASpaceNpc* Comes = Pair[0].Get();
	ASpaceNpc* Stays = Pair[1].Get();
	if (!Comes || !Stays || !Comes->CanConverse() || !Stays->CanConverse() || Comes->InFocus() || Stays->InFocus()) { End(25.); return; }
	if (!bFacing)
	{
		if (Comes->IsWalkingAboard() || FVector::Dist2D(Comes->ShipPoint(), SpotM) > .5) { return; }
		bFacing = Comes->HearOut(Stays) && Stays->HearOut(Comes);
		if (!bFacing) { End(25.); return; }
	}
	if (Turn.Advance(Dt))
	{
		const FString Line(SpaceCrewLines::Talks[Topic].Lines[Turn.Line]);
		Turn.Length = Pair[Turn.Speaker()]->PlayStreetLine(Line, Line.EndsWith(TEXT("?")));
		UE_LOG(LogTemp, Display, TEXT("[crew-talk] turn %d, %.2f s: %s"), Turn.Line, Turn.Length, *Line);
	}
	Comes->RespondToNeighbour(Turn.Speaker() == 1 ? Turn.Response() : 0.);
	Stays->RespondToNeighbour(Turn.Speaker() == 0 ? Turn.Response() : 0.);
	if (Turn.Finished) { Heard |= 1u << Topic; End(70. + 50.*FMath::FRand()); }
}

void FSpaceCrewTalk::End(const double Rest)
{
	if (!Active()) { return; }
	double Now = 0.;
	for (auto& Weak : Pair)
	{
		if (ASpaceNpc* Each = Weak.Get()) { Each->EndStreetTalk(); Now = Each->GetWorld()->GetTimeSeconds(); }
		Weak.Reset();
	}
	Next = Now + Rest;
	Topic = INDEX_NONE;
	bFacing = false;
	Turn = {};
}

void FSpaceCrewTalk::Draw(const FSpacePaint& Paint, const float Width, const FVector& EarCm) const
{
	const ASpaceNpc* Speaker = Speaking() && Turn.Line >= 0 ? Pair[Turn.Speaker()].Get() : nullptr;
	if (!Speaker) { return; }
	const double Away = FVector::Dist(EarCm, Speaker->TalkPoint());
	SpaceStreetCaption(Paint, Width, Speaker->Name(), SpaceCrewLines::Talks[Topic].Lines[Turn.Line], FMath::SmoothStep(0., .10, Turn.Elapsed)
		*(1.-FMath::SmoothStep(Turn.Length, Turn.Length+.18, Turn.Elapsed))*(1.-FMath::SmoothStep(420., 620., Away)));
}
