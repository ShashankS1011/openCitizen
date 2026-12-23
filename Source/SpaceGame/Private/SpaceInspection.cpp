// Patrols stopping her: a lawful power's patrol that comes near her out in the lanes may stop her to search her hold.
// The more its people suspect her (and the more so running dark, or wanted by them), the likelier; one she has sworn to
// leaves her be. Stopped, the patrol holds off on her quarter and hails her. She lets them search (arms they mind are
// taken and she is fined; a clean hold eases their suspicion), offers them something to look the other way (some take
// it; others take offence, think the worse of her and search all the same), or refuses (they open fire, and their people
// hear of it). Running from them (out of hailing range, or away by jump) or long silence is a refusal.

#include "SpaceGameMode.h"
#include "SpaceLog.h"

#include "SpaceBattle.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWorld.h"

int32 ASpaceGameMode::InspectionBribe() const
{
	// Enough to be worth their while: more for a hold they would mind finding.
	return 150 + 90 * Economy.Held(ESpaceGood::Ordnance);
}

double ASpaceGameMode::BribeTaken() const
{
	// The government's own navy is the hardest to buy; the more they already suspect her, the less they will take it.
	const ESpaceFaction By = Inspection.By;
	const double Strict = By == ESpaceFaction::Concord ? 0.2 : 0.0;
	return FMath::Clamp(0.55 - Strict - Sim.SuspicionOf(By) / 100.0, 0.1, 0.8);
}

void ASpaceGameMode::AnswerInspection(const EInspectionAnswer Answer)
{
	if (!Inspection.bOpen)
	{
		return;
	}
	Inspection.bOpen = false;
	if (MenuStack.IsOpen())
	{
		MenuStack.Close();
	}
	const ESpaceFaction By = Inspection.By;
	const FString Whose = By < ESpaceFaction::Count ? FString(FSpaceFactions::Info(By).Short).ToUpper() : FString(TEXT("THE"));
	bool bSearch = Answer == EInspectionAnswer::Submit;
	if (Answer == EInspectionAnswer::Bribe)
	{
		const int32 Price = InspectionBribe();
		if (Economy.Credits() >= Price && FMath::FRand() < BribeTaken())
		{
			Economy.Spend(Price);
			Sim.SuspectPlayer(By, 1.0, TEXT("paid a patrol to look the other way"), Factions);
			Economy.CrewConscience(-2.0, 1.0, 0.0);
			Inspection.Result = TEXT("bribed");
			Announce(FString::Printf(TEXT("THE %s PATROL TAKES %d CR AND LOOKS THE OTHER WAY"), *Whose, Price));
			UE_LOG(LogTemp, Display, TEXT("[inspection] the %s patrol takes %d cr"), *Whose, Price);
		}
		else
		{
			// Offended (or she had not the money): they think the worse of her, and look all the same.
			Factions.Adjust(By, -3.0, TEXT("offered a patrol a bribe"));
			Sim.SuspectPlayer(By, 4.0, TEXT("offered a patrol a bribe"), Factions);
			Announce(FString::Printf(TEXT("THE %s PATROL TAKES OFFENCE AND SEARCHES YOU ALL THE SAME"), *Whose));
			UE_LOG(LogTemp, Display, TEXT("[inspection] the %s patrol will not be bought"), *Whose);
			bSearch = true;
		}
	}
	if (bSearch)
	{
		const int32 Arms = Economy.Held(ESpaceGood::Ordnance);
		const FString Found = Sim.SearchedInSpace(By, Economy, Factions);
		Inspection.Result = Economy.Held(ESpaceGood::Ordnance) < Arms ? TEXT("arms found") : TEXT("clean");
		Announce(Found);
		UE_LOG(LogTemp, Display, TEXT("[inspection] searched: %s"), *Found);
	}
	if (Answer == EInspectionAnswer::Refuse)
	{
		// They open fire, and their people hear of it.
		if (By < ESpaceFaction::Count)
		{
			Factions.Attacked(By);
			Announce(Factions.TakeNews());
			Sim.SuspectPlayer(By, 5.0, TEXT("refused a patrol's search"), Factions);
		}
		Inspection.Result = TEXT("refused");
		Economy.CrewConscience(-3.0, 1.0, -1.0); // (guns on the law: the upright hands like it least)
		SpaceLog::Alarm(*this, FString::Printf(TEXT("YOU REFUSE: THE %s PATROL OPENS FIRE"), *Whose));
		UE_LOG(LogTemp, Display, TEXT("[inspection] she refuses the %s patrol"), *Whose);
	}
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Inspection.Patrol)
	{
		if (ASpaceRaider* Craft = Each.Get(); Craft && Craft->IsAlive())
		{
			Craft->Command = ASpaceRaider::FCommand();
			if (Answer == EInspectionAnswer::Refuse)
			{
				Craft->Provoke();
			}
		}
	}
	Inspection.Patrol.Reset();
	SkirmishClock = 0.0;
	// Refused: her fight, with them.
	if (Answer == EInspectionAnswer::Refuse && Ship && Ship->HasPilot() && (!FleetWar.IsValid() || FleetWar->bOver))
	{
		if (FleetWar.IsValid())
		{
			EndEngagement();
		}
		StartSkirmish();
	}
}

void ASpaceGameMode::TickInspection(const float DeltaSeconds)
{
	if (!Ship || !Battle)
	{
		return;
	}
	if (Inspection.bOpen)
	{
		Inspection.Clock += DeltaSeconds;
		bool bAny = false;
		int32 Index = 0;
		double Nearest = 1.0e12;
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Inspection.Patrol)
		{
			ASpaceRaider* Craft = Each.Get();
			if (!Craft || !Craft->IsAlive() || Craft->HasFled())
			{
				continue;
			}
			bAny = true;
			Nearest = FMath::Min(Nearest, FVector::Dist(Craft->GetActorLocation(), Ship->GetActorLocation()));
			// Off her quarter, a kilometre and a half, keeping her course and speed.
			const FVector Off = Ship->GetActorRightVector() * (Index % 2 == 0 ? 1.0 : -1.0) * (150000.0 + 50000.0 * (Index / 2)) + Ship->GetActorUpVector() * 40000.0;
			Craft->Command.StationCm = Ship->GetActorLocation() + Off;
			Craft->Command.StationVelocity = Ship->Velocity();
			Craft->Command.FacingCm = Ship->GetActorForwardVector();
			++Index;
		}
		if (!bAny)
		{
			Inspection.bOpen = false;
			if (MenuStack.IsOpen())
			{
				MenuStack.Close();
			}
			return;
		}
		// Run from them (past hailing range, or away by jump), the channel cut, or long silence: a refusal.
		Inspection.bMenuSeen = Inspection.bMenuSeen || MenuStack.IsOpen();
		const bool bRan = Nearest > 3000000.0 || Ship->JumpState() != ASpaceShip::EJump::None;
		const bool bCut = Inspection.bMenuSeen && !MenuStack.IsOpen() && Inspection.Clock > 0.5;
		if (bRan || bCut || Inspection.Clock > 30.0 || Ship->IsWrecked())
		{
			AnswerInspection(EInspectionAnswer::Refuse);
		}
		return;
	}
	InspectClock -= DeltaSeconds;
	if (InspectClock > 0.0)
	{
		return;
	}
	InspectClock = 1.0;
	if (!bInspections || !Sim.IsBuilt() || (FleetWar.IsValid() && !FleetWar->bOver) || Shakedown.bOpen || bTermsOpen || MenuStack.IsOpen() || !Ship->HasPilot() || Ship->IsLanded()
		|| Ship->JumpState() != ASpaceShip::EJump::None || Ship->IsWrecked())
	{
		return;
	}
	// A patrol of a lawful power, not at odds with her, coming within twelve kilometres, that has not looked her over yet.
	ASpaceRaider* Lead = nullptr;
	double Best = 1200000.0;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		const ESpaceFaction Whose = Each ? Each->Faction() : ESpaceFaction::None;
		if (!Each || !Each->IsAlive() || Each->HasFled() || Each->Part() != ESpaceCraftRole::Fighter || Each->Command.bActive || Each->IsHostile() || Whose >= ESpaceFaction::Count
			|| Whose == ESpaceFaction::Kites || Sim.IsPirate(Whose) || Whose == Factions.Member() || Inspected.Contains(Each) || Each->Job() > 0)
		{
			continue;
		}
		const double Far = FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation());
		if (Far < Best)
		{
			Best = Far;
			Lead = Each;
		}
	}
	if (!Lead)
	{
		return;
	}
	// The patrol: it and its fellows near it. Each looks her over once, stopped or not.
	const ESpaceFaction By = Lead->Faction();
	TArray<ASpaceRaider*> Patrol;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each && Each->IsAlive() && !Each->HasFled() && Each->Faction() == By && Each->Part() == ESpaceCraftRole::Fighter && !Each->Command.bActive
			&& FVector::Dist(Each->GetActorLocation(), Lead->GetActorLocation()) < 500000.0)
		{
			Patrol.Add(Each);
			Inspected.Add(Each);
		}
	}
	const double Odds = InspectionOdds >= 0.0 ? InspectionOdds
		: FMath::Clamp(0.15 + Sim.SuspicionOf(By) / 150.0 + (Ship->IsDark() ? 0.15 : 0.0) + (Sim.IsWantedBy(By) ? 0.5 : 0.0), 0.0, 0.85);
	if (FMath::FRand() >= Odds)
	{
		return;
	}
	Inspection = FInspection();
	Inspection.bOpen = true;
	Inspection.By = By;
	for (ASpaceRaider* Each : Patrol)
	{
		Inspection.Patrol.Add(Each);
		Each->Command = ASpaceRaider::FCommand();
		Each->Command.bActive = true;
		Each->Command.Stance = ASpaceRaider::EStance::HoldFire;
		Each->Command.LeashCm = 0.0;
	}
	const FString Whose = FString(FSpaceFactions::Info(By).Name);
	const int32 Price = InspectionBribe();
	const double Taken = BribeTaken();
	SpaceLog::Alarm(*this, FString::Printf(TEXT("THE %s PATROL ORDERS YOU TO HEAVE TO"), *FString(FSpaceFactions::Info(By).Short).ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[inspection] a %s patrol of %d stops her (%.0f%%)"), *Whose, Patrol.Num(), Odds * 100.0);
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this, Whose, Price, Taken](FSpaceMenuPage& Page)
	{
		Page.Title = FString::Printf(TEXT("A %s patrol hails you"), *Whose);
		Page.Glyph = TEXT("shield");
		Page.Subtitle = TEXT("\"Heave to and stand by to be searched. Make no move toward your guns.\"");
		FSpaceMenuRow& Let = Page.Add(TEXT("Let them search"));
		Let.Hint = TEXT("arms they mind are taken and you are fined; a clean hold, and they think the better of you");
		Let.Act = [this]() { AnswerInspection(EInspectionAnswer::Submit); };
		FSpaceMenuRow& Pay = Page.Add(FString::Printf(TEXT("Offer them %d cr to look the other way"), Price));
		Pay.Hint = FString::Printf(TEXT("about %d in 10 take it; the rest take offence and search you anyway"), FMath::RoundToInt32(Taken * 10.0));
		Pay.Act = [this]() { AnswerInspection(EInspectionAnswer::Bribe); };
		FSpaceMenuRow& No = Page.Add(TEXT("Refuse"));
		No.Hint = TEXT("they open fire, and their people will hear of it");
		No.Act = [this]() { AnswerInspection(EInspectionAnswer::Refuse); };
	});
}
