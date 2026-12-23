// Raiders' demands: raiders who come up on a ship with goods in her hold would sooner have the goods than a fight. They
// hold off on her quarter, guns trained and quiet, and hail her: a share of her goods out of the lock and she goes on her
// way. She can put it out (they take it and go), refuse (they come on), or warn them off (whether they believe her is by
// how she and her wing stand against them, and who she is). Fired on while they wait, by her or hers, the answer is
// given; silence, or cutting the channel, is a refusal. A ship plainly too strong for them is not hailed at all: they
// sheer off. Wanted men (a bounty's wing) do not bargain, and nobody asks twice.

#include "SpaceGameMode.h"
#include "SpaceLog.h"

#include "SpaceBattle.h"
#include "SpaceEconomy.h"
#include "SpaceFleet.h"
#include "SpaceItems.h"
#include "SpaceShip.h"

namespace SpaceShakedownPart
{
	/** What a raider has left in it, shields and hull together. */
	double Health(const ASpaceRaider* Craft)
	{
		return Craft ? Craft->ShieldShare() + Craft->HullShare() : 0.0;
	}
}

double ASpaceGameMode::OddsAgainstRaiders(const TArray<ASpaceRaider*>& Them) const
{
	// Theirs: each raider by how well it is flown. Hers: her ship as it stands (shields and hull), and her own fighters.
	double Theirs = 0.0;
	for (const ASpaceRaider* Each : Them)
	{
		Theirs += Each && Each->IsAlive() ? (1.0 + 0.25 * Each->Grade()) * (0.5 + 0.25 * (Each->ShieldShare() + Each->HullShare())) : 0.0;
	}
	double Hers = Ship ? 1.2 * (0.4 + 0.3 * (Ship->Shield() + Ship->HullLevel())) : 0.0;
	for (const ASpaceRaider* Wing : Battle ? Battle->Escorts() : TArray<ASpaceRaider*>())
	{
		Hers += Wing && Wing->IsAlive() && !Wing->IsRecalled() ? 1.0 + 0.25 * Wing->Grade() : 0.0;
	}
	return Hers / FMath::Max(Theirs, 0.1);
}

double ASpaceGameMode::WarnOffChance() const
{
	TArray<ASpaceRaider*> Them;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Shakedown.Raiders)
	{
		if (Each.IsValid())
		{
			Them.Add(Each.Get());
		}
	}
	// Even odds: about one in five. The stronger she is against them (and the better known), the likelier.
	return FMath::Clamp(0.2 + 0.3 * (OddsAgainstRaiders(Them) - 1.0) + 0.05 * FMath::Min(Factions.Rank(), 3), 0.05, 0.85);
}

bool ASpaceGameMode::OfferShakedown(const TArray<ASpaceRaider*>& Them)
{
	if (!bShakedowns || Shakedown.bOpen || !Ship || !Battle || Them.IsEmpty())
	{
		return false;
	}
	// Raiders all, after her herself, unhurt by her, with no price on their heads, and not asked before.
	for (ASpaceRaider* Each : Them)
	{
		if (!Each || Each->Faction() != ESpaceFaction::Kites || Each->Job() > 0 || Each->After() != Ship || Each->WasPlayers() || ShakenDown.Contains(Each))
		{
			return false;
		}
	}
	// Her goods (what she trades in, not a haul she carries for someone): the dearest first.
	TArray<TPair<int32, int32>> Held;
	int32 Tonnes = 0;
	for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
	{
		const int32 Type = SpaceItems::OfGood(Good);
		const int32 Count = Type >= 0 ? Economy.Hold().Count(Type) : 0;
		if (Count > 0)
		{
			Held.Add(TPair<int32, int32>(Type, Count));
			Tonnes += Count;
		}
	}
	if (Tonnes <= 0)
	{
		return false;
	}
	Held.Sort([](const TPair<int32, int32>& A, const TPair<int32, int32>& B) { return SpaceItems::Type(A.Key).Price > SpaceItems::Type(B.Key).Price; });
	for (ASpaceRaider* Each : Them)
	{
		ShakenDown.Add(Each);
	}
	// Plainly too strong for them: they think better of it.
	const double Odds = OddsAgainstRaiders(Them);
	if (Odds >= 2.5)
	{
		for (ASpaceRaider* Each : Them)
		{
			Each->BreakOff();
		}
		Announce(TEXT("THE RAIDERS TAKE ONE LOOK AT YOU AND SHEER OFF"));
		UE_LOG(LogTemp, Display, TEXT("[shakedown] %d raiders sheer off (her odds %.1f)"), Them.Num(), Odds);
		return true;
	}
	// What they ask: a share of it, the more of them the more.
	const int32 Want = FMath::Clamp(FMath::CeilToInt32(Tonnes * (0.25 + 0.1 * Them.Num())), 1, Tonnes);
	Shakedown = FShakedown();
	Shakedown.bOpen = true;
	Shakedown.Tonnes = Want;
	int32 Left = Want;
	for (const TPair<int32, int32>& Each : Held)
	{
		if (Left > 0)
		{
			const int32 Take = FMath::Min(Left, Each.Value);
			Shakedown.Goods.Add(TPair<int32, int32>(Each.Key, Take));
			Left -= Take;
		}
	}
	// They hold off on her quarter, guns trained and quiet.
	for (ASpaceRaider* Each : Them)
	{
		Shakedown.Raiders.Add(Each);
		Shakedown.Health.Add(SpaceShakedownPart::Health(Each));
		Each->Command = ASpaceRaider::FCommand();
		Each->Command.bActive = true;
		Each->Command.Stance = ASpaceRaider::EStance::HoldFire;
		Each->Command.LeashCm = 0.0;
	}
	FString What;
	for (int32 Index = 0; Index < Shakedown.Goods.Num(); ++Index)
	{
		What += FString::Printf(TEXT("%s%d t of %s"), Index == 0 ? TEXT("") : Index + 1 == Shakedown.Goods.Num() ? TEXT(" and ") : TEXT(", "), Shakedown.Goods[Index].Value,
			*SpaceItems::Type(Shakedown.Goods[Index].Key).Name.ToLower());
	}
	SpaceLog::Alarm(*this, TEXT("THE RAIDERS HAIL YOU"));
	UE_LOG(LogTemp, Display, TEXT("[shakedown] %d raiders hail her: %s (her odds %.1f)"), Them.Num(), *What, Odds);
	const double Believe = WarnOffChance();
	MenuStack.Open([this, What, Believe](FSpaceMenuPage& Page)
	{
		Page.Title = TEXT("The Red Kites hail you");
		Page.Glyph = TEXT("warning");
		Page.Subtitle = FString::Printf(TEXT("\"Heave to, trader. Put %s out the lock and you go on your way. Or don't, and we take the lot.\""), *What);
		FSpaceMenuRow& Pay = Page.Add(TEXT("Put it out the lock"));
		Pay.Hint = FString::Printf(TEXT("%s, gone; they take it and leave you be"), *What);
		Pay.Act = [this]() { AnswerShakedown(EShakedownAnswer::Pay); };
		FSpaceMenuRow& No = Page.Add(TEXT("Refuse"));
		No.Hint = TEXT("they come on, all of them");
		No.Act = [this]() { AnswerShakedown(EShakedownAnswer::Refuse); };
		FSpaceMenuRow& Warn = Page.Add(TEXT("Warn them off"));
		Warn.Hint = FString::Printf(TEXT("about %d in 10 they believe you; if not, they come on"), FMath::RoundToInt32(Believe * 10.0));
		Warn.Act = [this]() { AnswerShakedown(EShakedownAnswer::WarnOff); };
	});
	return true;
}

void ASpaceGameMode::AnswerShakedown(const EShakedownAnswer Answer)
{
	if (!Shakedown.bOpen)
	{
		return;
	}
	Shakedown.bOpen = false;
	if (MenuStack.IsOpen())
	{
		MenuStack.Close();
	}
	bool bGo = Answer == EShakedownAnswer::Pay;
	if (Answer == EShakedownAnswer::Pay)
	{
		// Out the lock: they take it and go. (Her crew think the less of her for it.)
		int32 Gone = 0;
		for (const TPair<int32, int32>& Each : Shakedown.Goods)
		{
			Gone += Economy.Hold().Remove(Each.Key, Each.Value);
		}
		++ShakedownsPaid;
		Economy.CrewConscience(0.0, -2.0, -1.0); // (the hard cases worst: paying raiders off)
		Announce(FString::Printf(TEXT("%d T OUT THE LOCK: THE RAIDERS TAKE IT AND GO"), Gone));
		UE_LOG(LogTemp, Display, TEXT("[shakedown] she pays: %d t out the lock"), Gone);
	}
	else if (Answer == EShakedownAnswer::WarnOff)
	{
		const double Chance = WarnOffChance();
		bGo = FMath::FRand() < Chance;
		Announce(bGo ? TEXT("THEY THINK BETTER OF IT AND SHEER OFF") : TEXT("THEY LAUGH AT YOU, AND COME ON"));
		Economy.CrewMorale(bGo ? 3.0 : 0.0); // (a captain who faces raiders down)
		UE_LOG(LogTemp, Display, TEXT("[shakedown] she warns them off (%.0f%%): %s"), Chance * 100.0, bGo ? TEXT("they go") : TEXT("they come on"));
	}
	else
	{
		Announce(TEXT("YOU REFUSE: THE RAIDERS COME ON"));
		UE_LOG(LogTemp, Display, TEXT("[shakedown] she refuses"));
	}
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Shakedown.Raiders)
	{
		ASpaceRaider* Raider = Each.Get();
		if (!Raider || !Raider->IsAlive())
		{
			continue;
		}
		if (bGo)
		{
			Raider->BreakOff();
		}
		else
		{
			// Back to it, on her (the fight is set out as any is, next time it is looked for).
			Raider->Command = ASpaceRaider::FCommand();
		}
	}
	Shakedown.Raiders.Reset();
	SkirmishClock = 0.0;
	// Coming on: her fight, with them (not one between them and whoever else is about).
	if (!bGo && Ship && Ship->HasPilot() && (!FleetWar.IsValid() || FleetWar->bOver))
	{
		if (FleetWar.IsValid())
		{
			EndEngagement();
		}
		StartSkirmish();
	}
}

void ASpaceGameMode::OfferTerms()
{
	bTermsOffered = true;
	bTermsOpen = true;
	TermsClock = 0.0;
	SpaceLog::Alarm(*this, TEXT("THE RAIDERS HAIL YOU: THEY OFFER TERMS"));
	UE_LOG(LogTemp, Display, TEXT("[shakedown] beaten (hull %.0f%%, shields %.0f%%): the raiders offer terms"), Ship->HullLevel() * 100.0, Ship->Shield() * 100.0);
	MenuStack.Open([this](FSpaceMenuPage& Page)
	{
		Page.Title = TEXT("The Red Kites offer terms");
		Page.Glyph = TEXT("warning");
		Page.Subtitle = TEXT("\"Your shields are gone and you're leaking air, trader. The whole hold out the lock and you can limp home. Last offer.\"");
		FSpaceMenuRow& Take = Page.Add(TEXT("Put it all out the lock"));
		Take.Hint = TEXT("every tonne of your goods, gone; they break off and let you go");
		Take.Act = [this]() { AnswerTerms(true); };
		FSpaceMenuRow& No = Page.Add(TEXT("Fight on"));
		No.Hint = TEXT("they will not offer again");
		No.Act = [this]() { AnswerTerms(false); };
	});
}

void ASpaceGameMode::AnswerTerms(const bool bTake)
{
	if (!bTermsOpen)
	{
		return;
	}
	bTermsOpen = false;
	if (MenuStack.IsOpen())
	{
		MenuStack.Close();
	}
	FSpaceFleetBattle* War = FleetWar.Get();
	if (!bTake || !War)
	{
		Announce(TEXT("YOU FIGHT ON"));
		UE_LOG(LogTemp, Display, TEXT("[shakedown] she fights on"));
		return;
	}
	int32 Gone = 0;
	for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
	{
		const int32 Type = SpaceItems::OfGood(Good);
		Gone += Type >= 0 ? Economy.Hold().Remove(Type, Economy.Hold().Count(Type)) : 0;
	}
	// They take it and go: every raider of their side breaks off.
	const int32 Theirs = War->PlayerSide == 0 ? 1 : 0;
	for (const FFleetGroup& Each : War->Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Side == Theirs ? Each.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
		{
			if (ASpaceRaider* Raider = Craft.Get(); Raider && Raider->IsAlive() && !Raider->IsCapital())
			{
				Raider->BreakOff();
			}
		}
	}
	++ShakedownsPaid;
	Economy.CrewConscience(1.0, -3.0, -3.0); // (glad to be alive, the upright; the hard cases ashamed of it)
	Announce(FString::Printf(TEXT("%d T OUT THE LOCK: THE RAIDERS TAKE IT AND BREAK OFF"), Gone));
	UE_LOG(LogTemp, Display, TEXT("[shakedown] she takes their terms: %d t out the lock"), Gone);
}

void ASpaceGameMode::TickShakedown(const float DeltaSeconds)
{
	// Terms, in a fight against raiders that is going badly for her: once a fight.
	const FSpaceFleetBattle* War = FleetWar.Get();
	if (!War || War->bOver)
	{
		bTermsOffered = false;
		if (bTermsOpen)
		{
			AnswerTerms(false);
		}
	}
	else if (bTermsOpen)
	{
		TermsClock += DeltaSeconds;
		if (TermsClock > 15.0 || (TermsClock > 0.5 && !MenuStack.IsOpen()) || !Ship || Ship->IsWrecked())
		{
			AnswerTerms(false);
		}
	}
	else if (bShakedowns && !bTermsOffered && !Shakedown.bOpen && Ship && Ship->HasPilot() && !MenuStack.IsOpen() && War->PlayerSide >= 0 && War->Sides.Num() == 2
		&& War->Sides[War->PlayerSide == 0 ? 1 : 0].Faction == ESpaceFaction::Kites && Ship->Shield() < 0.05 && Ship->HullLevel() < 0.35 && !Ship->IsWrecked())
	{
		int32 Tonnes = 0;
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			const int32 Type = SpaceItems::OfGood(Good);
			Tonnes += Type >= 0 ? Economy.Hold().Count(Type) : 0;
		}
		if (Tonnes > 0)
		{
			OfferTerms();
		}
	}
	if (!Shakedown.bOpen)
	{
		return;
	}
	Shakedown.Clock += DeltaSeconds;
	bool bAny = false;
	bool bHit = false;
	int32 Index = 0;
	for (int32 Each = 0; Each < Shakedown.Raiders.Num(); ++Each)
	{
		ASpaceRaider* Raider = Shakedown.Raiders[Each].Get();
		if (!Raider || !Raider->IsAlive() || Raider->HasFled())
		{
			bHit = bHit || (Raider && !Raider->IsAlive());
			continue;
		}
		bAny = true;
		bHit = bHit || SpaceShakedownPart::Health(Raider) < Shakedown.Health[Each] - 0.01;
		// On her quarter, two and a half kilometres off, keeping her course and speed.
		if (Ship)
		{
			const FVector Off = Ship->GetActorRightVector() * (Index % 2 == 0 ? 1.0 : -1.0) * (250000.0 + 60000.0 * (Index / 2)) - Ship->GetActorForwardVector() * 120000.0;
			Raider->Command.StationCm = Ship->GetActorLocation() + Off;
			Raider->Command.StationVelocity = Ship->Velocity();
			Raider->Command.FacingCm = (Ship->GetActorLocation() - Raider->GetActorLocation()).GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
		}
		++Index;
	}
	if (!bAny)
	{
		// (All gone: nothing to answer.)
		Shakedown.bOpen = false;
		Shakedown.Raiders.Reset();
		if (MenuStack.IsOpen())
		{
			MenuStack.Close();
		}
		return;
	}
	// Fired on while they wait, or no answer (the channel cut, or long silence), or away by jump: a refusal.
	const bool bGone = !Ship || Ship->IsWrecked() || Ship->IsLanded() || Ship->JumpState() != ASpaceShip::EJump::None;
	Shakedown.bMenuSeen = Shakedown.bMenuSeen || MenuStack.IsOpen();
	const bool bCut = Shakedown.bMenuSeen && !MenuStack.IsOpen() && Shakedown.Clock > 0.5;
	if (bHit || bGone || bCut || Shakedown.Clock > 25.0)
	{
		if (bHit)
		{
			SpaceLog::Alarm(*this, TEXT("FIRED ON: THE RAIDERS COME ON"));
		}
		AnswerShakedown(EShakedownAnswer::Refuse);
	}
}
